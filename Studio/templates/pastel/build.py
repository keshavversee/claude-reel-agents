"""'Pastel cards' reel template (layouts learned from the user's refs My/Video-4691, 16292, 20734; structure only).

- soft lavender / pink / mint ground with slowly drifting colour blobs
- small caption line at the TOP, current word in a lavender box (karaoke, snapped to the voice)
- ONE big white rounded card per beat with a live UI that does something; the old card swings out,
  the new one swings in (3D turn)
- scenes: stat, hero, download, vs, prompt, list, ring, chat, apps, comment
- bottom: floating white app-icon bubbles + channel handle
Reel json: "template": "pastel", beat "scene": {"type": ..., ...}, optional "kicker", "sticker".
"""
import html as _html
import importlib.util
import json
import math
import os
import re

W, H = 1080, 1920
CRIM = "#9C1C44"
INK = "#17121F"
LAV = "#CDB8FF"
COLS = ["#7C5CFF", "#FF5C8A", "#18B87A", "#FF9F1C", "#2F80ED", "#9C1C44"]


def _load(name):
    sp = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), "..", name, "build.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


_map = _load("map")
icon, cap_times = _map.icon, _map.cap_times


def esc(s):
    return _html.escape(str(s), quote=True)


def J(s):
    return json.dumps(s, ensure_ascii=False)


def scene(sc, pid, st, nxt, ev):
    """Returns (inner html, js list) of one card."""
    t = sc.get("type", "hero")
    js, h = [], ""
    if t == "stat":
        v = float(sc.get("value", 100))
        h = (f'<div class="sic" style="background:{sc.get("color", "#FF5C8A")}">{icon(sc.get("icon", "rupee"), "#fff", 5)}</div>'
             f'<div class="snum"><span>{esc(sc.get("prefix", ""))}</span><b id="{pid}n">0</b></div><div class="slab">{esc(sc.get("label", ""))}</div>'
             f'<div class="bars">{"".join(f"<i id={chr(34)}{pid}b{k}{chr(34)} style={chr(34)}height:{x}%;background:{COLS[k % 6]}{chr(34)}></i>" for k, x in enumerate(sc.get("bars", [90, 55, 40, 30, 22])))}</div>')
        js.append(f'const o{pid} = {{v:0}}; tl.to(o{pid}, {{v:{v}, duration:1.2, ease:"power2.out", onUpdate:()=>{{document.querySelector("#{pid}n").textContent = Math.round(o{pid}.v).toLocaleString("en-IN");}}}}, {st + 0.4:.3f});')
        for k in range(len(sc.get("bars", [90, 55, 40, 30, 22]))):
            js.append(f'tl.fromTo("#{pid}b{k}", {{scaleY:0}}, {{scaleY:1, duration:.5, ease:"back.out(1.6)"}}, {st + 0.6 + k * 0.1:.3f});')
        ev.append((st + 1.6, "ding", 0.26, 0.5))
    elif t == "hero":
        lines = sc.get("text", "").split("|")
        h = "".join(f'<div class="hl" id="{pid}l{k}" style="color:{CRIM if k % 2 else INK}">{esc(x)}</div>' for k, x in enumerate(lines))
        if sc.get("sub"):
            h += f'<div class="hsub" id="{pid}s">{esc(sc["sub"])}</div>'
        for k in range(len(lines)):
            js.append(f'tl.fromTo("#{pid}l{k}", {{y:90, opacity:0, scale:1.3}}, {{y:0, opacity:1, scale:1, duration:.4, ease:"power4.out"}}, {st + 0.15 + k * 0.25:.3f});')
            ev.append((st + 0.15 + k * 0.25, "hit" if k == 0 else "thud", 0.3, 0.6))
        if sc.get("sub"):
            js.append(f'tl.fromTo("#{pid}s", {{opacity:0}}, {{opacity:1, duration:.3}}, {st + 0.8:.3f});')
    elif t == "download":
        h = (f'<div class="ttl">{esc(sc.get("app", "Bank app"))}</div>'
             f'<div class="frow"><div class="fic">{icon("file", CRIM, 5)}</div><div class="fn"><b>{esc(sc.get("file", "statement.pdf"))}</b><span>{esc(sc.get("meta", "Last 1 month · PDF"))}</span></div></div>'
             f'<div class="pbar"><i id="{pid}p"></i></div><div class="pst" id="{pid}d">&#10003; {esc(sc.get("done", "Downloaded"))}</div>')
        js += [f'tl.fromTo("#{pid}p", {{scaleX:0}}, {{scaleX:1, duration:1.3, ease:"power1.inOut"}}, {st + 0.5:.3f});',
               f'tl.fromTo("#{pid}d", {{opacity:0, y:20}}, {{opacity:1, y:0, duration:.3}}, {st + 1.85:.3f});']
        ev += [(st + 0.5, "typing", 0.12, 1.2), (st + 1.85, "success", 0.28, 0.5)]
    elif t == "vs":
        cols = []
        for side, col, mk in (("left", "#E5484D", "&#10005;"), ("right", "#18B87A", "&#10003;")):
            c = sc.get(side, {})
            cols.append(f'<div class="vc" id="{pid}{side}" style="background:{col}14;border-color:{col}55"><div class="vb" style="background:{col}">{mk}</div>'
                        f'<h4 style="color:{col}">{esc(c.get("title", ""))}</h4>{"".join(f"<p>{esc(x)}</p>" for x in c.get("items", []))}</div>')
        h = f'<div class="vs">{cols[0]}<div class="vm" id="{pid}m">VS</div>{cols[1]}</div>'
        js += [f'tl.fromTo("#{pid}left", {{x:-120, opacity:0, rotation:-6}}, {{x:0, opacity:1, rotation:0, duration:.45, ease:"back.out(1.6)"}}, {st + 0.2:.3f});',
               f'tl.fromTo("#{pid}m", {{scale:0}}, {{scale:1, duration:.35, ease:"back.out(3)"}}, {st + 0.6:.3f});',
               f'tl.fromTo("#{pid}right", {{x:120, opacity:0, rotation:6}}, {{x:0, opacity:1, rotation:0, duration:.45, ease:"back.out(1.6)"}}, {st + 0.95:.3f});']
        ev += [(st + 0.25, "buzz", 0.18, 0.4), (st + 1.0, "success", 0.28, 0.5)]
    elif t == "prompt":
        txt = sc.get("text", "")
        logo = f'<div class="plogo" style="background:{sc.get("color", "#7C5CFF")}">{icon(sc.get("icon", "bolt"), "#fff", 5)}</div>'
        h = (f'<div class="phead">{logo}<b>{esc(sc.get("app", "Gemini"))}</b></div><div class="pbox"><span id="{pid}t"></span><i class="cur"></i><div class="psend" id="{pid}g">{icon("send", "#fff", 5)}</div></div>'
             f'<div class="pchips">{"".join(f"<em id={chr(34)}{pid}c{k}{chr(34)}>{esc(x)}</em>" for k, x in enumerate(sc.get("chips", [])))}</div>')
        for q in range(1, len(txt) + 1, 2):
            js.append(f'tl.set("#{pid}t", {{textContent:{J(txt[:q])}}}, {st + 0.4 + q * 0.035:.3f});')
        te = st + 0.4 + len(txt) * 0.035
        js.append(f'tl.set("#{pid}t", {{textContent:{J(txt)}}}, {te:.3f});')
        js.append(f'tl.fromTo("#{pid}g", {{scale:1}}, {{scale:1.25, duration:.15, yoyo:true, repeat:1}}, {te + 0.1:.3f});')
        ev += [(st + 0.4, "typing", 0.2, min(2.0, len(txt) * 0.035)), (te + 0.1, "click2", 0.3, 0.1)]
        for k in range(len(sc.get("chips", []))):
            js.append(f'tl.fromTo("#{pid}c{k}", {{opacity:0, y:20}}, {{opacity:1, y:0, duration:.25, ease:"back.out(2)"}}, {te + 0.35 + k * 0.2:.3f});')
            ev.append((te + 0.35 + k * 0.2, "pop2", 0.22, 0.2))
    elif t == "list":
        h = f'<div class="lw" id="{pid}w">{esc(sc.get("word", ""))}</div>' if sc.get("word") else ""
        js.append(f'tl.fromTo("#{pid}w", {{opacity:0, scale:1.4}}, {{opacity:1, scale:1, duration:.35, ease:"power4.out"}}, {st + 0.1:.3f});')
        for k, r in enumerate(sc.get("rows", [])):
            c = r.get("color", COLS[k % 6])
            h += (f'<div class="lr" id="{pid}r{k}"><div class="li" style="background:{c}">{icon(r.get("icon", "check"), "#fff", 5)}</div>'
                  f'<div class="lt"><b>{esc(r["text"])}</b>{("<span>" + esc(r["sub"]) + "</span>") if r.get("sub") else ""}</div><div class="ln">{esc(r.get("value", f"{k + 1:02d}"))}</div></div>')
            tt = st + 0.45 + k * 0.32
            js.append(f'tl.fromTo("#{pid}r{k}", {{opacity:0, x:80}}, {{opacity:1, x:0, duration:.3, ease:"power3.out"}}, {tt:.3f});')
            ev.append((tt, "tick", 0.24, 0.3))
    elif t == "ring":
        a, b = float(sc.get("from", 0)), float(sc.get("to", 100)); mx = float(sc.get("max", b))
        circ = 2 * math.pi * 230
        h = (f'<div class="rw"><svg viewBox="0 0 540 540"><circle cx="270" cy="270" r="230" stroke="#EEE8FA" stroke-width="44" fill="none"/>'
             f'<circle id="{pid}a" cx="270" cy="270" r="230" stroke="url(#gr{pid})" stroke-width="44" fill="none" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - a / mx):.1f}"/>'
             f'<defs><linearGradient id="gr{pid}"><stop offset="0" stop-color="#7C5CFF"/><stop offset="1" stop-color="#FF5C8A"/></linearGradient></defs></svg>'
             f'<div class="rn"><small>{esc(sc.get("prefix", ""))}</small><b id="{pid}n" style="font-size:{150 if len(str(int(b))) < 4 else 112}px">{int(a)}</b><span>{esc(sc.get("unit", ""))}</span></div></div><div class="rl">{esc(sc.get("label", ""))}</div>')
        js += [f'tl.to("#{pid}a", {{attr:{{"stroke-dashoffset":{circ * (1 - b / mx):.1f}}}, duration:1.4, ease:"power2.inOut"}}, {st + 0.35:.3f});',
               f'const o{pid} = {{v:{a}}}; tl.to(o{pid}, {{v:{b}, duration:1.4, ease:"power2.inOut", onUpdate:()=>{{document.querySelector("#{pid}n").textContent = Math.round(o{pid}.v).toLocaleString("en-IN");}}}}, {st + 0.35:.3f});']
        ev.append((st + 1.75, "ding", 0.28, 0.5))
    elif t == "chat":
        msgs = sc.get("messages", [])
        h = (f'<div class="chd"><div class="av">{esc(sc.get("name", "D")[:1])}</div><b>{esc(sc.get("name", "Dost"))}</b><span>online</span></div><div class="cbody">'
             + "".join(f'<div class="cm {"me" if m.get("me") else ""}" id="{pid}m{k}">{esc(m["text"])}</div>' for k, m in enumerate(msgs)) + '</div>')
        for k in range(len(msgs)):
            tt = st + 0.4 + k * 0.6
            js.append(f'tl.fromTo("#{pid}m{k}", {{opacity:0, y:30, scale:.9}}, {{opacity:1, y:0, scale:1, duration:.3, ease:"back.out(2)"}}, {tt:.3f});')
            ev.append((tt, "notify" if not msgs[k].get("me") else "pop1", 0.26, 0.3))
    elif t == "apps":
        for k, ap in enumerate(sc.get("items", [])):
            c = ap.get("color", COLS[k % 6])
            h += f'<div class="ap" id="{pid}a{k}"><div class="ai" style="background:{c}">{icon(ap.get("icon", "star"), "#fff", 5)}</div><b>{esc(ap.get("label", ""))}</b></div>'
            js.append(f'tl.fromTo("#{pid}a{k}", {{opacity:0, scale:.2}}, {{opacity:1, scale:1, duration:.35, ease:"back.out(2.4)"}}, {st + 0.3 + k * 0.15:.3f});')
            ev.append((st + 0.3 + k * 0.15, ["pop1", "pop2", "pop3"][k % 3], 0.22, 0.2))
        h = f'<div class="ag">{h}</div>'
    elif t == "comment":
        h = (f'<div class="cbtn" id="{pid}b">{icon("chat", "#fff", 5)}<b>Comment</b></div>'
             f'<svg class="carr" viewBox="0 0 600 120"><path id="{pid}ar" d="M20,60 L540,60" stroke="{CRIM}" stroke-width="10" stroke-dasharray="26 18" fill="none"/><path d="M520,30 L570,60 L520,90" stroke="{CRIM}" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>'
             f'<div class="kw" id="{pid}k">{esc(sc.get("keyword", ""))}</div><div class="kws">{esc(sc.get("sub", "comment karo, DM mein link"))}</div>')
        js += [f'tl.fromTo("#{pid}b", {{scale:.5, opacity:0}}, {{scale:1, opacity:1, duration:.4, ease:"back.out(2.2)"}}, {st + 0.2:.3f});',
               f'tl.fromTo("#{pid}ar", {{attr:{{"stroke-dashoffset":300}}}}, {{attr:{{"stroke-dashoffset":0}}, duration:{max(0.5, nxt - st - 0.4):.2f}, ease:"none"}}, {st + 0.3:.3f});',
               f'tl.fromTo("#{pid}k", {{opacity:0, scale:1.6}}, {{opacity:1, scale:1, duration:.35, ease:"power4.out"}}, {st + 0.8:.3f});']
        ev += [(st + 0.2, "pophi", 0.3, 0.2), (st + 0.8, "hit", 0.3, 0.6)]
    return h, js


def build(project, reel, channel, beats, total, env, voice_path, voice_dur, music, sfx_lib):
    ev = [(0.0, "hit", 0.35, 0.9)]
    js, cards, caps, kick = [], [], [], []
    n = len(beats)
    for i, (b, bt) in enumerate(zip(reel["beats"], beats)):
        st = bt["start"]; nxt = beats[i + 1]["start"] if i + 1 < n else total + 1
        sc = b.get("scene", {"type": "hero", "text": b.get("show", "")})
        pid = f"s{i}"
        inner, sj = scene(sc, pid, st, nxt, ev)
        wide = " wide" if sc.get("type") in ("hero",) else ""
        cards.append(f'<div class="card{wide}" id="{pid}">{inner}</div>')
        js.append(f'tl.fromTo("#{pid}", {{opacity:0, x:620, rotationY:-38, scale:.9}}, {{opacity:1, x:0, rotationY:0, scale:1, duration:.5, ease:"power3.out"}}, {max(0, st - 0.12):.3f});')
        js.extend(sj)
        js.append(f'tl.to("#{pid}", {{y:-14, duration:{max(0.3, nxt - st - 0.6):.2f}, ease:"sine.inOut"}}, {st + 0.4:.3f});')
        if i + 1 < n:
            js.append(f'tl.to("#{pid}", {{opacity:0, x:-620, rotationY:38, scale:.9, duration:.42, ease:"power3.in"}}, {nxt - 0.3:.3f});')
            ev.append((nxt - 0.3, "whoosh1" if i % 2 else "whoosh2", 0.24, 0.5))
        if b.get("kicker"):
            kick.append(f'<div class="kick" id="k{i}">{esc(b["kicker"])}</div>')
            js.append(f'tl.fromTo("#k{i}", {{opacity:0, y:-20}}, {{opacity:1, y:0, duration:.3}}, {st:.3f});')
            if i + 1 < n:
                js.append(f'tl.to("#k{i}", {{opacity:0, duration:.15}}, {nxt - 0.1:.3f});')
        if b.get("sticker"):
            kick.append(f'<div class="stk" id="t{i}">{esc(b["sticker"])}</div>')
            js.append(f'tl.fromTo("#t{i}", {{opacity:0, scale:2, rotation:12}}, {{opacity:1, scale:1, rotation:6, duration:.4, ease:"back.out(2)"}}, {st + 0.7:.3f});')
            if i + 1 < n:
                js.append(f'tl.to("#t{i}", {{opacity:0, duration:.15}}, {nxt - 0.15:.3f});')
            ev.append((st + 0.7, "pophi", 0.3, 0.2))
        # top captions: whole phrase line(s) of up to 5 words, current word boxed
        toks = (b.get("cap") or "").split()
        if toks and bt.get("speech"):
            times = cap_times(toks, bt["speech"], bt.get("words"))
            chunks, cur = [], []
            for k, tk in enumerate(toks):
                cur.append(k)
                if len(cur) == 5 or re.search(r"[,.!?]$", tk) and len(cur) >= 2 or k == len(toks) - 1:
                    chunks.append(cur); cur = []
            for q, ch in enumerate(chunks):
                a0 = st + times[ch[0]] - 0.05
                a1 = st + (times[chunks[q + 1][0]] - 0.05 if q + 1 < len(chunks) else min(bt["end"] - st, bt["speech"][1] + 0.3))
                cid = f"c{i}_{q}"
                caps.append(f'<div class="cap" id="{cid}">' + " ".join(f'<span id="{cid}w{k}">{esc(toks[k])}</span>' for k in ch) + '</div>')
                js.append(f'tl.fromTo("#{cid}", {{opacity:0, y:12}}, {{opacity:1, y:0, duration:.12}}, {a0:.3f});')
                js.append(f'tl.set("#{cid}", {{opacity:0}}, {max(a0 + 0.12, a1):.3f});')
                for k in ch:
                    js.append(f'tl.set("#{cid}w{k}", {{backgroundColor:"{LAV}"}}, {st + times[k]:.3f});')
                    nx = st + (times[k + 1] if k + 1 < len(toks) else bt["speech"][1])
                    js.append(f'tl.set("#{cid}w{k}", {{backgroundColor:"rgba(0,0,0,0)"}}, {max(st + times[k] + 0.08, nx):.3f});')
    # floating icon bubbles at the bottom
    bub_icons = reel.get("bubbles", ["chat", "rupee", "file", "bolt", "heart", "send", "star", "lock"])
    bubs = []
    for k, ic in enumerate(bub_icons):
        x = 70 + k * 125 + (30 if k % 2 else 0); y = 1560 + (70 if k % 2 else 0)
        bubs.append(f'<div class="bub" id="bb{k}" style="left:{x}px;top:{y}px">{icon(ic, COLS[k % 6], 5)}</div>')
        js.append(f'tl.fromTo("#bb{k}", {{y:0}}, {{y:-26, duration:{1.6 + (k % 3) * 0.3:.1f}, ease:"sine.inOut", yoyo:true, repeat:{int(total / (1.6 + (k % 3) * 0.3)) + 1}}}, {k * 0.15:.2f});')
    js += [f'tl.to("#bl1", {{x:180, y:240, duration:{total:.2f}, ease:"sine.inOut"}}, 0);',
           f'tl.to("#bl2", {{x:-220, y:-160, duration:{total:.2f}, ease:"sine.inOut"}}, 0);',
           f'tl.to("#bl3", {{x:140, y:-260, duration:{total:.2f}, ease:"sine.inOut"}}, 0);']
    ev.sort()
    sfx, last_t = [], -1
    for t, nm, vol, d in ev:
        if nm not in sfx_lib or t >= total - 0.05:
            continue
        if t - last_t < 0.06 and nm != "hit":
            continue
        sfx.append((sfx_lib[nm], round(t, 3), round(min(d, total - t), 3), vol)); last_t = t
    mus = (f'<audio id="music" class="clip" src="{music["src"]}" data-start="0" data-duration="{total:.3f}" data-track-index="5" '
           f'data-volume="{music["volume"]:.3f}" data-fade-in="0.3" data-fade-out="1.5"></audio>') if music else ""
    fx = "\n".join(f'<audio id="sfx{k}" class="clip" src="{fl}" data-start="{t:.3f}" data-duration="{d}" data-track-index="{6 + (k % 2)}" data-volume="{v}"></audio>'
                   for k, (fl, t, d, v) in enumerate(sfx))
    handle = channel.get("handle", "")
    handle = handle if handle.startswith("@") or not handle else "@" + handle
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; font-family:'Inter', sans-serif; color:{INK}; }}
#root {{ position:relative; width:{W}px; height:{H}px; overflow:hidden; background:linear-gradient(170deg, #EFE6FF 0%, #FBE3F0 48%, #DDF7EC 100%); perspective:1600px; }}
.blob {{ position:absolute; width:900px; height:900px; border-radius:50%; filter:blur(90px); opacity:.75; }}
#bl1 {{ left:-300px; top:-200px; background:#D9C6FF; }} #bl2 {{ right:-350px; top:600px; background:#FFC9DF; }} #bl3 {{ left:-200px; bottom:-300px; background:#C3F2DD; }}
#capw {{ position:absolute; left:60px; right:60px; top:118px; height:150px; z-index:30; }}
.cap {{ position:absolute; left:0; right:0; text-align:center; font-weight:800; font-size:50px; line-height:1.25; opacity:0; }}
.cap span {{ padding:2px 10px; border-radius:12px; }}
.kick {{ position:absolute; left:50%; top:300px; transform:translateX(-50%); z-index:30; background:{CRIM}; color:#fff; font-weight:900; font-size:30px; letter-spacing:.12em; padding:10px 26px; border-radius:40px; opacity:0; white-space:nowrap; }}
.card {{ position:absolute; left:90px; top:400px; width:900px; min-height:860px; background:#fff; border-radius:56px; padding:60px 56px; z-index:10; opacity:0;
  box-shadow:0 50px 120px rgba(80,40,120,.18), 0 8px 30px rgba(80,40,120,.08); transform-style:preserve-3d; display:flex; flex-direction:column; justify-content:center; }}
.card.wide {{ background:transparent; box-shadow:none; }}
.hl {{ font-weight:900; font-size:150px; line-height:.95; letter-spacing:-.04em; text-align:center; }}
.hsub {{ text-align:center; font-size:44px; font-weight:700; color:#6B6480; margin-top:30px; }}
.sic {{ width:120px; height:120px; border-radius:34px; padding:24px; margin:0 auto; }}
.snum {{ text-align:center; font-weight:900; font-size:190px; letter-spacing:-.05em; color:{CRIM}; line-height:1.05; margin-top:20px; }} .snum span {{ font-size:120px; }}
.slab {{ text-align:center; font-size:46px; font-weight:800; color:#4A4358; }}
.bars {{ display:flex; align-items:flex-end; gap:22px; height:200px; margin-top:44px; }} .bars i {{ flex:1; border-radius:18px 18px 8px 8px; transform-origin:bottom; }}
.ttl {{ font-size:40px; font-weight:900; color:#6B6480; margin-bottom:30px; }}
.frow {{ display:flex; align-items:center; gap:30px; background:#F6F1FF; border-radius:32px; padding:34px; }}
.fic {{ width:130px; height:150px; background:#fff; border-radius:24px; padding:26px; box-shadow:0 10px 30px rgba(0,0,0,.08); }}
.fn b {{ display:block; font-size:50px; font-weight:900; }} .fn span {{ font-size:34px; color:#6B6480; font-weight:700; }}
.pbar {{ height:30px; background:#EEE8FA; border-radius:20px; margin-top:50px; overflow:hidden; }} .pbar i {{ display:block; height:100%; background:linear-gradient(90deg,#7C5CFF,#FF5C8A); transform-origin:left; border-radius:20px; }}
.pst {{ margin-top:34px; font-size:48px; font-weight:900; color:#18B87A; text-align:center; opacity:0; }}
.vs {{ display:flex; gap:24px; align-items:stretch; position:relative; }}
.vc {{ flex:1; border:3px solid; border-radius:36px; padding:36px 28px; text-align:center; }}
.vb {{ width:130px; height:130px; border-radius:50%; margin:0 auto 22px; color:#fff; font-size:80px; font-weight:900; display:flex; align-items:center; justify-content:center; }}
.vc h4 {{ font-size:46px; font-weight:900; margin-bottom:18px; }} .vc p {{ font-size:38px; font-weight:700; padding:12px 0; color:#3B3548; }}
.vm {{ position:absolute; left:50%; top:50%; transform:translate(-50%,-50%); width:120px; height:120px; border-radius:50%; background:{INK}; color:#fff; font-weight:900; font-size:46px; display:flex; align-items:center; justify-content:center; box-shadow:0 10px 30px rgba(0,0,0,.25); }}
.phead {{ display:flex; align-items:center; gap:24px; margin-bottom:34px; }} .phead b {{ font-size:52px; font-weight:900; }}
.plogo {{ width:100px; height:100px; border-radius:30px; padding:22px; }}
.pbox {{ position:relative; border:4px solid #E3DAF8; border-radius:34px; padding:40px; font-size:50px; font-weight:800; line-height:1.3; min-height:330px; }}
.cur {{ display:inline-block; width:6px; height:54px; background:#7C5CFF; vertical-align:middle; margin-left:6px; }}
.psend {{ position:absolute; right:24px; bottom:24px; width:110px; height:110px; border-radius:50%; background:#7C5CFF; padding:26px; }}
.pchips {{ display:flex; gap:18px; flex-wrap:wrap; margin-top:40px; }} .pchips em {{ font-style:normal; background:#F6F1FF; color:#5B3FD9; font-size:38px; font-weight:800; padding:14px 26px; border-radius:30px; }}
.lw {{ font-weight:900; font-size:140px; letter-spacing:-.04em; color:{CRIM}; line-height:1; margin-bottom:30px; }}
.lr {{ display:flex; align-items:center; gap:28px; padding:26px 0; border-top:3px solid #F1ECFA; }}
.li {{ width:100px; height:100px; border-radius:28px; padding:22px; flex:none; }}
.lt {{ flex:1; }} .lt b {{ display:block; font-size:48px; font-weight:900; }} .lt span {{ font-size:34px; color:#6B6480; font-weight:700; }}
.ln {{ font-size:52px; font-weight:900; color:{CRIM}; }}
.rw {{ position:relative; width:540px; height:540px; margin:0 auto; }} .rw svg {{ width:100%; height:100%; transform:rotate(-90deg); }}
.rn {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }}
.rn small {{ font-size:60px; font-weight:900; color:{CRIM}; }} .rn b {{ font-size:150px; font-weight:900; letter-spacing:-.04em; line-height:1; }} .rn span {{ font-size:38px; font-weight:800; color:#6B6480; }}
.rl {{ text-align:center; font-size:50px; font-weight:900; margin-top:30px; }}
.chd {{ display:flex; align-items:center; gap:22px; padding-bottom:26px; border-bottom:3px solid #F1ECFA; }}
.chd .av {{ width:96px; height:96px; border-radius:50%; background:linear-gradient(135deg,#7C5CFF,#FF5C8A); color:#fff; font-size:48px; font-weight:900; display:flex; align-items:center; justify-content:center; }}
.chd b {{ font-size:48px; font-weight:900; flex:1; }} .chd span {{ font-size:32px; color:#18B87A; font-weight:800; }}
.cbody {{ padding-top:20px; }} .cm {{ background:#F3F0F8; border-radius:34px 34px 34px 10px; padding:24px 32px; margin:20px 0; font-size:44px; font-weight:700; max-width:85%; }}
.cm.me {{ margin-left:auto; background:#DCF8C6; border-radius:34px 34px 10px 34px; }}
.ag {{ display:grid; grid-template-columns:repeat(3,1fr); gap:40px 20px; }} .ap {{ text-align:center; }}
.ai {{ width:200px; height:200px; margin:0 auto; border-radius:54px; padding:46px; box-shadow:0 20px 40px rgba(0,0,0,.12); }} .ap b {{ display:block; font-size:36px; font-weight:800; margin-top:16px; }}
.cbtn {{ display:flex; align-items:center; gap:30px; justify-content:center; background:#2F6BFF; color:#fff; border-radius:44px; padding:44px; box-shadow:0 30px 60px rgba(47,107,255,.35); }}
.cbtn svg {{ width:110px; height:110px; }} .cbtn b {{ font-size:90px; font-weight:900; }}
.carr {{ width:100%; height:120px; margin:30px 0; }}
.kw {{ text-align:center; font-size:150px; font-weight:900; letter-spacing:-.03em; color:{CRIM}; }}
.kws {{ text-align:center; font-size:40px; font-weight:700; color:#6B6480; }}
.stk {{ position:absolute; right:60px; top:1220px; z-index:31; background:#FFE45C; color:{INK}; font-weight:900; font-size:52px; padding:18px 34px; border-radius:18px; box-shadow:0 14px 30px rgba(0,0,0,.18); opacity:0; }}
.bub {{ position:absolute; width:110px; height:110px; border-radius:50%; background:#fff; padding:26px; z-index:5; box-shadow:0 14px 30px rgba(80,40,120,.15); }}
#handle {{ position:absolute; left:0; right:0; top:1810px; text-align:center; font-weight:900; font-size:34px; color:{CRIM}; z-index:6; letter-spacing:.02em; }}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
<div class="blob" id="bl1" data-layout-ignore></div><div class="blob" id="bl2" data-layout-ignore></div><div class="blob" id="bl3" data-layout-ignore></div>
<div id="bubs" data-layout-ignore>{"".join(bubs)}</div>
<div id="cards" data-layout-ignore>{"".join(cards)}</div>
<div id="kicks" data-layout-ignore>{"".join(kick)}</div>
<div id="capw" data-layout-ignore>{"".join(caps)}</div>
<div id="handle" data-layout-ignore>{esc(handle)}</div>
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
