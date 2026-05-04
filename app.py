import asyncio
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

# Import agent and skills metadata from main
from llmfy import Message, Role

from main import _skills, agent, agent_plain

load_dotenv()

SKILLS_DIR = Path(__file__).parent / "skills"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _skill_badges() -> str:
    if not _skills:
        return "_No skills loaded._"
    badges = " &nbsp;·&nbsp; ".join(f"`{s['name']}`" for s in _skills)
    return f"**Active skills:** {badges}"


async def _chat(message: str, history: list[dict], include_skills: bool) -> str:
    selected_agent = agent if include_skills else agent_plain
    reply = await selected_agent.invoke(
        {"messages": [Message(role=Role.USER, content=message)]},
        session_id=f"gradio-{'skills' if include_skills else 'plain'}",
    )
    last = reply["messages"][-1]
    return last.content


def chat_fn(message: str, history: list[dict]) -> str:
    return asyncio.run(_chat(message, history, include_skills=True))


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

skill_info = _skill_badges()
skill_count = len(_skills)

with gr.Blocks(title="Agent Demo", theme=gr.themes.Soft()) as demo:  # type: ignore
    gr.Markdown(
        """
# 🤖 Agent Asep - Skills Demo
        """
    )

    chatbot = gr.ChatInterface(
        fn=chat_fn,
        chatbot=gr.Chatbot(
            height=500,
            placeholder="<strong>Asep siap membantu!</strong><br>Tanya apa saja atau gunakan skill yang tersedia.",
            show_label=False,
        ),
        textbox=gr.Textbox(
            placeholder="Tulis pesan di sini...",
            container=False,
        ),
        cache_examples=False,
    )

    # with gr.Accordion("Skills yang tersedia", open=False):
    #     rows = []
    #     for s in _skills:
    #         rows.append([s["name"], s["description"]])
    #     gr.DataFrame(
    #         value=rows,
    #         headers=["Nama Skill", "Deskripsi"],
    #         interactive=False,
    #         wrap=True,
    #     )

if __name__ == "__main__":
    demo.launch(share=False, debug=True)
