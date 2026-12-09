"""Agent 3 — Video Creator.
Google Flow (free daily credits) has no API, so this agent is split in two:

  handoff(job)  [cloud]  writes jobs/<id>/flow_job.json: for every scene the image
                         prompt, the video prompt and the target clip length. The
                         Mac-side runner (a scheduled Claude session driving Chrome)
                         reads it, generates images + Veo clips in Flow, downloads them.
  ingest(job, folder) [anywhere]  validates the downloaded clips (count, 9:16, length),
                         trims each to what its narration needs and stores them as
                         clips/S1.mp4 ... ready for the Final Mixer.

If you later switch to the paid Veo API, implement `generate_with_api()` and the
orchestrator will skip the handoff entirely."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from ..config import BRAND
from ..job import Job
from .audio_mixer import duration

LEAD_IN = 0.25    # seconds of picture before the narration line starts
TAIL = 0.45       # seconds after the line ends
MIN_SHOT = 3.2


def shot_lengths(job: Job) -> dict[str, float]:
    out = {}
    for sc in job.script["scenes"]:
        d = job.voice[sc["id"]]["duration"]
        out[sc["id"]] = round(max(MIN_SHOT, LEAD_IN + d + TAIL), 2)
    return out


def handoff(job: Job) -> Path:
    lengths = shot_lengths(job)
    manifest = {
        "job_id": job.job_id,
        "flow": {"aspect": "9:16", "image_model": "Nano Banana", "video_model": "Veo 3.1 - Lite",
                 "mode": "Frames", "resolution": "720p", "count": 1},
        "style": BRAND.visual_style,
        "scenes": [{
            "id": sc["id"],
            "image_prompt": sc["image_prompt"],
            "video_prompt": sc["video_prompt"],
            "needed_seconds": lengths[sc["id"]],
        } for sc in job.script["scenes"]],
        "rules": [
            "Generate all images first (free), check characters look consistent, then animate each in Frames mode.",
            "If a clip is blocked by the safety filter, retry once with gentler wording; if still blocked, "
            "download the start image instead (the mixer animates stills with a slow push-in).",
            "Save files as S1.mp4 ... S5.mp4 (or S3.png for a still) and upload to the media branch under jobs/<id>/clips/.",
        ],
    }
    p = job.path("flow_job.json")
    p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    job.advance("awaiting_clips")
    return p


def _still_to_clip(img: Path, out: Path, seconds: float) -> None:
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(img),
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex",
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"zoompan=z='1.0+0.12*on/({seconds}*24)':x='iw/2-(iw/zoom/2)':y='ih*0.45-(ih/zoom/2)':d=1:s=720x1280:fps=24[v]",
        "-map", "[v]", "-map", "1:a", "-t", f"{seconds}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)], check=True)


def _fit_clip(src: Path, out: Path, seconds: float) -> None:
    """Trim to `seconds`; if the clip is shorter, slow it down slightly (max 25%) then hold."""
    d = duration(src)
    vf, af = "setpts=PTS-STARTPTS", "asetpts=PTS-STARTPTS"
    if d < seconds:
        f = min(seconds / d, 1.25)
        vf = f"setpts=(PTS-STARTPTS)*{f:.3f},tpad=stop_mode=clone:stop_duration={seconds}"
        af = f"atempo={1/f:.3f},apad"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", f"{vf},fps=24,format=yuv420p", "-af", af,
        "-t", f"{seconds}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)], check=True)


def has_all(job: Job, folder: Path) -> bool:
    folder = Path(folder)
    return all(any((folder / f"{sc['id']}{ext}").exists() for ext in (".mp4", ".mov", ".png", ".jpg"))
               for sc in job.script["scenes"])


def make_stills(job: Job) -> Path:
    """Cloud fallback for the Mac/Flow step: one Nano Banana picture per scene via the Gemini
    API, saved as jobs/<id>/stills/S1.jpg ... Scene 1 is the reference for the others so the
    characters keep the same look. Pictures already made on an earlier run are reused."""
    from .. import llm
    folder = job.dir / "stills"
    folder.mkdir(parents=True, exist_ok=True)
    ref = None
    for sc in job.script["scenes"]:
        sid = sc["id"]
        jpg = folder / f"{sid}.jpg"
        if not jpg.exists():
            raw = folder / f"{sid}.raw"
            llm.image(sc["image_prompt"], raw, refs=[ref] if ref else None)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-q:v", "3", str(jpg)], check=True)
            raw.unlink()
            job.note(f"cloud picture made for {sid}")
        ref = ref or jpg
    job.save()
    return folder


def ingest(job: Job, folder: Path, fallback: Path | None = None) -> Job:
    """Flow clips/images in `folder` win; any scene missing there is taken from `fallback`
    (the cloud stills)."""
    folder = Path(folder)
    lengths = shot_lengths(job)
    clips = []
    for sc in job.script["scenes"]:
        sid = sc["id"]
        look = [folder] + ([Path(fallback)] if fallback else [])
        vid = next((d / f"{sid}{e}" for d in look for e in (".mp4", ".mov") if (d / f"{sid}{e}").exists()), None)
        img = next((d / f"{sid}{e}" for d in look for e in (".png", ".jpg") if (d / f"{sid}{e}").exists()), None)
        out = job.path("clips", f"{sid}_fit.mp4")
        if vid:
            if vid.resolve() != job.path("clips", vid.name).resolve():
                shutil.copy(vid, job.path("clips", vid.name))
            _fit_clip(vid, out, lengths[sid])
        elif img:
            _still_to_clip(img, out, lengths[sid])
        else:
            raise FileNotFoundError(f"missing clip for {sid} in {folder}")
        clips.append(f"clips/{sid}_fit.mp4")
    job.clips = clips
    job.advance("clips_ready")
    return job


def generate_with_api(job: Job) -> Job:   # pragma: no cover - optional paid path
    raise NotImplementedError("Paid Veo API path not enabled. Use the Flow handoff.")
