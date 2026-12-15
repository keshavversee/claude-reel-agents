"""Real media for reels: free-license photos (Openverse, CC0 preferred) and real website screenshots/logos
(HyperFrames capture). Used by make_reel.py to resolve visuals before the scenes are built.

  photo(query, out_dir)        -> {"path", "credit" or None}
  capture(url, name)           -> folder Studio/assets/captures/<name> (screenshots/, assets/)
Everything downloaded is cached in Studio/assets/library/ so a photo is fetched once.
"""
import json, os, re, subprocess, urllib.request, urllib.parse, hashlib

STUDIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(STUDIO, "Studio", "assets", "library")
CAP = os.path.join(STUDIO, "Studio", "assets", "captures")
HF = os.path.expanduser("~/.claude/skills/hyperframes/scripts/plugin-cli.mjs")
UA = {"User-Agent": "media-client/1.0"}


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def photo(query, tall=True):
    """Best free-license photo for `query`. CC0 first; CC BY returns a credit line."""
    os.makedirs(LIB, exist_ok=True)
    blocked = os.path.join(LIB, "_blocked.json")
    if os.path.exists(blocked) and query.lower() in [q.lower() for q in json.load(open(blocked)).get("blocked_queries", [])]:
        raise RuntimeError(f"query {query!r} is blocked (its result was unsuitable); use a more specific query")
    key = hashlib.md5(query.lower().encode()).hexdigest()[:10]
    meta_p = os.path.join(LIB, f"{key}.json")
    if os.path.exists(meta_p):
        m = json.load(open(meta_p, encoding="utf-8"))
        if os.path.exists(m["path"]):
            return m
    for lic, aspect in (("cc0", "tall"), ("by", "tall"), ("cc0", None), ("by", None)):
        if aspect and not tall:
            continue
        q = urllib.parse.urlencode({"q": query, "license": lic, "page_size": 15,
                                    **({"aspect_ratio": aspect, "size": "large"} if aspect else {})})
        try:
            res = json.loads(_get(f"https://api.openverse.org/v1/images/?{q}"))["results"]
        except Exception:
            res = []
        for r in res:
            url = r.get("url", "")
            if not url or (r.get("width") or 0) < 900:
                continue
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
            ext = ext if ext in (".jpg", ".jpeg", ".png", ".webp") else ".jpg"
            path = os.path.join(LIB, f"{key}{ext}")
            try:
                data = _get(url)
                if len(data) < 30000:
                    continue
                open(path, "wb").write(data)
            except Exception:
                continue
            credit = None if lic == "cc0" else \
                f'Photo: "{r.get("title", "")}" by {r.get("creator", "unknown")}, CC BY {r.get("license_version", "")} ({r.get("foreign_landing_url", "")})'
            m = {"query": query, "path": path, "credit": credit, "source": r.get("foreign_landing_url"), "license": lic}
            json.dump(m, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return m
    raise RuntimeError(f"no free photo found for {query!r}")


def capture(url, name):
    """Real screenshots + images of a public website (no login)."""
    out = os.path.join(CAP, name)
    if not os.path.exists(os.path.join(out, "screenshots", "scroll-000.png")):
        os.makedirs(CAP, exist_ok=True)
        subprocess.run(["node", HF, "capture", url, "-o", name, "--skip-vision", "--max-screenshots", "6", "--timeout", "60s", "--json"],
                       cwd=CAP, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return out


def shot_path(spec):
    """'capture:chatgpt' / 'capture:chatgpt/assets/og-image.png' / a file path -> absolute image path."""
    if spec.startswith("capture:"):
        rest = spec[len("capture:"):]
        name, _, sub = rest.partition("/")
        base = os.path.join(CAP, name)
        return os.path.join(base, sub) if sub else os.path.join(base, "screenshots", "scroll-000.png")
    return spec if os.path.isabs(spec) else os.path.join(STUDIO, spec)


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "photo":
        print(photo(" ".join(sys.argv[2:])))
    elif sys.argv[1] == "capture":
        print(capture(sys.argv[2], sys.argv[3]))
