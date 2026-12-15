"""'Kinetic UI' reel template (look of the user's best references: Video-90944 / Video-16533).

- light ground, giant outlined section number behind, brand shapes turning in the corners
- top: kinetic headline, words pop one by one with the voice; *word* = solid accent box,
  _word_ = italic serif accent word
- centre: ONE realistic hero object per beat that *does something*: phone (chat / form / notify /
  pay / list screens), browser (website), repo card, calendar, clock, orbit (hub + nodes),
  comment (CTA), stat, cross, checklist
- the same object type on consecutive beats stays put and only its content changes; a new object
  flies in, with a dashed arrow drawing towards it
- section beats: a big italic word (e.g. "Doosra", "Step 2") for ~0.55 s and the number changes
Called by Studio/tools/make_reel.py through build(...).
"""
import html as _html
import json
import math
import os
import re

W, H = 1080, 1920
SX, SW = 120, 768
SERIF = "'Playfair Display'"
OV = 0.24  # seconds each scene overlaps the next one (exit + entry play together)
SANS = "'Inter'"


def esc(s):
    return _html.escape(str(s), quote=True)


# --------------------------------------------------------------------------- icons
ICONS = {
    "check": '<polyline points="12,34 26,48 52,18"/>',
    "cross": '<line x1="16" y1="16" x2="48" y2="48"/><line x1="48" y1="16" x2="16" y2="48"/>',
    "bolt": '<polygon points="36,6 14,36 30,36 26,58 50,26 34,26"/>',
    "folder": '<path d="M8 18 H26 L31 24 H56 V50 H8 Z"/>',
    "file": '<path d="M16 8 H38 L50 20 V56 H16 Z M38 8 V20 H50"/>',
    "star": '<polygon points="32,8 39,24 56,25 43,36 47,53 32,44 17,53 21,36 8,25 25,24"/>',
    "globe": '<circle cx="32" cy="32" r="21"/><ellipse cx="32" cy="32" rx="9" ry="21"/><line x1="11" y1="32" x2="53" y2="32"/>',
    "user": '<circle cx="32" cy="22" r="10"/><path d="M12 54 C12 38 52 38 52 54"/>',
    "users": '<circle cx="22" cy="21" r="8"/><circle cx="43" cy="21" r="8"/><path d="M8 52 C8 36 36 36 36 52 M29 52 C29 36 57 36 57 52"/>',
    "rupee": '<path d="M18 12 H46 M18 23 H46 M22 12 C42 12 42 34 20 34 L44 54"/>',
    "bell": '<path d="M16 44 H48 L44 38 V28 C44 18 38 12 32 12 C26 12 20 18 20 28 V38 Z M27 50 C28 54 36 54 37 50"/>',
    "calendar": '<rect x="10" y="14" width="44" height="40" rx="5"/><line x1="10" y1="26" x2="54" y2="26"/><line x1="22" y1="8" x2="22" y2="18"/><line x1="42" y1="8" x2="42" y2="18"/>',
    "chat": '<path d="M10 14 H54 V42 H30 L18 52 V42 H10 Z"/>',
    "code": '<polyline points="22,18 10,32 22,46"/><polyline points="42,18 54,32 42,46"/><line x1="37" y1="12" x2="27" y2="52"/>',
    "bulb": '<path d="M22 40 C10 30 16 10 32 10 C48 10 54 30 42 40 Z"/><line x1="25" y1="48" x2="39" y2="48"/><line x1="27" y1="55" x2="37" y2="55"/>',
    "robot": '<rect x="14" y="22" width="36" height="28" rx="6"/><circle cx="25" cy="35" r="3.5"/><circle cx="39" cy="35" r="3.5"/><line x1="32" y1="11" x2="32" y2="22"/><circle cx="32" cy="9" r="3"/>',
    "play": '<rect x="8" y="12" width="48" height="40" rx="8"/><polygon points="27,23 27,41 41,32" fill="currentColor"/>',
    "image": '<rect x="8" y="12" width="48" height="40" rx="6"/><circle cx="22" cy="26" r="5"/><polyline points="8,46 24,34 36,44 44,38 56,48"/>',
    "mic": '<rect x="24" y="8" width="16" height="30" rx="8"/><path d="M16 30 C16 50 48 50 48 30 M32 46 V56"/>',
    "search": '<circle cx="28" cy="28" r="16"/><line x1="40" y1="40" x2="54" y2="54"/>',
    "pencil": '<path d="M12 52 L16 40 L42 14 L50 22 L24 48 Z"/>',
    "table": '<rect x="8" y="12" width="48" height="40" rx="4"/><line x1="8" y1="24" x2="56" y2="24"/><line x1="8" y1="38" x2="56" y2="38"/><line x1="26" y1="12" x2="26" y2="52"/>',
    "heart": '<path d="M32 54 C10 40 6 28 12 18 C18 10 28 12 32 20 C36 12 46 10 52 18 C58 28 54 40 32 54 Z"/>',
    "lock": '<rect x="14" y="28" width="36" height="26" rx="4"/><path d="M22 28 V20 C22 8 42 8 42 20 V28"/>',
    "phone": '<rect x="18" y="6" width="28" height="52" rx="6"/><line x1="28" y1="50" x2="36" y2="50"/>',
    "camera": '<rect x="8" y="18" width="48" height="34" rx="6"/><circle cx="32" cy="35" r="10"/><path d="M22 18 L26 10 H38 L42 18"/>',
    "send": '<polygon points="8,30 56,8 40,56 30,36"/>',
    "clock": '<circle cx="32" cy="32" r="22"/><polyline points="32,18 32,32 42,38"/>',
}


def icon(name, color, sw=5):
    return (f'<svg viewBox="0 0 64 64" width="100%" height="100%" fill="none" stroke="{color}" color="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS.get(name, ICONS["star"])}</svg>')


def asterisk(color, n=10):
    """The brand 'burst' shape used in the corners (like the orange asterisks in the reference)."""
    petals = "".join(
        f'<rect x="92" y="10" width="16" height="90" rx="8" fill="{color}" transform="rotate({i * 360 / n} 100 100)"/>' for i in range(n))
    return f'<svg viewBox="0 0 200 200" width="100%" height="100%">{petals}<circle cx="100" cy="100" r="22" fill="{color}"/></svg>'


# --------------------------------------------------------------------------- headline
def headline_ed(show, c, pid):
    lines = [x.strip() for x in show.split("|")]
    out, k = [], 0
    for li, line in enumerate(lines):
        plain = re.sub(r"[*_]", "", line)
        if li == 0:
            fs = 168 if len(plain) <= 6 else 140 if len(plain) <= 9 else 112 if len(plain) <= 13 else 92
            col = c["accent"]
        else:
            fs = 66 if len(plain) <= 18 else 56
            col = c.get("ink2", "#2B1A12")
        spans = []
        for tok in line.split():
            hi = tok.strip(",.!?").startswith(("*", "_")) or tok.strip(",.!?").endswith(("*", "_"))
            spans.append(f'<span id="{pid}-w{k}" class="hw" style="color:{c["accent"] if (hi and li) else col};">{esc(tok.replace("*", "").replace("_", ""))}</span>')
            k += 1
        out.append(f'<div class="edl" style="font-size:{fs}px;">{" ".join(spans)}</div>')
    return "".join(out), k, 60


def headline(show, c, pid):
    if c.get("theme") == "editorial":
        return headline_ed(show, c, pid)
    toks = show.split()
    plain = re.sub(r"[*_]", "", show)
    fs = 82 if len(plain) <= 20 else 72 if len(plain) <= 30 else 64 if len(plain) <= 42 else 56
    out = []
    for i, tok in enumerate(toks):
        m = re.match(r"^(.*?)([,.!?:;…]*)$", tok)
        core, punct = m.group(1), m.group(2)
        word = esc(core.strip("*_") + punct)
        tok = core
        if (tok.startswith("*") or tok.endswith("*")) and c.get("theme") == "pastel":
            out.append(f'<span id="{pid}-w{i}" class="hw kw" style="color:{c["accent"]};">{word}</span>')
        elif (tok.startswith("*") or tok.endswith("*")) and c.get("hstyle") == "outline":
            out.append(f'<span id="{pid}-w{i}" class="hw obox" style="color:{c["accent"]};border-color:{c["accent"]};transform:rotate({(-2 if i % 2 else 2)}deg);">{word}</span>')
        elif tok.startswith("*") or tok.endswith("*"):
            out.append(f'<span id="{pid}-w{i}" class="hw box"><span id="{pid}-bx{i}" class="bx" style="background:{c["accent"]};"></span><span class="bt">{word}</span></span>')
        elif tok.startswith("_") or tok.endswith("_"):
            out.append(f'<span id="{pid}-w{i}" class="hw ser" style="color:{c["accent"]};">{word}</span>')
        else:
            out.append(f'<span id="{pid}-w{i}" class="hw">{word}</span>')
    return " ".join(out), len(toks), fs


# --------------------------------------------------------------------------- hero objects
def phone_screen(v, c, pid, dur):
    """Returns (screen_html, js) for the phone's screen content."""
    kind = v.get("screen", "chat")
    js = []
    if kind == "chat":
        title = v.get("title", "WhatsApp")
        msgs = v.get("messages", [])
        rows = []
        for k, m in enumerate(msgs):
            me = m.get("me", False)
            rows.append(f'<div id="{pid}-m{k}" class="bub {"me" if me else ""}">{esc(m.get("text", ""))}<span class="bt2">{esc(m.get("time", "10:0" + str(k)))}</span></div>')
            t = round(0.25 + k * min(0.75, (dur - 0.5) / max(1, len(msgs))), 2)
            js.append(f'tl.fromTo("#{pid}-m{k}", {{ opacity: 0, y: 40, scale: 0.85 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {t});')
        html = (f'<div class="chathead"><div class="cav" style="background:{c["accent"]};">{esc(title[:1])}</div><div><b>{esc(title)}</b><small>online</small></div></div>'
                f'<div class="chatbody">{"".join(rows)}</div>')
    elif kind == "form":
        fields = v.get("fields", [])
        rows = "".join(f'<div class="fl"><small>{esc(f[0])}</small><div class="fi"><span id="{pid}-f{k}"></span></div></div>' for k, f in enumerate(fields))
        html = (f'<div class="apphead" style="background:{c["accent"]};">{esc(v.get("title", "Form"))}</div><div class="formbody">{rows}'
                f'<div id="{pid}-sub" class="btn" style="background:{c["accent"]};">{esc(v.get("button", "Submit"))}</div></div>')
        per = max(0.35, (dur - 1.0) / max(1, len(fields)))
        for k, f in enumerate(fields):
            js.append(f'const {pid}_f{k} = {{ p: 0 }}; tl.to({pid}_f{k}, {{ p: 1, duration: {per * 0.8:.2f}, ease: "none", onUpdate: () => {{ document.getElementById("{pid}-f{k}").textContent = {json.dumps(f[1], ensure_ascii=False)}.slice(0, Math.round({pid}_f{k}.p * {len(f[1])})); }} }}, {0.3 + k * per:.2f});')
        js.append(f'tl.fromTo("#{pid}-sub", {{ scale: 1 }}, {{ scale: 0.92, duration: 0.08, yoyo: true, repeat: 1 }}, {max(0.4, dur - 0.5):.2f});')
    elif kind == "notify":
        html = (f'<div class="lock" style="background:linear-gradient(160deg,{c["accent"]},#1b1b3a);"><div class="ltime">{esc(v.get("time", "10:00"))}</div>'
                f'<div class="ldate">{esc(v.get("date", "Tuesday, 9 December"))}</div>'
                f'<div id="{pid}-nt" class="ncard"><div class="nic" style="background:{c["accent"]};">{icon(v.get("icon", "bell"), "#fff", 5)}</div>'
                f'<div><b>{esc(v.get("app", "App"))}</b><span>{esc(v.get("text", ""))}</span></div></div></div>')
        js.append(f'tl.fromTo("#{pid}-nt", {{ y: -160, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.35, ease: "back.out(1.6)" }}, 0.45);')
    elif kind == "pay":
        html = (f'<div class="payw"><div id="{pid}-pc" class="pcirc">{icon("check", "#fff", 7)}</div>'
                f'<div class="pamt">{esc(v.get("amount", "₹2,500"))}</div><div class="plab">{esc(v.get("label", "Payment successful"))}</div></div>')
        js.append(f'tl.fromTo("#{pid}-pc", {{ scale: 0, rotation: -90 }}, {{ scale: 1, rotation: 0, duration: 0.4, ease: "back.out(2.2)" }}, 0.2);')
    else:  # list
        items = v.get("items", [])
        rows = "".join(f'<div id="{pid}-l{k}" class="lrow"><span class="lic" style="background:{c["accent"]}22;color:{c["accent"]};">{k + 1}</span>{esc(t)}'
                       f'<span id="{pid}-lk{k}" class="lck">{icon("check", "#1DB954", 8)}</span></div>' for k, t in enumerate(items))
        html = f'<div class="apphead" style="background:{c["accent"]};">{esc(v.get("title", ""))}</div><div class="formbody">{rows}</div>'
        per = max(0.3, (dur - 0.6) / max(1, len(items)))
        for k in range(len(items)):
            js.append(f'tl.fromTo("#{pid}-l{k}", {{ opacity: 0, x: 60 }}, {{ opacity: 1, x: 0, duration: 0.22, ease: "power3.out" }}, {0.2 + k * per:.2f});')
            js.append(f'tl.fromTo("#{pid}-lk{k}", {{ scale: 0 }}, {{ scale: 1, duration: 0.2, ease: "back.out(3)" }}, {0.35 + k * per:.2f});')
    return html, js


def hero(v, c, pid, dur):
    """Returns (html, js, kind). The object sits in the hero box (centre of the frame)."""
    t = v.get("type")
    js = []
    if t == "phone":
        scr, js = phone_screen(v, c, pid, dur)
        html = f'<div class="phone"><div class="island"></div><div class="scr">{scr}</div></div>'
    elif t == "browser":
        tiles = v.get("tiles", ["Home", "About", "Contact", "Pay"])
        tl_html = "".join(f'<div id="{pid}-tile{k}" class="tile"><div class="tic" style="color:{c["accent"]};">{icon(["rupee", "calendar", "users", "bell", "file", "globe"][k % 6], c["accent"], 5)}</div>{esc(x)}</div>' for k, x in enumerate(tiles))
        html = (f'<div class="browser"><div class="bbar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i><span>{esc(v.get("url", "yourwebsite.com"))}</span></div>'
                f'<div class="bnav"><b style="color:{c["accent"]};">{esc(v.get("brand", "Brand"))}</b><span>Home</span><span>About</span><span>Contact</span></div>'
                f'<div id="{pid}-hero" class="bhero" style="background:{c["accent"]};"><div class="bht">{esc(v.get("title", "Welcome"))}</div><div class="bbtn">{esc(v.get("cta", "Get started"))}</div></div>'
                f'<div class="tiles">{tl_html}</div></div>')
        js.append(f'tl.fromTo("#{pid}-hero", {{ scaleY: 0, transformOrigin: "50% 0%" }}, {{ scaleY: 1, duration: 0.35, ease: "power3.out" }}, 0.25);')
        for k in range(len(tiles)):
            js.append(f'tl.fromTo("#{pid}-tile{k}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.2, ease: "back.out(2)" }}, {0.45 + k * 0.08:.2f});')
    elif t == "repo":
        files = v.get("files", [".claude-plugin/", "README.md", "skills/", "examples/"])
        tags = v.get("tags", [])
        fl = "".join(f'<div class="rf">{icon("folder" if f.endswith("/") else "file", "#C9A227" if f.endswith("/") else "#888", 5)}<span>{esc(f)}</span></div>' for f in files)
        tg = "".join(f'<span id="{pid}-tg{k}" class="tag" style="border-color:{c["accent"]};color:{c["accent"]};">{esc(x)}</span>' for k, x in enumerate(tags))
        html = (f'<div class="repo"><div class="rh"><span class="rnum" style="background:{c["accent"]};">{esc(v.get("num", "01"))}</span><span class="rurl">github.com/{esc(v.get("name", "owner/repo"))}</span>'
                f'<span class="rstar">★ {esc(v.get("stars", "2.4k"))}</span></div><div class="rbody"><div class="rname">{esc(v.get("name", "owner/repo"))}</div>{fl}'
                f'<div class="rnote" style="color:{c["accent"]};">{esc(v.get("note", ""))}</div></div></div><div class="tags">{tg}</div>')
        for k in range(len(tags)):
            js.append(f'tl.fromTo("#{pid}-tg{k}", {{ opacity: 0, y: 20, scale: 0.7 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.22, ease: "back.out(2.5)" }}, {0.5 + k * 0.25:.2f});')
    elif t == "calendar":
        html = (f'<div class="cal"><div class="calh" style="background:{c["accent"]};">{esc(v.get("month", "DECEMBER"))}</div>'
                f'<div id="{pid}-day" class="cald">{esc(v.get("day", "10"))}</div><div class="calt" style="color:{c["accent"]};">{esc(v.get("label", ""))}</div></div>')
        js.append(f'tl.fromTo("#{pid}-day", {{ rotationX: -90, transformPerspective: 600, opacity: 0 }}, {{ rotationX: 0, opacity: 1, duration: 0.4, ease: "back.out(1.6)" }}, 0.3);')
    elif t == "clock":
        hh, mm = (v.get("time", "10:00").split(":") + ["00"])[:2]
        ha, ma = (int(hh) % 12) * 30 + int(mm) * 0.5, int(mm) * 6
        html = (f'<div class="clock"><svg viewBox="0 0 200 200" width="300" height="300"><circle cx="100" cy="100" r="92" fill="#fff" stroke="#151312" stroke-width="6"/>'
                + "".join(f'<line x1="{100 + 78 * math.sin(math.radians(a)):.1f}" y1="{100 - 78 * math.cos(math.radians(a)):.1f}" x2="{100 + 86 * math.sin(math.radians(a)):.1f}" y2="{100 - 86 * math.cos(math.radians(a)):.1f}" stroke="#151312" stroke-width="4"/>' for a in range(0, 360, 30))
                + f'<line id="{pid}-hh" x1="100" y1="100" x2="100" y2="52" stroke="#151312" stroke-width="8" stroke-linecap="round"/>'
                  f'<line id="{pid}-mh" x1="100" y1="100" x2="100" y2="30" stroke="{c["accent"]}" stroke-width="5" stroke-linecap="round"/><circle cx="100" cy="100" r="7" fill="#151312"/></svg>'
                  f'<div class="ctime">{esc(v.get("time", "10:00"))} {esc(v.get("ampm", "AM"))}</div></div>')
        js.append(f'tl.fromTo("#{pid}-hh", {{ rotation: {ha - 120} }}, {{ rotation: {ha}, duration: 0.8, ease: "power3.out", svgOrigin: "100 100" }}, 0.15);')
        js.append(f'tl.fromTo("#{pid}-mh", {{ rotation: {ma - 720} }}, {{ rotation: {ma}, duration: 0.8, ease: "power3.out", svgOrigin: "100 100" }}, 0.15);')
    elif t == "orbit":
        nodes = v.get("nodes", [])
        n = max(1, len(nodes))
        parts, lines = [], []
        for k, nd in enumerate(nodes):
            a = -90 + k * 360 / n
            x, y = 384 + 270 * math.cos(math.radians(a)), 290 + 230 * math.sin(math.radians(a))
            lines.append(f'<line id="{pid}-ol{k}" x1="384" y1="290" x2="{x:.0f}" y2="{y:.0f}" stroke="{c["accent"]}" stroke-width="3" stroke-dasharray="8 8" opacity=".55"/>')
            label, ic = (nd if isinstance(nd, list) else [nd, "star"])[:2]
            parts.append(f'<div id="{pid}-on{k}" class="onode" style="left:{x - 60:.0f}px;top:{y - 60:.0f}px;"><div class="oic">{icon(ic, c["accent"], 5)}</div><small>{esc(label)}</small></div>')
            js.append(f'tl.fromTo("#{pid}-on{k}", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.25, ease: "back.out(2.4)" }}, {0.35 + k * 0.12:.2f});')
        html = (f'<div class="orbit"><svg class="olines" viewBox="0 0 768 580" width="768" height="580">{"".join(lines)}</svg>'
                f'<div id="{pid}-oc" class="ocenter" style="background:{c["accent"]};">{icon(v.get("icon", "globe"), "#fff", 5)}<small>{esc(v.get("center", ""))}</small></div>{"".join(parts)}</div>')
        js.insert(0, f'tl.fromTo("#{pid}-oc", {{ scale: 0 }}, {{ scale: 1, duration: 0.3, ease: "back.out(2)" }}, 0.1);')
    elif t == "comment":
        kw = v.get("keyword", "LINK")
        html = (f'<div class="cmt"><div class="cmtbox"><span class="cav2" style="background:{c["accent"]};">@</span><span id="{pid}-kw" class="cmtt"></span><span class="cpost" style="color:{c["accent"]};">Post</span></div>'
                f'<div id="{pid}-fol" class="fol">' + (f'<img class="cav2" src="{esc(c["avatar"])}" style="object-fit:cover;"/>' if c.get("avatar") else f'<span class="cav2" style="background:{c["accent"]};">{esc(c.get("initials", "AI"))}</span>') + f'<b>@{esc(c.get("handle", ""))}</b><span class="fbtn">Follow</span></div></div>')
        js.append(f'const {pid}_k = {{ p: 0 }}; tl.to({pid}_k, {{ p: 1, duration: 0.6, ease: "none", onUpdate: () => {{ document.getElementById("{pid}-kw").textContent = {json.dumps(kw)}.slice(0, Math.round({pid}_k.p * {len(kw)})); }} }}, 0.3);')
        js.append(f'tl.fromTo("#{pid}-fol", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(2)" }}, 1.0);')
    elif t == "stat":
        html = (f'<div class="stat"><div class="snum" style="color:{c["accent"]};">{esc(v.get("prefix", ""))}<span id="{pid}-n">0</span>{esc(v.get("suffix", ""))}</div>'
                f'<div class="slab">{esc(v.get("label", ""))}</div></div>')
        js.append(f'const {pid}_n = {{ v: 0 }}; tl.to({pid}_n, {{ v: {float(v.get("value", 0))}, duration: 0.9, ease: "power2.out", onUpdate: () => {{ document.getElementById("{pid}-n").textContent = Math.round({pid}_n.v).toLocaleString("en-IN"); }} }}, 0.15);')
    elif t == "cross":
        html = (f'<div class="xcard"><div class="xt">{esc(v.get("text", ""))}</div><div id="{pid}-x" class="xmark">{icon("cross", "#fff", 9)}</div>'
                f'<div id="{pid}-xs" class="xslash"></div></div>')
        js.append(f'tl.fromTo("#{pid}-xs", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.2, ease: "power3.out" }}, 0.35);')
        js.append(f'tl.fromTo("#{pid}-x", {{ scale: 2.4, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.22, ease: "power4.out" }}, 0.45);')
    elif t == "prompt":
        items = v.get("items", [])
        rows = "".join(f'<div id="{pid}-pi{k}" class="pit"><span id="{pid}-pk{k}" class="pck">{icon("check", "#1DB954", 8)}</span>{esc(x)}</div>' for k, x in enumerate(items))
        html = (f'<div class="pcard"><div class="pbar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i><b>{esc(v.get("app", "Claude"))}</b></div>'
                f'<div class="pin" style="border-color:{c["accent"]};"><span id="{pid}-pt"></span><span class="caret" style="background:{c["accent"]};"></span>'
                f'<span class="psend" style="background:{c["accent"]};">{icon("send", "#fff", 5)}</span></div>{rows}</div>')
        p = v.get("prompt", "")
        te = min(1.4, max(0.5, dur * 0.35))
        js.append(f'const {pid}_t = {{ p: 0 }}; tl.to({pid}_t, {{ p: 1, duration: {te:.2f}, ease: "none", onUpdate: () => {{ document.getElementById("{pid}-pt").textContent = {json.dumps(p, ensure_ascii=False)}.slice(0, Math.round({pid}_t.p * {len(p)})); }} }}, 0.2);')
        per = max(0.25, (dur - te - 0.5) / max(1, len(items)))
        for k in range(len(items)):
            js.append(f'tl.fromTo("#{pid}-pi{k}", {{ opacity: 0, x: 50 }}, {{ opacity: 1, x: 0, duration: 0.22, ease: "power3.out" }}, {0.3 + te + k * per:.2f});')
            js.append(f'tl.fromTo("#{pid}-pk{k}", {{ scale: 0 }}, {{ scale: 1, duration: 0.2, ease: "back.out(3)" }}, {0.45 + te + k * per:.2f});')
    elif t == "checklist":
        items = v.get("items", [])
        rows = "".join(f'<div id="{pid}-ci{k}" class="pit big"><span id="{pid}-ck{k}" class="pck">{icon("check", "#1DB954", 8)}</span>{esc(x)}</div>' for k, x in enumerate(items))
        html = f'<div class="pcard">{rows}</div>'
        per = max(0.25, (dur - 0.5) / max(1, len(items)))
        for k in range(len(items)):
            js.append(f'tl.fromTo("#{pid}-ci{k}", {{ opacity: 0, x: 50 }}, {{ opacity: 1, x: 0, duration: 0.22, ease: "power3.out" }}, {0.2 + k * per:.2f});')
            js.append(f'tl.fromTo("#{pid}-ck{k}", {{ scale: 0 }}, {{ scale: 1, duration: 0.2, ease: "back.out(3)" }}, {0.35 + k * per:.2f});')
    elif t == "shot":
        # a REAL screenshot on a 3D-tilted screen; the camera dives to `focus` (x%, y%) and can type text there
        fx, fy = (v.get("focus") or [50, 50])[:2]
        zoom = float(v.get("zoom", 1.8))
        typed = v.get("type_text", "")
        tx, ty = (v.get("type_at") or [fx, fy])[:2]
        overlay = (f'<div class="styp" style="left:{tx}%;top:{ty}%;"><span id="{pid}-st"></span><span class="caret" style="background:{c["accent"]};"></span></div>' if typed else "")
        html = (f'<div class="s3d"><div id="{pid}-scr" class="sframe"><div class="sbar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i>'
                f'<span>{esc(v.get("url", ""))}</span></div><div class="sview"><div id="{pid}-cam" class="scam" style="transform-origin:{fx}% {fy}%;">'
                f'<img src="{esc(v["src"])}"/>{overlay}</div><div id="{pid}-gl" class="gloss"></div></div></div></div>')
        js.append(f'tl.fromTo("#{pid}-scr", {{ rotationY: -28, rotationX: 14, transformPerspective: 1300 }}, {{ rotationY: -6, rotationX: 4, duration: {max(0.6, dur):.2f}, ease: "power2.out" }}, 0);')
        js.append(f'tl.fromTo("#{pid}-cam", {{ scale: 1.15 }}, {{ scale: {zoom}, duration: {max(0.5, min(1.4, dur * 0.5)):.2f}, ease: "power3.inOut" }}, 0.05);')
        js.append(f'tl.fromTo("#{pid}-gl", {{ x: -700 }}, {{ x: 900, duration: 0.9, ease: "power2.inOut" }}, 0.35);')
        if typed:
            js.append(f'const {pid}_s = {{ p: 0 }}; tl.to({pid}_s, {{ p: 1, duration: {min(1.4, max(0.5, dur * 0.45)):.2f}, ease: "none", onUpdate: () => {{ document.getElementById("{pid}-st").textContent = {json.dumps(typed, ensure_ascii=False)}.slice(0, Math.round({pid}_s.p * {len(typed)})); }} }}, {min(0.9, dur * 0.3):.2f});')
    elif t == "photo":
        html = ""  # rendered as a full-bleed layer by beat_scene
    elif t == "logos":
        items = v.get("items", [])
        n = max(1, len(items))
        cards = "".join(f'<div class="lg3" style="transform:rotateY({k * 360 / n:.1f}deg) translateZ(300px);"><img src="{esc(src)}"/><small>{esc(lab)}</small></div>'
                        for k, (src, lab) in enumerate(items))
        html = f'<div class="lgw"><div id="{pid}-ring" class="lgring">{cards}</div></div>'
        js.append(f'tl.fromTo("#{pid}-ring", {{ rotationY: 0 }}, {{ rotationY: -{int(360 * max(0.4, dur / 6))}, duration: {max(0.6, dur):.2f}, ease: "power1.inOut" }}, 0);')
    elif t == "vfinder":  # icon in a camera viewfinder frame (brackets snap in)
        src = v.get("src")
        inner = f'<img src="{esc(src)}"/>' if src else f'<div style="width:150px;height:150px;">{icon(v.get("icon", "clock"), c["accent"], 5)}</div>'
        br = "".join(f'<i id="{pid}-br{q}" style="border-color:{c["accent"]};{pos}"></i>' for q, pos in enumerate(
            ["left:0;top:0;border-right:none;border-bottom:none;", "right:0;top:0;border-left:none;border-bottom:none;",
             "left:0;bottom:0;border-right:none;border-top:none;", "right:0;bottom:0;border-left:none;border-top:none;"]))
        html = f'<div class="vf"><div id="{pid}-vin" class="vin">{inner}</div>{br}</div>'
        js.append(f'tl.fromTo("#{pid}-vin", {{ scale: 0.4, rotation: -12, opacity: 0 }}, {{ scale: 1, rotation: 0, opacity: 1, duration: 0.4, ease: "back.out(2)" }}, 0.1);')
        for q, (dx, dy) in enumerate([(-40, -40), (40, -40), (-40, 40), (40, 40)]):
            js.append(f'tl.fromTo("#{pid}-br{q}", {{ x: {dx}, y: {dy}, opacity: 0 }}, {{ x: 0, y: 0, opacity: 1, duration: 0.3, ease: "power3.out" }}, 0.3);')
    elif t == "terminal":  # dark terminal, lines type in one after another
        lines = v.get("lines", [])
        lh = "".join(f'<div class="tl"><b>›</b> <span id="{pid}-tl{q}"></span></div>' for q in range(len(lines)))
        html = (f'<div class="term"><div class="tbar"><i style="background:#FF5F57"></i><i style="background:#FEBC2E"></i><i style="background:#28C840"></i>'
                f'<span style="margin-left:10px;">{esc(v.get("title", "reel-studio"))}</span></div><div style="padding:14px 0 20px;">{lh}</div></div>')
        per = max(0.4, (dur - 0.4) / max(1, len(lines)))
        for q, ln in enumerate(lines):
            js.append(f'const {pid}_l{q} = {{ p: 0 }}; tl.to({pid}_l{q}, {{ p: 1, duration: {per * 0.75:.2f}, ease: "none", onUpdate: () => {{ document.getElementById("{pid}-tl{q}").textContent = {json.dumps(ln, ensure_ascii=False)}.slice(0, Math.round({pid}_l{q}.p * {len(ln)})); }} }}, {0.2 + q * per:.2f});')
    elif t == "words":  # huge bold lines that slam in ("ABHI KHATAM NAHI")
        lines = v.get("lines", [])
        acc = set(v.get("accent", [len(lines) - 1]))
        rows = "".join(f'<div id="{pid}-bw{k}" class="bigw" style="color:{c["accent"] if k in acc else c["ink"]};">{esc(x)}</div>' for k, x in enumerate(lines))
        html = f'<div class="bigwrap">{rows}</div>'
        for k in range(len(lines)):
            js.append(f'tl.fromTo("#{pid}-bw{k}", {{ scale: 2.2, opacity: 0, filter: "blur(10px)" }}, {{ scale: 1, opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "power4.out" }}, {0.1 + k * 0.32:.2f});')
    elif t == "grid":  # Instagram-style search grid of reels with a live counter
        n = int(v.get("count", 24)); shown = min(15, n)
        hues = ["#F6C9D8", "#CDE7F7", "#D9F2D0", "#F8E3C2", "#E2D6F8", "#C9F0EA"]
        tiles = "".join(f'<div id="{pid}-gt{k}" class="gtile" style="background:{hues[k % 6]};"><div class="gplay">{icon("play", "#fff", 5)}</div>'
                        f'<span class="gv">{["1.2M", "870K", "2.4M", "640K", "1.8M", "3.1M", "920K", "1.5M"][k % 8]}</span></div>' for k in range(shown))
        html = (f'<div class="gcard"><div class="gsearch"><span class="gig" style="background:linear-gradient(45deg,#F58529,#DD2A7B,#8134AF);"></span>'
                f'<span>{esc(v.get("query", "viral reels"))}</span><b id="{pid}-gn" style="color:{c["accent"]};">0</b><small>found</small></div>'
                f'<div class="ggrid">{tiles}</div></div>')
        js.append(f'const {pid}_g = {{ v: 0 }}; tl.to({pid}_g, {{ v: {n}, duration: {min(1.6, max(0.6, dur * 0.5)):.2f}, ease: "power2.out", onUpdate: () => {{ document.getElementById("{pid}-gn").textContent = Math.round({pid}_g.v); }} }}, 0.2);')
        for k in range(shown):
            js.append(f'tl.fromTo("#{pid}-gt{k}", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.18, ease: "back.out(2)" }}, {0.25 + k * 0.06:.2f});')
        for k in v.get("pick", []):
            js.append(f'tl.to("#{pid}-gt{k}", {{ boxShadow: "0 0 0 6px {c["accent"]}", scale: 1.08, duration: 0.2 }}, {min(dur - 0.4, 1.4 + k * 0.05):.2f});')
    elif t == "dash":  # Excel-like dashboard: KPIs count up, bars grow
        kpis = v.get("kpis", [["Projects", 48, ""], ["Done", 92, "%"], ["Growth", 34, "%"]])
        bars = v.get("bars", [30, 45, 40, 60, 55, 72, 80, 95])
        kh = "".join(f'<div class="kpi"><small>{esc(lb)}</small><b id="{pid}-k{q}" style="color:{c["accent"]};">0</b><i>{esc(sfx)}</i></div>' for q, (lb, val, sfx) in enumerate(kpis))
        bh = "".join(f'<div id="{pid}-b{q}" class="dbar" style="height:{h * 2.2:.0f}px;background:{c["accent"]};"></div>' for q, h in enumerate(bars))
        html = f'<div class="dcard"><div class="dhead"><span class="xl">X</span><b>{esc(v.get("title", "Dashboard.xlsx"))}</b><em>LIVE</em></div><div class="kpis">{kh}</div><div class="dbars">{bh}</div></div>'
        for q, (lb, val, sfx) in enumerate(kpis):
            pre = '"+"' if q == 2 else '""'
            js.append(f'const {pid}_k{q} = {{ v: 0 }}; tl.to({pid}_k{q}, {{ v: {val}, duration: 1.0, ease: "power2.out", onUpdate: () => {{ document.getElementById("{pid}-k{q}").textContent = ({pre}) + Math.round({pid}_k{q}.v); }} }}, {0.25 + q * 0.12:.2f});')
        for q in range(len(bars)):
            js.append(f'tl.fromTo("#{pid}-b{q}", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.35, ease: "back.out(1.6)", transformOrigin: "50% 100%" }}, {0.5 + q * 0.08:.2f});')
    elif t == "invoice":  # billing card: rows appear, GST, total counts up
        rows_ = v.get("rows", [])
        total = v.get("total", 0)
        rh = "".join(f'<div id="{pid}-r{q}" class="irow"><span>{esc(a)}</span><b>{esc(b)}</b></div>' for q, (a, b) in enumerate(rows_))
        html = (f'<div class="icard"><div class="ihead"><b style="color:{c["accent"]};">{esc(v.get("app", "TallyPrime"))}</b><em>GST READY</em></div>{rh}'
                f'<div id="{pid}-tot" class="itot" style="background:{c["accent"]};"><span>TOTAL</span><b>₹<span id="{pid}-tv">0</span></b></div></div>')
        for q in range(len(rows_)):
            js.append(f'tl.fromTo("#{pid}-r{q}", {{ opacity: 0, x: 40 }}, {{ opacity: 1, x: 0, duration: 0.22, ease: "power3.out" }}, {0.25 + q * 0.28:.2f});')
        tt = 0.35 + len(rows_) * 0.28
        js.append(f'tl.fromTo("#{pid}-tot", {{ scaleX: 0.3, opacity: 0 }}, {{ scaleX: 1, opacity: 1, duration: 0.3, ease: "back.out(1.8)" }}, {tt:.2f});')
        js.append(f'const {pid}_t = {{ v: 0 }}; tl.to({pid}_t, {{ v: {total}, duration: 0.9, ease: "power2.out", onUpdate: () => {{ document.getElementById("{pid}-tv").textContent = Math.round({pid}_t.v).toLocaleString("en-IN"); }} }}, {tt + 0.1:.2f});')
    elif t == "poster":  # Canva-like design card
        html = (f'<div class="pcard2"><div class="pbar2"><span class="cv">C</span><b>Untitled design</b><em>Share</em></div>'
                f'<div id="{pid}-pb" class="pban" style="background:{c["accent"]};"><b>{esc(v.get("title", "FESTIVE OFFER"))}</b><i id="{pid}-pd">{esc(v.get("badge", "50% OFF"))}</i></div>'
                f'<div class="prow"><div id="{pid}-p1" class="pimg">{icon(v.get("icon", "star"), c["accent"], 4)}</div><div id="{pid}-p2" class="ptxt"><span></span><span></span><span></span></div></div></div>')
        js += [f'tl.fromTo("#{pid}-pb", {{ scaleY: 0, transformOrigin: "50% 0%" }}, {{ scaleY: 1, duration: 0.35, ease: "power3.out" }}, 0.2);',
               f'tl.fromTo("#{pid}-pd", {{ scale: 0, rotation: -30 }}, {{ scale: 1, rotation: 0, duration: 0.3, ease: "back.out(3)" }}, 0.55);',
               f'tl.fromTo("#{pid}-p1", {{ scale: 0 }}, {{ scale: 1, duration: 0.3, ease: "back.out(2)" }}, 0.7);',
               f'tl.fromTo("#{pid}-p2", {{ opacity: 0, x: 40 }}, {{ opacity: 1, x: 0, duration: 0.3, ease: "power3.out" }}, 0.85);']
    elif t == "apps":  # app tiles (letter tiles in brand-like colours, no logos)
        items = v.get("items", [["W", "Word", "#2B579A"], ["X", "Excel", "#217346"], ["P", "PowerPoint", "#D24726"]])
        cols = 3 if len(items) > 4 else len(items)
        th = "".join(f'<div id="{pid}-a{q}" class="atile"><div class="aic" style="background:{col};">{esc(ch)}</div><small>{esc(nm)}</small></div>' for q, (ch, nm, col) in enumerate(items))
        html = f'<div class="agrid" style="grid-template-columns:repeat({cols},200px);">{th}</div>'
        for q in range(len(items)):
            js.append(f'tl.fromTo("#{pid}-a{q}", {{ scale: 0, rotation: -20 }}, {{ scale: 1, rotation: 0, duration: 0.25, ease: "back.out(2.4)" }}, {0.15 + q * 0.12:.2f});')
    elif t == "approve":  # big approve button gets pressed, counter of ready reels
        n = int(v.get("count", 4))
        html = (f'<div class="apw" data-layout-allow-overlap><div id="{pid}-ab" class="apbtn" style="background:{c["accent"]};">APPROVE</div>'
                f'<div id="{pid}-ok" class="apok">APPROVE ✓</div><div class="apcnt"><span>{esc(v.get("label", "Reels ready"))}</span><b id="{pid}-an" style="color:{c["accent"]};">0</b></div></div>')
        tp = min(1.0, max(0.5, dur * 0.35))
        js += [f'tl.fromTo("#{pid}-ab", {{ scale: 1 }}, {{ scale: 0.9, duration: 0.08, yoyo: true, repeat: 1 }}, {tp:.2f});',
               f'tl.fromTo("#{pid}-ok", {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.2, ease: "back.out(2)" }}, {tp + 0.12:.2f});',
               f'const {pid}_a = {{ v: 0 }}; tl.to({pid}_a, {{ v: {n}, duration: 0.8, ease: "power2.out", onUpdate: () => {{ document.getElementById("{pid}-an").textContent = Math.round({pid}_a.v); }} }}, {tp + 0.3:.2f});']
    else:  # big icon fallback
        html = (f'<div class="bigic"><div id="{pid}-bi" class="bic" style="background:{c["accent"]};">{icon(v.get("icon", "star"), "#fff", 4.5)}</div>'
                f'<div class="slab">{esc(v.get("label", ""))}</div></div>')
        js.append(f'tl.fromTo("#{pid}-bi", {{ scale: 0.3, rotation: -25 }}, {{ scale: 1, rotation: 0, duration: 0.4, ease: "back.out(2)" }}, 0.1);')
    return html, js, t


# --------------------------------------------------------------------------- css
def css(c):
    a = c["accent"]
    return f"""
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    .abs {{ position: absolute; }}
    .chip {{ position: absolute; left: {SX}px; width: {SW}px; top: 290px; text-align: center; }}
    .chip span {{ display: inline-flex; align-items: center; gap: 10px; padding: 8px 20px; border-radius: 30px; background: #fff; border: 2px solid {a}33;
      font-family: {SANS}; font-weight: 800; font-size: 26px; letter-spacing: .08em; color: {a}; }}
    .head {{ position: absolute; left: {SX}px; top: 352px; width: {SW}px; text-align: center; font-family: {SANS}; font-weight: 900; line-height: 1.12; color: {c["ink"]}; letter-spacing: -0.02em; }}
    .hw {{ display: inline-block; position: relative; }}
    .hw.box {{ padding: 0 14px; margin: 0 2px; color: #fff; }}
    .bx {{ position: absolute; left: 0; right: 0; top: 6%; bottom: 0; border-radius: 10px; transform-origin: 0% 50%; }}
    .bt {{ position: relative; }}
    .stk {{ left: 700px; top: 600px; padding: 14px 24px; border-radius: 16px; font-family: {SANS}; font-weight: 900; font-size: 34px;
      letter-spacing: .02em; z-index: 5; box-shadow: 0 14px 30px rgba(0,0,0,.25); }}
    .stk i {{ position: absolute; left: -10px; top: -10px; width: 26px; height: 26px; border-radius: 50%; }}
    .hw.obox {{ font-family: {SERIF}; font-style: italic; font-weight: 700; border: 4px solid; border-radius: 8px; padding: 0 12px 4px; margin: 4px 4px;
      background: #fff; letter-spacing: 0; box-shadow: 4px 4px 0 rgba(0,0,0,.08); }}
    .tagl {{ position: absolute; left: {SX}px; width: {SW}px; top: 1185px; text-align: center; font-family: {SERIF}; font-style: italic; font-weight: 700; font-size: 58px; z-index: 4; }}
    .tagl span {{ display: inline-block; border: 4px solid; border-radius: 8px; padding: 0 12px 6px; margin: 4px; background: #fff; }}
    .pastel .head {{ top: 300px; font-size: 58px !important; font-weight: 900; color: #1C1630; line-height: 1.1; letter-spacing: -0.01em; }}
    .pastel .herobox {{ top: 520px; height: 820px; }}
    .pastel .hobj > div {{ zoom: 1.38; }}
    .pastel .hobj > div.phone {{ zoom: 1.0; }}
    .pastel .hobj > div.orbit {{ zoom: 1.1; }}
    .pastel .hw {{ border-radius: 8px; padding: 0 6px; }}
    .pastel .hw.kw {{ font-weight: 900; }}
    .ed .head {{ text-align: left; top: 330px; left: 110px; width: 860px; font-family: 'Archivo Black'; text-transform: uppercase; line-height: 0.92; letter-spacing: -0.01em; }}
    .ed .edl {{ margin-bottom: 8px; }}
    .ed .herobox {{ top: 780px; height: 600px; }}
    .ed .hobj > div {{ zoom: 1.32; }}
    .ed .hobj > div.orbit {{ zoom: 1.0; }}
    .ed .hobj > div.gcard {{ zoom: 0.95; }}
    .ed .hobj > div.phone {{ zoom: 1.0; }}
    .ed.red .hw {{ color: #FFF6E6 !important; }}
    .brand {{ position: absolute; left: 106px; top: 128px; display: flex; align-items: center; gap: 16px; z-index: 9; }}
    .brand .brlogo {{ width: 70px; height: 70px; border-radius: 50%; object-fit: cover; border: 3px solid #2B1A12; background: #fff; }}
    .brand b {{ display: block; font-family: 'Archivo Black'; font-size: 28px; letter-spacing: .04em; color: #2B1A12; line-height: 1.05; }}
    .brand span {{ display: block; font-family: {SANS}; font-weight: 800; font-size: 20px; color: #C8102E; letter-spacing: .03em; }}
    .brand.onred .brlogo {{ border-color: #FFF3DC; }}
    .brand.onred b {{ color: #FFF3DC; }}
    .brand.onred span {{ color: #FFD9A8; }}
    .kick {{ position: absolute; left: 112px; top: 290px; font-family: {SANS}; font-weight: 900; font-size: 24px; letter-spacing: .14em; text-transform: uppercase; color: #2B1A12; }}
    .ed.red .kick {{ color: #FFE7C2; }}
    .ed.red .snum {{ color: #FFF6E6 !important; }}
    .ed.red .slab {{ color: #FFE7C2 !important; }}
    .steppill {{ position: absolute; left: 110px; top: 246px; background: #2B1A12; color: #F6E9C8; font-family: {SANS}; font-weight: 900; font-size: 20px; letter-spacing: .12em; padding: 6px 14px; border-radius: 20px; }}
    .pills {{ position: absolute; left: 112px; top: 700px; display: flex; gap: 12px; }}
    .pill {{ font-family: {SANS}; font-weight: 900; font-size: 22px; letter-spacing: .08em; padding: 10px 18px; border-radius: 24px; text-transform: uppercase; }}
    .bigbg {{ position: absolute; left: -40px; top: 560px; font-family: 'Archivo Black'; font-size: 520px; line-height: 1; color: rgba(255,255,255,.08); letter-spacing: -10px; white-space: nowrap; }}
    .vf {{ position: relative; width: 300px; height: 300px; margin: 40px auto 0; }}
    .vf .vin {{ position: absolute; inset: 40px; border-radius: 48px; background: #FFF8EA; box-shadow: 0 24px 50px rgba(80,30,10,.25); display: flex; align-items: center; justify-content: center; }}
    .vf .vin img {{ width: 150px; height: 150px; border-radius: 34px; }}
    .vf i {{ position: absolute; width: 56px; height: 56px; border: 7px solid; }}
    .term {{ width: 760px; border-radius: 26px; background: #2A1410; box-shadow: 0 30px 60px rgba(60,20,10,.35); overflow: hidden; font-family: 'JetBrains Mono'; }}
    .term .tbar {{ display: flex; align-items: center; gap: 10px; padding: 14px 20px; background: #3A1D17; color: #E9C9A8; font-size: 20px; font-weight: 700; }}
    .term .tbar i {{ width: 13px; height: 13px; border-radius: 50%; display: inline-block; }}
    .term .tl {{ color: #F7E3C8; font-size: 28px; padding: 6px 24px; min-height: 42px; }}
    .term .tl b {{ color: #FF7A59; }}
    .capw {{ position: absolute; left: 40px; width: 1000px; top: 1430px; height: 200px; z-index: 8; }}
    .capch {{ position: absolute; left: 0; right: 0; top: 0; text-align: center; font-family: {SANS}; font-weight: 900; font-size: 70px; line-height: 1.15;
      letter-spacing: -0.01em; text-shadow: 0 4px 18px rgba(255,255,255,.35); opacity: 0; }}
    .cw {{ display: inline-block; padding: 2px 14px 6px; border-radius: 14px; }}
    .hw.ser {{ font-family: {SERIF}; font-style: italic; font-weight: 700; letter-spacing: 0; }}
    .herobox {{ position: absolute; left: {SX}px; top: 590px; width: {SW}px; height: 700px; }}
    .hobj {{ position: absolute; inset: 0; display: flex; align-items: flex-start; justify-content: center; }}
    /* phone */
    .phone {{ position: relative; width: 362px; height: 700px; border-radius: 58px; background: #111; padding: 12px; box-shadow: 0 40px 80px rgba(20,19,18,.25), 0 0 0 3px #2a2a2a inset; }}
    .island {{ position: absolute; left: 50%; top: 22px; width: 100px; height: 28px; margin-left: -50px; border-radius: 20px; background: #000; z-index: 3; }}
    .scr {{ position: relative; width: 100%; height: 100%; border-radius: 44px; overflow: hidden; background: #F4F1EC; font-family: {SANS}; }}
    .chathead {{ display: flex; align-items: center; gap: 12px; padding: 62px 18px 14px; background: #fff; border-bottom: 1px solid #eee; }}
    .chathead b {{ display: block; font-size: 22px; }} .chathead small {{ font-size: 16px; color: #1DB954; }}
    .cav {{ width: 46px; height: 46px; border-radius: 50%; color: #fff; font-weight: 900; font-size: 22px; display: flex; align-items: center; justify-content: center; }}
    .chatbody {{ padding: 14px; background: #ECE5DD; height: 100%; }}
    .bub {{ position: relative; max-width: 84%; background: #fff; border-radius: 16px 16px 16px 4px; padding: 12px 14px 22px; margin: 12px 0; font-size: 23px; font-weight: 600; line-height: 1.25; box-shadow: 0 2px 4px rgba(0,0,0,.08); }}
    .bub.me {{ margin-left: auto; background: #D9FDD3; border-radius: 16px 16px 4px 16px; }}
    .bt2 {{ position: absolute; right: 10px; bottom: 4px; font-size: 13px; color: #888; font-weight: 500; }}
    .apphead {{ padding: 64px 22px 18px; color: #fff; font-weight: 900; font-size: 26px; }}
    .formbody {{ padding: 18px; }}
    .fl small {{ display: block; font-size: 16px; color: #777; font-weight: 700; margin: 12px 0 6px; }}
    .fi {{ height: 52px; border-radius: 12px; background: #fff; border: 2px solid #E2DED6; padding: 12px 14px; font-size: 20px; font-weight: 700; }}
    .btn {{ margin-top: 22px; height: 58px; border-radius: 14px; color: #fff; font-weight: 900; font-size: 22px; display: flex; align-items: center; justify-content: center; }}
    .lock {{ height: 100%; padding-top: 90px; text-align: center; color: #fff; }}
    .ltime {{ font-size: 92px; font-weight: 800; letter-spacing: -2px; }} .ldate {{ font-size: 20px; opacity: .85; }}
    .ncard {{ display: flex; gap: 12px; text-align: left; margin: 40px 14px 0; padding: 14px; border-radius: 22px; background: rgba(255,255,255,.92); color: #151312; }}
    .ncard b {{ display: block; font-size: 18px; }} .ncard span {{ font-size: 18px; font-weight: 600; line-height: 1.25; }}
    .nic {{ width: 46px; height: 46px; border-radius: 12px; flex: none; padding: 9px; }}
    .payw {{ height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #fff; }}
    .pcirc {{ width: 150px; height: 150px; border-radius: 50%; background: #1DB954; padding: 34px; box-shadow: 0 16px 40px rgba(29,185,84,.35); }}
    .pamt {{ font-size: 56px; font-weight: 900; margin-top: 26px; }} .plab {{ font-size: 22px; color: #1DB954; font-weight: 800; }}
    .lrow {{ display: flex; align-items: center; gap: 12px; background: #fff; border-radius: 14px; padding: 14px; margin: 10px 0; font-size: 20px; font-weight: 700; }}
    .lic {{ width: 34px; height: 34px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-weight: 900; flex: none; }}
    .lck {{ width: 28px; height: 28px; margin-left: auto; }}
    /* browser */
    .browser {{ width: 720px; border-radius: 26px; background: #fff; overflow: hidden; box-shadow: 0 40px 80px rgba(20,19,18,.18); font-family: {SANS}; }}
    .bbar {{ height: 52px; background: #F1EFEA; display: flex; align-items: center; gap: 10px; padding: 0 20px; }}
    .bbar i {{ width: 15px; height: 15px; border-radius: 50%; display: inline-block; }}
    .bbar span {{ margin-left: 16px; flex: 1; background: #fff; border-radius: 10px; padding: 6px 14px; font-size: 18px; color: #777; }}
    .bnav {{ display: flex; gap: 26px; align-items: center; padding: 18px 26px; font-size: 18px; font-weight: 700; color: #555; }}
    .bnav b {{ font-size: 24px; margin-right: auto; }}
    .bhero {{ margin: 0 24px; border-radius: 20px; padding: 34px 30px; color: #fff; }}
    .bht {{ font-size: 40px; font-weight: 900; line-height: 1.1; }}
    .bbtn {{ display: inline-block; margin-top: 18px; background: #fff; color: #151312; font-weight: 800; font-size: 18px; padding: 10px 22px; border-radius: 12px; }}
    .tiles {{ display: flex; gap: 14px; padding: 22px 24px 26px; }}
    .tile {{ flex: 1; background: #F7F5F0; border-radius: 16px; padding: 14px 6px; text-align: center; font-size: 17px; font-weight: 800; color: #333; }}
    .tic {{ width: 40px; height: 40px; margin: 0 auto 6px; }}
    /* repo */
    .repo {{ width: 720px; border-radius: 24px; background: #fff; overflow: hidden; box-shadow: 0 36px 70px rgba(20,19,18,.16); border: 2px solid #ECE8E1; font-family: {SANS}; }}
    .rh {{ display: flex; align-items: center; gap: 14px; padding: 18px 22px; border-bottom: 2px solid #F0ECE5; }}
    .rnum {{ color: #fff; font-weight: 900; font-size: 20px; padding: 4px 12px; border-radius: 10px; }}
    .rurl {{ font-family: 'JetBrains Mono'; font-size: 20px; font-weight: 700; color: #333; flex: 1; }}
    .rstar {{ background: #FFF4D6; color: #9A6B00; font-weight: 800; font-size: 18px; padding: 4px 12px; border-radius: 20px; }}
    .rbody {{ padding: 18px 26px 22px; }}
    .rname {{ font-family: 'JetBrains Mono'; font-weight: 800; font-size: 28px; margin-bottom: 12px; }}
    .rf {{ display: flex; align-items: center; gap: 12px; font-family: 'JetBrains Mono'; font-size: 20px; color: #444; margin: 8px 0; }}
    .rf svg {{ width: 26px; height: 26px; }}
    .rnote {{ margin-top: 12px; font-size: 20px; font-weight: 800; }}
    .tags {{ position: absolute; left: 0; width: 768px; top: 470px; text-align: center; }}
    .tag {{ display: inline-block; margin: 6px; padding: 8px 18px; border-radius: 24px; border: 3px solid; background: #fff; font-family: {SANS}; font-weight: 800; font-size: 24px; }}
    /* calendar, clock */
    .cal {{ width: 330px; border-radius: 30px; background: #fff; overflow: hidden; box-shadow: 0 36px 70px rgba(20,19,18,.18); text-align: center; font-family: {SANS}; }}
    .calh {{ color: #fff; font-weight: 900; font-size: 30px; letter-spacing: .12em; padding: 22px 0; }}
    .cald {{ font-size: 190px; font-weight: 900; line-height: 1.1; letter-spacing: -6px; }}
    .calt {{ font-size: 26px; font-weight: 800; padding-bottom: 26px; }}
    .clock {{ text-align: center; font-family: {SANS}; }} .ctime {{ font-size: 46px; font-weight: 900; margin-top: 16px; }}
    /* orbit */
    .orbit {{ position: relative; width: 768px; height: 580px; }} .olines {{ position: absolute; left: 0; top: 0; }}
    .ocenter {{ position: absolute; left: 314px; top: 220px; width: 140px; height: 140px; border-radius: 50%; padding: 30px; box-shadow: 0 20px 40px rgba(0,0,0,.2); text-align: center; }}
    .ocenter small {{ position: absolute; left: -40px; right: -40px; top: 150px; font-family: {SANS}; font-weight: 900; font-size: 24px; color: {c["ink"]}; }}
    .onode {{ position: absolute; width: 120px; text-align: center; font-family: {SANS}; }}
    .oic {{ width: 96px; height: 96px; margin: 0 auto; border-radius: 26px; background: #fff; padding: 22px; box-shadow: 0 14px 30px rgba(0,0,0,.12); }}
    .onode small {{ display: block; margin-top: 8px; font-weight: 800; font-size: 20px; color: #333; }}
    /* comment */
    .cmt {{ width: 700px; font-family: {SANS}; }}
    .cmtbox {{ display: flex; align-items: center; gap: 14px; background: #fff; border-radius: 22px; padding: 18px 20px; box-shadow: 0 24px 50px rgba(0,0,0,.12); font-size: 30px; font-weight: 800; }}
    .cmtt {{ flex: 1; }} .cpost {{ font-weight: 900; }}
    .cav2 {{ width: 54px; height: 54px; border-radius: 50%; color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 22px; flex: none; }}
    .fol {{ display: flex; align-items: center; gap: 14px; margin-top: 26px; background: #fff; border-radius: 22px; padding: 16px 20px; box-shadow: 0 24px 50px rgba(0,0,0,.12); font-size: 26px; }}
    .fol b {{ flex: 1; }} .fbtn {{ background: #0095F6; color: #fff; font-weight: 800; padding: 10px 24px; border-radius: 12px; }}
    /* real media */
    .s3d {{ perspective: 1300px; padding-top: 30px; }}
    .sframe {{ width: 860px; margin-left: -46px; border-radius: 22px; overflow: hidden; background: #fff; box-shadow: 0 50px 90px rgba(20,19,18,.32), 0 0 0 1px rgba(0,0,0,.06); transform-style: preserve-3d; }}
    .sbar {{ height: 44px; background: #EEEBE6; display: flex; align-items: center; gap: 9px; padding: 0 18px; font-family: {SANS}; }}
    .sbar i {{ width: 13px; height: 13px; border-radius: 50%; display: inline-block; }} .sbar span {{ margin-left: 12px; font-size: 17px; color: #777; }}
    .sview {{ position: relative; width: 860px; height: 484px; overflow: hidden; }}
    .scam {{ position: absolute; inset: 0; }} .scam img {{ width: 100%; height: 100%; object-fit: cover; object-position: 50% 0%; }}
    .styp {{ position: absolute; transform: translate(0, -50%); font-family: {SANS}; font-weight: 600; font-size: 15px; color: #111; background: #fff; padding: 2px 4px; white-space: nowrap; }}
    .styp .caret {{ height: 16px; vertical-align: -3px; }}
    .gloss {{ position: absolute; top: -20%; left: 0; width: 220px; height: 140%; background: linear-gradient(90deg, transparent, rgba(255,255,255,.55), transparent); transform: rotate(18deg); }}
    .leak {{ position: absolute; left: 0; top: 380px; width: 1100px; height: 1100px; z-index: 6; mix-blend-mode: screen; pointer-events: none; }}
    .ph {{ position: absolute; inset: 0; overflow: hidden; }} .ph img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
    .phshade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,.55) 0%, rgba(0,0,0,.05) 38%, rgba(0,0,0,.05) 60%, rgba(0,0,0,.6) 100%); }}
    .bgsoft {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(246,244,239,.86) 0%, rgba(246,244,239,.55) 45%, rgba(246,244,239,.9) 100%); }}
    .onphoto .head {{ color: #fff; text-shadow: 0 4px 24px rgba(0,0,0,.45); }}
    .lgw {{ perspective: 1100px; width: 768px; height: 520px; display: flex; align-items: center; justify-content: center; }}
    .lgring {{ position: relative; width: 200px; height: 220px; transform-style: preserve-3d; }}
    .lg3 {{ position: absolute; inset: 0; background: #fff; border-radius: 30px; box-shadow: 0 24px 50px rgba(0,0,0,.18); display: flex; flex-direction: column; align-items: center; justify-content: center; backface-visibility: hidden; font-family: {SANS}; }}
    .lg3 img {{ width: 110px; height: 110px; object-fit: contain; }} .lg3 small {{ margin-top: 10px; font-weight: 800; font-size: 22px; }}
    /* My-style cards */
    .bigwrap {{ padding-top: 120px; text-align: center; }}
    .bigw {{ font-family: {SANS}; font-weight: 900; font-size: 128px; line-height: 0.98; letter-spacing: -3px; }}
    .gcard, .dcard, .icard, .pcard2 {{ width: 740px; background: #fff; border-radius: 30px; box-shadow: 0 30px 60px rgba(60,40,90,.16); padding: 24px; font-family: {SANS}; }}
    .gsearch {{ display: flex; align-items: center; gap: 14px; background: #F3F1F7; border-radius: 16px; padding: 14px 18px; font-size: 26px; font-weight: 700; color: #555; }}
    .gsearch b {{ margin-left: auto; font-size: 46px; font-weight: 900; }} .gsearch small {{ font-size: 18px; color: #888; }}
    .gig {{ width: 34px; height: 34px; border-radius: 10px; }}
    .ggrid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-top: 18px; }}
    .gtile {{ position: relative; height: 150px; border-radius: 14px; }}
    .gplay {{ position: absolute; left: 50%; top: 50%; width: 46px; height: 46px; margin: -23px; }}
    .gv {{ position: absolute; left: 8px; bottom: 6px; font-size: 15px; font-weight: 800; background: rgba(0,0,0,.55); color: #fff; border-radius: 6px; padding: 1px 6px; }}
    .dhead, .ihead, .pbar2 {{ display: flex; align-items: center; gap: 12px; font-size: 24px; margin-bottom: 18px; }}
    .dhead em, .ihead em, .pbar2 em {{ margin-left: auto; font-style: normal; font-size: 16px; font-weight: 800; color: #1DB954; background: #E5F8EC; padding: 4px 10px; border-radius: 10px; }}
    .xl {{ width: 40px; height: 40px; border-radius: 10px; background: #217346; color: #fff; font-weight: 900; display: flex; align-items: center; justify-content: center; }}
    .kpis {{ display: flex; gap: 14px; }} .kpi {{ flex: 1; background: #F7F5FA; border-radius: 16px; padding: 14px 16px; }}
    .kpi small {{ display: block; font-size: 17px; color: #888; font-weight: 700; }} .kpi b {{ font-size: 54px; font-weight: 900; }} .kpi i {{ font-style: normal; font-size: 30px; font-weight: 900; }}
    .dbars {{ display: flex; align-items: flex-end; gap: 16px; height: 230px; margin-top: 20px; padding: 0 10px; border-bottom: 3px solid #EEE; }}
    .dbar {{ flex: 1; border-radius: 10px 10px 0 0; }}
    .irow {{ display: flex; justify-content: space-between; font-size: 28px; font-weight: 700; padding: 14px 6px; border-bottom: 2px dashed #EEE; }}
    .itot {{ display: flex; justify-content: space-between; align-items: center; color: #fff; border-radius: 18px; padding: 18px 22px; margin-top: 18px; font-size: 26px; font-weight: 800; transform-origin: 0% 50%; }}
    .itot b {{ font-size: 50px; font-weight: 900; }}
    .cv {{ width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg,#00C4CC,#7D2AE8); color: #fff; font-weight: 900; display: flex; align-items: center; justify-content: center; }}
    .pban {{ position: relative; border-radius: 22px; padding: 30px 28px 84px; color: #fff; }} .pban b {{ font-size: 64px; font-weight: 900; line-height: 1; }}
    .pban i {{ position: absolute; right: 22px; bottom: 22px; font-style: normal; background: #FFD84D; color: #151312; font-weight: 900; font-size: 26px; padding: 6px 14px; border-radius: 12px; }}
    .prow {{ display: flex; gap: 18px; margin-top: 18px; }} .pimg {{ width: 200px; height: 200px; border-radius: 20px; background: #F7F2F5; padding: 40px; }}
    .ptxt {{ flex: 1; display: flex; flex-direction: column; gap: 16px; padding-top: 20px; }} .ptxt span {{ height: 22px; border-radius: 11px; background: #EEE; }}
    .ptxt span:first-child {{ width: 80%; height: 30px; background: #DDD; }}
    .agrid {{ display: grid; gap: 26px; justify-content: center; padding-top: 40px; }}
    .atile {{ width: 200px; height: 200px; background: #fff; border-radius: 34px; box-shadow: 0 20px 44px rgba(60,40,90,.14); display: flex; flex-direction: column; align-items: center; justify-content: center; font-family: {SANS}; }}
    .aic {{ width: 104px; height: 104px; border-radius: 26px; color: #fff; font-weight: 900; font-size: 58px; display: flex; align-items: center; justify-content: center; }}
    .atile small {{ margin-top: 12px; font-weight: 800; font-size: 22px; color: #333; }}
    .apw {{ text-align: center; padding-top: 70px; font-family: {SANS}; position: relative; }}
    .apbtn, .apok {{ display: inline-block; color: #fff; font-weight: 900; font-size: 60px; padding: 28px 70px; border-radius: 26px; box-shadow: 0 20px 40px rgba(0,0,0,.18); }}
    .apok {{ position: absolute; left: 50%; top: 70px; transform: translateX(-50%); background: #1DB954; white-space: nowrap; }}
    .apcnt {{ margin: 60px auto 0; width: 600px; background: #fff; border-radius: 24px; padding: 24px 30px; display: flex; justify-content: space-between; align-items: center;
      box-shadow: 0 20px 44px rgba(60,40,90,.12); font-size: 30px; font-weight: 800; }} .apcnt b {{ font-size: 64px; font-weight: 900; }}
    /* stat / cross / prompt / checklist / big icon */
    .stat, .bigic {{ text-align: center; font-family: {SANS}; padding-top: 60px; }}
    .snum {{ font-size: 200px; font-weight: 900; letter-spacing: -6px; line-height: 1; }}
    .slab {{ font-size: 42px; font-weight: 900; color: {c["ink"]}; margin-top: 18px; }}
    .bic {{ width: 300px; height: 300px; margin: 0 auto; border-radius: 80px; padding: 70px; box-shadow: 0 30px 60px rgba(0,0,0,.18); }}
    .xcard {{ position: relative; margin-top: 70px; background: #fff; border-radius: 26px; padding: 44px 50px; box-shadow: 0 30px 60px rgba(0,0,0,.14); font-family: {SANS}; }}
    .xt {{ font-size: 48px; font-weight: 800; color: #555; }}
    .xslash {{ position: absolute; left: 30px; right: 30px; top: 50%; height: 7px; background: #E5484D; border-radius: 4px; transform-origin: 0% 50%; }}
    .xmark {{ position: absolute; right: -40px; top: -40px; width: 110px; height: 110px; border-radius: 50%; background: #E5484D; padding: 24px; box-shadow: 0 12px 30px rgba(229,72,77,.4); }}
    .pcard {{ width: 720px; background: #fff; border-radius: 26px; padding: 22px 26px; box-shadow: 0 36px 70px rgba(20,19,18,.16); font-family: {SANS}; }}
    .pbar {{ display: flex; align-items: center; gap: 10px; margin-bottom: 18px; }} .pbar i {{ width: 15px; height: 15px; border-radius: 50%; display: inline-block; }}
    .pbar b {{ margin-left: 10px; font-size: 22px; }}
    .pin {{ position: relative; border: 3px solid; border-radius: 18px; padding: 22px 84px 22px 22px; font-size: 34px; font-weight: 700; min-height: 80px; margin-bottom: 10px; }}
    .caret {{ display: inline-block; width: 4px; height: 32px; vertical-align: -5px; margin-left: 2px; }}
    .psend {{ position: absolute; right: 14px; top: 50%; margin-top: -26px; width: 52px; height: 52px; border-radius: 14px; padding: 12px; }}
    .pit {{ display: flex; align-items: center; gap: 14px; font-size: 34px; font-weight: 800; margin: 16px 4px; }}
    .pit.big {{ font-size: 46px; margin: 24px 8px; }}
    .pck {{ width: 40px; height: 40px; flex: none; }}
"""


JS = """
    const tl = gsap.timeline({ paused: true });
"""


def caption_block(b, c, pid, speech, dur, light=False):
    """Big bottom captions, 1-3 words at a time, timed by character length across the beat's REAL speech region."""
    text = (b.get("cap") or "").strip()
    if not text or not speech:
        return "", []
    s0, s1 = speech
    toks = text.split()
    wts = [len(re.sub(r"[^\w]", "", t)) + 2 for t in toks]
    tot = float(sum(wts)); cum = 0.0; times = []
    for w in wts:
        times.append(round(s0 + (s1 - s0) * cum / tot, 3)); cum += w
    chunks, cur = [], []
    for k, t in enumerate(toks):
        cur.append(k)
        if len(cur) == 3 or re.search(r"[,.!?।]$", t) or k == len(toks) - 1:
            chunks.append(cur); cur = []
    ink = "#FFFFFF" if light else c.get("cap_ink", "#1C1630")
    html, js = [], []
    for q, ch in enumerate(chunks):
        st = max(0.0, times[ch[0]] - 0.04)
        en = times[chunks[q + 1][0]] - 0.04 if q + 1 < len(chunks) else min(dur + 0.2, s1 + 0.35)
        spans = " ".join(f'<span id="{pid}-c{k}" class="cw">{esc(toks[k])}</span>' for k in ch)
        html.append(f'<div id="{pid}-ch{q}" class="capch" style="color:{ink};">{spans}</div>')
        js.append(f'tl.fromTo("#{pid}-ch{q}", {{ opacity: 0, y: 26, scale: 0.86 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.12, ease: "back.out(2.2)" }}, {st:.3f});')
        js.append(f'tl.set("#{pid}-ch{q}", {{ opacity: 0 }}, {max(st + 0.1, en):.3f});')
        for n_, k in enumerate(ch):
            js.append(f'tl.set("#{pid}-c{k}", {{ backgroundColor: "{"#2B1A12" if light else c["accent"]}", color: "#FFFFFF" }}, {times[k]:.3f});')
            nxt = times[k + 1] if k + 1 < len(toks) else s1 + 0.3
            js.append(f'tl.set("#{pid}-c{k}", {{ backgroundColor: "rgba(0,0,0,0)", color: "{ink}" }}, {max(times[k] + 0.06, nxt):.3f});')
    return f'<div class="capw">{"".join(html)}</div>', js


def beat_scene(i, b, c, dur, words, prev_type, is_hook, sec_num, chip, next_type=None, last=False, speech=None):
    pid = f"b{i}"
    js = []
    if b.get("section"):
        word = b["section"]
        body = (f'<div id="{pid}-sw" class="abs" style="left:{SX}px;width:{SW}px;top:700px;text-align:center;font-family:{SERIF};font-style:italic;font-weight:700;'
                f'font-size:150px;color:{c["accent"]};line-height:1;">{esc(word)}</div>'
                f'<div class="abs" style="left:{SX}px;width:{SW}px;top:880px;text-align:center;font-family:{SANS};font-weight:900;font-size:48px;color:{c["ink"]};">{esc(b.get("show", "").replace("*", "").replace("_", ""))}</div>')
        js.append(f'tl.fromTo("#{pid}-sw", {{ scale: 0.6, opacity: 0, filter: "blur(10px)" }}, {{ scale: 1, opacity: 1, filter: "blur(0px)", duration: 0.22, ease: "back.out(2)" }}, 0);')
        js.append(f'tl.to("#{pid}-sw", {{ scale: 1.08, duration: {max(0.2, dur - 0.22):.2f}, ease: "none" }}, 0.22);')
        js.append(f'tl.to("#{pid}-sw", {{ scale: 2.2, opacity: 0, filter: "blur(12px)", duration: 0.22, ease: "power3.in" }}, {max(0.1, dur - 0.04):.2f});')
    else:
        hl, n, fs = headline(b.get("show", ""), c, pid)
        v = b.get("visual") or {}
        hhtml, hjs, kind = hero(v, c, pid, dur) if v else ("", [], None)
        chip_html = f'<div class="chip"><span>{esc(chip)}</span></div>' if chip and v.get("type") != "comment" and c.get("theme") != "pastel" else ""
        arrow = ""
        same = kind is not None and kind == prev_type and kind in ("phone", "repo", "browser")
        if kind and not same and not is_hook:
            sd = -1 if i % 2 else 1
            arrow = (f'<svg class="abs" style="left:0;top:0;" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><path id="{pid}-ar" d="M {540 - sd * 420} 1500 C {540 - sd * 380} 1150, {540 + sd * 260} 1250, 540 1000" '
                     f'fill="none" stroke="{c["accent"]}" stroke-width="5" stroke-dasharray="14 12" stroke-linecap="round" opacity=".75"/></svg>')
            js.append(f'tl.fromTo("#{pid}-ar", {{ opacity: 0.8, clipPath: "inset(0 0 0 0)" }}, {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, 0.25);')
            style = (i + int(c.get("seed", 0))) % 5
            entries = [
                f'{{ x: {sd * 520}, y: 260, rotation: {sd * 10}, rotationY: {sd * -60}, scale: 0.7, opacity: 0, transformPerspective: 1200 }}',   # 3D fly
                '{ scale: 0.35, opacity: 0, filter: "blur(14px)" }',                                                                            # zoom pop
                '{ y: -700, rotation: -6, opacity: 1 }',                                                                                        # drop from top
                '{ rotationY: 95, opacity: 0, transformPerspective: 1100 }',                                                                    # card flip
                f'{{ x: {sd * 900}, skewX: {sd * -12}, opacity: 1 }}',                                                                          # whip slide
            ]
            eases = ["expo.out", "back.out(1.7)", "bounce.out", "power3.out", "expo.out"]
            js.append(f'tl.fromTo("#{pid}-hobj", {entries[style]}, {{ x: 0, y: 0, rotation: 0, rotationY: 0, skewX: 0, scale: 1, opacity: 1, filter: "blur(0px)", duration: {0.62 if style == 2 else 0.5}, ease: "{eases[style]}" }}, 0);')
        elif kind and is_hook:
            js.append(f'tl.fromTo("#{pid}-hobj", {{ scale: 1.25 }}, {{ scale: 1, duration: 0.4, ease: "expo.out" }}, 0);')
        # gentle life on the object for the rest of the beat
        if kind:
            js.append(f'tl.to("#{pid}-hobj", {{ y: -14, scale: 1.03, duration: {max(0.3, dur - 0.42):.2f}, ease: "sine.inOut" }}, 0.42);')
        if not last:
            stays = kind is not None and kind == next_type and kind in ("phone", "repo", "browser")
            if not stays:
                js.append(f'tl.to("#{pid}-hobj", {{ x: {(-1 if i % 2 else 1) * -460}, y: -120, rotation: {(-1 if i % 2 else 1) * -10}, scale: 0.75, opacity: 0, filter: "blur(6px)", duration: 0.24, ease: "power3.in" }}, {max(0.1, dur - 0.04):.2f});')
            js.append(f'tl.to(".head", {{ y: -60, opacity: 0, filter: "blur(6px)", duration: 0.18, ease: "power2.in" }}, {max(0.1, dur - 0.02):.2f});')
            js.append(f'tl.to(".chip", {{ opacity: 0, duration: 0.12 }}, {max(0.1, dur):.2f});')
        stk = b.get("sticker")
        if stk:
            body_stk = (f'<div id="{pid}-stk" class="abs stk" style="background:{c["ink"]};color:#fff;">{esc(stk)}'
                        f'<i style="background:{c["accent"]};"></i></div>')
            js.append(f'tl.fromTo("#{pid}-stk", {{ scale: 0, rotation: -40 }}, {{ scale: 1, rotation: 8, duration: 0.3, ease: "back.out(3)" }}, 0.55);')
            js.append(f'tl.to("#{pid}-stk", {{ rotation: -4, duration: 0.25, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((dur - 0.9) / 0.25))} }}, 0.85);')
        else:
            body_stk = ""
        layer, scene_cls = "", ""
        if v.get("type") == "photo" and v.get("src"):
            layer = f'<div class="ph"><img id="{pid}-ph" src="{esc(v["src"])}"/><div class="phshade"></div></div>'
            scene_cls = "onphoto"
            js.append(f'tl.fromTo("#{pid}-ph", {{ scale: 1.08, x: -20 }}, {{ scale: 1.2, x: 20, duration: {dur + 0.3:.2f}, ease: "none" }}, 0);')
        elif b.get("bg_src"):
            layer = f'<div class="ph"><img id="{pid}-ph" src="{esc(b["bg_src"])}"/><div class="bgsoft"></div></div>'
            js.append(f'tl.fromTo("#{pid}-ph", {{ scale: 1.05 }}, {{ scale: 1.14, duration: {dur + 0.3:.2f}, ease: "none" }}, 0);')
        if not is_hook and kind and not same:
            layer += f'<div id="{pid}-lk" class="leak" style="background:radial-gradient(closest-side, {c["accent"]}AA, {c["accent"]}00);"></div>'
            js.append(f'tl.fromTo("#{pid}-lk", {{ x: -900, opacity: 0.9 }}, {{ x: 900, opacity: 0, duration: 0.55, ease: "power2.out" }}, 0);')
        if c.get("theme") == "editorial":
            scene_cls = (scene_cls + " ed" + (" red" if b.get("red") else "")).strip()
            if b.get("red"):
                layer = (f'<div id="{pid}-redbg" class="abs" style="inset:0;background:{c["accent"]};"></div>'
                         f'<div id="{pid}-bigbg" class="bigbg">{esc(b.get("bigword", ""))}</div>') + layer
                js.append(f'tl.fromTo("#{pid}-redbg", {{ clipPath: "circle(0% at 78% 30%)" }}, {{ clipPath: "circle(150% at 78% 30%)", duration: 0.45, ease: "power3.in" }}, 0);')
                js.append(f'tl.fromTo("#{pid}-bigbg", {{ x: 200 }}, {{ x: -160, duration: {dur + 0.3:.2f}, ease: "none" }}, 0);')
            extra = ""
            if b.get("step"):
                extra += f'<div id="{pid}-sp" class="steppill">{esc(b["step"])}</div>'
                js.append(f'tl.fromTo("#{pid}-sp", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.25, ease: "power3.out" }}, 0.02);')
            if b.get("kicker"):
                extra += f'<div id="{pid}-kk" class="kick">{esc(b["kicker"])}</div>'
                js.append(f'tl.fromTo("#{pid}-kk", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power3.out" }}, 0.04);')
            if b.get("pills"):
                ph = "".join(f'<span id="{pid}-pl{q}" class="pill" style="background:{"#2B1A12" if q % 2 == 0 else c["accent"]};color:#FFF3DC;">{esc(x)}</span>' for q, x in enumerate(b["pills"]))
                extra += f'<div class="pills">{ph}</div>'
                for q in range(len(b["pills"])):
                    js.append(f'tl.fromTo("#{pid}-pl{q}", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.22, ease: "back.out(2.5)" }}, {max(0.3, dur * 0.45) + q * 0.18:.2f});')
            av = c.get("avatar")
            red_ = bool(b.get("red"))
            logo = f'<img src="{esc(av)}" class="brlogo"/>' if av else ""
            extra = (f'<div class="brand{" onred" if red_ else ""}">{logo}<div><b>{esc(c.get("name", "Keshav Tech Ai")).upper()}</b>'
                     f'<span>@{esc(c.get("handle", ""))}</span></div></div>') + extra
            chip_html = extra
        tag_html = ""
        if b.get("tag"):
            tws = b["tag"].split()
            tag_html = '<div class="tagl">' + "".join(
                f'<span id="{pid}-tg{k}" style="color:{c["accent"]};border-color:{c["accent"]};transform:rotate({(-2 if k % 2 else 2)}deg);">{esc(w)}</span>' for k, w in enumerate(tws)) + "</div>"
            t0 = max(0.4, dur * 0.4)
            for k in range(len(tws)):
                js.append(f'tl.fromTo("#{pid}-tg{k}", {{ opacity: 0, scale: 0.3, y: 30 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.2, ease: "back.out(2.6)" }}, {t0 + k * 0.18:.2f});')
        if c.get("theme") == "pastel":
            scene_cls = (scene_cls + " pastel").strip()
        body = f'''{layer}<div class="{scene_cls}" style="position:absolute;inset:0;">{arrow}{chip_html}{body_stk}{tag_html}
    <div class="head" style="font-size:{fs}px;">{hl}</div>
    <div class="herobox"><div id="{pid}-hobj" class="hobj">{hhtml}</div></div></div>'''
        cap_html, cap_js = caption_block(b, c, pid, speech, dur, light=bool(b.get("red") or (b.get("visual") or {}).get("type") == "photo"))
        if cap_html:
            body = body + cap_html
            js += cap_js
            for k in range(n):
                if not is_hook:
                    js.append(f'tl.fromTo("#{pid}-w{k}", {{ opacity: 0, y: 30, scale: 0.7 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.18, ease: "back.out(2.4)" }}, {min(0.04 * k, 0.4):.2f});')
                if f'id="{pid}-bx{k}"' in hl:
                    js.append(f'tl.fromTo("#{pid}-bx{k}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.18, ease: "power3.out" }}, {min(0.04 * k, 0.4) + 0.05:.2f});')
            n_loop = 0
        else:
            n_loop = n
        ns = max(1, len(words))
        for k in range(n_loop):
            j = min(ns - 1, int(k * ns / max(1, n)))
            t = 0.0 if is_hook else round(max(0.0, min(words[j]["start"] if words else k * 0.22, dur - 0.25)), 3)
            if not is_hook:
                js.append(f'tl.fromTo("#{pid}-w{k}", {{ opacity: 0, y: 40, scale: 0.6 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.15, ease: "back.out(2.6)" }}, {t});')
            boxed = f'id="{pid}-bx{k}"' in hl
            if c.get("theme") == "pastel":
                t_real = round(max(0.0, min(words[j]["start"] if words else k * 0.22, dur - 0.25)), 3)
                js.append(f'tl.set("#{pid}-w{k}", {{ backgroundColor: "#DCD3FA", color: "#3B2F6B" }}, {t_real});')
                t = t_real
                if k + 1 < n:
                    j2 = min(ns - 1, int((k + 1) * ns / max(1, n)))
                    t2 = round(max(t + 0.08, min(words[j2]["start"] if words else (k + 1) * 0.22, dur - 0.2)), 3)
                    rc = c["accent"] if 'class="hw kw"' in hl.split(f'id="{pid}-w{k}"')[0][-40:] + hl.split(f'id="{pid}-w{k}"')[1][:60] else "#6E6A7C"
                    js.append(f'tl.set("#{pid}-w{k}", {{ backgroundColor: "rgba(0,0,0,0)", color: "{rc}" }}, {t2});')
            elif c.get("theme") == "editorial":
                pass
            elif not is_hook and not boxed and 'class="hw ser"' not in hl.split(f'id="{pid}-w{k}"')[1][:40]:
                js.append(f'tl.fromTo("#{pid}-w{k}", {{ color: "{c["accent"]}" }}, {{ color: "{"#FFFFFF" if (b.get("visual") or {}).get("type") == "photo" else c["ink"]}", duration: 0.3, ease: "power1.out" }}, {t + 0.08});')
            if boxed:
                js.append(f'tl.fromTo("#{pid}-bx{k}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.18, ease: "power3.out" }}, {t + 0.03});')
                if not is_hook:
                    js.append(f'tl.fromTo(".head", {{ x: -9 }}, {{ x: 0, duration: 0.05, ease: "none", yoyo: true, repeat: 3 }}, {t + 0.05});')
        if is_hook:
            js.append(f'tl.fromTo("#{pid} .head", {{ scale: 1.15 }}, {{ scale: 1, duration: 0.35, ease: "expo.out" }}, 0);')
        js += hjs
    return f"""<template>
  <style>{css(c)}
  </style>
  <div id="root" data-composition-id="{pid}" data-width="{W}" data-height="{H}" data-layout-allow-overflow>
    {body}
  </div>
  <script>{JS}
    {(chr(10) + "    ").join(js)}
    window.__timelines["{pid}"] = tl;
  </script>
</template>
""".replace(f'"#{pid} .head"', '".head"')


PALETTES = {
    "lavender": ("#E7DDF8", "#F3DCEB", "#E9E4F6", "#DDF2E6"),
    "peach":    ("#FFE4D6", "#FFF1E3", "#FFF6EC", "#E6F0FF"),
    "mint":     ("#D8F3E8", "#EAF8F0", "#F3F8EE", "#E0EAFF"),
    "sky":      ("#D9E8FF", "#ECF2FF", "#F6F0FF", "#FDE6F0"),
    "sand":     ("#F5EBD8", "#FBF4E6", "#F7F3EA", "#E5EEDF"),
}


def pastel_bg(c, total):
    """Pastel gradient (palette per reel) + optional presenter + optional topic bubbles + soft moving light."""
    pal = PALETTES.get(c.get("palette", "lavender"), PALETTES["lavender"])
    bubbles = c.get("bubbles") or []
    spots = [(70, 1330), (900, 1300), (40, 1560), (920, 1560), (180, 1760), (820, 1780)]
    bub = "".join(f'<div id="bb{k}" class="bub" style="left:{x}px;top:{y}px;"><div style="width:58px;height:58px;">{icon(ic, c["accent"], 6)}</div></div>'
                  for k, (ic, (x, y)) in enumerate(zip(bubbles, spots)))
    pres = (f'<img id="pres" src="{esc(c["presenter"])}" style="position:absolute;left:290px;top:1150px;width:500px;height:auto;"/>'
            if c.get("presenter") else "")
    js = "".join(f'tl.fromTo("#bb{k}", {{ y: 0, rotation: 0 }}, {{ y: {-18 if k % 2 else 18}, rotation: {(-6 if k % 2 else 6)}, duration: {1.4 + (k % 3) * 0.3:.1f}, ease: "sine.inOut", yoyo: true, repeat: {int(total / 1.4) + 1} }}, {k * 0.15:.2f});'
                 for k in range(len(bubbles[:len(spots)])))
    if pres:
        js += f'tl.fromTo("#pres", {{ y: 0, rotation: 0 }}, {{ y: -10, rotation: 1.2, duration: 1.1, ease: "sine.inOut", yoyo: true, repeat: {int(total / 1.1) + 1}, transformOrigin: "50% 100%" }}, 0);'
    js += f'tl.fromTo("#glow1", {{ x: -200, y: 0 }}, {{ x: 260, y: 300, duration: {total / 2:.2f}, ease: "sine.inOut", yoyo: true, repeat: 1 }}, 0);'
    js += f'tl.fromTo("#glow2", {{ x: 200, y: 0 }}, {{ x: -240, y: -260, duration: {total / 2:.2f}, ease: "sine.inOut", yoyo: true, repeat: 1 }}, 0);'
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    .bub {{ position: absolute; width: 96px; height: 96px; border-radius: 26px; background: #fff; box-shadow: 0 14px 30px rgba(60,40,90,.14);
      display: flex; align-items: center; justify-content: center; }}
    .glow {{ position: absolute; width: 760px; height: 760px; border-radius: 50%; filter: blur(110px); opacity: .55; }}
  </style>
  <div id="root" data-composition-id="bg" data-width="{W}" data-height="{H}" data-layout-ignore>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg,{pal[0]} 0%,{pal[1]} 38%,{pal[2]} 62%,{pal[3]} 100%);"></div>
    <div id="glow1" class="glow" style="left:-120px;top:200px;background:#FFFFFF;"></div>
    <div id="glow2" class="glow" style="left:420px;top:1000px;background:{c["accent"]}22;"></div>
    {bub}{pres}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    window.__timelines["bg"] = tl;
  </script>
</template>
"""


def editorial_bg(c, total):
    stripes = "repeating-linear-gradient(135deg, rgba(120,80,20,.045) 0 2px, transparent 2px 26px)"
    ticks = "".join(f'<div style="position:absolute;left:{110 + k * 44}px;bottom:150px;width:2px;height:{18 if k % 5 == 0 else 9}px;background:rgba(43,26,18,.35);"></div>' for k in range(20))
    return f"""<template>
  <style>#root {{ position: absolute; inset: 0; overflow: hidden; }}</style>
  <div id="root" data-composition-id="bg" data-width="{W}" data-height="{H}" data-layout-ignore>
    <div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 30% 20%, #FBF1D3 0%, {c.get("paper", "#F1E2B8")} 70%, #E6D2A0 100%);"></div>
    <div id="edstripes" style="position:absolute;inset:-200px;background:{stripes};"></div>
    {ticks}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#edstripes", {{ x: 0 }}, {{ x: 120, duration: {total}, ease: "none" }}, 0);
    window.__timelines["bg"] = tl;
  </script>
</template>
"""


def bg_scene(c, total, sections):
    """Light ground, giant outlined section numbers, turning brand shapes in two corners, handle."""
    if c.get("theme") == "editorial":
        return editorial_bg(c, total)
    if c.get("theme") == "pastel":
        return pastel_bg(c, total)
    nums = []
    js = []
    for k, (s, e, num) in enumerate(sections):
        nums.append(f'<div id="bgn{k}" class="bgn">{esc(num)}</div>')
        js.append(f'tl.fromTo("#bgn{k}", {{ opacity: 0, x: 120 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, {s:.3f});')
        js.append(f'tl.to("#bgn{k}", {{ opacity: 0, duration: 0.15 }}, {max(s, e - 0.15):.3f});')
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    .bgn {{ position: absolute; right: -10px; top: 760px; font-family: 'Inter'; font-weight: 900; font-size: 560px; line-height: 1; color: transparent;
      -webkit-text-stroke: 4px {c["accent"]}22; opacity: 0; letter-spacing: -20px; }}
    .shape {{ position: absolute; opacity: .9; }}
  </style>
  <div id="root" data-composition-id="bg" data-width="{W}" data-height="{H}" data-layout-ignore>
    <div id="bg-tint" style="position:absolute;inset:0;background:radial-gradient(90% 60% at 50% 45%, #FFFFFF 0%, {c["bg"]} 70%);"></div>
    {"".join(nums)}
    <div id="sh1" class="shape" style="left:-110px;top:-70px;width:290px;height:290px;">{asterisk(c["accent"])}</div>
    <div id="sh2" class="shape" style="left:880px;top:1520px;width:340px;height:340px;">{asterisk(c["accent"])}</div>
    <div style="position:absolute;left:{SX}px;top:262px;width:{SW}px;height:7px;border-radius:4px;background:rgba(21,19,18,.08);"></div>
    <div id="bg-pf" style="position:absolute;left:{SX}px;top:262px;width:{SW}px;height:7px;border-radius:4px;background:{c["accent"]};transform-origin:0% 50%;"></div>
    <div id="bg-h" style="position:absolute;left:0;width:{W}px;top:1318px;text-align:center;font-family:'Inter';font-weight:700;font-size:26px;color:#9A938A;">@{esc(c.get("handle", ""))}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#bg-pf", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {total}, ease: "none" }}, 0);
    tl.fromTo("#sh1", {{ rotation: 0 }}, {{ rotation: {int(total * 14)}, duration: {total}, ease: "none" }}, 0);
    tl.fromTo("#sh2", {{ rotation: 0 }}, {{ rotation: -{int(total * 12)}, duration: {total}, ease: "none" }}, 0);
    {(chr(10) + "    ").join(js)}
    window.__timelines["bg"] = tl;
  </script>
</template>
"""


def index_html(c, total, beats_t, voice_path, voice_dur, music, sfx):
    hosts = "\n".join(
        f'      <div id="b{i}" data-composition-id="b{i}" data-composition-src="compositions/b{i}.html" data-start="{s:.3f}" data-duration="{(e - s) + (OV if i < len(beats_t) - 1 else 0):.3f}" '
        f'data-track-index="{1 + (i % 2)}" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:{2 + i}"></div>'
        for i, (s, e) in enumerate(beats_t))
    mus = (f'      <audio id="music" class="clip" src="{music["src"]}" data-start="0" data-duration="{total:.3f}" data-track-index="5" '
           f'data-volume="{music["volume"]:.3f}" data-fade-in="0.3" data-fade-out="1.5"></audio>') if music else ""
    fx = "\n".join(
        f'      <audio id="sfx{k}" class="clip" src="{f}" data-start="{t:.3f}" data-duration="{d}" data-track-index="{6 + (k % 2)}" data-volume="{v}"></audio>'
        for k, (f, t, d, v) in enumerate(sfx))
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{ --ground: {c["bg"]}; --ink: {c["ink"]}; --accent: {c["accent"]}; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: var(--ground); }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      #ground {{ position: absolute; inset: 0; background: var(--ground); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
      <div id="ground" data-layout-ignore></div>
      <div id="bg" data-composition-id="bg" data-composition-src="compositions/bg.html" data-start="0" data-duration="{total:.3f}" data-track-index="3" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:1"></div>
{hosts}
      <div id="grain" data-layout-ignore style="position:absolute;inset:-60px;z-index:90;pointer-events:none;opacity:.07;mix-blend-mode:multiply;background-image:url(&quot;data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='2' seed='3'/></filter><rect width='220' height='220' filter='url(%23n)'/></svg>&quot;);"></div>
      <div id="vig" data-layout-ignore style="position:absolute;inset:0;z-index:91;pointer-events:none;background:radial-gradient(120% 85% at 50% 45%, rgba(0,0,0,0) 60%, rgba(0,0,0,.22) 100%);"></div>
      <audio id="voice" class="clip" src="{voice_path}" data-start="0" data-duration="{voice_dur:.3f}" data-track-index="4" data-volume="1"></audio>
{mus}
{fx}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      // grain jitter: a new offset every 2 frames, deterministic
      for (let k = 0; k < {int(total * 15)}; k++) tl.set("#grain", {{ x: ((k * 37) % 60) - 30, y: ((k * 53) % 60) - 30 }}, k / 15);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""


def visual_sounds(v, dur, i):
    """(local time, sound, volume, max duration) for one beat's hero object, matching hero()'s animation timings."""
    t = (v or {}).get("type")
    ev = []
    pops = ["pop1", "pop2", "pop3"]
    if t == "phone":
        sc = v.get("screen", "chat")
        if sc == "chat":
            msgs = v.get("messages", [])
            for k in range(len(msgs)):
                ev.append((0.25 + k * min(0.75, (dur - 0.5) / max(1, len(msgs))), pops[k % 3], 0.32, 0.3))
        elif sc == "form":
            f = v.get("fields", [])
            per = max(0.35, (dur - 1.0) / max(1, len(f)))
            for k in range(len(f)):
                ev.append((0.3 + k * per, "typing", 0.22, round(per * 0.8, 2)))
            ev.append((max(0.4, dur - 0.5), "click2", 0.35, 0.1))
        elif sc == "notify":
            ev.append((0.45, "notify", 0.4, 0.8))
        elif sc == "pay":
            ev.append((0.2, "success", 0.4, 0.9))
        else:
            n = len(v.get("items", []))
            per = max(0.3, (dur - 0.6) / max(1, n))
            for k in range(n):
                ev.append((0.35 + k * per, "tick", 0.3, 0.1))
    elif t == "browser":
        ev.append((0.25, "pop3", 0.3, 0.3))
        for k in range(len(v.get("tiles", [1, 2, 3, 4]))):
            ev.append((0.45 + k * 0.08, "click1", 0.22, 0.1))
    elif t == "repo":
        for k in range(len(v.get("tags", []))):
            ev.append((0.5 + k * 0.25, pops[k % 3], 0.25, 0.3))
    elif t == "calendar":
        ev.append((0.3, "thud", 0.4, 0.3))
    elif t == "clock":
        ev += [(0.2, "tick", 0.3, 0.1), (0.45, "tick", 0.3, 0.1), (0.7, "tick", 0.3, 0.1)]
    elif t == "orbit":
        ev.append((0.1, "pophi", 0.3, 0.2))
        for k in range(len(v.get("nodes", []))):
            ev.append((0.35 + k * 0.12, pops[k % 3], 0.28, 0.3))
    elif t == "comment":
        ev += [(0.3, "typing", 0.25, 0.6), (1.0, "pophi", 0.32, 0.2)]
    elif t == "stat":
        ev.append((1.05, "ding", 0.35, 1.0))
    elif t == "cross":
        ev.append((0.45, "buzz", 0.32, 0.4))
    elif t == "prompt":
        te = min(1.4, max(0.5, dur * 0.35))
        n = len(v.get("items", []))
        per = max(0.25, (dur - te - 0.5) / max(1, n))
        ev.append((0.2, "typing", 0.24, round(te, 2)))
        for k in range(n):
            ev.append((0.45 + te + k * per, "tick", 0.3, 0.1))
    elif t == "checklist":
        n = len(v.get("items", []))
        per = max(0.25, (dur - 0.5) / max(1, n))
        for k in range(n):
            ev.append((0.35 + k * per, "tick", 0.32, 0.1))
    elif t == "shot":
        ev.append((0.05, "whoosh2", 0.3, 0.6))
        if v.get("type_text"):
            ev.append((min(0.9, dur * 0.3), "typing", 0.24, round(min(1.4, max(0.5, dur * 0.45)), 2)))
    elif t == "photo":
        ev.append((0.0, "shutter", 0.28, 0.2))
    elif t == "vfinder":
        ev += [(0.1, "pop3", 0.3, 0.3), (0.3, "click2", 0.3, 0.1)]
    elif t == "terminal":
        n_ = len(v.get("lines", [])); per = max(0.4, (dur - 0.4) / max(1, n_))
        ev += [(0.2 + q * per, "typing", 0.22, round(per * 0.75, 2)) for q in range(n_)]
    elif t == "words":
        for k in range(len(v.get("lines", []))):
            ev.append((0.1 + k * 0.32, "hit" if k == len(v.get("lines", [])) - 1 else "thud", 0.32, 0.6))
    elif t == "grid":
        for k in range(0, min(15, int(v.get("count", 24))), 3):
            ev.append((0.25 + k * 0.06, pops[k % 3], 0.22, 0.2))
        ev.append((min(1.8, dur * 0.5) + 0.2, "ding", 0.3, 0.8))
    elif t == "dash":
        ev += [(0.25, "click2", 0.25, 0.1), (0.5, "riser", 0.12, 0.8), (1.3, "ding", 0.3, 0.8)]
    elif t == "invoice":
        n_ = len(v.get("rows", []))
        ev += [(0.25 + q * 0.28, "click1", 0.28, 0.1) for q in range(n_)] + [(0.45 + n_ * 0.28, "success", 0.35, 0.9)]
    elif t == "poster":
        ev += [(0.2, "whoosh1", 0.2, 0.4), (0.55, "pophi", 0.3, 0.2), (0.7, "pop2", 0.25, 0.2)]
    elif t == "apps":
        ev += [(0.15 + q * 0.12, pops[q % 3], 0.26, 0.2) for q in range(len(v.get("items", [])))]
    elif t == "approve":
        tp = min(1.0, max(0.5, dur * 0.35))
        ev += [(tp, "click2", 0.4, 0.1), (tp + 0.12, "success", 0.4, 0.9)]
    elif t == "logos":
        ev.append((0.2, "sparkle", 0.3, 0.8))
    elif t:
        ev.append((0.1, pops[i % 3], 0.3, 0.3))
    return ev


def build(project, reel, channel, beats, total, env, voice_path, voice_dur, music, sfx_lib):
    os.makedirs(os.path.join(project, "compositions"), exist_ok=True)
    sections = []
    events = []  # (absolute time, sound, volume, max duration)
    hook_i = next((k for k, b in enumerate(reel["beats"]) if not b.get("section")), 0)
    events += [(0.0, "hit", 0.4, 0.9), (0.0, "whoosh2", 0.25, 0.5)]
    prev_type, sec_n, chip = None, 0, ""
    n_sec = sum(1 for b in reel["beats"] if b.get("section"))
    cur_sec_start = None
    kinds = [None if b.get("section") else (b.get("visual") or {}).get("type") for b in reel["beats"]]
    for i, (b, bt) in enumerate(zip(reel["beats"], beats)):
        dur = bt["end"] - bt["start"]
        st = bt["start"]
        last = i == len(beats) - 1
        if b.get("section"):
            sec_n += 1
            chip = f"{sec_n}/{n_sec} · {re.sub(r'[*_]', '', b.get('show', '')).upper()}"[:34]
            if cur_sec_start is not None:
                sections[-1] = (sections[-1][0], st, sections[-1][2])
            sections.append((st, total, f"{sec_n:02d}"))
            cur_sec_start = st
            prev_type = None
            if st >= 0.9:
                events.append((st - 0.9, "riser", 0.18, 1.0))
            events.append((st + 0.03, "thud", 0.38, 0.3))
        html = beat_scene(i, b, channel, dur, bt["words"], prev_type, i == hook_i, sec_n, chip if not b.get("section") else "",
                          next_type=kinds[i + 1] if i + 1 < len(kinds) else None, last=last, speech=bt.get("speech"))
        open(os.path.join(project, "compositions", f"b{i}.html"), "w", encoding="utf-8").write(html)
        if not b.get("section"):
            v = b.get("visual") or {}
            kind = v.get("type")
            same = kind is not None and kind == prev_type and kind in ("phone", "repo", "browser")
            if kind and not same and i != hook_i:
                events.append((max(0, st - 0.02), "whoosh1" if i % 2 else "whoosh2", 0.26, 0.5))
            nxt = kinds[i + 1] if i + 1 < len(kinds) else None
            if kind and not last and not (kind == nxt and kind in ("phone", "repo", "browser")):
                events.append((st + max(0.1, dur - 0.04), "swish", 0.16, 0.3))
            events += [(st + t, n, vol, d) for (t, n, vol, d) in visual_sounds(v, dur, i)]
            if b.get("sticker"):
                events.append((st + 0.55, "pophi", 0.3, 0.2))
            if b.get("red"):
                events += [(max(0, st - 0.05), "whoosh2", 0.3, 0.5), (st + 0.4, "hit", 0.32, 0.8)]
            if b.get("pills"):
                events += [(st + max(0.3, dur * 0.45) + q * 0.18, "pophi", 0.22, 0.2) for q in range(len(b["pills"]))]
            if b.get("tag"):
                for k in range(len(b["tag"].split())):
                    events.append((st + max(0.4, dur * 0.4) + k * 0.18, ["pop1", "pop2", "pop3"][k % 3], 0.26, 0.2))
            toks = b.get("show", "").split()
            ws = bt["words"]
            if i != hook_i and ws:
                for k, tok in enumerate(toks):
                    core = re.sub(r"[,.!?:;…]+$", "", tok)
                    if core.startswith("*") or core.endswith("*"):
                        j = min(len(ws) - 1, int(k * len(ws) / max(1, len(toks))))
                        events.append((st + ws[j]["start"] + 0.04, "click2", 0.22, 0.1))
            prev_type = kind
    # keep it clean: drop a sound that starts < 60 ms after another one
    events.sort()
    sfx, last_t = [], -1
    for t, n, vol, d in events:
        if n not in sfx_lib or t >= total - 0.05:
            continue
        if t - last_t < 0.06 and n not in ("hit", "riser"):
            continue
        sfx.append((sfx_lib[n], round(t, 3), round(min(d, total - t), 3), vol))
        last_t = t
    open(os.path.join(project, "compositions", "bg.html"), "w", encoding="utf-8").write(bg_scene(channel, total, sections))
    open(os.path.join(project, "index.html"), "w", encoding="utf-8").write(
        index_html(channel, total, [(bt["start"], bt["end"]) for bt in beats], voice_path, voice_dur, music, sfx))
    return len(beats)
