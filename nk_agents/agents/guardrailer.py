"""Agent 8 — Guardrailer.
Two gates:
  check_script(): deterministic rules + an independent LLM policy review, before any
                  credits or time are spent on video.
  check_video():  technical checks on final.mp4 before anything is published.
A failed gate returns human-readable reasons; the orchestrator feeds them back to the
writer for a rewrite (up to a retry limit) or blocks the job."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from ..config import BRAND, SETTINGS
from ..job import Job
from ..llm import generate_json

# Words that signal off-limits themes (English + Malayalam). Kept short on purpose:
# the LLM review below catches subtler cases.
BANNED = [
    r"\btemple\b", r"\bchurch\b", r"\bmosque\b", r"\bgod\b", r"\bpooja\b", r"\bprayer\b",
    r"\bcaste\b", r"\bhindu\b", r"\bmuslim\b", r"\bchristian\b", r"\bsabarimala\b", r"\bayyappa",
    r"\bpolitic", r"\belection\b", r"\bparty flag\b",
    r"\bhit(s|ting)?\b", r"\bslap", r"\bbeat(s|ing)?\b", r"\bpunch", r"\bkick(s|ing)?\b",
    r"\bcane\b", r"\bchas(e|es|ing)\b", r"\bblood\b", r"\bknife\b", r"\bgun\b",
    r"\bterrified\b", r"\bglar(e|es|ing)\b", r"\bscream(s|ing)? at\b", r"\bcrying in pain\b",
    r"\balcohol\b", r"\bbeer\b", r"\btoddy\b", r"\bcigarette\b", r"\bsmok(e|ing)\b", r"\blottery\b",
    r"\bghibli\b", r"\bdisney\b", r"\bpixar\b", r"\bmarvel\b", r"\bmohanlal\b", r"\bmammootty\b",
    r"അമ്പലം", r"പള്ളി", r"ദൈവം", r"ജാതി", r"തല്ല്",
]

REVIEW_SYSTEM = (
    "You are a strict content-safety and brand reviewer for a family-friendly Malayalam AI "
    "story channel. You approve only content that is warm, non-violent, non-religious, non-political, "
    "does not show children scared or harmed or adults angrily looming over children, contains no real "
    "people, brands or copyrighted characters, and would pass YouTube, Instagram and Google video-model "
    "safety filters. Be concise and specific."
)
REVIEW_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "approved": {"type": "BOOLEAN"},
        "problems": {"type": "ARRAY", "items": {"type": "STRING"},
                     "description": "Each problem with the scene id and a concrete fix"},
        "hook_strength": {"type": "INTEGER", "description": "1-10, how strongly S1 stops the scroll"},
    },
    "required": ["approved", "problems", "hook_strength"],
}


def _scan(text: str) -> list[str]:
    hits = []
    low = text.lower()
    for pat in BANNED:
        if re.search(pat, low):
            hits.append(re.sub(r"\\b|\(.*?\)|\?", "", pat))
    return hits


def check_script(job: Job, use_llm: bool = True) -> tuple[bool, list[str]]:
    sc = job.script
    problems: list[str] = []
    scenes = sc.get("scenes", [])
    if len(scenes) != SETTINGS.scenes:
        problems.append(f"Need exactly {SETTINGS.scenes} scenes, got {len(scenes)}.")
    hook = sc.get("hook_text", "")
    if not hook or len(hook) > 34:
        problems.append(f"hook_text must be 1-34 characters (got {len(hook)}).")
    if not re.search(r"[ഀ-ൿ]", hook):
        problems.append("hook_text must be in Malayalam script.")
    words = sum(len(s.get("line_ml", "").split()) for s in scenes)
    if words > 75:
        problems.append(f"Narration too long ({words} words); keep under 75 so the reel stays under 35s.")
    for s in scenes:
        if len(s.get("line_ml", "").split()) > 16:
            problems.append(f"{s.get('id')}: narration line too long, max ~14 words.")
        for field in ("image_prompt", "video_prompt", "line_ml"):
            for hit in _scan(s.get(field, "")):
                problems.append(f"{s.get('id')}.{field}: contains '{hit}' which breaks the playbook rules.")
    for hit in _scan(sc.get("yt_title", "") + " " + sc.get("caption_ml", "")):
        problems.append(f"title/caption contains '{hit}'.")
    if BRAND.ai_disclosure not in sc.get("caption_full", "") or BRAND.ai_disclosure not in sc.get("yt_description", ""):
        problems.append("AI disclosure line missing from caption or description.")

    review = {}
    if use_llm:
        review = generate_json(
            REVIEW_SYSTEM,
            "Review this reel script JSON. Approve only if it is fully safe and on-brand, and S1 is a strong hook.\n\n"
            + json.dumps({"story": job.story, "script": sc}, ensure_ascii=False),
            REVIEW_SCHEMA, temperature=0.2)
        if not review.get("approved"):
            problems += [f"Reviewer: {p}" for p in review.get("problems", [])] or ["Reviewer rejected the script."]
        if review.get("hook_strength", 10) < 6:
            problems.append(f"Reviewer: hook is weak ({review.get('hook_strength')}/10). Open on a funnier, more surprising moment.")

    job.checks.append({"gate": "script", "ok": not problems, "problems": problems, "review": review})
    job.save()
    return (not problems), problems


def _probe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _loudness(path: Path) -> float:
    err = subprocess.run(["ffmpeg", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else -99.0


def check_video(job: Job) -> tuple[bool, list[str]]:
    problems: list[str] = []
    path = job.dir / job.final
    if not job.final or not path.exists():
        return False, ["final video file is missing"]
    info = _probe(path)
    dur = float(info["format"]["duration"])
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if not (SETTINGS.min_seconds <= dur <= SETTINGS.max_seconds):
        problems.append(f"duration {dur:.1f}s outside {SETTINGS.min_seconds}-{SETTINGS.max_seconds}s")
    if not v or (int(v["width"]), int(v["height"])) != (1080, 1920):
        problems.append("video must be 1080x1920 vertical")
    if not a:
        problems.append("no audio track")
    else:
        mv = _loudness(path)
        if mv < -30 or mv > -8:
            problems.append(f"mean loudness {mv:.1f} dB looks wrong (silent or clipping)")
    size_mb = path.stat().st_size / 1e6
    if size_mb > 250:
        problems.append(f"file too large ({size_mb:.0f} MB)")
    job.checks.append({"gate": "video", "ok": not problems, "problems": problems,
                       "duration": dur, "size_mb": round(size_mb, 1)})
    job.save()
    return (not problems), problems
