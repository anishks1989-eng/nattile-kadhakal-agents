"""Agent 7 — Orchestrator.
Moves each job through the stages, feeds guardrail feedback back to the writers,
and decides what to do next. Commands (python -m nk_agents ...):

  plan [--publish-at 2026-12-08T19:00] [--idea "..."]
        Story -> Script -> Guardrail(script, with rewrites) -> Voice -> Flow handoff
  ingest <job_id> <clips_folder>      validate + fit the Flow clips
  render <job_id>                     Final mix -> Guardrail(video)
  publish <job_id>                    publish to NK_TARGETS (dry-run unless NK_DRY_RUN=false)
  produce [--clips-root DIR]          for every job due now: ingest -> render -> publish
  status                              table of all jobs
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

from .agents import audio_mixer, final_mixer, guardrailer, publisher, script_writer, story_teller, video_creator
from .job import IST, Job, all_jobs

MAX_REWRITES = 3


def is_cartoon(job: Job) -> bool:
    """Hand-made zero-credit cartoon reels: rendered and posted from the Mac session, never by the cloud."""
    return job.story.get("format") == "cartoon"


def _push_each(job: Job) -> None:
    """In CI (NK_PUSH_EACH=1) save each voiced job right away, so a long run never loses finished work."""
    import os
    import subprocess as sp
    if os.environ.get("NK_PUSH_EACH") != "1":
        return
    sp.run(["git", "add", str(job.dir)], check=False)
    sp.run(["git", "commit", "-q", "-m", f"voice: {job.job_id}"], check=False)
    sp.run("git pull -q --rebase && git push -q", shell=True, check=False)


def align_cartoons() -> list[Job]:
    """Re-cut one-take narrations at the real line starts (Gemini listens to the take)."""
    done = []
    for job in all_jobs():
        if not is_cartoon(job) or not job.voice or job.story.get("voice_aligned") or job.stage == "published":
            continue
        try:
            audio_mixer.align(job)
            done.append(job)
            _push_each(job)
        except Exception as e:
            job.note(f"align failed, will retry: {e}"[:300]); job.save()
    return done


def voice_cartoons() -> list[Job]:
    """Make the Achird narration for cartoon jobs that do not have it yet (needs GEMINI_API_KEY)."""
    done = []
    for job in all_jobs():
        if not is_cartoon(job) or job.voice or job.blocked:
            continue
        try:
            audio_mixer.run_full(job)
            done.append(job)
            _push_each(job)
        except Exception as e:   # quota etc.: the next run tries again
            job.note(f"voice failed, will retry: {e}"[:300]); job.save()
            if " HTTP 429" in str(e):
                import time
                time.sleep(70)   # per-minute free-tier limit: let it refill before the next job
    return done


def plan(publish_at: datetime, idea: str | None = None) -> Job:
    job_id = publish_at.strftime("%Y%m%d-%H%M")
    try:
        job = Job.create(publish_at)
    except FileExistsError:
        job = Job.load(job_id)          # resume a plan that failed half-way
        if job.at_least("awaiting_clips") or job.blocked or is_cartoon(job):
            raise SystemExit(f"{job_id} is already planned ({job.stage}); not touching it")
        job.stage, job.story, job.script, job.voice = "new", {}, {}, {}
        job.note("resuming an unfinished plan")
    story_teller.run(job, idea=idea)
    feedback = ""
    for attempt in range(MAX_REWRITES + 1):
        script_writer.run(job, feedback=feedback) if attempt == 0 else _rewrite(job, feedback)
        ok, problems = guardrailer.check_script(job)
        if ok:
            job.advance("script_ok")
            break
        feedback = "\n".join(f"- {p}" for p in problems)
        job.note(f"script rejected (attempt {attempt + 1}): {len(problems)} problems")
        job.save()
    else:
        job.block("script failed the guardrail after rewrites:\n" + feedback)
        return job
    audio_mixer.run(job)
    video_creator.handoff(job)
    return job


def _rewrite(job: Job, feedback: str) -> None:
    job.stage = "storied"   # allow the script writer to run again
    script_writer.run(job, feedback=feedback)


def ingest(job: Job, folder: Path, fallback: Path | None = None) -> Job:
    return video_creator.ingest(job, folder, fallback)


def render(job: Job) -> Job:
    final_mixer.run(job)
    ok, problems = guardrailer.check_video(job)
    if ok:
        job.advance("video_ok")
    else:
        job.block("final video failed checks: " + "; ".join(problems))
    return job


def publish(job: Job) -> Job:
    if job.blocked:
        raise SystemExit(f"{job.job_id} is blocked: {job.blocked}")
    if not job.at_least("video_ok"):
        raise SystemExit(f"{job.job_id} is at stage {job.stage}, not ready to publish")
    return publisher.run(job)


CLOUD_PICTURES_WITHIN = timedelta(hours=6)   # Mac/Flow gets first chance until then


def produce(clips_root: Path, now: datetime | None = None) -> list[Job]:
    """Runs when clips arrive, at 13:30 and before each slot. For every job: take the Flow
    clips if the Mac delivered them, otherwise (within 6 h of posting) make the pictures in
    the cloud; render and check; schedule Facebook/YouTube; post the rest when due."""
    from .config import SETTINGS
    now = now or datetime.now(IST)
    done = []
    for job in all_jobs():
        if job.blocked or job.stage == "published" or is_cartoon(job):
            continue
        at = datetime.fromisoformat(job.publish_at)
        if at < now - timedelta(hours=2):
            continue   # slot long gone
        due = at <= now + timedelta(minutes=20)
        soon = at <= now + CLOUD_PICTURES_WITHIN
        folder = clips_root / job.job_id / "clips"
        flow_ready = folder.exists() and video_creator.has_all(job, folder)
        if not (due or soon or flow_ready):
            continue
        # final.mp4 is not stored between cloud runs: rebuild it if needed
        if job.at_least("clips_ready") and not (job.dir / "final.mp4").exists():
            job.stage = "awaiting_clips"
        try:
            if job.stage == "awaiting_clips":
                fallback = None
                if not flow_ready:
                    if not SETTINGS.cloud_images:
                        if due:
                            job.block(f"no Flow clips found in {folder} at publish time")
                        continue
                    try:
                        fallback = video_creator.make_stills(job)
                    except Exception as e:   # e.g. image quota: try again on the next run
                        if due:
                            raise
                        job.note(f"cloud pictures failed, will retry: {e}"[:300]); job.save()
                        continue
                ingest(job, folder, fallback)
            if job.stage == "clips_ready":
                render(job)
            if job.stage == "video_ok" and not job.blocked:
                publisher.run(job, now)   # schedules early; posts the rest when due
        except Exception as e:  # never let one job stop the others
            job.block(f"{type(e).__name__}: {e}"[:500])
        done.append(job)
    return done


def status() -> None:
    print(f"{'job':<15} {'stage':<15} {'publish_at':<20} title / problem")
    for j in all_jobs():
        title = j.story.get("title_en", "")
        print(f"{j.job_id:<15} {j.stage:<15} {j.publish_at[:16]:<20} {j.blocked[:60] or title}")


def _free(slot: datetime) -> bool:
    try:
        j = Job.load(slot.strftime("%Y%m%d-%H%M"))
    except FileNotFoundError:
        return True
    return not (j.at_least("awaiting_clips") or j.blocked or is_cartoon(j))   # unfinished plan: resume it


def next_slots(count: int | None = None, now: datetime | None = None) -> list[datetime]:
    """The next `count` posting slots (NK_SLOTS, IST) at least 4 h away with no finished plan."""
    from .config import SETTINGS
    now = now or datetime.now(IST)
    count = count or len(SETTINGS.slots)
    out: list[datetime] = []
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for _ in range(30):
        for hm in sorted(SETTINGS.slots):
            h, m = (int(x) for x in hm.split(":"))
            slot = day.replace(hour=h, minute=m)
            if slot > now + timedelta(hours=SETTINGS.plan_horizon_hours):
                return out
            if slot > now + timedelta(hours=4) and _free(slot):
                out.append(slot)
                if len(out) == count:
                    return out
        day += timedelta(days=1)
    return out


def next_slot(hour: int = 19) -> datetime:
    return next_slots(1)[0]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="nk_agents")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("--publish-at"); p.add_argument("--idea")
    p.add_argument("--count", type=int, help="reels to plan (default: one per NK_SLOTS slot)")
    p = sub.add_parser("ingest"); p.add_argument("job_id"); p.add_argument("folder")
    p = sub.add_parser("render"); p.add_argument("job_id")
    p = sub.add_parser("publish"); p.add_argument("job_id")
    p = sub.add_parser("produce"); p.add_argument("--clips-root", default="media/jobs")
    sub.add_parser("status")
    sub.add_parser("voice")
    sub.add_parser("align")
    p = sub.add_parser("cartoon"); p.add_argument("job_id"); p.add_argument("--out")
    a = ap.parse_args(argv)

    if a.cmd == "plan":
        whens = ([datetime.fromisoformat(a.publish_at).replace(tzinfo=IST)] if a.publish_at
                 else next_slots(a.count))
        failed = 0
        for i, when in enumerate(whens):
            try:
                job = plan(when, a.idea if i == 0 else None)
                print(job.job_id, job.stage, job.blocked or job.story.get("title_en"))
                failed += bool(job.blocked)
            except Exception as e:   # one bad slot must not stop the other
                print(f"{when:%Y%m%d-%H%M} FAILED: {type(e).__name__}: {e}"[:600])
                failed += 1
        return 1 if failed else 0
    if a.cmd == "ingest":
        print(ingest(Job.load(a.job_id), Path(a.folder)).stage)
    elif a.cmd == "render":
        j = render(Job.load(a.job_id)); print(j.stage, j.blocked)
        return 1 if j.blocked else 0
    elif a.cmd == "publish":
        j = publish(Job.load(a.job_id)); print(j.stage, j.published)
    elif a.cmd == "produce":
        jobs = produce(Path(a.clips_root))
        for j in jobs:
            print(j.job_id, j.stage, j.published, j.blocked)
        return 1 if any(j.blocked for j in jobs) else 0
    elif a.cmd == "status":
        status()
    elif a.cmd == "voice":
        for j in voice_cartoons():
            print(j.job_id, j.stage)
    elif a.cmd == "align":
        for j in align_cartoons():
            print(j.job_id, "aligned")
    elif a.cmd == "cartoon":
        from .agents import cartoon
        j = Job.load(a.job_id)
        print(cartoon.render(j, Path(a.out) if a.out else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
