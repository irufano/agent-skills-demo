# 🎓 Demo Agent Skills

Tiga contoh skill dari sederhana ke kompleks — siap dicoba langsung.

---

## Struktur Demo

```
demo-skills/
│
├── rekap_harian/          ← LEVEL 1: Paling sederhana
│   └── SKILL.md               Hanya satu file, tidak ada referensi/scripts
│
├── review_pr/             ← LEVEL 2: Menengah
│   ├── SKILL.md               Ada referensi dan script pendukung
│   ├── references/
│   │   └── coding-standards.md
│   └── scripts/
│       └── hitung-kompleksitas.py
│
└── analisis_feedback/     ← LEVEL 3: Paling lengkap
    ├── SKILL.md               Ada referensi, script, dan analisis multi-langkah
    ├── references/
    │   └── kategori-feedback.md
    └── scripts/
        └── hitung-sentimen.py
```

---

## Cara Pakai

### Di Claude Code
Letakkan folder skill di `.claude/skills/` dalam project kamu:
```
project-kamu/
└── .claude/
    └── skills/
        └── rekap-harian/
            └── SKILL.md
```
Claude akan otomatis menemukan dan menggunakan skill yang relevan.

### Di VS Code + GitHub Copilot
Letakkan di `.github/skills/` atau folder yang dikonfigurasi di settings `chat.agentSkillsLocations`.

### Di Cursor / OpenCode
Letakkan di `.agents/skills/` dalam root project.

---

## Cara Trigger Skill

Skill aktif secara **otomatis** berdasarkan instruksi user.
Kamu juga bisa memanggilnya **eksplisit** dengan `/nama-skill`.

| Skill | Trigger Otomatis | Trigger Eksplisit |
|-------|-----------------|-------------------|
| rekap-harian | "buat daily report saya" | `/rekap-harian` |
| review-pr | "tolong review kode ini" | `/review-pr` |
| analisis-feedback | "analisis feedback ini" | `/analisis-feedback` |

---

## Yang Bisa Dipelajari dari Demo Ini

| Skill | Konsep yang Didemonstrasikan |
|-------|------------------------------|
| `1-rekap-harian` | Skill paling minimal: nama, deskripsi, instruksi |
| `2-review-pr` | Referensi eksternal + script yang bisa dijalankan |
| `3-analisis-feedback` | Workflow multi-langkah + analisis tematik terstruktur |

---

## Tips Membuat Skill Sendiri

1. **Mulai dari `description` yang baik** — ini yang menentukan kapan skill dipanggil
2. **Tulis "Gunakan ketika..."** di description untuk trigger yang tepat
3. **Batasi SKILL.md di bawah 500 baris** — pindahkan detail ke `references/`
4. **Script hanya untuk komputasi** — bukan untuk logika yang bisa dijelaskan teks
5. **Test trigger-nya** — coba instruksi yang seharusnya memanggilnya, dan yang seharusnya tidak
