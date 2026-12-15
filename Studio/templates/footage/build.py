"""'Footage' reel template: the user's own phone shots + premium overlays.

- landscape clips sit sharp in the middle with a blurred, zoomed copy of themselves filling the frame;
  vertical clips go full-bleed; every shot slowly pushes in, cuts land on beats with a flash + punch-in
- fixed top title (2 lines, `_word_` = italic serif orange box), a per-beat chip ("AGENT 01 · RESEARCHER")
- bottom white caption pill, 3 words at a time, karaoke snapped to the voice
- last beat: comment CTA card
Reel json: "template": "footage", "footage": {"A": "<abs path>", ...}, "title": "LINE 1|LINE _2_",
beat: "clip": {"src": "A", "from": 0.0, "kind": "land"|"vert"}, "chip", optional "sticker", "cta".
"""
import html as _html
import importlib.util
import os
import re
import shutil

W, H = 1080, 1920
HUB = "#FF6B2C"
_s = importlib.util.spec_from_file_location("mapt", os.path.join(os.path.dirname(__file__), "..", "map", "build.py"))
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
cap_times, icon = _m.cap_times, _m.icon


def esc(s):
    return _html.escape(str(s), quote=True)


def build(project, reel, channel, beats, total, env, voice_path, voice_dur, music, sfx_lib):
    fdir = os.path.join(project, "assets", "footage"); os.makedirs(fdir, exist_ok=True)
    src = {}
    for k, p in reel.get("footage", {}).items():
        dst = os.path.join(fdir, f"{k}.mp4")
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(p):
            shutil.copy(p, dst)
        src[k] = f"assets/footage/{k}.mp4"
    m = reel.get("footage_meta", {})  # {"A": {"dur": 9.06, "kind": "land"}}
    ev = [(0.0, "hit", 0.38, 0.9)]
    vids, js, chips, caps, extra = [], [], [], [], []
    n = len(beats)
    for i, (b, bt) in enumerate(zip(reel["beats"], beats)):
        st = bt["start"]; en = beats[i + 1]["start"] if i + 1 < n else total
        dur = en - st
        c = b.get("clip", {})
        k = c.get("src", "A"); frm = float(c.get("from", 0)); meta = m.get(k, {})
        avail = max(0.5, meta.get("dur", 10) - frm - 0.05)
        rate = max(0.6, min(1.0, avail / dur))           # slow the shot a little if the beat is longer than the footage
        kind = c.get("kind", meta.get("kind", "land"))
        common = f'data-start="{st:.3f}" data-duration="{dur:.3f}" data-media-start="{frm:.3f}" data-playback-rate="{rate:.3f}" muted playsinline'
        if kind == "land":
            vids.append(f'<video id="bg{i}" class="clip vbg" src="{src[k]}" {common} data-track-index="{10 + (i % 2)}"></video>')
            vids.append(f'<div class="fgw" id="fw{i}"><video id="fg{i}" class="clip vfg" src="{src[k]}" {common} data-track-index="{12 + (i % 2)}"></video></div>')
            js.append(f'tl.fromTo("#fw{i}", {{scale:1.0}}, {{scale:1.09, duration:{dur:.3f}, ease:"none"}}, {st:.3f});')
            js.append(f'tl.set("#fw{i}", {{opacity:1}}, {st:.3f}); tl.set("#fw{i}", {{opacity:0}}, {en:.3f});')
        else:
            vids.append(f'<div class="fullw" id="fw{i}"><video id="fg{i}" class="clip vfull" src="{src[k]}" {common} data-track-index="{12 + (i % 2)}"></video></div>')
            js.append(f'tl.fromTo("#fw{i}", {{scale:1.04}}, {{scale:1.13, duration:{dur:.3f}, ease:"none"}}, {st:.3f});')
            js.append(f'tl.set("#fw{i}", {{opacity:1}}, {st:.3f}); tl.set("#fw{i}", {{opacity:0}}, {en:.3f});')
        if i:
            js.append(f'tl.fromTo("#flash", {{opacity:.55}}, {{opacity:0, duration:.18, ease:"power2.out", immediateRender:false}}, {st:.3f});')
            js.append(f'tl.fromTo("#fw{i}", {{filter:"blur(8px)"}}, {{filter:"blur(0px)", duration:.22, immediateRender:false}}, {st:.3f});')
            ev.append((max(0, st - 0.12), "whoosh1" if i % 2 else "whoosh2", 0.28, 0.5))
        if b.get("chip"):
            col = b.get("color", HUB)
            chips.append(f'<div class="chip" id="ch{i}" style="border-color:{col};box-shadow:0 0 24px {col}66"><i style="background:{col}"></i>{esc(b["chip"])}</div>')
            js.append(f'tl.fromTo("#ch{i}", {{opacity:0, y:-16, scale:.9}}, {{opacity:1, y:0, scale:1, duration:.3, ease:"back.out(2)"}}, {st + 0.05:.3f});')
            js.append(f'tl.to("#ch{i}", {{opacity:0, duration:.12}}, {en - 0.1:.3f});')
            ev.append((st + 0.08, "pop2", 0.2, 0.2))
        if b.get("sticker"):
            extra.append(f'<div class="stk" id="sk{i}">{esc(b["sticker"])}</div>')
            js.append(f'tl.fromTo("#sk{i}", {{opacity:0, scale:2.2, rotation:-14}}, {{opacity:1, scale:1, rotation:-5, duration:.4, ease:"back.out(2)"}}, {st + 0.5:.3f});')
            js.append(f'tl.to("#sk{i}", {{opacity:0, duration:.15}}, {en - 0.15:.3f});')
            ev.append((st + 0.5, "pophi", 0.3, 0.2))
        if b.get("cta"):
            extra.append(f'<div class="cta" id="cta{i}"><div class="cbtn">{icon("chat", "#fff", 5)}<b>Comment</b></div><div class="kw">{esc(b["cta"])}</div><div class="kws">setup DM mein milega</div></div>')
            js.append(f'tl.fromTo("#cta{i}", {{opacity:0, y:80, scale:.9}}, {{opacity:1, y:0, scale:1, duration:.45, ease:"back.out(1.6)"}}, {st + 0.3:.3f});')
            ev += [(st + 0.3, "pophi", 0.3, 0.2), (st + 0.9, "hit", 0.28, 0.6)]
        # captions
        toks = (b.get("cap") or "").split()
        if toks and bt.get("speech"):
            times = cap_times(toks, bt["speech"], bt.get("words"))
            chunks, cur = [], []
            for q, t in enumerate(toks):
                cur.append(q)
                if len(cur) == 3 or re.search(r"[,.!?]$", t) or q == len(toks) - 1:
                    chunks.append(cur); cur = []
            for q, ch in enumerate(chunks):
                a0 = st + times[ch[0]] - 0.05
                a1 = st + (times[chunks[q + 1][0]] - 0.05 if q + 1 < len(chunks) else min(bt["end"] - st, bt["speech"][1] + 0.3))
                cid = f"c{i}_{q}"
                caps.append(f'<div class="cap" id="{cid}">' + " ".join(f'<span id="{cid}w{w}">{esc(toks[w].strip(",."))}</span>' for w in ch) + '</div>')
                js.append(f'tl.fromTo("#{cid}", {{opacity:0, scale:.88, y:12}}, {{opacity:1, scale:1, y:0, duration:.12, ease:"back.out(2)"}}, {a0:.3f});')
                js.append(f'tl.set("#{cid}", {{opacity:0}}, {max(a0 + 0.12, a1):.3f});')
                for w in ch:
                    js.append(f'tl.set("#{cid}w{w}", {{color:"{HUB}"}}, {st + times[w]:.3f});')
                    nx = st + (times[w + 1] if w + 1 < len(toks) else bt["speech"][1])
                    js.append(f'tl.set("#{cid}w{w}", {{color:"#12131A"}}, {max(st + times[w] + 0.08, nx):.3f});')
    title = reel.get("headline", reel.get("title", "")).split("|")
    t_html = "<br>".join(re.sub(r"_(.+?)_", r'<em class="ser">\1</em>', esc(t)) for t in title)
    js.insert(0, 'tl.fromTo("#title", {opacity:0, y:-30}, {opacity:1, y:0, duration:.5, ease:"power3.out"}, 0);')
    ev.sort(); sfx, last = [], -1
    for t, nm, vol, d in ev:
        if nm not in sfx_lib or t >= total - 0.05 or (t - last < 0.06 and nm != "hit"):
            continue
        sfx.append((sfx_lib[nm], round(t, 3), round(min(d, total - t), 3), vol)); last = t
    mus = (f'<audio id="music" class="clip" src="{music["src"]}" data-start="0" data-duration="{total:.3f}" data-track-index="5" '
           f'data-volume="{music["volume"]:.3f}" data-fade-in="0.3" data-fade-out="1.5"></audio>') if music else ""
    fx = "\n".join(f'<audio id="sfx{q}" class="clip" src="{f}" data-start="{t:.3f}" data-duration="{d}" data-track-index="{6 + (q % 2)}" data-volume="{v}"></audio>'
                   for q, (f, t, d, v) in enumerate(sfx))
    handle = channel.get("handle", ""); handle = handle if handle.startswith("@") or not handle else "@" + handle
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:#05060A; font-family:'Inter', sans-serif; }}
#root {{ position:relative; width:{W}px; height:{H}px; overflow:hidden; background:#05060A; }}
.vbg {{ position:absolute; left:-180px; top:-120px; width:1440px; height:2160px; object-fit:cover; filter:blur(34px) brightness(.62) saturate(1.35); z-index:1; }}
.fgw {{ position:absolute; left:0; top:600px; width:1080px; height:720px; z-index:3; opacity:0; border-top:3px solid rgba(255,255,255,.12); border-bottom:3px solid rgba(255,255,255,.12);
  box-shadow:0 40px 120px rgba(0,0,0,.7); overflow:hidden; }}
.vfg {{ width:100%; height:100%; object-fit:cover; filter:contrast(1.06) saturate(1.1); }}
.fullw {{ position:absolute; inset:0; z-index:2; opacity:0; overflow:hidden; }}
.vfull {{ width:100%; height:100%; object-fit:cover; filter:contrast(1.06) saturate(1.1); }}
#shade {{ position:absolute; inset:0; z-index:6; pointer-events:none; background:linear-gradient(180deg, rgba(5,6,10,.92) 0%, rgba(5,6,10,.55) 16%, rgba(5,6,10,0) 30%, rgba(5,6,10,0) 70%, rgba(5,6,10,.75) 88%, rgba(5,6,10,.95) 100%); }}
#flash {{ position:absolute; inset:0; z-index:20; background:#fff; opacity:0; pointer-events:none; }}
#top {{ position:absolute; left:0; right:0; top:96px; text-align:center; z-index:10; }}
#title {{ color:#fff; font-weight:900; font-size:80px; line-height:1.02; text-transform:uppercase; letter-spacing:-.01em; text-shadow:0 6px 30px rgba(0,0,0,.8); }}
.ser {{ font-family:'Playfair Display', serif; font-style:italic; font-weight:800; text-transform:none; background:{HUB}; padding:0 18px 4px; border-radius:12px; display:inline-block; transform:rotate(-2deg); font-size:86px; box-shadow:0 10px 40px {HUB}66; }}
.chips {{ position:relative; height:70px; margin-top:28px; }}
.chip {{ position:absolute; left:50%; transform:translateX(-50%); white-space:nowrap; padding:12px 28px; border:3px solid; border-radius:40px; background:rgba(8,9,14,.88); color:#fff; font-weight:900; font-size:30px; letter-spacing:.06em; text-transform:uppercase; opacity:0; display:flex; gap:12px; align-items:center; }}
.chip i {{ width:14px; height:14px; border-radius:50%; }}
#caps {{ position:absolute; left:0; right:0; top:1560px; z-index:12; }}
.cap {{ position:absolute; left:50%; transform:translateX(-50%); white-space:nowrap; background:#fff; color:#A3A7B7; font-weight:900; font-size:62px; padding:16px 34px; border-radius:24px; box-shadow:0 12px 40px rgba(0,0,0,.6); opacity:0; }}
.stk {{ position:absolute; right:70px; top:1360px; z-index:13; background:#FFE45C; color:#12131A; font-weight:900; font-size:52px; padding:16px 30px; border-radius:14px; box-shadow:0 14px 30px rgba(0,0,0,.5); opacity:0; }}
.cta {{ position:absolute; left:120px; right:120px; top:1050px; z-index:14; background:#fff; border-radius:36px; padding:34px; text-align:center; opacity:0; box-shadow:0 30px 80px rgba(0,0,0,.6); }}
.cbtn {{ display:inline-flex; gap:20px; align-items:center; background:#2F6BFF; color:#fff; border-radius:28px; padding:20px 40px; }} .cbtn svg {{ width:70px; height:70px; }} .cbtn b {{ font-size:60px; font-weight:900; }}
.kw {{ font-size:120px; font-weight:900; color:#C8102E; letter-spacing:-.03em; margin-top:10px; }} .kws {{ font-size:36px; font-weight:700; color:#555; }}
#handle {{ position:absolute; left:0; right:0; top:1800px; text-align:center; color:rgba(255,255,255,.7); font-weight:800; font-size:32px; z-index:12; }}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(vids)}
<div id="shade" data-layout-ignore></div>
<div id="top" data-layout-ignore><div id="title">{t_html}</div><div class="chips">{"".join(chips)}</div></div>
<div id="caps" data-layout-ignore>{"".join(caps)}</div>
{"".join(extra)}
<div id="handle" data-layout-ignore>{esc(handle)}</div>
<div id="flash" data-layout-ignore></div>
<audio id="voice" class="clip" src="{voice_path}" data-start="0" data-duration="{voice_dur:.3f}" data-track-index="4" data-volume="1"></audio>
{mus}
{fx}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["main"] = tl;
</script>
</body></html>
"""
    open(os.path.join(project, "index.html"), "w", encoding="utf-8").write(page)
    return n
