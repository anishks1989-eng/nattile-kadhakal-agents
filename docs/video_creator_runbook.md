# Video Creator runbook (Mac side, run by a scheduled Claude session)

## Current format (from 11 Dec 2026): zero-credit cartoon reels

The Flow/Veo reels got 3-12 views; the old code-drawn cartoons (Power Cut, The Report Card,
The Broken Window) got thousands. Reels are now hand-written cartoon jobs (`story.format == "cartoon"`)
that cost no Flow credits. The cloud never plans or posts them.

1. `git pull`. Jobs for the next 36 h whose `story.format` is `cartoon` and that have `voice`
   (the plan workflow makes the Achird narration on push) are ready.
2. Render in the cloud session: `python -m nk_agents cartoon <job_id> --out /mnt/user-data/outputs/<name>.mp4`.
3. Upload in the owner's Chrome (Claude in Chrome, "Browser 1"; file_upload takes the
   /mnt/user-data/outputs path):
   - YouTube Studio (Nattile Kadhakal channel): title = `script.yt_full_title`,
     description = `script.yt_description`, not made for kids, altered/synthetic content = yes,
     Schedule at `publish_at`.
   - Meta Business Suite: Reel to Facebook + Instagram, caption = `script.caption_full`,
     AI label on, Schedule at `publish_at`.
4. Mark the job `published` with the links and push to main.
5. New cartoon jobs: write them like `scripts/cartoon_week_dec14.py` (props, backgrounds and poses are
   listed in `nk_agents/agents/cartoon.py`).

## Older Flow format (kept for reference)

The cloud plan workflow leaves `jobs/<job_id>/flow_job.json` with stage `awaiting_clips`.
Flow has no API, so this step runs in the owner's Chrome on the Mac.

Schedule: every day at 13:00 IST (the Mac wakes at 12:50 via `pmset repeat`).

## Steps
1. `git pull` the repo. Find ALL jobs whose `job.json` stage is `awaiting_clips` and whose
   `publish_at` is within the next 36 hours (normally two: 7 PM and 9:30 PM). Do them in
   publish order. Skip a job whose clips are already on the `media` branch.

   **Clip budget (2 reels a day).** Flow gives about 4-5 Veo clips a day, so not every scene
   can move. Spend them in this order: 7 PM reel S1 (hook), 9:30 PM reel S1, 7 PM reel S5
   (punchline), 9:30 PM reel S5, then 7 PM reel S3. Every other scene uses its still image
   (`S<n>.png`); the Final Video Mixer animates stills with a slow zoom. Images are free, so
   make all 10 images first.
2. Keep the Mac awake for the run (`caffeinate -dimsu -t 3600 &`).
3. In Chrome open `https://flow.google.com/project/cfc185f2-59ac-4e79-8867-e0b05c327c5c?authuser=anishks1989@gmail.com`.
   Turn the agent spark switch OFF. Settings: Image, 9:16, Nano Banana (0 credits).
4. For each scene in `flow_job.json`: paste `image_prompt`, generate, wait ~20 s between prompts
   (fast batches trigger Flow's "unusual activity" block).
5. Check the images: same characters across scenes, no text errors, nothing scary.
   Regenerate any bad one (images are free).
6. Switch to Video → Frames → 9:16 → Veo 3.1 Lite → x1 (10 credits each). For each scene:
   Start → pick that scene's image → paste `video_prompt` → generate. ~15 s apart.
   - Blocked by the safety filter: retry once with gentler wording (no chasing, no angry adults).
   - Still blocked or out of credits: download the start image instead (`S<n>.png`).
7. Download each result (right-click → Download → 720p / 1K). Files land in
   `~/Downloads/Instagram Videos/`.
8. Rename to `S1.mp4 … S5.mp4` (or `.png`), one folder per job, and push them to the `media` branch at
   `jobs/<job_id>/clips/`. The push triggers the produce workflow, which checks the clips
   and renders a preview right away; publishing happens at the job's `publish_at` time.
9. Report to the owner: which scenes are animated vs stills, and the job id.
