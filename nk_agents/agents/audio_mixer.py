"""Agent 4 — Audio Mixer (narration half).
Generates one narration take per scene with Gemini TTS (voice Achird), trims
leading/trailing silence and records exact durations so the Final Mixer can time
subtitles and clip lengths. The ambience/ducking half lives in final_mixer.mix_audio()."""
from __future__ import annotations

import subprocess
import time

from ..config import BRAND
from ..job import Job
from ..llm import tts


def duration(path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def trim(src, dst) -> None:
    # remove silence at both ends (reverse trick), keep a tiny 60 ms tail
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.06,areverse",
        "-ar", "44100", "-ac", "1", str(dst)], check=True)


def run(job: Job) -> Job:
    voice = {}
    for i, sc in enumerate(job.script["scenes"]):
        raw = job.path("vo", f"{sc['id']}_raw.wav")
        out = job.path("vo", f"{sc['id']}.wav")
        tts(sc["line_ml"], raw, BRAND.voice, BRAND.voice_style)
        trim(raw, out)
        raw.unlink(missing_ok=True)
        voice[sc["id"]] = {"file": f"vo/{sc['id']}.wav", "duration": round(duration(out), 3)}
        if i < len(job.script["scenes"]) - 1:
            time.sleep(7)   # stay well inside the free-tier requests-per-minute limit
    job.voice = voice
    job.advance("voiced")
    return job


COMIC_STYLE = ("Narrate in Malayalam like a funny friend telling a hilarious true childhood story: lively, "
               "expressive, quick comic timing, exaggerated surprise on the twist, and a clear one-second pause "
               "between sentences. Read the quoted dialogue in character.")


def split_on_pauses(wav_path, n: int, out_dir) -> list:
    """Cut one narration take into n parts at the n-1 longest pauses."""
    import wave as _w
    import numpy as np
    with _w.open(str(wav_path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if ch > 1:
        a = a.reshape(-1, ch).mean(1).astype(np.int16)
    hop = sr // 100
    e = np.array([np.abs(a[i:i + hop].astype(float)).mean() for i in range(0, len(a) - hop, hop)])
    quiet = e < max(150.0, np.percentile(e, 20) * 1.5)
    runs, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        if (not q or i == len(quiet) - 1) and start is not None:
            if i - start >= 18:                       # >= 0.18 s of silence
                runs.append((i - start, start, i))
            start = None
    runs = [r for r in runs if r[1] > 30 and r[2] < len(quiet) - 30]
    cuts = sorted(sorted(runs, reverse=True)[:n - 1], key=lambda r: r[1])
    if len(cuts) < n - 1:
        return []
    bounds = [0] + [((s + e2) // 2) * hop for _, s, e2 in cuts] + [len(a)]
    files = []
    for i in range(n):
        seg = a[bounds[i]:bounds[i + 1]]
        p = out_dir / f"S{i + 1}_raw.wav"
        with _w.open(str(p), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(seg.tobytes())
        files.append(p)
    return files


def run_full(job: Job) -> Job:
    """Cartoon reels: the whole narration in ONE TTS call (free-tier friendly), then split per beat.
    Falls back to one call per line if the pauses cannot be found."""
    scenes = job.script["scenes"]
    raw = job.path("vo", "full_raw.wav")
    tts("\n\n".join(sc["line_ml"] for sc in scenes), raw, BRAND.voice, COMIC_STYLE)
    parts = split_on_pauses(raw, len(scenes), raw.parent)
    if not parts:
        job.note("could not split the narration on pauses; voicing line by line")
        return run(job)
    voice = {}
    for sc, p in zip(scenes, parts):
        out = job.path("vo", f"{sc['id']}.wav")
        trim(p, out)
        p.unlink(missing_ok=True)
        voice[sc["id"]] = {"file": f"vo/{sc['id']}.wav", "duration": round(duration(out), 3)}
    raw.unlink(missing_ok=True)
    job.voice = voice
    job.advance("voiced")
    return job
