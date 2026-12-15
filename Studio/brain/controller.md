# Controller brain (quality control for EVERY channel)

The approval agent reads this before passing any reel. A reel that fails any **hard rule** is rejected
(`post.json` → `status: "rejected"`, with reasons in `qc.md`) and goes back to the script writer.

## Hard rules (reject)
1. **Facts:** every claim, number, feature or price must be true today. Tool features/prices that change
   often must be checked against the official site in this run (link in `qc.md`). No "99% log" style made-up stats.
2. **No fake news / no rumours / no medical, legal or financial advice.** Finance = education only (SEBI rules).
3. **Format:** 1080x1920, 15–60 s, -16…-12 LUFS, hook visible on frame 0, the channel handle on screen is correct.
4. **Hook:** first line is a result, a shock or a clear promise in ≤ 8 words. "Aaj main batata hoon…" style intros fail.
5. **No dead air:** speech covers ≥ 80% of the reel; no scene holds > 3 s without motion.
6. **Not a repeat:** topic not posted in the last 30 days (`brain/history.md`).
7. **Rights:** only our own visuals, CC0/CC BY media with credits in `post.json`. No competitor footage, logos used as
   our brand, or copyrighted music.
8. **Promise kept:** if the CTA says "comment X for link/DM", the DM content must exist (`brain/freebies.md`).
   Until DM automation is live, CTAs say "Follow" or "Save" instead.
9. **Platform rules:** AI-generated voice/visuals → `ai_generated: true`.

## Soft rules (fix, then pass)
- One idea per beat, ≤ 12 words on screen per beat, keywords boxed.
- A new object or a visible change at least every 2–3 s.
- Ending: CTA + loop-friendly last frame.

## Output of QC
`qc.md` next to `post.json`: PASS/REJECT, each rule checked, sources for facts, fixes made.
