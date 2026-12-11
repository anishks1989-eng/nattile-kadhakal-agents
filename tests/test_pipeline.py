"""Offline tests: no API keys needed. Run with `python -m pytest -q`."""
import subprocess
from datetime import datetime
from pathlib import Path

from nk_agents import orchestrator
from nk_agents.agents import guardrailer
from nk_agents.config import BRAND
from nk_agents.job import IST, Job

LINES = ["ഫ്രിഡ്ജിൽ ഒരു വലിയ ഐസ്ക്രീം ബോക്സ്!", "തുറന്നപ്പോൾ… മീൻകറി!", "അമ്മയുടെ പാത്രങ്ങൾ!",
         "ഒരു ഐഡിയ!", "ഇപ്പോൾ എന്റെ ഐസ്ക്രീം ആരും തൊടില്ല!"]


def _script(**over):
    sc = {"hook_text": "ഫ്രിഡ്ജിൽ ഐസ്ക്രീം!",
          "scenes": [{"id": f"S{i+1}", "purpose": "x", "image_prompt": "a kitchen", "video_prompt": "gentle",
                      "line_ml": l} for i, l in enumerate(LINES)],
          "yt_title": "ടെസ്റ്റ്", "caption_ml": "ടെസ്റ്റ്", "question_ml": "എന്താ? 👇", "hashtags": [], "tags": [],
          "caption_full": BRAND.ai_disclosure, "yt_description": BRAND.ai_disclosure, "yt_full_title": "t"}
    sc.update(over)
    return sc


def _job(tmp_path, monkeypatch, **over):
    monkeypatch.setattr("nk_agents.job.JOBS_DIR", tmp_path / "jobs")
    job = Job.create(datetime(2026, 12, 8, 19, 0, tzinfo=IST))
    job.story = {"title_en": "t", "characters": []}
    job.script = _script(**over)
    job.stage = "scripted"
    return job


def test_script_gate_passes_clean_script(tmp_path, monkeypatch):
    ok, problems = guardrailer.check_script(_job(tmp_path, monkeypatch), use_llm=False)
    assert ok, problems


def test_script_gate_blocks_violence_and_religion(tmp_path, monkeypatch):
    job = _job(tmp_path, monkeypatch)
    job.script["scenes"][0]["video_prompt"] = "the father chasing the boy with a stick near the temple"
    ok, problems = guardrailer.check_script(job, use_llm=False)
    assert not ok and any("temple" in p for p in problems) and any("chas" in p for p in problems)


def test_script_gate_requires_disclosure(tmp_path, monkeypatch):
    job = _job(tmp_path, monkeypatch, caption_full="no label here")
    ok, problems = guardrailer.check_script(job, use_llm=False)
    assert not ok and any("disclosure" in p for p in problems)


def test_end_to_end_render_dry_run(tmp_path, monkeypatch):
    job = _job(tmp_path, monkeypatch)
    job.stage = "script_ok"
    for i in range(5):  # synthetic narration (tone) and synthetic 8 s clips
        wav = job.path("vo", f"S{i+1}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=4", str(wav)], check=True)
        job.voice[f"S{i+1}"] = {"file": f"vo/S{i+1}.wav", "duration": 4.0}
    job.stage = "awaiting_clips"; job.save()
    clips = tmp_path / "media" / job.job_id / "clips"; clips.mkdir(parents=True)
    for i in range(5):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=720x1280:d=8:r=24",
                        "-f", "lavfi", "-i", "anoisesrc=d=8:a=0.05", "-shortest", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", str(clips / f"S{i+1}.mp4")], check=True)
    monkeypatch.setattr("nk_agents.orchestrator.all_jobs", lambda: [job])
    out = orchestrator.produce(tmp_path / "media", now=datetime(2026, 12, 8, 18, 55, tzinfo=IST))
    assert out[0].stage == "video_ok", out[0].blocked   # dry run keeps it at video_ok
    assert out[0].published == {"facebook": "DRY_RUN", "instagram": "DRY_RUN"}
    assert Path(job.dir / "final.mp4").exists()


def test_publisher_schedules_early_and_waits_for_instagram(tmp_path, monkeypatch):
    """Ready at 13:30 for a 19:00 slot: FB + YT get native scheduled posts, IG waits."""
    from nk_agents.agents import publisher
    from nk_agents.config import SETTINGS
    job = _job(tmp_path, monkeypatch)
    job.stage = "video_ok"; job.final = "final.mp4"
    job.script.update(caption_full="c", yt_title="t", yt_full_title="t", yt_description="d", question_ml="q")
    job.publish_at = datetime(2026, 12, 8, 19, 0, tzinfo=IST).isoformat(); job.save()
    monkeypatch.setattr(SETTINGS, "dry_run", False)
    monkeypatch.setattr(SETTINGS, "targets", ["facebook", "instagram", "youtube"])
    calls = []
    monkeypatch.setattr(publisher, "publish_facebook", lambda v, c, t, at=None: calls.append(("fb", at)) or "FB1")
    monkeypatch.setattr(publisher, "publish_youtube", lambda *a: calls.append(("yt", a[5])) or "YT1")
    monkeypatch.setattr(publisher, "publish_instagram", lambda v, c: calls.append(("ig", None)) or "IG1")
    publisher.run(job, now=datetime(2026, 12, 8, 13, 30, tzinfo=IST))
    assert [c[0] for c in calls] == ["fb", "yt"] and all(c[1] for c in calls)
    assert job.published["facebook"].startswith("SCHEDULED FB1")
    assert job.published["instagram"].startswith("WAIT")
    assert job.stage == "video_ok"
    publisher.run(job, now=datetime(2026, 12, 8, 18, 50, tzinfo=IST))   # evening run
    assert calls[-1] == ("ig", None) and job.published["instagram"] == "IG1"
    assert job.stage == "published"


def test_cloud_pictures_when_mac_sends_nothing(tmp_path, monkeypatch):
    """No Flow clips 5 h before the slot: pictures are made in the cloud and the reel is built."""
    from nk_agents import llm
    job = _job(tmp_path, monkeypatch)
    job.stage = "script_ok"
    for i in range(5):
        wav = job.path("vo", f"S{i+1}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=4", str(wav)], check=True)
        job.voice[f"S{i+1}"] = {"file": f"vo/S{i+1}.wav", "duration": 4.0}
    job.stage = "awaiting_clips"
    job.publish_at = datetime(2026, 12, 9, 19, 0, tzinfo=IST).isoformat(); job.save()
    refs_seen = []

    def fake_image(prompt, out, refs=None, aspect="9:16"):
        refs_seen.append(bool(refs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=768x1344:d=1",
                        "-frames:v", "1", "-f", "image2", "-c:v", "png", str(out)], check=True)
        return out
    monkeypatch.setattr(llm, "image", fake_image)
    monkeypatch.setattr("nk_agents.orchestrator.all_jobs", lambda: [job])
    out = orchestrator.produce(tmp_path / "media", now=datetime(2026, 12, 9, 13, 30, tzinfo=IST))
    assert out and out[0].stage == "video_ok", out[0].blocked if out else "not processed"
    assert refs_seen == [False, True, True, True, True]          # S1 is the reference for the rest
    assert (job.dir / "stills" / "S3.jpg").exists() and (job.dir / "final.mp4").exists()
    assert out[0].published["facebook"].startswith("DRY_RUN scheduled")


def test_cartoon_render_and_guards(tmp_path, monkeypatch):
    """Zero-credit cartoon reels render without any API, and the cloud never re-plans or posts them."""
    import json, wave
    from datetime import datetime
    from nk_agents import orchestrator
    from nk_agents.agents import cartoon
    from nk_agents.job import IST, Job
    monkeypatch.setattr("nk_agents.job.JOBS_DIR", tmp_path)
    job = Job(job_id="20991231-1900", stage="voiced", publish_at="2099-12-31T19:00:00+05:30")
    job.story = {"format": "cartoon", "cast": {"appu": {"type": "boy", "shirt": "#f1c40f"}}}
    job.script = {"hook_text": "ടെസ്റ്റ്", "scenes": [
        {"id": "S1", "line_ml": "ഒന്ന്", "cartoon": {"bg": "kitchen", "chars": [{"who": "appu", "x": .5, "pose": "shock"}],
                                               "props": [{"kind": "cat", "x": .7, "y": .8}], "fx": ["exclaim:appu"]}}]}
    w = job.path("vo", "S1.wav")
    with wave.open(str(w), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000); f.writeframes(b"\0\0" * 24000)
    job.voice = {"S1": {"file": "vo/S1.wav", "duration": 1.0}}
    job.save()
    out = cartoon.render(job, tmp_path / "c.mp4")
    assert out.exists() and out.stat().st_size > 10000
    assert orchestrator.is_cartoon(job)
    assert not orchestrator._free(datetime(2099, 12, 31, 19, 0, tzinfo=IST))
