import asyncio
import subprocess
from pathlib import Path
from typing import List, TypedDict, cast

import yaml
from dotenv import load_dotenv
from llmfy import (
    END,
    START,
    FlowEngine,
    InMemoryCheckpointer,
    LLMfy,
    Message,
    OpenAIModel,
    Role,
    Tool,
    ToolRegistry,
    tools_node,
)
from typing_extensions import Annotated

load_dotenv()

SKILLS_DIR = Path(__file__).parent / "skills"


# ============================================================================
# Progressive Disclosure — Tier 1: Skills Discovery
# ============================================================================

def _load_skills(skills_dir: Path) -> list[dict]:
    """Scan skills dir, parse SKILL.md frontmatter, return catalog entries."""
    skills = []
    if not skills_dir.exists():
        return skills
    for item in sorted(skills_dir.iterdir()):
        if item.is_dir():
            skill_file = item / "SKILL.md"
            if skill_file.exists():
                raw = skill_file.read_text(encoding="utf-8")
                if raw.startswith("---"):
                    parts = raw.split("---", 2)
                    if len(parts) >= 3:
                        meta = yaml.safe_load(parts[1]) or {}
                        body = parts[2].strip()
                        skills.append({
                            "name": meta.get("name", item.name),
                            "description": meta.get("description", "").strip(),
                            "dir": item,
                            "body": body,
                        })
    return skills


_skills: list[dict] = _load_skills(SKILLS_DIR)


def _build_skills_catalog() -> str:
    if not _skills:
        return "No skills available."
    lines = ["**Available Skills** (call `activate_skill` to load full instructions):"]
    for s in _skills:
        lines.append(f"- `{s['name']}`: {s['description']}")
    return "\n".join(lines)


# ============================================================================
# State
# ============================================================================

def add_message(old_messages: List[Message], new_message: List[Message]):
    if old_messages is None:
        return new_message
    return old_messages + new_message


class AppState(TypedDict):
    messages: Annotated[list[Message], add_message]
    status: str


# ============================================================================
# Agent
# ============================================================================

def build_agent(include_skills: bool = True):
    checkpointer = InMemoryCheckpointer()

    # --- Existing utility tools ---

    @Tool()
    def get_current_weather(location: str, unit: str = "celsius") -> str:
        """Get the current weather for a location."""
        return f"The weather in {location} is 22 degrees {unit}"

    @Tool()
    def get_current_time(location: str) -> str:
        """Get the current time for a location."""
        return f"The time in {location} is 09:00 AM"

    @Tool()
    def get_laporan_keuangan_pribadi(nama: str, bulan: str, tahun: int) -> dict:
        """Mendapatkan laporan keuangan pribadi seseorang berdasarkan nama, bulan, dan tahun.
        Mengembalikan pemasukan, pengeluaran, tabungan, dan ringkasan per kategori.
        """
        dummy_data = {
            "nama": nama,
            "periode": f"{bulan} {tahun}",
            "pemasukan": {
                "gaji": 8_000_000,
                "freelance": 2_500_000,
                "investasi": 500_000,
                "total": 11_000_000,
            },
            "pengeluaran": {
                "kebutuhan_pokok": 2_000_000,
                "transportasi": 800_000,
                "tagihan_listrik_air": 400_000,
                "makan_minum": 1_500_000,
                "hiburan": 600_000,
                "kesehatan": 300_000,
                "lain_lain": 400_000,
                "total": 6_000_000,
            },
            "tabungan": 3_500_000,
            "investasi_bulanan": 1_500_000,
            "saldo_akhir": 5_000_000,
            "rasio_tabungan": "31.8%",
            "status": "sehat",
        }
        return dummy_data

    # --- Progressive Disclosure: Tier 2 — Activate skill ---

    @Tool()
    def activate_skill(skill_name: str) -> str:
        """Load the full instructions for a named skill. Call this when the user's request matches a skill description."""
        for s in _skills:
            if s["name"] == skill_name:
                return f"<skill name='{skill_name}'>\n{s['body']}\n</skill>"
        available = [s["name"] for s in _skills]
        return f"Skill '{skill_name}' not found. Available skills: {available}"

    # --- Progressive Disclosure: Tier 3 — Read reference file ---

    @Tool()
    def read_skill_resource(skill_name: str, resource_path: str) -> str:
        """Read a reference or resource file bundled with a skill (e.g. 'references/coding-standards.md')."""
        skill_dir: Path | None = None
        for s in _skills:
            if s["name"] == skill_name:
                skill_dir = Path(s["dir"])
                break
        if skill_dir is None:
            return f"Skill '{skill_name}' not found."

        resolved = (skill_dir / resource_path).resolve()
        if not str(resolved).startswith(str(skill_dir.resolve())):
            return "Error: path traversal outside skill directory is not allowed."
        if not resolved.exists():
            return f"Resource '{resource_path}' not found in skill '{skill_name}'."
        return resolved.read_text(encoding="utf-8")

    # --- Progressive Disclosure: Tier 3 — Run skill script ---

    @Tool()
    def run_skill_script(skill_name: str, script_name: str, input_text: str = "") -> str:
        """Execute a Python script bundled with a skill. Pass input_text as stdin to the script."""
        skill_dir: Path | None = None
        for s in _skills:
            if s["name"] == skill_name:
                skill_dir = Path(s["dir"])
                break
        if skill_dir is None:
            return f"Skill '{skill_name}' not found."

        scripts_dir = skill_dir / "scripts"
        script_path = (scripts_dir / script_name).resolve()
        if not str(script_path).startswith(str(scripts_dir.resolve())):
            return "Error: path traversal outside scripts directory is not allowed."
        if not script_path.exists():
            return f"Script '{script_name}' not found in skill '{skill_name}'."

        try:
            result = subprocess.run(
                ["python", str(script_path)],
                input=input_text,
                capture_output=True,
                text=True,
                timeout=30,
            )
            output = result.stdout
            if result.returncode != 0 and result.stderr:
                output += f"\nSTDERR: {result.stderr}"
            return output or "(no output)"
        except subprocess.TimeoutExpired:
            return "Error: script timed out after 30 seconds."
        except Exception as e:
            return f"Error running script: {e}"

    # --- Model + system prompt with Tier 1 catalog ---

    if include_skills:
        skills_catalog = _build_skills_catalog()
        system_message = f"""You are Asep, a helpful assistant with access to specialized skills.

{skills_catalog}

## MANDATORY: How to Use Skills (Progressive Disclosure)
**RULE: If the user's request matches any skill above, you MUST call `activate_skill(skill_name)` FIRST before doing anything else — even if you already have a relevant tool available. Never skip this step.**

1. Call `activate_skill(skill_name)` to load the full workflow instructions for the matching skill.
2. Follow the activated skill's instructions exactly — it will tell you which tools to call and in what order.
3. If the skill references a file (e.g. `references/coding-standards.md`), call `read_skill_resource(skill_name, resource_path)`.
4. If the skill asks you to run a script, call `run_skill_script(skill_name, script_name, input_text)`.

If the user types `/skill-name` (e.g. `/rekap-harian`), treat it as an explicit request to activate that skill — call `activate_skill(skill_name)` immediately."""
    else:
        system_message = "You are Asep, a helpful assistant."

    model = OpenAIModel(model="gpt-4o")
    llm = LLMfy(model, system_message=system_message)

    tools = [
        get_current_weather,
        get_current_time,
        get_laporan_keuangan_pribadi,
        *(
            [activate_skill, read_skill_resource, run_skill_script]
            if include_skills
            else []
        ),
    ]
    llm.register_tool(tools)
    tool_registry = ToolRegistry(tools, model)

    flow = FlowEngine(state_schema=AppState, checkpointer=checkpointer)

    def main_orchestrator(state: AppState):
        messages = state.get("messages", [])
        response = llm.chat(messages)
        last = response.messages[-1]
        if last.tool_calls:
            for tc in last.tool_calls:
                print(f"[tool_call] {tc.name}({tc.arguments})")
        else:
            print(f"[assistant] {(last.content or '')[:120]}")
        return {"messages": [last], "status": "main"}

    def tools_executor(state):
        tool_results = tools_node(
            messages=state.get("messages", []),
            registry=tool_registry,
        )
        for msg in tool_results:
            print(f"[tool_result] {str(msg.tool_results)[:120]}")
        return {"messages": tool_results}

    def should_continue(state):
        messages = state.get("messages", [])
        last_message = messages[-1]
        if last_message.tool_calls:
            return "tools"
        return END

    flow.add_node("main", main_orchestrator)
    flow.add_node("tools", tools_executor)
    flow.add_edge(START, "main")
    flow.add_edge("tools", "main")
    flow.add_conditional_edge("main", ["tools", END], should_continue)

    return flow.build()


# ============================================================================
# Main execution
# ============================================================================

agent = build_agent(include_skills=True)
agent_plain = build_agent(include_skills=False)


async def chat(message: str):
    result = await agent.invoke(
        {"messages": [Message(role=Role.USER, content=message)]},
        session_id="demo-session",
    )
    return cast(Message, result["messages"][-1])


async def main():
    print("=== Hoki Agent with Skills ===")
    print(f"Loaded {len(_skills)} skill(s): {[s['name'] for s in _skills]}")
    print("Type '/skill-name' to trigger a skill explicitly, or 'exit' to quit.\n")

    while True:
        user_msg = input("You: ")
        if user_msg.strip().lower() in ["exit", "quit"]:
            print("Hoki: Goodbye! 👋")
            break
        reply = await chat(user_msg)
        print(f"Hoki: {reply.content}\n")


if __name__ == "__main__":
    asyncio.run(main())
