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
