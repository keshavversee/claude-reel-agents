"""Free neural TTS (Microsoft Edge voices via edge-tts) with word timings.

Usage (from make_reel.py):  synth(text, voice, rate, out_mp3) -> list of {text,start,end}
Run with the venv python: ~/.hyperframes/venv-kokoro/Scripts/python.exe
"""
import asyncio
import edge_tts


async def _synth(text, voice, rate, pitch, out_path, volume="+0%"):
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume, boundary="WordBoundary")
    words = []
    with open(out_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = chunk["offset"] / 1e7
                words.append({"text": chunk["text"], "start": round(s, 3), "end": round(s + chunk["duration"] / 1e7, 3)})
    return words


def synth(text, voice="hi-IN-MadhurNeural", rate="+12%", pitch="+0Hz", out_path="out.mp3", retries=3, volume="+0%"):
    last = None
    for _ in range(retries):
        try:
            return asyncio.run(_synth(text, voice, rate, pitch, out_path, volume))
        except Exception as e:  # network hiccups
            last = e
    raise last


# --------------------------------------------------------------------------- Google Gemini TTS (free tier)
import base64, json as _json, os as _os, struct as _struct, urllib.request as _ur, wave as _wave

_STUDIO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
_KEYFILE = _os.path.join(_STUDIO, "Studio", ".secrets", "gemini.key")
_GEM_API = "https://generativelanguage.googleapis.com/v1beta"


def _gemini_key():
    k = _os.environ.get("GEMINI_API_KEY") or (open(_KEYFILE, encoding="utf-8").read().strip() if _os.path.exists(_KEYFILE) else "")
    if not k:
        raise RuntimeError("No Gemini key: save it in Studio/.secrets/gemini.key")
    return k


def _gemini_req(path, body=None):
    req = _ur.Request(f"{_GEM_API}/{path}", data=_json.dumps(body).encode() if body is not None else None,
                      headers={"x-goog-api-key": _gemini_key(), "Content-Type": "application/json"})
    with _ur.urlopen(req, timeout=120) as r:
        return _json.loads(r.read())


def gemini_tts_model():
    """Newest Gemini model that can speak (name contains 'tts'), flash preferred."""
    names = [m["name"].split("/")[-1] for m in _gemini_req("models?pageSize=200").get("models", [])
             if "tts" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    if not names:
        raise RuntimeError("No Gemini TTS model available for this key")
    names.sort(key=lambda n: (("flash" in n), n), reverse=True)
    return names[0]


def synth_gemini(text, voice="Puck", style="", out_wav="out.wav", model=None, retries=6):
    """Speak `text` with a Gemini prebuilt voice; `style` is a plain-language direction. Writes 24 kHz mono WAV."""
    model = model or gemini_tts_model()
    prompt = f"{style.strip()}\n\n{text}" if style else text
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    last = None
    for _ in range(retries):
        try:
            res = _gemini_req(f"models/{model}:generateContent", body)
            part = res["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            rate = 24000
            mt = part.get("mimeType", "")
            if "rate=" in mt:
                rate = int(mt.split("rate=")[1].split(";")[0])
            with _wave.open(out_wav, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
            return model
        except Exception as e:
            last = e
            import time
            code = getattr(e, "code", None)
            time.sleep(20 if code == 429 else 3)  # free tier rate limit: wait and retry
    raise last


if __name__ == "__main__":
    import sys, json
    w = synth(sys.argv[1], out_path=sys.argv[2] if len(sys.argv) > 2 else "out.mp3")
    print(json.dumps(w, ensure_ascii=False))
