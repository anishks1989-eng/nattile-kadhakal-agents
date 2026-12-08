"""A Job is one reel moving through the pipeline. Its state lives in
jobs/<job_id>/job.json so every stage (cloud or Mac) can pick it up."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path

from .config import JOBS_DIR

IST = timezone(timedelta(hours=5, minutes=30))

# Ordered stages. A job only moves forward; a guardrail failure marks it BLOCKED.
STAGES = [
    "new",            # created by orchestrator
    "storied",        # Story Teller picked an idea
    "scripted",       # Script Writer produced scenes
    "script_ok",      # Guardrailer approved the script
    "voiced",         # Audio Mixer produced narration
    "awaiting_clips", # Video Creator handoff: waiting for Flow clips from the Mac
    "clips_ready",    # clips ingested and validated
    "rendered",       # Final Mixer produced final.mp4
    "video_ok",       # Guardrailer approved the final video
    "published",      # Publisher finished all targets
]


@dataclass
class Job:
    job_id: str
    stage: str = "new"
    publish_at: str = ""                      # ISO time in IST
    story: dict = field(default_factory=dict)
    script: dict = field(default_factory=dict)
    voice: dict = field(default_factory=dict)  # line id -> {"file":..., "duration":...}
    clips: list = field(default_factory=list)  # ordered clip filenames
    final: str = ""
    published: dict = field(default_factory=dict)  # target -> id/url
    checks: list = field(default_factory=list)     # guardrail reports
    blocked: str = ""
    log: list = field(default_factory=list)

    # ---- paths
    @property
    def dir(self) -> Path:
        return JOBS_DIR / self.job_id

    def path(self, *parts: str) -> Path:
        p = self.dir.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    # ---- persistence
    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "job.json").write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2))

    @classmethod
    def load(cls, job_id: str) -> "Job":
        data = json.loads((JOBS_DIR / job_id / "job.json").read_text())
        return cls(**data)

    @classmethod
    def create(cls, publish_at: datetime) -> "Job":
        job_id = publish_at.strftime("%Y%m%d-%H%M")
        if (JOBS_DIR / job_id / "job.json").exists():
            raise FileExistsError(f"job {job_id} already exists; refusing to overwrite it")
        job = cls(job_id=job_id, publish_at=publish_at.isoformat())
        job.note("created")
        job.save()
        return job

    # ---- state
    def advance(self, stage: str) -> None:
        if STAGES.index(stage) < STAGES.index(self.stage):
            raise ValueError(f"cannot move {self.job_id} back from {self.stage} to {stage}")
        self.stage = stage
        self.note(f"stage -> {stage}")
        self.save()

    def block(self, reason: str) -> None:
        self.blocked = reason
        self.note(f"BLOCKED: {reason}")
        self.save()

    def note(self, msg: str) -> None:
        self.log.append(f"{datetime.now(IST).isoformat(timespec='seconds')} {msg}")

    def at_least(self, stage: str) -> bool:
        return STAGES.index(self.stage) >= STAGES.index(stage)


def all_jobs() -> list[Job]:
    if not JOBS_DIR.exists():
        return []
    out = []
    for d in sorted(JOBS_DIR.iterdir()):
        if (d / "job.json").exists():
            out.append(Job.load(d.name))
    return out
