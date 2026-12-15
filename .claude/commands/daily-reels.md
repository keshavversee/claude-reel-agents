---
description: Run the full daily reel pipeline for a channel (research → competitors → scripts → render → QC → approval request → upload after the user's yes)
argument-hint: <channel-slug> [date YYYY-MM-DD, default tomorrow] [count, default channel posts_per_day]
---

Run the studio's 6-agent pipeline for channel **$1** (date: `$2` or tomorrow IST; reels: `$3` or the channel's
`posts_per_day`). Talk to the user in Hinglish. Work from `<project folder>`.

1. **Researcher** (subagent `researcher`): topics for the date → `Channels/$1/research/<date>.md`.
2. **Competitor analyst** (subagent `competitor-analyst`): run in parallel with step 1; updates
   `Channels/$1/brain/competitors.md` and `formats.md`.
3. **Video generator** (subagent `video-generator`): pick the best `count` topics using both outputs, write the
   reel JSONs for the date's posting slots.
4. **Video editor** (subagent `video-editor`): build, check frames, render, queue every reel. Reels can render one
   after another in the background.
5. **Approval controller** (subagent `approval-controller`): QC every queued item; rejected ones go back to step 3/4
   once (max one retry each); write `qc.md`s and the approval message.
6. **Ask the user** with the approval message: list each reel (time, title, hook, duration, path) and ask for a clear
   yes/no per day. Do not continue without their own words.
7. **Auto uploader** (subagent `auto-uploader`): only after the user's yes — the publishing desk records the approval
   (`uv run publish.py approve --date <d> --by "<user's words, time>"`) and posts at the scheduled times.

Finish with a short report: what was made, what was rejected and why, what is waiting for the user.
