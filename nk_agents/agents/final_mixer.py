"""Agent 5 — Final Mixer (+ the ambience/ducking half of the Audio Mixer).
Builds the 1080x1920 reel: crossfaded clips, big hook text for the first seconds,
Malayalam subtitles per line, narration over the clips' own ambience (ducked under
the voice), loudness-normalised to -14 LUFS for Shorts/Reels."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..config import FONT_PATH
from ..job import Job
from .audio_mixer import duration
from .video_creator import LEAD_IN

W, H, XF, SR = 1080, 1920, 0.25, 44100


def _font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(FONT_PATH), size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:  # RAQM missing -> basic layout (Malayalam conjuncts may degrade)
        return ImageFont.truetype(str(FONT_PATH), size)


def _wrap(text: str, f, width: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


def subtitle_png(text: str, path: Path) -> None:
    f = _font(50)
    lines = _wrap(text, f, W - 160)
    lh, hh = 76, 76 * len(lines) + 40
    im, sh = Image.new("RGBA", (W, hh)), Image.new("RGBA", (W, hh))
    d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        x, y = (W - f.getlength(l)) / 2, 20 + i * lh
        ds.text((x, y), l, font=f, fill=(0, 0, 0, 230), stroke_width=6, stroke_fill=(0, 0, 0, 230))
        d.text((x, y), l, font=f, fill=(255, 248, 235, 255), stroke_width=2, stroke_fill=(30, 20, 10, 255))
    Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), im).save(path)


def hook_png(text: str, path: Path) -> None:
    f = _font(78)
    lines = _wrap(text, f, W - 140)
    lh = 112
    im = Image.new("RGBA", (W, lh * len(lines) + 60))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((W - f.getlength(l)) / 2, 30 + i * lh), l, font=f, fill=(255, 221, 0, 255),
               stroke_width=9, stroke_fill=(0, 0, 0, 255))
    im.save(path)


def _read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    if sr != SR:
        a = np.interp(np.arange(0, len(a) * SR / sr) * sr / SR, np.arange(len(a)), a)
    return a


def mix_audio(job: Job, starts: list[float], total: float, out: Path) -> None:
    N = int(total * SR)
    amb, vo = np.zeros(N), np.zeros(N)
    tmp = job.dir / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    for i, clip in enumerate(job.clips):
        w = tmp / f"amb{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(job.dir / clip), "-vn", "-ac", "1",
                        "-ar", str(SR), str(w)], check=True)
        a = _read_wav(w)
        env = np.ones(len(a)); f = int(XF * SR)
        if len(a) > 2 * f:
            env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
        j = int(starts[i] * SR); m = min(len(a), N - j)
        if m > 0:
            amb[j:j + m] += a[:m] * env[:m] * 0.7
    for i, sc in enumerate(job.script["scenes"]):
        a = _read_wav(job.dir / job.voice[sc["id"]]["file"])
        j = int((starts[i] + LEAD_IN) * SR); m = min(len(a), N - j)
        if m > 0:
            vo[j:j + m] += a[:m]
    vo = vo / (np.abs(vo).max() + 1e-9) * 0.9
    k = int(0.3 * SR)
    env = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(k) / k, "same")
    duck = 1 - 0.45 * np.clip(env * 3, 0, 1)
    T = np.arange(N) / SR
    fade = np.clip(np.minimum(T / 0.05, (total - T) / 0.4), 0, 1)
    full = (amb * duck + vo) * fade
    full = full / (np.abs(full).max() + 1e-9) * 0.95
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([full, full], 1) * 32767).astype(np.int16).tobytes())


def run(job: Job) -> Job:
    tmp = job.dir / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    D = [duration(job.dir / c) for c in job.clips]
    starts, t = [], 0.0
    for d in D:
        starts.append(t); t += d - XF
    total = t + XF

    inp, fc = [], []
    for i, c in enumerate(job.clips):
        inp += ["-i", str(job.dir / c)]
        fc.append(f"[{i}:v]scale={W}:{H}:flags=lanczos,fps=30,format=yuv420p,setpts=PTS-STARTPTS[v{i}]")
    prev = "v0"
    for i in range(1, len(job.clips)):
        fc.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XF}:offset={starts[i]:.3f}[x{i}]")
        prev = f"x{i}"
    n = len(job.clips)
    # hook text over the first ~3.6 s
    hook = tmp / "hook.png"; hook_png(job.script["hook_text"], hook)
    inp += ["-loop", "1", "-t", f"{total:.2f}", "-i", str(hook)]
    fc.append(f"[{n}:v]format=rgba,fade=t=out:st=3.6:d=0.3:alpha=1[hk]")
    fc.append(f"[{prev}][hk]overlay=0:230:shortest=1[vh]"); prev = "vh"
    k = n + 1
    for i, sc in enumerate(job.script["scenes"]):
        p = tmp / f"sub_{sc['id']}.png"; subtitle_png(sc["line_ml"], p)
        a = starts[i] + LEAD_IN; b = a + job.voice[sc["id"]]["duration"] + 0.35
        inp += ["-loop", "1", "-t", f"{total:.2f}", "-i", str(p)]
        fc.append(f"[{k}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.2:alpha=1,fade=t=out:st={b:.2f}:d=0.25:alpha=1[s{k}]")
        fc.append(f"[{prev}][s{k}]overlay=0:{H-560}:shortest=1[o{k}]"); prev = f"o{k}"; k += 1
    mix = tmp / "mix.wav"; mix_audio(job, starts, total, mix)
    inp += ["-i", str(mix)]

    out = job.path("final.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error"] + inp + [
        "-filter_complex", ";".join(fc), "-map", f"[{prev}]", "-map", f"{k}:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30",
        "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}",
        "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    job.final = "final.mp4"
    job.advance("rendered")
    return job
