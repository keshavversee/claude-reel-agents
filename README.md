# Claude Reel Agents 🤖🎬

**6 Claude AI agents jo milkar Instagram Reels / YouTube Shorts banate hain** — research se lekar render aur schedule tak.
Aapka kaam: bas **approve** karna. By [@keshav.techai](https://instagram.com/keshav.techai) · Resource page: https://keshav-tech-ai.vercel.app/r/agent

```
 Researcher ─┐
             ├─► Script writer ─► Video editor ─► Approval agent ─► AAP "haan" ─► Uploader
 Competitor ─┘   (Hinglish +     (voice, captions,  (facts, sync,                 (YouTube schedule,
                  sources)        music, render)     rights, repeats)               links, stats)
```

| Agent | File | Kya karta hai |
|---|---|---|
| Researcher | `.claude/agents/researcher.md` | YouTube/Reddit/X/news se trending topics + fact sources |
| Competitor analyst | `.claude/agents/competitor-analyst.md` | niche ke top reels ka hook/format/timing |
| Script writer | `.claude/agents/video-generator.md` | topic → reel script (beats, voice, captions, visuals) |
| Video editor | `.claude/agents/video-editor.md` | voice + captions + SFX + music → MP4 render, frame check |
| Approval agent | `.claude/agents/approval-controller.md` | quality rules: facts, fake news, sync, rights, repeats |
| Uploader | `.claude/agents/auto-uploader.md` | sirf approved reels: YouTube schedule, logs |

Ek command sab chalati hai: **`/daily-reels <channel>`** (`.claude/commands/daily-reels.md`).

## Kya chahiye (sab free tier pe chal jaata hai)
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) (desktop app ya CLI)
- [HyperFrames](https://hyperframes.heygen.com/) (HTML → video render) + Node.js
- Python 3.11+ (`numpy`, `soundfile`), [FFmpeg](https://ffmpeg.org/), [whisper.cpp](https://github.com/ggerganov/whisper.cpp) (`ggml-base` model, word timings ke liye)
- Free Gemini API key ([Google AI Studio](https://aistudio.google.com/)) → `Studio/.secrets/gemini.key` mein (**kabhi commit mat karna**, `.gitignore` mein hai)

## Setup (10 min)
1. Ye repo clone karo aur folder Claude Code mein kholo.
2. `Channels/example-channel/` ko copy karke apne channel ka naam do; `channel.json` (handle, rang, voice) aur `brain/identity.md` bharo.
3. Gemini key `Studio/.secrets/gemini.key` mein daalo.
4. Ek example reel banao:
   ```
   python Studio/tools/make_reel.py Channels/example-channel/reels/example-pastel.json --snap --no-queue
   ```
5. Roz ke liye: Claude Code mein `/daily-reels example-channel` → 3 scripts → render → approval request.

## 4 reel styles (har reel alag dikhe)
| Template | Look | Kab use karein |
|---|---|---|
| `map` | dark animated node map, camera node-to-node, panels (list / VS / ring / apps) | systems, workflows, tool setups |
| `pastel` | light pastel, white app cards, top karaoke captions | paisa, padhai, naukri, phone tricks |
| `kinetic` (editorial) | cream + red, bold type, real UI objects | quick tips, tool lists, "galti mat karo" |
| `footage` | aapki phone shooting + title, chips, captions, CTA | behind-the-scenes, real setup |

Har template ka reel JSON format uski `build.py` ke upar likha hai; examples `Channels/example-channel/reels/` mein.
Bonus: `Studio/agents-live/index.html` — shooting ke liye live "agents dashboard" (F11 full screen).

## Rules jo kabhi nahi tootte
- Kuch bhi post nahi hota jab tak aap chat mein **"haan"** na bolo.
- Accounts, passwords, API keys sirf aap khud daalte ho.
- Har fact ka source; doosre creators ka script/visual copy nahi, sirf structure.
- CC BY music ho to caption mein credit.

## Note
Ye mera personal studio setup hai, as-is share kiya hai (MIT license). Paths aur voice models apne hisaab se badal lena.
Sawal? Instagram pe [@keshav.techai](https://instagram.com/keshav.techai) pe **AGENT** comment karo.
