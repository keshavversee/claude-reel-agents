"""'Map' reel template: one dark, fully animated node map; the camera flies from node to node.

Look (user reference Video-1140, structure only):
- near-black ground with a dot grid that moves with the camera, coloured light wedges from the hub
- one hub (the tool) in the middle, 3-6 step nodes around it, each with its own colour, sub-nodes
  and a small live UI card (list / chart / chat / prompt / stat / comment)
- fixed top title (2 lines) + a chip "01 / 04 · STEP" in the active node's colour
- bottom white caption pill, 3 words at a time, karaoke words snapped to the real voice
- the camera never stops: it glides to the active node every beat and drifts slowly in between

Reel json: "template": "map", "map": {"title": "LINE 1|LINE 2", "hub": {"label", "icon"},
  "nodes": [{"label", "icon", "color", "subs": [{"label", "icon"}], "card": {...}}]}
Beat: "focus": "hub" | <node index> | "all", optional "chip", "sticker", "reveal": "all".
Called by Studio/tools/make_reel.py through build(...).
"""
import html as _html
import importlib.util
import math
import os
import re

W, H = 1080, 1920
O = 2200            # world origin (hub) inside the world box
WORLD = 2 * O
CY = 950           # screen y where the camera centre sits (between title and captions)
R_NODE = 600        # hub -> node distance
COLORS = ["#4C8DFF", "#F5B82E", "#A970FF", "#FF4F9A", "#2FD27A", "#25C7D9"]
HUB = "#FF6B2C"

_k = importlib.util.spec_from_file_location("kin", os.path.join(os.path.dirname(__file__), "..", "kinetic", "build.py"))
_kin = importlib.util.module_from_spec(_k); _k.loader.exec_module(_kin)
icon = _kin.icon


def esc(s):
    return _html.escape(str(s), quote=True)


def layout(m):
    """World positions of nodes, subs and cards (relative to the hub)."""
    nodes = m.get("nodes", [])
    n = max(1, len(nodes))
    out = []
    for k, nd in enumerate(nodes):
        a = math.radians(-90 + k * 360 / n + (18 if n == 2 else 0))
        x, y = R_NODE * math.cos(a), R_NODE * math.sin(a)
        subs = []
        ns = len(nd.get("subs", []))
        for j in range(ns):
            off = math.radians((j - (ns - 1) / 2) * 46)
            subs.append((x + 300 * math.cos(a + off), y + 300 * math.sin(a + off)))
        # card goes further out along the node's direction
        cx, cy = x + 690 * math.cos(a), y + 690 * math.sin(a)
        out.append({"x": x, "y": y, "a": a, "subs": subs, "card": (cx, cy),
                    "color": nd.get("color") or COLORS[k % len(COLORS)]})
    return out


def card_h(cd):
    t = cd.get("type", "list")
    if t == "list":
        return 110 + 62 * len(cd.get("rows", []))
    if t == "chat":
        return 110 + 105 * len(cd.get("messages", []))
    return {"prompt": 250, "stat": 260, "comment": 260, "chart": 300}.get(t, 200)


def focus_box(nd, p):
    """Camera target + scale that fits the node, its subs (with labels) and its card."""
    xs, ys = [], []
    def box(x, y, w, h):
        xs.extend([x - w / 2, x + w / 2]); ys.extend([y - h / 2, y + h / 2])
    lw = max(200, len(nd.get("label", "")) * 24)
    box(p["x"], p["y"] + 40, max(180, lw), 280)
    for sb, (sx, sy) in zip(nd.get("subs", []), p["subs"]):
        box(sx, sy + 30, max(130, len(sb.get("label", "")) * 18), 190)
    if nd.get("card"):
        cx, cy = p["card"]
        box(cx, cy - 150 + card_h(nd["card"]) / 2, 560, card_h(nd["card"]))
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    s = min(1.15, 960 / bw, 980 / bh)
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, s


def card_html(cd, color, pid):
    t = cd.get("type", "list")
    head = f'<div class="ch" style="color:{color}">&#9635; {esc(cd.get("title", "").upper())}</div>'
    if t == "list":
        rows = "".join(f'<div class="row" id="{pid}-r{i}"><span>{esc(r[0])}</span><b style="color:{color}">{esc(r[1] if len(r) > 1 else "")}</b></div>'
                       for i, r in enumerate(cd.get("rows", [])))
        body = rows
    elif t == "chart":
        pts = cd.get("points", [10, 22, 18, 35, 30, 52, 70, 95])
        mx = max(pts) or 1
        poly = " ".join(f"{20 + i * 440 / max(1, len(pts) - 1):.0f},{200 - p / mx * 170:.0f}" for i, p in enumerate(pts))
        body = (f'<svg viewBox="0 0 480 220" class="chart"><polyline id="{pid}-pl" points="{poly}" pathLength="1" fill="none" '
                f'stroke="{color}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1" stroke-dashoffset="1"/></svg>')
    elif t == "chat":
        body = "".join(f'<div class="msg {"me" if mm.get("me") else ""}" id="{pid}-r{i}" style="{"background:" + color + ";color:#0B0D14" if mm.get("me") else ""}">{esc(mm["text"])}</div>'
                       for i, mm in enumerate(cd.get("messages", [])))
    elif t == "prompt":
        body = f'<div class="pr" style="border-color:{color}"><span id="{pid}-tx"></span><i class="cur" style="background:{color}"></i></div>'
    elif t == "stat":
        body = f'<div class="stat" style="color:{color}"><span id="{pid}-num">0</span>{esc(cd.get("suffix", ""))}</div><div class="slab">{esc(cd.get("label", ""))}</div>'
    elif t == "comment":
        body = (f'<div class="cmt" id="{pid}-r0"><i style="background:{color}">@</i><b>{esc(cd.get("keyword", ""))}</b><em style="color:{color}">Post</em></div>'
                f'<div class="cmt" id="{pid}-r1"><i style="background:#FF6B2C">K</i><b>{esc(cd.get("handle", "@your.handle"))}</b><em class="fol">Follow</em></div>')
    else:
        body = ""
    return f'<div class="card" id="{pid}" style="border-color:{color}66;box-shadow:0 0 60px {color}33">{head}{body}</div>'


def card_js(cd, pid, t0, events):
    t = cd.get("type", "list")
    js = [f'tl.fromTo("#{pid}", {{opacity:0, scale:.82, y:40}}, {{opacity:1, scale:1, y:0, duration:.45, ease:"back.out(1.6)"}}, {t0:.3f});']
    events.append((t0, "whoosh1", 0.18, 0.5))
    if t in ("list", "chat", "comment"):
        n = len(cd.get("rows", cd.get("messages", [1, 2] if t == "comment" else [])))
        for i in range(n):
            tt = t0 + 0.45 + i * 0.32
            js.append(f'tl.fromTo("#{pid}-r{i}", {{opacity:0, x:-30}}, {{opacity:1, x:0, duration:.25, ease:"power2.out"}}, {tt:.3f});')
            events.append((tt, "notify" if t == "chat" else "tick", 0.22, 0.3))
    elif t == "chart":
        js.append(f'tl.to("#{pid}-pl", {{attr:{{"stroke-dashoffset":0}}, duration:1.1, ease:"power2.inOut"}}, {t0 + 0.4:.3f});')
        events.append((t0 + 1.4, "ding", 0.2, 0.5))
    elif t == "prompt":
        txt = cd.get("text", "")
        n = len(txt)
        for q in range(1, n + 1, 2):
            js.append(f'tl.set("#{pid}-tx", {{textContent:{_json(txt[:q])}}}, {t0 + 0.4 + q * 0.03:.3f});')
        js.append(f'tl.set("#{pid}-tx", {{textContent:{_json(txt)}}}, {t0 + 0.4 + n * 0.03 + 0.02:.3f});')
        events.append((t0 + 0.4, "typing", 0.2, min(1.6, n * 0.03)))
    elif t == "stat":
        v = float(cd.get("value", 100))
        js.append(f'const o{pid.replace("-", "")} = {{v:0}}; tl.to(o{pid.replace("-", "")}, {{v:{v}, duration:1.0, ease:"power2.out", '
                  f'onUpdate:()=>{{document.querySelector("#{pid}-num").textContent = Math.round(o{pid.replace("-", "")}.v).toLocaleString("en-IN");}}}}, {t0 + 0.35:.3f});')
        events.append((t0 + 1.3, "ding", 0.24, 0.5))
    return js


def _json(s):
    import json
    return json.dumps(s, ensure_ascii=False)


def cap_times(toks, speech, words):
    """Token start times: character-proportional over the real speech region, then snapped to whisper word onsets."""
    s0, s1 = speech
    wts = [len(re.sub(r"[^\w]", "", t)) + 2 for t in toks]
    tot = float(sum(wts)); cum = 0.0; est = []
    for w in wts:
        est.append(s0 + (s1 - s0) * cum / tot); cum += w
    ons = sorted(w["start"] for w in (words or []) if s0 - 0.1 <= w["start"] <= s1)
    out, last = [], -1.0
    for t in est:
        cand = [o for o in ons if abs(o - t) <= 0.3 and o > last + 0.05]
        tt = min(cand, key=lambda o: abs(o - t)) if cand else max(t, last + 0.08)
        out.append(round(tt, 3)); last = tt
    return out


def panel(pv, pid, color, st, nxt, events):
    """Full-screen glass panel over the map (layouts learned from the user's references)."""
    t = pv.get("type", "list")
    js = [f'tl.fromTo("#{pid}", {{opacity:0, y:120, scale:.92}}, {{opacity:1, y:0, scale:1, duration:.5, ease:"back.out(1.4)"}}, {st:.3f});',
          f'tl.to("#world", {{opacity:.35, duration:.4}}, {st:.3f});',
          f'tl.to("#{pid}", {{opacity:0, y:-80, scale:.96, duration:.3, ease:"power2.in"}}, {nxt - 0.28:.3f});',
          f'tl.to("#world", {{opacity:1, duration:.4}}, {nxt - 0.3:.3f});']
    events.append((st, "whoosh2", 0.28, 0.5))
    head = f'<div class="ptitle" style="color:{color}">&#9679; {esc(pv.get("title", "").upper())}</div>' if pv.get("title") else ""
    body = ""
    if t == "list":
        word = f'<div class="pword" style="background:linear-gradient(90deg,#fff,{color});-webkit-background-clip:text;background-clip:text;color:transparent">{esc(pv["word"])}</div>' if pv.get("word") else ""
        rows = []
        for k, r in enumerate(pv.get("rows", [])):
            rc = r.get("color", COLORS[k % len(COLORS)])
            rows.append(f'<div class="prow" id="{pid}r{k}"><div class="pi" style="background:{rc}22;border:2px solid {rc}">{icon(r.get("icon", "check"), rc, 5)}</div>'
                        f'<div class="pt">{esc(r["text"])}{("<small>" + esc(r["sub"]) + "</small>") if r.get("sub") else ""}</div><div class="pnum" style="color:{rc}">{k + 1:02d}</div></div>')
            tt = st + 0.45 + k * 0.28
            js.append(f'tl.fromTo("#{pid}r{k}", {{opacity:0, x:-60}}, {{opacity:1, x:0, duration:.3, ease:"power3.out"}}, {tt:.3f});')
            events.append((tt, "tick", 0.24, 0.3))
        body = word + "".join(rows)
    elif t == "vs":
        cols = []
        for side, (col, mark) in (("left", ("#FF4D5E", "&#10005;")), ("right", ("#2FD27A", "&#10003;"))):
            c = pv.get(side, {})
            items = "".join(f'<p id="{pid}{side[0]}{k}">{"&#10007;" if side == "left" else "&#10003;"} {esc(x)}</p>' for k, x in enumerate(c.get("items", [])))
            cols.append(f'<div class="vcol" id="{pid}{side}" style="border-color:{col}55"><div class="vbadge" style="background:{col};box-shadow:0 0 50px {col}88">{mark}</div>'
                        f'<h4 style="color:{col};text-align:center">{esc(c.get("title", ""))}</h4>{items}</div>')
        body = f'<div class="vs">{cols[0]}{cols[1]}</div><div class="vsmid" id="{pid}m">VS</div>'
        js.append(f'tl.fromTo("#{pid}left", {{x:-200, opacity:0}}, {{x:0, opacity:1, duration:.45, ease:"power3.out"}}, {st + 0.2:.3f});')
        js.append(f'tl.fromTo("#{pid}right", {{x:200, opacity:0}}, {{x:0, opacity:1, duration:.45, ease:"power3.out"}}, {st + 0.9:.3f});')
        js.append(f'tl.fromTo("#{pid}m", {{scale:0}}, {{scale:1, duration:.35, ease:"back.out(3)"}}, {st + 0.6:.3f});')
        events += [(st + 0.25, "buzz", 0.2, 0.4), (st + 0.6, "hit", 0.25, 0.6), (st + 0.95, "success", 0.28, 0.5)]
    elif t == "ring":
        a, b_ = float(pv.get("from", 0)), float(pv.get("to", 10))
        mx = float(pv.get("max", b_))
        circ = 2 * math.pi * 240
        body = (f'<div class="ringw"><svg viewBox="0 0 560 560"><circle cx="280" cy="280" r="240" stroke="rgba(255,255,255,.08)" stroke-width="40" fill="none"/>'
                f'<circle id="{pid}arc" cx="280" cy="280" r="240" stroke="{color}" stroke-width="40" fill="none" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - a / mx):.1f}" style="filter:drop-shadow(0 0 18px {color})"/></svg>'
                f'<div class="rnum"><b id="{pid}n" style="color:#fff">{int(a)}</b><span>{esc(pv.get("unit", ""))}</span></div></div><div class="plab">{esc(pv.get("label", ""))}</div>')
        js.append(f'tl.to("#{pid}arc", {{attr:{{"stroke-dashoffset":{circ * (1 - b_ / mx):.1f}}}, duration:1.4, ease:"power2.inOut"}}, {st + 0.4:.3f});')
        js.append(f'const o{pid} = {{v:{a}}}; tl.to(o{pid}, {{v:{b_}, duration:1.4, ease:"power2.inOut", onUpdate:()=>{{document.querySelector("#{pid}n").textContent = Math.round(o{pid}.v);}}}}, {st + 0.4:.3f});')
        events.append((st + 1.8, "ding", 0.28, 0.5))
    elif t == "apps":
        cells = []
        for k, ap in enumerate(pv.get("items", [])):
            ac = ap.get("color", COLORS[k % len(COLORS)])
            cells.append(f'<div class="app" id="{pid}a{k}"><div class="ai" style="background:linear-gradient(150deg,{ac},{ac}AA);box-shadow:0 18px 50px {ac}55">{icon(ap.get("icon", "star"), "#fff", 5)}</div><b>{esc(ap.get("label", ""))}</b></div>')
            tt = st + 0.35 + k * 0.16
            js.append(f'tl.fromTo("#{pid}a{k}", {{opacity:0, scale:.3, y:40}}, {{opacity:1, scale:1, y:0, duration:.35, ease:"back.out(2.2)"}}, {tt:.3f});')
            events.append((tt, ["pop1", "pop2", "pop3"][k % 3], 0.24, 0.2))
        body = f'<div class="agrid">{"".join(cells)}</div>'
    elif t == "big":
        body = f'<div class="pword" id="{pid}w" style="text-align:center;font-size:{pv.get("size", 170)}px;color:{color};text-shadow:0 0 60px {color}">{esc(pv.get("text", ""))}</div>' \
               f'<div class="plab">{esc(pv.get("label", ""))}</div>'
        js.append(f'tl.fromTo("#{pid}w", {{scale:2.4, opacity:0}}, {{scale:1, opacity:1, duration:.45, ease:"power4.out"}}, {st + 0.1:.3f});')
        events.append((st + 0.15, "hit", 0.35, 0.8))
    top = pv.get("top", 430)
    return f'<div class="pn" id="{pid}" style="top:{top}px;box-shadow:0 40px 120px rgba(0,0,0,.6), 0 0 80px {color}22">{head}{body}</div>', js


def build(project, reel, channel, beats, total, env, voice_path, voice_dur, music, sfx_lib):
    m = reel.get("map", {})
    L = layout(m)
    nodes = m.get("nodes", [])
    events = [(0.0, "hit", 0.4, 0.9)]
    js = []
    world = []

    # ---- world: grid, wedges, lines, hub, nodes, subs, cards
    for k, p in enumerate(L):
        ang = math.degrees(p["a"]) + 90
        world.append(f'<div class="wedge" id="wg{k}" style="background:conic-gradient(from {ang - 30:.1f}deg at 50% 50%, {p["color"]}55 0deg, {p["color"]}22 60deg, transparent 60deg)"></div>')
        world.append(f'<div class="fog" id="fg{k}" style="left:{O + p["x"] - 700:.0f}px;top:{O + p["y"] - 700:.0f}px;background:radial-gradient(circle, {p["color"]}40 0%, transparent 62%)"></div>')
    svg = []
    for k, p in enumerate(L):
        c = p["color"]
        d = f'M{O:.0f},{O:.0f} L{O + p["x"]:.0f},{O + p["y"]:.0f}'
        svg.append(f'<path id="ln{k}" d="{d}" pathLength="1" stroke="{c}" stroke-width="5" fill="none" stroke-dasharray="1" stroke-dashoffset="1" opacity=".9"/>')
        svg.append(f'<path id="fl{k}" d="{d}" pathLength="1" stroke="#fff" stroke-width="6" fill="none" stroke-dasharray=".015 .05" stroke-linecap="round" opacity="0"/>')
        for j, (sx, sy) in enumerate(p["subs"]):
            svg.append(f'<path id="sl{k}_{j}" d="M{O + p["x"]:.0f},{O + p["y"]:.0f} L{O + sx:.0f},{O + sy:.0f}" pathLength="1" stroke="{c}" stroke-width="4" fill="none" stroke-dasharray="1" stroke-dashoffset="1" opacity=".8"/>')
        cx, cy = p["card"]
        svg.append(f'<path id="cl{k}" d="M{O + p["x"]:.0f},{O + p["y"]:.0f} L{O + cx:.0f},{O + cy:.0f}" pathLength="1" stroke="{c}" stroke-width="3" fill="none" stroke-dasharray=".02 .025" opacity="0"/>')
    world.append(f'<svg class="lines" viewBox="0 0 {WORLD} {WORLD}" width="{WORLD}" height="{WORLD}">{"".join(svg)}</svg>')
    for k, p in enumerate(L):
        mx, my = O + p["x"] * 0.5, O + p["y"] * 0.5
        world.append(f'<div class="badge" id="bd{k}" style="left:{mx - 30:.0f}px;top:{my - 30:.0f}px;border-color:{p["color"]};color:{p["color"]}">{k + 1}</div>')
    hub = m.get("hub", {})
    world.append(f'<div class="ring" id="ring" style="left:{O - 210}px;top:{O - 210}px"></div>'
                 f'<div class="hub" id="hub" style="left:{O - 150}px;top:{O - 150}px"><div class="hic">{icon(hub.get("icon", "bolt"), "#fff", 5)}</div>'
                 f'<b>{esc(hub.get("label", ""))}</b></div>')
    for k, (nd, p) in enumerate(zip(nodes, L)):
        c = p["color"]
        world.append(f'<div class="node" id="nd{k}" style="left:{O + p["x"] - 90:.0f}px;top:{O + p["y"] - 90:.0f}px;border-color:{c};box-shadow:0 0 50px {c}88, inset 0 0 30px {c}33">'
                     f'<div class="nic">{icon(nd.get("icon", "star"), c, 4)}</div><div class="nlab">{esc(nd.get("label", ""))}</div></div>')
        for j, (sb, (sx, sy)) in enumerate(zip(nd.get("subs", []), p["subs"])):
            world.append(f'<div class="sub" id="sb{k}_{j}" style="left:{O + sx - 58:.0f}px;top:{O + sy - 58:.0f}px;border-color:{c}aa">'
                         f'<div class="sic">{icon(sb.get("icon", "star"), c, 5)}</div><div class="slab2">{esc(sb.get("label", ""))}</div></div>')
        if nd.get("card"):
            cx, cy = p["card"]
            world.append(f'<div class="cwrap" style="left:{O + cx - 280:.0f}px;top:{O + cy - 150:.0f}px">{card_html(nd["card"], c, f"cd{k}")}</div>')

    # initial states
    js.append('tl.set(".node,.sub,.badge,.cwrap .card", {opacity:0, scale:.4});')
    js.append('tl.set(".wedge,.fog", {opacity:0});')
    js.append('tl.fromTo("#hub", {scale:0, opacity:0}, {scale:1, opacity:1, duration:.55, ease:"back.out(1.8)"}, 0);')
    js.append('tl.fromTo("#ring", {scale:.6, opacity:0}, {scale:1, opacity:1, duration:.7, ease:"power2.out"}, .1);')
    js.append(f'tl.to("#ring", {{rotation:360, duration:{total:.2f}, ease:"none"}}, 0);')
    js.append(f'tl.to("#grid", {{backgroundPosition:"0px {int(total * 40)}px", duration:{total:.2f}, ease:"none"}}, 0);')
    for k in range(len(L)):
        js.append(f'tl.to("#fl{k}", {{attr:{{"stroke-dashoffset":{-total * 0.35:.2f}}}, duration:{total:.2f}, ease:"none"}}, 0);')

    shown = set()

    def reveal(k, t0):
        if k in shown:
            return
        shown.add(k)
        js.append(f'tl.to("#ln{k}", {{attr:{{"stroke-dashoffset":0}}, duration:.5, ease:"power2.out"}}, {t0:.3f});')
        js.append(f'tl.to("#fl{k}", {{opacity:.55, duration:.3}}, {t0 + 0.4:.3f});')
        js.append(f'tl.to("#bd{k}", {{opacity:1, scale:1, duration:.3, ease:"back.out(2)"}}, {t0 + 0.2:.3f});')
        js.append(f'tl.to("#nd{k}", {{opacity:1, scale:1, duration:.45, ease:"back.out(1.7)"}}, {t0 + 0.35:.3f});')
        events.append((t0 + 0.35, ["pop1", "pop2", "pop3"][k % 3], 0.28, 0.2))

    def reveal_detail(k, t0):
        nd = nodes[k]
        for j in range(len(nd.get("subs", []))):
            tt = t0 + 0.35 + j * 0.18
            js.append(f'tl.to("#sl{k}_{j}", {{attr:{{"stroke-dashoffset":0}}, duration:.35}}, {tt:.3f});')
            js.append(f'tl.to("#sb{k}_{j}", {{opacity:1, scale:1, duration:.35, ease:"back.out(2)"}}, {tt + 0.15:.3f});')
            events.append((tt + 0.15, "pop2", 0.2, 0.2))
        if nd.get("card"):
            js.append(f'tl.to("#cl{k}", {{opacity:.8, duration:.3}}, {t0 + 0.6:.3f});')
            js.append(f'tl.set("#cd{k}", {{scale:1}}, {t0 + 0.69:.3f});')
            js.extend(card_js(nd["card"], f"cd{k}", t0 + 0.7, events))

    # ---- camera + per-beat state
    detailed = set()
    cam_prev, act_prev = None, None
    chip_html, panels = [], []
    for i, (b, bt) in enumerate(zip(reel["beats"], beats)):
        st, en = bt["start"], bt["end"]
        f = b.get("focus", "hub" if i == 0 else "all")
        if b.get("reveal") == "all" or f == "all":
            for k in range(len(L)):
                reveal(k, st + 0.1 + k * 0.22)
        if f == "keep" and cam_prev:
            (tx, ty, s), act = cam_prev, act_prev
        elif f == "hub":
            tx, ty, s = 0, 40, 0.7
            act = None
        elif f == "all":
            tx, ty, s = 0, 120, 0.34
            act = None
        else:
            k = int(f)
            p = L[k]
            reveal(k, st)
            if k not in detailed:
                detailed.add(k); reveal_detail(k, st)
            tx, ty, s = focus_box(nodes[k], p)
            act = k
        cam = (tx, ty, s)
        x = W / 2 - s * (O + tx); y = CY - s * (O + ty)
        if cam_prev is None:
            js.append(f'tl.set("#world", {{x:{x:.1f}, y:{y:.1f}, scale:{s * 1.25:.3f}}}, 0);')
            js.append(f'tl.to("#world", {{x:{x:.1f}, y:{y:.1f}, scale:{s:.3f}, duration:1.1, ease:"power3.out"}}, 0);')
        elif cam != cam_prev:
            js.append(f'tl.to("#world", {{x:{x:.1f}, y:{y:.1f}, scale:{s:.3f}, duration:.85, ease:"power3.inOut"}}, {max(0, st - 0.25):.3f});')
            events.append((max(0, st - 0.25), "whoosh2" if i % 2 else "whoosh1", 0.26, 0.5))
        # slow drift inside the beat so the camera never stops
        ds = s * 1.035
        js.append(f'tl.to("#world", {{scale:{ds:.3f}, x:{W / 2 - ds * (O + tx):.1f}, y:{CY - ds * (O + ty):.1f}, duration:{max(0.3, en - st - 0.7):.2f}, ease:"none"}}, {st + 0.62:.3f});')
        cam_prev, act_prev = cam, act
        if b.get("panel"):
            pc = L[act]["color"] if act is not None else b["panel"].get("color", HUB)
            nxt = beats[i + 1]["start"] if i + 1 < len(beats) else total
            ph, pj = panel(b["panel"], f"pn{i}", pc, st, nxt, events)
            panels.append(ph); js.extend(pj)
        # light: active wedge bright, others dim
        for k in range(len(L)):
            on = (act == k) or f == "all"
            vis = k in shown
            js.append(f'tl.to("#wg{k},#fg{k}", {{opacity:{(1 if on else (0.18 if vis else 0)):.2f}, duration:.6}}, {max(0, st - 0.2):.3f});')
            if vis:
                js.append(f'tl.to("#nd{k}", {{opacity:{1 if (on or act is None) else 0.45}, duration:.5}}, {max(0, st - 0.2) + 0.4:.3f});')
        # chip
        chip = b.get("chip")
        if chip:
            col = L[act]["color"] if act is not None else HUB
            chip_html.append(f'<div class="chip" id="chip{i}" style="border-color:{col};box-shadow:0 0 24px {col}55"><i style="background:{col}"></i><span style="color:{col}">{esc(chip.split("·")[0].strip())}</span>'
                             f'{(" · " + esc(chip.split("·", 1)[1].strip())) if "·" in chip else ""}</div>')
            js.append(f'tl.fromTo("#chip{i}", {{opacity:0, y:-14}}, {{opacity:1, y:0, duration:.3}}, {st:.3f});')
            if i + 1 < len(beats):
                js.append(f'tl.to("#chip{i}", {{opacity:0, duration:.15}}, {beats[i + 1]["start"] - 0.05:.3f});')
        if b.get("sticker"):
            js.append(f'tl.fromTo("#stk{i}", {{opacity:0, scale:2.2, rotation:-14}}, {{opacity:1, scale:1, rotation:-5, duration:.4, ease:"back.out(2)"}}, {st + 0.5:.3f});')
            if i + 1 < len(beats):
                js.append(f'tl.to("#stk{i}", {{opacity:0, scale:.8, duration:.2}}, {beats[i + 1]["start"] - 0.1:.3f});')
            events.append((st + 0.5, "pophi", 0.3, 0.2))

    # ---- captions (3 words a pill, karaoke snapped to the voice)
    caps = []
    for i, (b, bt) in enumerate(zip(reel["beats"], beats)):
        toks = (b.get("cap") or "").split()
        if not toks or not bt.get("speech"):
            continue
        st = bt["start"]
        times = cap_times(toks, bt["speech"], bt.get("words"))
        chunks, cur = [], []
        for k, t in enumerate(toks):
            cur.append(k)
            if len(cur) == 3 or re.search(r"[,.!?]$", t) or k == len(toks) - 1:
                chunks.append(cur); cur = []
        for q, ch in enumerate(chunks):
            a0 = st + times[ch[0]] - 0.05
            a1 = st + (times[chunks[q + 1][0]] - 0.05 if q + 1 < len(chunks) else min(bt["end"] - st, bt["speech"][1] + 0.3))
            cid = f"c{i}_{q}"
            spans = " ".join(f'<span id="{cid}w{k}">{esc(toks[k].strip(",."))}</span>' for k in ch)
            caps.append(f'<div class="cap" id="{cid}">{spans}</div>')
            js.append(f'tl.fromTo("#{cid}", {{opacity:0, scale:.9, y:10}}, {{opacity:1, scale:1, y:0, duration:.12, ease:"back.out(2)"}}, {a0:.3f});')
            js.append(f'tl.set("#{cid}", {{opacity:0}}, {max(a0 + 0.12, a1):.3f});')
            for k in ch:
                js.append(f'tl.set("#{cid}w{k}", {{color:"{HUB}"}}, {st + times[k]:.3f});')
                nx = st + (times[k + 1] if k + 1 < len(toks) else bt["speech"][1])
                js.append(f'tl.set("#{cid}w{k}", {{color:"#12131A"}}, {max(st + times[k] + 0.08, nx):.3f});')

    PSTK = ' style="left:auto;right:70px;top:1400px"'
    stickers = "".join(f'<div class="stk" id="stk{i}"{PSTK if b.get("panel") else ""}>{esc(b["sticker"])}</div>' for i, b in enumerate(reel["beats"]) if b.get("sticker"))
    title = m.get("title", reel.get("title", "")).split("|")
    hub_ic = f'<span class="tic">{icon(hub.get("icon", "bolt"), "#fff", 6)}</span>'
    t_html = "<br>".join(re.sub(r"_(.+?)_", r'<em class="ser">\1</em>', esc(t)).replace("[i]", hub_ic) for t in title)

    events.sort()
    sfx, last_t = [], -1
    for t, n, vol, d in events:
        if n not in sfx_lib or t >= total - 0.05:
            continue
        if t - last_t < 0.06 and n != "hit":
            continue
        sfx.append((sfx_lib[n], round(t, 3), round(min(d, total - t), 3), vol)); last_t = t
    mus = (f'<audio id="music" class="clip" src="{music["src"]}" data-start="0" data-duration="{total:.3f}" data-track-index="5" '
           f'data-volume="{music["volume"]:.3f}" data-fade-in="0.3" data-fade-out="1.5"></audio>') if music else ""
    fx = "\n".join(f'<audio id="sfx{k}" class="clip" src="{fl}" data-start="{t:.3f}" data-duration="{d}" data-track-index="{6 + (k % 2)}" data-volume="{v}"></audio>'
                   for k, (fl, t, d, v) in enumerate(sfx))
    handle = channel.get("handle", "")
    handle = handle if handle.startswith("@") or not handle else "@" + handle
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:#06070C; font-family:'Inter', sans-serif; }}
#root {{ position:relative; width:{W}px; height:{H}px; overflow:hidden; background:#06070C; }}
#world {{ position:absolute; left:0; top:0; width:{WORLD}px; height:{WORLD}px; transform-origin:0 0; }}
#grid {{ position:absolute; inset:0; background-image:radial-gradient(circle, rgba(255,255,255,.13) 2.2px, transparent 2.6px); background-size:56px 56px; }}
.wedge {{ position:absolute; left:0; top:0; width:{WORLD}px; height:{WORLD}px;
  -webkit-mask-image:radial-gradient(circle at 50% 50%, #000 0%, #000 18%, transparent 42%); mask-image:radial-gradient(circle at 50% 50%, #000 0%, #000 18%, transparent 42%); }}
.fog {{ position:absolute; width:1400px; height:1400px; }}
.lines {{ position:absolute; left:0; top:0; }}
.badge {{ position:absolute; width:60px; height:60px; border-radius:50%; border:4px solid; background:#0B0D14; font-weight:900; font-size:30px;
  display:flex; align-items:center; justify-content:center; }}
.hub {{ position:absolute; width:300px; height:300px; border-radius:50%; background:radial-gradient(circle at 35% 30%, #FF9A5C, {HUB} 55%, #C2410C);
  box-shadow:0 0 120px {HUB}AA, 0 0 0 14px {HUB}22; display:flex; flex-direction:column; align-items:center; justify-content:center; color:#fff; }}
.hub .hic {{ width:110px; height:110px; padding:18px; border-radius:28px; background:rgba(255,255,255,.18); }}
.hub b {{ margin-top:14px; font-size:38px; font-weight:900; letter-spacing:-.01em; }}
.ring {{ position:absolute; width:420px; height:420px; border-radius:50%; border:3px dashed {HUB}88; }}
.node {{ position:absolute; width:180px; height:180px; border-radius:40px; border:4px solid; background:#0D1019; }}
.node .nic {{ position:absolute; left:42px; top:34px; width:96px; height:96px; }}
.nlab {{ position:absolute; left:50%; top:200px; transform:translateX(-50%); width:420px; text-align:center; color:#fff; font-weight:900; font-size:40px; line-height:1.1; text-shadow:0 4px 20px #000; }}
.sub {{ position:absolute; width:116px; height:116px; border-radius:30px; border:3px solid; background:#0D1019; }}
.sub .sic {{ position:absolute; left:28px; top:24px; width:60px; height:60px; }}
.slab2 {{ position:absolute; left:50%; top:128px; transform:translateX(-50%); width:300px; text-align:center; color:#D7DAE6; font-weight:700; font-size:28px; }}
.cwrap {{ position:absolute; width:560px; }}
.card {{ width:560px; border-radius:26px; border:3px solid; background:rgba(12,14,22,.94); padding:26px 28px; color:#fff; }}
.ch {{ font-family:'JetBrains Mono', monospace; font-weight:800; font-size:26px; letter-spacing:.12em; margin-bottom:16px; }}
.row {{ display:flex; justify-content:space-between; gap:18px; font-size:36px; font-weight:700; padding:14px 0; border-top:1px solid rgba(255,255,255,.08); }}
.msg {{ background:#1C2030; border-radius:22px; padding:16px 22px; margin:12px 0; font-size:34px; font-weight:600; max-width:88%; }}
.msg.me {{ margin-left:auto; }}
.pr {{ border:3px solid; border-radius:18px; padding:22px; font-size:37px; font-weight:700; min-height:120px; line-height:1.3; }}
.cur {{ display:inline-block; width:4px; height:34px; vertical-align:middle; margin-left:4px; }}
.stat {{ font-size:120px; font-weight:900; line-height:1; letter-spacing:-.03em; }}
.slab {{ font-size:28px; color:#AEB3C5; font-weight:700; margin-top:8px; }}
.chart {{ width:100%; height:200px; }}
.cmt {{ display:flex; align-items:center; gap:18px; background:#fff; color:#12131A; border-radius:18px; padding:14px 18px; margin:10px 0; font-size:32px; }}
.cmt i {{ width:52px; height:52px; border-radius:50%; color:#fff; font-style:normal; font-weight:900; display:flex; align-items:center; justify-content:center; }}
.cmt b {{ flex:1; font-weight:900; }} .cmt em {{ font-style:normal; font-weight:900; }}
.cmt .fol {{ background:#1D8CF8; color:#fff; padding:8px 20px; border-radius:12px; }}
#top {{ position:absolute; left:0; right:0; top:70px; text-align:center; z-index:20; }}
.ser {{ font-family:'Playfair Display', serif; font-style:italic; font-weight:800; text-transform:none; color:#fff; background:{HUB}; padding:0 18px 4px;
  border-radius:12px; display:inline-block; transform:rotate(-2deg); font-size:84px; letter-spacing:0; box-shadow:0 10px 40px {HUB}66; }}
#panels {{ position:absolute; inset:0; z-index:18; pointer-events:none; }}
.pn {{ position:absolute; left:70px; width:940px; top:430px; border-radius:40px; background:linear-gradient(160deg, rgba(22,25,38,.97), rgba(10,11,18,.97));
  border:2px solid rgba(255,255,255,.10); padding:44px 46px; color:#fff; opacity:0; }}
.pword {{ font-weight:900; font-size:150px; line-height:.95; letter-spacing:-.03em; margin-bottom:26px; }}
.prow {{ display:flex; align-items:center; gap:24px; padding:20px 0; border-top:1px solid rgba(255,255,255,.08); }}
.prow .pi {{ width:74px; height:74px; border-radius:20px; padding:14px; flex:none; }}
.prow .pt {{ flex:1; font-size:42px; font-weight:800; line-height:1.1; }} .prow .pt small {{ display:block; font-size:28px; font-weight:600; color:#9AA0B4; margin-top:6px; }}
.prow .pnum {{ font-weight:900; font-size:52px; }}
.vs {{ display:flex; gap:26px; align-items:stretch; }} .vcol {{ flex:1; border-radius:28px; padding:28px; background:rgba(255,255,255,.04); border:2px solid; }}
.vcol h4 {{ font-size:40px; font-weight:900; margin-bottom:14px; }} .vcol p {{ font-size:34px; font-weight:700; padding:12px 0; color:#D9DCE8; }}
.vbadge {{ width:120px; height:120px; border-radius:50%; margin:0 auto 18px; display:flex; align-items:center; justify-content:center; font-size:76px; font-weight:900; color:#fff; }}
.vsmid {{ position:absolute; left:50%; top:52%; transform:translate(-50%,-50%); width:110px; height:110px; border-radius:50%; background:#fff; color:#12131A; font-weight:900; font-size:44px; display:flex; align-items:center; justify-content:center; box-shadow:0 0 50px rgba(255,255,255,.4); }}
.ringw {{ position:relative; width:560px; height:560px; margin:10px auto 0; }} .ringw svg {{ width:100%; height:100%; transform:rotate(-90deg); }}
.rnum {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }}
.rnum b {{ font-size:200px; font-weight:900; line-height:1; letter-spacing:-.04em; }} .rnum span {{ font-size:40px; font-weight:800; color:#9AA0B4; letter-spacing:.1em; }}
.plab {{ text-align:center; font-size:44px; font-weight:900; margin-top:18px; }}
.agrid {{ display:grid; grid-template-columns:repeat(3, 1fr); gap:30px; }} .app {{ text-align:center; }}
.app .ai {{ width:200px; height:200px; margin:0 auto; border-radius:52px; padding:44px; }} .app b {{ display:block; font-size:34px; font-weight:800; margin-top:14px; }}
.ptitle {{ font-family:'JetBrains Mono', monospace; font-size:28px; font-weight:800; letter-spacing:.14em; margin-bottom:24px; }}
#title {{ color:#fff; font-weight:900; font-size:78px; line-height:1.02; letter-spacing:-.01em; text-transform:uppercase; text-shadow:0 6px 30px rgba(0,0,0,.8); }}
.tic {{ display:inline-block; width:74px; height:74px; padding:12px; border-radius:18px; background:{HUB}; vertical-align:-8px; }}
.chips {{ position:relative; height:70px; margin-top:26px; }}
.chip {{ position:absolute; left:50%; transform:translateX(-50%); white-space:nowrap; padding:12px 28px; border:3px solid; border-radius:40px; background:rgba(8,9,14,.85);
  color:#fff; font-weight:900; font-size:28px; letter-spacing:.08em; text-transform:uppercase; opacity:0; display:flex; align-items:center; gap:12px; }}
.chip i {{ width:14px; height:14px; border-radius:50%; }}
#caps {{ position:absolute; left:0; right:0; top:1560px; height:140px; z-index:20; }}
.cap {{ position:absolute; left:50%; top:0; transform:translateX(-50%); white-space:nowrap; background:#fff; border-radius:24px; padding:16px 34px;
  font-weight:900; font-size:60px; color:#A3A7B7; box-shadow:0 12px 40px rgba(0,0,0,.5); opacity:0; }}
.stk {{ position:absolute; left:80px; top:420px; z-index:21; background:#fff; color:#12131A; padding:16px 30px; font-weight:900; font-size:54px;
  font-family:'JetBrains Mono', monospace; letter-spacing:.02em; border-radius:10px; box-shadow:0 14px 40px rgba(0,0,0,.6); opacity:0; }}
#handle {{ position:absolute; left:0; right:0; top:1760px; text-align:center; color:rgba(255,255,255,.55); font-weight:800; font-size:30px; z-index:20; letter-spacing:.04em; }}
#vig {{ position:absolute; inset:0; z-index:15; pointer-events:none; background:radial-gradient(110% 75% at 50% 50%, transparent 55%, rgba(0,0,0,.75) 100%),
  linear-gradient(180deg, rgba(6,7,12,1) 0%, rgba(6,7,12,.97) 14%, rgba(6,7,12,0) 25%, rgba(6,7,12,0) 76%, rgba(6,7,12,.85) 100%); }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
<div id="world" data-layout-ignore><div id="grid"></div>{"".join(world)}</div>
<div id="vig" data-layout-ignore></div>
<div id="top" data-layout-ignore><div id="title">{t_html}</div><div class="chips">{"".join(chip_html)}</div></div>
{stickers}
<div id="panels" data-layout-ignore>{"".join(panels)}</div>
<div id="caps" data-layout-ignore>{"".join(caps)}</div>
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
</body>
</html>
"""
    open(os.path.join(project, "index.html"), "w", encoding="utf-8").write(page)
    return len(beats)
