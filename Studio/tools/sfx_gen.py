"""Generates the studio's own UI/motion sound-effect library with FFmpeg (no licence needed: we made them).

  python Studio/tools/sfx_gen.py   -> Studio/assets/sfx/gen/*.wav
Every sound is short, clean and made from math (sines, noise, envelopes), so it is identical on every run.
"""
import os, subprocess

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Studio", "assets", "sfx", "gen")

R = "(random(0)*2-1)"   # white noise sample
SOUNDS = {
    # name: (expression, duration, extra filters)
    "pop1":    ("sin(2*PI*t*(700-2600*t))*exp(-28*t)", 0.14, "highpass=f=150"),
    "pop2":    ("sin(2*PI*t*(950-3400*t))*exp(-32*t)", 0.12, "highpass=f=150"),
    "pop3":    ("sin(2*PI*t*(520-1800*t))*exp(-24*t)", 0.16, "highpass=f=120"),
    "pophi":   ("sin(2*PI*t*(1500-5000*t))*exp(-34*t)", 0.11, "highpass=f=300"),
    "click1":  (f"{R}*exp(-420*t)", 0.03, "highpass=f=1800"),
    "click2":  (f"{R}*exp(-300*t)*0.8+sin(2*PI*3000*t)*exp(-200*t)*0.4", 0.04, "highpass=f=1200"),
    "tick":    ("sin(2*PI*2400*t)*exp(-70*t)+sin(2*PI*3600*t)*exp(-90*t)*0.5", 0.07, ""),
    "whoosh1": (f"{R}*pow(sin(PI*t/0.42),3)", 0.42, "bandpass=f=900:width_type=h:w=1400,volume=2.2"),
    "whoosh2": (f"{R}*pow(sin(PI*t/0.5),2)*(1-0.5*t)", 0.5, "bandpass=f=1400:width_type=h:w=1800,volume=2"),
    "swish":   (f"{R}*pow(sin(PI*t/0.24),2)", 0.24, "bandpass=f=3200:width_type=h:w=2400,volume=2"),
    "riser":   (f"(sin(2*PI*t*(180+700*t*t))*0.45+{R}*0.25)*pow(t/1.0,2)", 1.0, "lowpass=f=6000"),
    "hit":     (f"sin(2*PI*52*t)*exp(-5*t)+sin(2*PI*104*t)*exp(-9*t)*0.4+{R}*exp(-45*t)*0.35", 0.9, "lowpass=f=2500"),
    "ding":    ("sin(2*PI*1320*t)*exp(-5*t)+0.35*sin(2*PI*2640*t)*exp(-8*t)", 0.9, ""),
    "success": ("sin(2*PI*880*t)*exp(-9*t)*lt(t,0.12)+sin(2*PI*1320*(t-0.12))*exp(-6*(t-0.12))*gte(t,0.12)", 0.8, ""),
    "notify":  ("sin(2*PI*988*t)*exp(-10*t)*lt(t,0.14)+sin(2*PI*1319*(t-0.14))*exp(-7*(t-0.14))*gte(t,0.14)", 0.7, ""),
    "buzz":    ("(2*gte(sin(2*PI*130*t),0)-1)*0.35*exp(-5*t)", 0.32, "lowpass=f=1400"),
    "sparkle": ("sin(2*PI*2093*t)*exp(-14*t)+sin(2*PI*2637*(t-0.06))*exp(-14*(t-0.06))*gte(t,0.06)+sin(2*PI*3136*(t-0.12))*exp(-12*(t-0.12))*gte(t,0.12)", 0.7, ""),
    "shutter": (f"{R}*(exp(-160*t)+exp(-160*abs(t-0.07))*0.8)", 0.16, "highpass=f=900"),
    "thud":    ("sin(2*PI*t*(140-300*t))*exp(-18*t)", 0.25, "lowpass=f=900"),
}


def gen(name, expr, dur, extra):
    path = os.path.join(OUT, f"{name}.wav")
    af = "afade=t=in:d=0.004,afade=t=out:st={:.3f}:d=0.02".format(max(0.0, dur - 0.02))
    if extra:
        af = extra + "," + af
    af += ",loudnorm=I=-18:TP=-2,aresample=44100"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc='{expr}':d={dur}:s=44100", "-af", af, path], check=True)
    return path


def typing():
    """2.4 s of irregular keystrokes built from the click sounds."""
    pattern = [0.0, 0.11, 0.19, 0.33, 0.41, 0.58, 0.66, 0.74, 0.92, 1.0, 1.15, 1.27, 1.35, 1.52, 1.61, 1.78, 1.86, 2.02, 2.15, 2.28]
    inputs, filt = [], []
    for k, t in enumerate(pattern):
        src = os.path.join(OUT, "click1.wav" if k % 3 else "click2.wav")
        inputs += ["-i", src]
        filt.append(f"[{k}]adelay={int(t * 1000)}|{int(t * 1000)},volume={0.6 + 0.4 * ((k * 7) % 5) / 4:.2f}[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(pattern))) + f"amix=inputs={len(pattern)}:normalize=0,atrim=0:2.45,loudnorm=I=-20:TP=-2"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt) + ";" + mix, os.path.join(OUT, "typing.wav")], check=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n, (e, d, x) in SOUNDS.items():
        gen(n, e, d, x)
    typing()
    print(sorted(os.listdir(OUT)))
