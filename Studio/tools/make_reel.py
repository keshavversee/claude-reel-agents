"""One command: script (reel.json) -> voice -> HyperFrames project -> MP4 -> publishing queue.

  <venv python> Studio/tools/make_reel.py Channels/<channel>/reels/<id>.json [--no-render] [--snap]

venv python: ~/.hyperframes/venv-kokoro/Scripts/python.exe  (has edge-tts, numpy, soundfile)
Paths are relative to the studio root (<project folder>).
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys

import numpy as np
import soundfile as sf

STUDIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # <project folder>
sys.path.insert(0, os.path.join(STUDIO, "Studio", "tools"))
from tts import synth  # noqa: E402
import importlib.util  # noqa: E402


def load_template(name):
    path = os.path.join(STUDIO, "Studio", "templates", name, "build.py")
    spec = importlib.util.spec_from_file_location(f"tpl_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

HF = os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs")
GAP = 0.04        # silence between beats (s)
TAIL = 0.6        # hold after the last word (s)
SECTION_S = 0.55  # step/section screens are a silent flash
FPS = 30


def run(cmd, cwd=None, check=True):
    print("  $", " ".join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"command failed: {cmd}")
    return r


def hf(args, cwd, check=True):
    return run(["node", HF] + args, cwd=cwd, check=check)


def lufs(path):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"], check=False)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else -20.0


def envelope(wav, fps=FPS):
    x, sr = sf.read(wav)
    if x.ndim > 1:
        x = x.mean(axis=1)
    hop = int(sr / fps)
    n = len(x) // hop
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    ref = np.percentile(rms, 95) or 1.0
    e = np.clip(rms / ref, 0, 1)
    k = np.array([0.25, 0.5, 0.25])
    return np.convolve(e, k, mode="same").tolist()


def _pct(v):
    return int(str(v).replace("%", "").replace("+", "") or 0)


def apply_expression(x, bwords, marks, voice, proj, sr, NORM):
    """Re-voice marked spans in their own style and splice them in; insert pauses. Returns (audio, words)."""
    base = _pct(voice.get("rate", "+20%"))
    styles = {
        "w": dict(rate=f"{base - 16:+d}%", pitch="-6Hz", volume="-25%",
                  af="highpass=f=170,lowpass=f=7200,acompressor=threshold=-24dB:ratio=2,volume=0.72"),
        "x": dict(rate=f"{base + 8:+d}%", pitch="+16Hz", volume="+15%",
                  af="acompressor=threshold=-18dB:ratio=2.5:makeup=1.5,volume=1.08"),
    }
    # normalized char position of each word
    wpos, p = [], 0
    for w in bwords:
        wpos.append(p); p += len(NORM.sub("", w["text"].lower()))
    edits = []  # (orig_a, orig_b, new_audio, new_words_rel)
    for k, (kind, text, n0, n1) in enumerate(marks):
        if kind == "p":
            j = next((q for q, wp in enumerate(wpos) if wp >= n0), None)
            if j is None:
                continue
            t = max(0.0, bwords[j]["start"] - 0.02)
            edits.append((t, t, np.zeros(int(0.32 * sr)), []))
            continue
        idx = [q for q, wp in enumerate(wpos) if n0 <= wp < n1]
        if not idx:
            continue
        a = max(0.0, bwords[idx[0]]["start"] - 0.03)
        nxt = bwords[idx[-1] + 1]["start"] if idx[-1] + 1 < len(bwords) else len(x) / sr
        bnd = min(nxt, bwords[idx[-1]]["end"] + 0.08)
        st = styles[kind]
        mp3 = os.path.join(proj, "assets", "voice", f"expr{k}.mp3")
        cw = synth(text, voice["voice"], st["rate"], st["pitch"], mp3, volume=st["volume"])
        wv = mp3[:-4] + ".wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", st["af"], "-ac", "1", "-ar", str(sr), wv])
        clip, _ = sf.read(wv)
        if cw:  # trim the engine's silence around the span
            c0, c1 = max(0.0, cw[0]["start"] - 0.02), min(len(clip) / sr, cw[-1]["end"] + 0.06)
            clip = clip[int(c0 * sr):int(c1 * sr)]
            cw = [{**w, "start": round(w["start"] - c0, 3), "end": round(w["end"] - c0, 3)} for w in cw]
        # gentle 15 ms fades so the splice never clicks
        f = min(len(clip) // 4, int(0.015 * sr))
        if f > 0:
            clip[:f] *= np.linspace(0, 1, f); clip[-f:] *= np.linspace(1, 0, f)
        edits.append((a, bnd, clip, cw, idx))
    edits.sort(key=lambda e: e[0])
    out, words, cur, shift = [], [], 0.0, 0.0
    replaced = set()
    for e in edits:
        a, bnd, audio = e[0], e[1], e[2]
        if a < cur:  # overlapping marks: skip the later one
            continue
        out.append(x[int(cur * sr):int(a * sr)])
        for q, w in enumerate(bwords):
            if cur <= w["start"] < a and q not in replaced:
                words.append({**w, "start": round(w["start"] + shift, 3), "end": round(w["end"] + shift, 3)})
        new_at = a + shift
        out.append(audio)
        if len(e) > 4:  # styled span: its own words replace the originals
            for q in e[4]:
                replaced.add(q)
            words += [{**w, "start": round(w["start"] + new_at, 3), "end": round(w["end"] + new_at, 3)} for w in e[3]]
        shift += len(audio) / sr - (bnd - a)
        cur = bnd
    out.append(x[int(cur * sr):])
    for q, w in enumerate(bwords):
        if w["start"] >= cur and q not in replaced:
            words.append({**w, "start": round(w["start"] + shift, 3), "end": round(w["end"] + shift, 3)})
    words.sort(key=lambda w: w["start"])
    return np.concatenate(out), words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reel")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--snap", action="store_true", help="contact-sheet snapshot after build")
    ap.add_argument("--no-queue", action="store_true")
    a = ap.parse_args()

    reel_path = os.path.abspath(a.reel)
    reel = json.load(open(reel_path, encoding="utf-8"))
    ch_dir = os.path.dirname(os.path.dirname(reel_path))            # Channels/<slug>
    channel = json.load(open(os.path.join(ch_dir, "channel.json"), encoding="utf-8"))
    look = dict(channel["look"]); look["handle"] = channel.get("handle", ""); look["initials"] = channel.get("initials", "AI"); look["name"] = channel.get("name", "")
    look.update(reel.get("look", {}))  # per-reel look overrides (e.g. "hstyle": "outline")
    voice = {**channel["voice"], **reel.get("voice", {})}
    rid = reel["id"]
    proj_root = os.path.join(STUDIO, "Raw", channel["slug"], rid)
    proj = os.path.join(proj_root, "video")
    os.makedirs(proj_root, exist_ok=True)
    shutil.copy(reel_path, os.path.join(proj_root, "reel.json"))

    # 1. project skeleton
    if not os.path.exists(os.path.join(proj, "hyperframes.json")):
        hf(["init", "video", "--skip-skills", "--skill=hyperframes"], cwd=proj_root)
    for sub in ("assets/voice", "assets/sfx", "assets/music", "assets/img"):
        os.makedirs(os.path.join(proj, sub), exist_ok=True)

    # 2. voice: the WHOLE script in one TTS pass (natural flow), then cut into beats by word timings
    print("voice:", voice["voice"], voice.get("rate"))
    sr = 24000
    NORM = re.compile(r"[\s.,!?।\"'“”‘’:;()\-–—…]+")
    if voice.get("engine") == "gemini":
        # Google Gemini TTS: each beat spoken as its own natural sentence, timings from Whisper
        from tts import synth_gemini, gemini_tts_model
        gmodel = voice.get("model") or gemini_tts_model()
        print("  gemini model:", gmodel)
        # ONE request per reel (free tier = 10 requests/day/model): voice the whole script, then cut at pauses
        items = []  # (beat index, text or None)
        for i, b in enumerate(reel["beats"]):
            raw = b.get("say") if b.get("section") else (b.get("say") or b.get("show", "").replace("*", "").replace("_", ""))
            raw = re.sub(r"\{(w|x):([^}]*)\}", lambda m: m.group(2), raw or "").replace("{p}", "").strip()
            if raw and not re.search(r"[.!?।]$", raw):
                raw += "।" if re.search(r"[ऀ-ॿ]", raw) else "."
            items.append((i, raw or None))
        spoken_items = [(i, tx) for i, tx in items if tx]
        full_text = "\n\n".join(tx for _, tx in spoken_items)
        gw = os.path.join(proj, "assets", "voice", "gemini-full.wav")
        models = [gmodel] + [m for m in voice.get("fallback_models", ["gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts",
                                                                       "gemini-3.8-flash-lite-tts", "gemini-2.5-pro-preview-tts"]) if m != gmodel]
        used = None
        import hashlib
        txt_hash = hashlib.md5((voice["voice"] + "|" + full_text).encode("utf-8")).hexdigest()
        hash_p = gw[:-4] + ".hash"
        if os.path.exists(gw) and os.path.exists(hash_p) and open(hash_p).read().strip() == txt_hash:
            used = "cached (same script)"
            models = []
        for mdl in models:
            try:
                synth_gemini(full_text, voice=voice["voice"], out_wav=gw, model=mdl, retries=2)
                used = mdl; break
            except Exception as e:
                print(f"  {mdl}: {str(e)[:80]} -> next model")
        if not used:
            raise SystemExit("All Gemini TTS models are out of free quota for today")
        if not used.startswith("cached"):
            open(hash_p, "w").write(txt_hash)
        print("  voiced with", used)
        gw2 = gw[:-4] + "-24k.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", gw, "-ac", "1", "-ar", str(sr), gw2])
        y, _ = sf.read(gw2)
        fr = int(0.01 * sr)
        en = np.array([np.sqrt(np.mean(y[k:k + fr] ** 2)) for k in range(0, max(1, len(y) - fr), fr)])
        thr = max(1e-4, en.max() * 0.04)
        on = np.where(en > thr)[0]
        y = y[max(0, (on[0] - 3) * fr):min(len(y), (on[-1] + 8) * fr)]
        en = np.array([np.sqrt(np.mean(y[k:k + fr] ** 2)) for k in range(0, max(1, len(y) - fr), fr)])
        dur_all = len(y) / sr
        # word timings with whisper.cpp (fast, local): any script is fine, we only need timing + relative length
        tmp16 = os.path.join(proj, "assets", "voice", "gem16.wav")
        sf.write(tmp16, y, sr)
        run(["ffmpeg", "-v", "error", "-y", "-i", tmp16, "-ar", "16000", "-ac", "1", tmp16[:-4] + "-16k.wav"])
        wcli = os.path.expanduser("~/AppData/Local/Programs/whisper-cpp/Release/whisper-cli.exe")
        wmod = os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-base.bin")
        wout = os.path.join(proj, "assets", "voice", "gem-words")
        run([wcli, "-m", wmod, "-l", voice.get("lang", "hi"), "-ml", "1", "-sow", "-oj", "-of", wout, "-t", "8", "--prompt", " ".join(full_text.split())[:220], tmp16[:-4] + "-16k.wav"], check=False)
        gwords = []
        if os.path.exists(wout + ".json"):
            for x_ in json.load(open(wout + ".json", encoding="utf-8")).get("transcription", []):
                tx_ = x_["text"].strip()
                if tx_:
                    gwords.append({"text": tx_, "start": x_["offsets"]["from"] / 1000, "end": x_["offsets"]["to"] / 1000})
        # sentence boundaries: whisper's own segmentation (translate-to-English mode splits at real sentence ends)
        sout = os.path.join(proj, "assets", "voice", "gem-sent")
        run([wcli, "-m", wmod, "-l", "en", "-oj", "-of", sout, "-t", "8", tmp16[:-4] + "-16k.wav"], check=False)
        sent_b = []
        if os.path.exists(sout + ".json"):
            sent_b = [x_["offsets"]["from"] / 1000 for x_ in json.load(open(sout + ".json", encoding="utf-8")).get("transcription", [])][1:]

        def spoken_len(tx):
            # digits and capital acronyms take much longer to say than their characters suggest
            n = len(NORM.sub("", tx.lower()))
            n += 4 * len(re.findall(r"[0-9]", tx))
            n += 2 * len(re.findall(r"[A-Z]", tx))
            return n
        lens = [spoken_len(tx) for _, tx in spoken_items]
        cuts = []
        # Gemini pauses 0.45-0.75 s between paragraphs (= our beats) and only 0.1-0.33 s inside a line,
        # so the K-1 longest pauses are the beat boundaries.
        fr_ = int(0.01 * sr)
        en_ = np.array([np.sqrt(np.mean(y[k:k + fr_] ** 2)) for k in range(0, max(1, len(y) - fr_), fr_)])
        q_ = en_ < max(1e-4, en_.max() * 0.04)
        pgaps, k_ = [], 0
        while k_ < len(q_):
            if q_[k_]:
                j_ = k_
                while j_ < len(q_) and q_[j_]:
                    j_ += 1
                if j_ - k_ >= 10:
                    c_ = (k_ + j_) / 2 * fr_ / sr
                    if 0.4 < c_ < dur_all - 0.4:
                        pgaps.append((c_, (j_ - k_) * fr_ / sr))
                k_ = j_
            else:
                k_ += 1
        need = len(spoken_items) - 1
        # choose, in order, the pause closest to where each paragraph should end (by text length),
        # preferring longer pauses; a comma pause far from the expected end can no longer steal a cut.
        top = []
        pall = pgaps
        pgaps = [g for g in pall if g[1] >= 0.25] if len([g for g in pall if g[1] >= 0.25]) >= need else pall
        if need and len(pgaps) >= need:
            speech_len = dur_all - sum(g[1] for g in pall)
            fr_cum, acc = [], 0
            for q in range(need):
                acc += lens[q]; fr_cum.append(acc / float(sum(lens)))
            P = len(pgaps)
            INF = 1e9
            dp = [[INF] * P for _ in range(need)]; bk = [[-1] * P for _ in range(need)]
            for q in range(need):
                for p in range(P):
                    pos, gl = pgaps[p]
                    before = sum(g[1] for g in pall if g[0] < pgaps[p][0])          # pauses already spoken before this one
                    exp = fr_cum[q] * speech_len + before + gl / 2
                    cost = abs(pos - exp) - 1.6 * gl
                    if any(pos - gl / 2 - 0.2 <= sb <= pos + gl / 2 + 0.2 for sb in sent_b):
                        cost -= 2.0                                     # a whisper sentence starts right here
                    if q == 0:
                        dp[q][p] = cost
                    else:
                        best, bi = INF, -1
                        for r in range(p):
                            if dp[q - 1][r] < best:
                                best, bi = dp[q - 1][r], r
                        if bi >= 0:
                            dp[q][p] = best + cost; bk[q][p] = bi
            p = min(range(P), key=lambda x: dp[need - 1][x])
            idx = []
            for q in range(need - 1, -1, -1):
                idx.append(p); p = bk[q][p]
            top = [pgaps[x] for x in sorted(idx)]
        if need == 0:
            cuts = []
        elif reel.get("voice_cuts") and len(reel["voice_cuts"]) == need:
            cuts = [float(x) for x in reel["voice_cuts"]]           # checked by hand against whisper sentence starts
            print(f"  cut at {need} fixed points from the script")
        elif len(top) == need and min(g[1] for g in top) >= 0.2:
            # cut at the END of the pause (just before the next words), so a new scene never shows before its voice
            cuts = [g[0] + g[1] / 2 - 0.05 for g in top]
            print(f"  cut at {need} paragraph pauses (shortest {min(g[1] for g in top):.2f}s)")
        elif len(gwords) >= len(spoken_items):
            wl = [max(1, len(NORM.sub("", w["text"]))) for w in gwords]
            tot_w = float(sum(wl)); cw = np.cumsum(wl) / tot_w          # fraction spoken after word j
            cum = 0; last_j = -1
            for q in range(len(spoken_items) - 1):
                cum += lens[q]
                f = cum / sum(lens)
                best = None
                for j in range(last_j + 1, len(gwords) - 1):
                    gap = max(0.0, gwords[j + 1]["start"] - gwords[j]["end"])
                    score = abs(cw[j] - f) * 4 - min(gap, 0.6)
                    if best is None or score < best[0]:
                        best = (score, j)
                    if cw[j] - f > 0.12:
                        break
                j = best[1]; last_j = j
                cuts.append((gwords[j]["end"] + gwords[j + 1]["start"]) / 2)
        else:  # fallback: proportional
            cum = 0
            for q in range(len(spoken_items) - 1):
                cum += lens[q]; cuts.append(dur_all * cum / sum(lens))
        bounds = [0.0] + cuts + [dur_all]
        seg_of = {i: y[int(bounds[q] * sr):int(bounds[q + 1] * sr)] for q, (i, _) in enumerate(spoken_items)}
        parts, beats, t = [], [], 0.0
        for i, tx in items:
            if tx is None:
                seg = np.zeros(int(SECTION_S * sr))
            else:
                seg = seg_of[i]
                hold = float(reel["beats"][i].get("hold", 0))
                if hold:
                    seg = np.concatenate([seg, np.zeros(int(hold * sr))])
            parts.append(seg)
            beats.append({"start": round(t, 3), "end": round(t + len(seg) / sr, 3), "words": []})
            t += len(seg) / sr
        total = round(t + TAIL, 3)
        full = np.concatenate(parts + [np.zeros(int(TAIL * sr))])
        raw_p = os.path.join(proj, "assets", "voice", "narration-raw.wav")
        sf.write(raw_p, full, sr)
        norm = os.path.join(proj, "assets", "voice", "narration.wav")
        chain = voice.get("polish", "highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90:makeup=1.5,loudnorm=I=-16:TP=-1.5:LRA=11")
        run(["ffmpeg", "-v", "error", "-y", "-i", raw_p, "-af", chain, "-ar", "44100", norm])
        beats[-1]["end"] = total
        # headline word timings: whisper.cpp words, shifted into each beat
        for q, (i, _) in enumerate(spoken_items):
            b0, b1 = bounds[q], bounds[q + 1]
            beats[i]["words"] = [{"text": w["text"], "start": round(w["start"] - b0, 3), "end": round(w["end"] - b0, 3)}
                                 for w in gwords if b0 <= w["start"] < b1]
        json.dump(beats, open(os.path.join(proj, "assets", "voice", "beats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        env = envelope(norm)
    else:
        # expression markers inside "say":  {w:soft secret words}  {x:surprise words}  {p} = short pause
        MARK = re.compile(r"\{(w|x):([^}]*)\}|\{p\}")
        spoken, marks, npos = [], [], 0  # marks: (kind, text, norm_start, norm_end)
        for i, b in enumerate(reel["beats"]):
            raw = b.get("say") if b.get("section") else (b.get("say") or b.get("show", "").replace("*", "").replace("_", ""))
            if not (raw and raw.strip()):
                continue
            raw = raw.strip()
            clean, last = "", 0
            for m in MARK.finditer(raw):
                before = raw[last:m.start()]
                clean += before
                npos_here = npos + len(NORM.sub("", clean.lower()))
                if m.group(0) == "{p}":
                    marks.append(("p", "", npos_here, npos_here))
                else:
                    inner = m.group(2)
                    clean += inner
                    marks.append((m.group(1), inner, npos_here, npos + len(NORM.sub("", clean.lower()))))
                last = m.end()
            clean += raw[last:]
            clean = re.sub(r"\s+", " ", clean).strip()
            if not re.search(r"[.!?।]$", clean):
                clean += "।" if re.search(r"[ऀ-ॿ]", clean) else "."
            spoken.append((i, clean))
            npos += len(NORM.sub("", clean.lower()))
        full_text = " ".join(t for _, t in spoken)
        mp3 = os.path.join(proj, "assets", "voice", "full.mp3")
        bwords = synth(full_text, voice["voice"], voice.get("rate", "+18%"), voice.get("pitch", "+0Hz"), mp3)
        wav = mp3[:-4] + ".wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", str(sr), wav])
        x, _ = sf.read(wav)
        if marks:
            x, bwords = apply_expression(x, bwords, marks, voice, proj, sr, NORM)
            print(f"  expression: {sum(1 for m in marks if m[0] == 'w')} soft, {sum(1 for m in marks if m[0] == 'x')} surprise, {sum(1 for m in marks if m[0] == 'p')} pauses")
        # assign each spoken word to its beat by character position
        cum, pos = [], 0
        for _, t in spoken:
            cum.append(pos); pos += len(NORM.sub("", t.lower()))
        per = {i: [] for i, _ in spoken}
        pos = 0
        for w in bwords:
            k = max(0, max(j for j, c in enumerate(cum) if c <= pos) if cum else 0)
            per[spoken[k][0]].append(w)
            pos += len(NORM.sub("", w["text"].lower()))
        # build the timeline: continuous audio, silent gaps only for silent section beats
        parts, beats, t = [], [], 0.0
        order = [i for i, _ in spoken]
        def seg_bounds(i):
            ws = per.get(i) or []
            if not ws:
                return None
            k = order.index(i)
            a0 = max(0.0, ws[0]["start"] - 0.06)
            nxt = next((per[j][0]["start"] - 0.06 for j in order[k + 1:] if per.get(j)), None)
            a1 = min(nxt, ws[-1]["end"] + 0.2) if nxt is not None else min(len(x) / sr, ws[-1]["end"] + 0.15)
            return a0, a1
        for i, b in enumerate(reel["beats"]):
            sb = seg_bounds(i)
            if sb is None:  # silent beat (e.g. a section flash with no "say")
                dur = SECTION_S
                parts.append(np.zeros(int(dur * sr)))
                beats.append({"start": round(t, 3), "end": round(t + dur, 3), "words": []})
                t += dur
                continue
            a0, a1 = sb
            seg = x[int(a0 * sr):int(a1 * sr)]
            hold = float(b.get("hold", 0))
            if hold:
                seg = np.concatenate([seg, np.zeros(int(hold * sr))])
            words = [{**w, "start": round(w["start"] - a0, 3), "end": round(w["end"] - a0, 3)} for w in per[i]]
            parts.append(seg)
            beats.append({"start": round(t, 3), "end": round(t + len(seg) / sr, 3), "words": words})
            t += len(seg) / sr
        total = round(t + TAIL, 3)
        full = np.concatenate(parts + [np.zeros(int(TAIL * sr))])
        raw = os.path.join(proj, "assets", "voice", "narration-raw.wav")
        sf.write(raw, full, sr)
        norm = os.path.join(proj, "assets", "voice", "narration.wav")
        # studio polish: low-cut, warmth, presence, gentle compression, then loudness
        chain = voice.get("polish", "highpass=f=75,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3200:t=q:w=1.2:g=3,"
                                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=90:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=11")
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain, "-ar", "44100", norm])
        beats[-1]["end"] = total
        json.dump(beats, open(os.path.join(proj, "assets", "voice", "beats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        env = envelope(norm)
    print(f"  {len(beats)} beats, {total:.1f}s")

    # 3. media: avatar, sfx, music
    av = channel["look"].get("avatar")
    if av and os.path.exists(os.path.join(ch_dir, av)):
        shutil.copy(os.path.join(ch_dir, av), os.path.join(proj, "assets", "img", os.path.basename(av)))
        look["avatar"] = "assets/img/" + os.path.basename(av)
    else:
        look["avatar"] = None
    pr = look.get("presenter")
    if pr and os.path.exists(os.path.join(ch_dir, pr)):
        shutil.copy(os.path.join(ch_dir, pr), os.path.join(proj, "assets", "img", os.path.basename(pr)))
        look["presenter"] = "assets/img/" + os.path.basename(pr)
    elif pr:
        look["presenter"] = None
    sfx_lib = {}
    gen_dir = os.path.join(STUDIO, "Studio", "assets", "sfx", "gen")
    if os.path.isdir(gen_dir):  # our own generated UI/motion sounds
        os.makedirs(os.path.join(proj, "assets", "sfx", "gen"), exist_ok=True)
        for fn in os.listdir(gen_dir):
            if fn.endswith(".wav"):
                shutil.copy(os.path.join(gen_dir, fn), os.path.join(proj, "assets", "sfx", "gen", fn))
                sfx_lib[fn[:-4]] = f"assets/sfx/gen/{fn}"
    for name in ("whoosh", "pop", "stamp", "ui-click", "chime"):
        src = os.path.join(STUDIO, "Studio", "assets", "sfx", name + ".mp3")
        if os.path.exists(src):
            shutil.copy(src, os.path.join(proj, "assets", "sfx", name + ".mp3"))
            sfx_lib[name] = f"assets/sfx/{name}.mp3"
    music = None
    mname = reel.get("music") or channel.get("music")
    if isinstance(mname, list):  # rotate the channel's tracks, stable per reel id
        mname = mname[sum(map(ord, rid)) % len(mname)]
    music_credit = (channel.get("music_credits") or {}).get(mname)
    if mname:
        msrc = os.path.join(STUDIO, "Studio", "assets", "music", mname)
        shutil.copy(msrc, os.path.join(proj, "assets", "music", mname))
        vol = min(0.8, 10 ** ((-27 - lufs(msrc)) / 20))
        music = {"src": f"assets/music/{mname}", "volume": vol}
    # images used by visuals
    for b in reel["beats"]:
        v = b.get("visual") or {}
        if v.get("type") == "image" and v.get("src") and not v["src"].startswith("assets/"):
            s = os.path.join(ch_dir, v["src"])
            shutil.copy(s, os.path.join(proj, "assets", "img", os.path.basename(s)))
            v["src"] = "assets/img/" + os.path.basename(s)

    # real media: free-license photos (Openverse), website screenshots (HyperFrames capture), logos
    import media as M
    media_credits = []
    def put(src_abs, tag):
        ext = os.path.splitext(src_abs)[1].lower() or ".jpg"
        name = f"{tag}{ext}"
        shutil.copy(src_abs, os.path.join(proj, "assets", "img", name))
        return "assets/img/" + name
    for i, b in enumerate(reel["beats"]):
        v = b.get("visual") or {}
        if v.get("type") == "photo" and v.get("query") and not v.get("src", "").startswith("assets/"):
            m = M.photo(v["query"])
            graded = os.path.join(proj, "assets", "img", f"ph{i}.jpg")
            run(["ffmpeg", "-v", "error", "-y", "-i", m["path"], "-vf",
                 "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.1:saturation=1.12:gamma=0.96,"
                 "colorbalance=rs=0.05:gs=0.01:bs=-0.04,vignette=PI/4.5", "-q:v", "3", graded])
            v["src"] = f"assets/img/ph{i}.jpg"
            if m.get("credit"): media_credits.append(m["credit"])
        if v.get("type") == "shot" and v.get("src") and not v["src"].startswith("assets/"):
            if v.get("capture_url"):
                M.capture(v["capture_url"], v["src"].split(":", 1)[-1].split("/")[0])
            v["src"] = put(M.shot_path(v["src"]), f"shot{i}")
        if v.get("type") == "vfinder" and v.get("src") and not v["src"].startswith("assets/"):
            v["src"] = put(M.shot_path(v["src"]), f"vf{i}")
        if v.get("type") == "logos":
            v["items"] = [[put(M.shot_path(sp), f"logo{i}_{k}"), lab] for k, (sp, lab) in enumerate(v.get("items", []))]
        if b.get("bg"):
            m = M.photo(b["bg"])
            blurred = os.path.join(proj, "assets", "img", f"bg{i}.jpg")
            run(["ffmpeg", "-v", "error", "-y", "-i", m["path"], "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=14", "-q:v", "3", blurred])
            b["bg_src"] = f"assets/img/bg{i}.jpg"
            if m.get("credit"): media_credits.append(m["credit"])

    # 4. compositions
    tpl = load_template(reel.get("template") or channel.get("template", "audiogram"))
    # real speech region of every beat (from the final narration), used to sync captions frame-accurately
    xa, sra = sf.read(os.path.join(proj, "assets", "voice", "narration.wav"))
    if xa.ndim > 1:
        xa = xa.mean(axis=1)
    hop = int(sra * 0.01)
    en_all = np.array([np.sqrt(np.mean(xa[k:k + hop] ** 2)) for k in range(0, max(1, len(xa) - hop), hop)])
    thr_a = max(1e-4, en_all.max() * 0.05)
    for bt in beats:
        f0, f1 = int(bt["start"] * 100), int(bt["end"] * 100)
        on = np.where(en_all[f0:f1] > thr_a)[0]
        bt["speech"] = [round(on[0] / 100, 3), round((on[-1] + 1) / 100, 3)] if len(on) else None
    json.dump(beats, open(os.path.join(proj, "assets", "voice", "beats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tpl.build(proj, reel, look, beats, total, env, "assets/voice/narration.wav", total, music, sfx_lib)

    # 5. check
    r = hf(["check", "--json"], cwd=proj, check=False)
    raw_out = r.stdout
    try:
        d, _ = json.JSONDecoder().raw_decode(raw_out[raw_out.find("{"):])
        print("  check ok:", d.get("ok"))
        if not d.get("ok"):
            print(raw_out[:4000])
            raise SystemExit("check failed")
    except ValueError:
        print(raw_out[-2000:])
    if a.snap:
        times = ",".join(f"{(b['start'] + b['end']) / 2:.2f}" for b in beats[:: max(1, len(beats) // 12)])
        s = hf(["snapshot", "--at", times], cwd=proj, check=False)
        print([ln for ln in s.stdout.splitlines() if "contact-sheet" in ln])
    if a.no_render:
        return

    # 6. render
    out_dir = os.path.join(STUDIO, "Exports", channel["slug"])
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{rid}.mp4")
    hf(["render", "--output", out], cwd=proj)
    print("  rendered:", out)

    # 7. publishing queue (Publishing session posts after the user approves)
    if a.no_queue:
        return
    day = reel.get("post_date") or datetime.date.today().isoformat()
    q = os.path.join(STUDIO, "Publishing", "queue", day, f"{channel['slug']}__{rid}")
    os.makedirs(q, exist_ok=True)
    shutil.copy(out, os.path.join(q, "video.mp4"))
    post = {
        "channel": channel["slug"], "id": rid, "status": "needs_approval",
        "platforms": reel.get("platforms") or channel.get("platforms", []),
        "title": reel.get("title", ""), "caption": reel.get("caption", ""),
        "hashtags": list(dict.fromkeys(h.lower() for h in reel.get("hashtags", []) + channel.get("hashtags", []))),
        "credits": channel.get("credits", []) + ([music_credit] if music_credit else []) + sorted(set(media_credits)), "scheduled_time": reel.get("scheduled_time"),
        "ai_generated": bool(channel.get("ai_generated", True)),
        "video": "video.mp4", "duration_s": total,
    }
    json.dump(post, open(os.path.join(q, "post.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("  queued:", q)


if __name__ == "__main__":
    main()
