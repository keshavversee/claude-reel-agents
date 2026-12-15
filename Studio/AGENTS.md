# Studio agent system (6 agents + brains + dashboard)

Inspired by the "6 AI employees" reel (@vanshh_ai) and the "Katran" autopilot reel (@harshilrekhi):
agents find ideas, study competitors, make, edit, quality-check and upload — the user only approves.

```
            ┌────────────── Controller brain (Studio/brain/controller.md) ──────────────┐
 Researcher ─┐                                                                         │
             ├─► Video generator ─► Video editor ─► Approval controller ─► USER "yes" ─► Auto uploader
 Competitor ─┘   (scripts)          (render+queue)   (QC, reject/pass)                    (post + stats)
     ▲                                                                                     │
     └──────────── Channel brain (Channels/<slug>/brain/*.md) ◄────── analytics ───────────┘
```

| Agent | File | Does | Writes |
|---|---|---|---|
| Researcher | `.claude/agents/researcher.md` | web/YouTube/Reddit/X/GitHub/news research, fact sources | `Channels/<slug>/research/<date>.md` |
| Competitor analyst | `.claude/agents/competitor-analyst.md` | studies competitors' latest top reels (public data only) | `brain/competitors.md`, `brain/formats.md` |
| Video generator | `.claude/agents/video-generator.md` | topic → reel script (voice + on-screen text + animated objects) | `Channels/<slug>/reels/*.json` |
| Video editor | `.claude/agents/video-editor.md` | voice, scenes, music, SFX, transitions, frame check, render | `Exports/`, `Publishing/queue/` |
| Approval controller | `.claude/agents/approval-controller.md` | controller rules: facts, fake news, format, hook, repeats, rights | `qc.md`, rejects → `Publishing/rejected/` |
| Auto uploader | `.claude/agents/auto-uploader.md` | posts approved days via official APIs, logs links, pulls stats | `Publishing/log.md`, `brain/history.md` |

## Brains (memory, so the AI never forgets)
- `Studio/brain/controller.md` — quality rules for every channel (the "controller brain").
- `Channels/<slug>/brain/` — `identity.md` (niche, audience, do/don't), `design.md` (look + user feedback),
  `formats.md` (hooks, reel shapes, performance notes), `competitors.md`, `history.md` (every topic, status, views),
  `freebies.md` (what each "comment X" CTA sends).

## Run it
- In Claude Code (open this folder): `/daily-reels keshav-tech-ai` (optional: date, count).
  New agents/commands load when a new session starts in this folder.
- Dashboard: `python Studio/tools/dashboard.py` → open `Studio/dashboard.html`.

## Rules that never change
- Nothing is posted without the user's own "yes" in chat for that day.
- Accounts, logins, passwords and API keys are always created and entered by the user.
- Facts must have official sources; rejected reels never stay in the posting queue.
