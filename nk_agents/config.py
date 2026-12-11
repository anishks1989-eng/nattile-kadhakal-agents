"""Central configuration. Everything secret comes from environment variables
(GitHub Actions secrets in the cloud, a local .env file on a laptop)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS_DIR = ROOT / "jobs"
ASSETS_DIR = ROOT / "assets"
FONT_PATH = ASSETS_DIR / "fonts" / "NotoSansMalayalam-Bold.ttf"
PLAYBOOK_PATH = ROOT / "playbook.md"
HISTORY_PATH = ROOT / "history.json"


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_dotenv()


def env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v not in (None, "") else default


def env_bool(name: str, default: bool) -> bool:
    v = env(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Brand:
    name: str = "Nattile Kadhakal"
    language: str = "Malayalam"
    ai_disclosure: str = "AI-generated visuals and narration. Story is fiction."
    follow_line: str = "🔔 Follow Nattile Kadhakal for a new Malayalam story every day."
    subscribe_line: str = "Subscribe to Nattile Kadhakal for more Malayalam stories 🔔"
    base_hashtags: list[str] = field(default_factory=lambda: [
        "#malayalam", "#kerala", "#malayalamcomedy", "#nattilekadhakal", "#funny"])
    visual_style: str = (
        "Hand-painted cinematic digital illustration, warm cinematic lighting, "
        "expressive faces, 1990s-2000s Kerala middle-class setting, vertical 9:16 composition")
    voice: str = "Achird"
    voice_style: str = ("Narrate in Malayalam like a lively, playful storyteller remembering a "
                        "funny childhood moment. Quick pace, comic timing, short pauses at '…'.")


@dataclass
class Settings:
    gemini_api_key: str | None = env("GEMINI_API_KEY")
    # First model that works is used; Google retires names often, so keep fallbacks.
    text_models: list[str] = field(default_factory=lambda: [m.strip() for m in (env(
        "GEMINI_TEXT_MODEL", "gemini-3.5-flash,gemini-3.5-flash-lite") or "").split(",") if m.strip()])
    tts_models: list[str] = field(default_factory=lambda: [m.strip() for m in (env(
        "GEMINI_TTS_MODEL", "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts,gemini-3.1-flash-tts-preview")
        or "").split(",") if m.strip()])

    # Meta Graph API (Facebook Page + linked Instagram professional account)
    graph_version: str = env("META_GRAPH_VERSION", "v26.0")
    fb_page_id: str | None = env("FB_PAGE_ID", "1403825419488618")
    ig_user_id: str | None = env("IG_USER_ID")
    meta_page_token: str | None = env("META_PAGE_TOKEN")

    # YouTube Data API (needs an audited project for public uploads)
    yt_client_id: str | None = env("YT_CLIENT_ID")
    yt_client_secret: str | None = env("YT_CLIENT_SECRET")
    yt_refresh_token: str | None = env("YT_REFRESH_TOKEN")

    # Behaviour switches
    dry_run: bool = env_bool("NK_DRY_RUN", True)            # publish nothing until set to false
    targets: list[str] = field(default_factory=lambda: [
        t.strip() for t in (env("NK_TARGETS", "facebook,instagram") or "").split(",") if t.strip()])
    image_models: list[str] = field(default_factory=lambda: [m.strip() for m in env(
        "GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image,gemini-3.1-flash-image-preview,gemini-3-pro-image-preview"
    ).split(",") if m.strip()])
    # make scene pictures in the cloud when the Mac has not delivered Flow clips
    cloud_images: bool = env_bool("NK_CLOUD_IMAGES", True)
    scenes: int = int(env("NK_SCENES", "5"))
    # daily posting slots, IST (comma separated HH:MM). Default: 2 reels a day.
    slots: list[str] = field(default_factory=lambda: [
        x.strip() for x in env("NK_SLOTS", "19:00,21:30").split(",") if x.strip()])
    # plan Flow jobs only this far ahead; slots further out are left free (cartoon jobs are hand-written)
    plan_horizon_hours: float = float(env("NK_PLAN_HORIZON_HOURS", "36"))
    min_seconds: float = float(env("NK_MIN_SECONDS", "18"))
    max_seconds: float = float(env("NK_MAX_SECONDS", "45"))


BRAND = Brand()
SETTINGS = Settings()
