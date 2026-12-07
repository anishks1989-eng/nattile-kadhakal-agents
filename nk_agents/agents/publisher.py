"""Agent 6 — Publisher.
Posts the final reel with no human touch:
  facebook   Page Reels API (3-phase upload)                    -> works today
  instagram  Content Publishing API, resumable REELS upload,
             is_ai_generated=true for the AI label              -> works today
  youtube    Data API v3 videos.insert, containsSyntheticMedia  -> public only after
             the Google API audit; before that YouTube locks uploads as private.
Scheduling: when the reel is ready early, Facebook and YouTube get it as a native
scheduled post for publish_at (Facebook video_state=SCHEDULED, YouTube private+publishAt).
Instagram's API has no scheduling, so Instagram is posted by the run at publish time.
Every call is skipped (and logged) while NK_DRY_RUN is true."""
from __future__ import annotations

import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

from ..config import SETTINGS
from ..job import IST, Job

MIN_LEAD = timedelta(minutes=15)   # platforms want a scheduled time at least ~10 min ahead

GRAPH = "https://graph.facebook.com/{v}"
RUPLOAD_FB = "https://rupload.facebook.com/video-upload/{v}/{vid}"


class PublishError(RuntimeError):
    pass


def _check(r: requests.Response, what: str) -> dict:
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in data:
        raise PublishError(f"{what} failed HTTP {r.status_code}: {data}")
    return data


# ---------------------------------------------------------------- Facebook
def publish_facebook(video: Path, caption: str, title: str, at: datetime | None = None) -> str:
    s, v = SETTINGS, SETTINGS.graph_version
    if not (s.fb_page_id and s.meta_page_token):
        raise PublishError("FB_PAGE_ID / META_PAGE_TOKEN not set")
    base = GRAPH.format(v=v)
    start = _check(requests.post(f"{base}/{s.fb_page_id}/video_reels",
                                 data={"upload_phase": "start", "access_token": s.meta_page_token}, timeout=60),
                   "facebook start")
    vid = start["video_id"]
    size = video.stat().st_size
    with open(video, "rb") as fh:
        _check(requests.post(RUPLOAD_FB.format(v=v, vid=vid), data=fh, timeout=600, headers={
            "Authorization": f"OAuth {s.meta_page_token}", "offset": "0", "file_size": str(size),
            "Content-Type": "application/octet-stream"}), "facebook upload")
    data = {"access_token": s.meta_page_token, "video_id": vid, "upload_phase": "finish",
            "video_state": "PUBLISHED", "description": caption, "title": title}
    if at:
        data.update(video_state="SCHEDULED", scheduled_publish_time=str(int(at.timestamp())))
    _check(requests.post(f"{base}/{s.fb_page_id}/video_reels", timeout=60, data=data), "facebook finish")
    return vid


# ---------------------------------------------------------------- Instagram
def publish_instagram(video: Path, caption: str, poll_seconds: int = 600) -> str:
    s, v = SETTINGS, SETTINGS.graph_version
    if not (s.ig_user_id and s.meta_page_token):
        raise PublishError("IG_USER_ID / META_PAGE_TOKEN not set")
    base = GRAPH.format(v=v)
    c = _check(requests.post(f"{base}/{s.ig_user_id}/media", timeout=60, params={"upload_type": "resumable"}, data={
        "media_type": "REELS", "caption": caption, "is_ai_generated": "true",
        "access_token": s.meta_page_token}), "instagram container")
    cid, uri = c["id"], c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{v}/{c['id']}"
    size = video.stat().st_size
    with open(video, "rb") as fh:
        _check(requests.post(uri, data=fh, timeout=600, headers={
            "Authorization": f"OAuth {s.meta_page_token}", "offset": "0", "file_size": str(size)}),
            "instagram upload")
    deadline = time.time() + poll_seconds
    while True:
        st = _check(requests.get(f"{base}/{cid}", timeout=60, params={
            "fields": "status_code,status", "access_token": s.meta_page_token}), "instagram status")
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise PublishError(f"instagram processing {code}: {st.get('status')}")
        if time.time() > deadline:
            raise PublishError("instagram processing timed out")
        time.sleep(15)
    pub = _check(requests.post(f"{base}/{s.ig_user_id}/media_publish", timeout=60, data={
        "creation_id": cid, "access_token": s.meta_page_token}), "instagram publish")
    return pub["id"]


# ---------------------------------------------------------------- YouTube
def publish_youtube(video: Path, title: str, description: str, tags: list[str], question: str,
                    at: datetime | None = None) -> str:
    s = SETTINGS
    if not (s.yt_client_id and s.yt_client_secret and s.yt_refresh_token):
        raise PublishError("YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN not set")
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(None, refresh_token=s.yt_refresh_token, client_id=s.yt_client_id,
                        client_secret=s.yt_client_secret, token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/youtube.upload",
                                "https://www.googleapis.com/auth/youtube.force-ssl"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {
        "snippet": {"title": title, "description": description, "tags": tags[:30],
                    "categoryId": "23", "defaultLanguage": "ml", "defaultAudioLanguage": "ml"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True},
    }
    if at:  # YouTube scheduling = private now, public at publishAt
        body["status"].update(privacyStatus="private",
                              publishAt=at.isoformat(timespec="seconds"))
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    try:  # the API cannot pin comments; we still post the question as the first comment
        yt.commentThreads().insert(part="snippet", body={"snippet": {"videoId": vid, "topLevelComment": {
            "snippet": {"textOriginal": question}}}}).execute()
    except Exception:
        pass
    return vid


# ---------------------------------------------------------------- run
def done(value) -> bool:
    """Published, scheduled or dry-run: nothing left to do for that target."""
    return bool(value) and not str(value).startswith(("ERROR", "WAIT"))


def run(job: Job, now: datetime | None = None) -> Job:
    """Schedule what can be scheduled; post the rest once publish_at has come."""
    now = now or datetime.now(IST)
    at = datetime.fromisoformat(job.publish_at)
    if at.tzinfo is None:
        at = at.replace(tzinfo=IST)
    early = at - now >= MIN_LEAD          # far enough ahead for a native scheduled post
    due = at - now <= timedelta(minutes=20)
    video = job.dir / job.final
    sc = job.script
    results = dict(job.published)
    for target in SETTINGS.targets:
        if done(results.get(target)):
            continue   # already published or scheduled on an earlier run
        can_schedule = target in ("facebook", "youtube") and early
        if not (can_schedule or due):
            results[target] = f"WAIT: posts at {at:%d %b %H:%M} (no API scheduling)"
            continue
        if SETTINGS.dry_run:
            results[target] = f"DRY_RUN scheduled for {at:%d %b %H:%M}" if can_schedule else "DRY_RUN"
            job.note(f"dry run: would {'schedule' if can_schedule else 'publish'} on {target}")
            continue
        when = at if can_schedule else None
        try:
            if target == "facebook":
                try:
                    vid = publish_facebook(video, sc["caption_full"], sc["yt_title"], when)
                except PublishError as e:
                    if not when:
                        raise
                    job.note(f"facebook scheduling refused, will post at publish time: {e}"[:400])
                    results[target] = "WAIT: facebook scheduling refused; posts at publish time"
                    continue
            elif target == "instagram":
                vid = publish_instagram(video, sc["caption_full"])
            elif target == "youtube":
                vid = publish_youtube(video, sc["yt_full_title"], sc["yt_description"],
                                      sc.get("tags", []), sc["question_ml"], when)
            else:
                continue
            results[target] = f"SCHEDULED {vid} for {at:%d %b %H:%M}" if when else vid
            job.note(f"{'scheduled' if when else 'published'} on {target}: {vid}")
        except Exception as e:  # keep going with the other platforms
            results[target] = f"ERROR: {e}"[:400]
            job.note(f"{target} failed: {e}"[:400])
    job.published = results
    job.save()
    if SETTINGS.dry_run:
        job.note("dry run finished; job stays at video_ok")
        job.save()
    elif all(done(results.get(t)) for t in SETTINGS.targets):
        job.advance("published")
    return job
