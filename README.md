# Nattile Kadhakal — reel factory (8 agents)

Daily Malayalam comedy reels, written, voiced, edited, checked and published by agents.

| # | Agent | Where it runs | File |
|---|---|---|---|
| 1 | Story Teller — fresh middle-class comedy premise, no repeats | Cloud | `nk_agents/agents/story_teller.py` |
| 2 | Script Writer — 5 scenes, prompts, Malayalam lines, captions | Cloud | `nk_agents/agents/script_writer.py` |
| 3 | Video Creator — Flow images + Veo clips | Mac Chrome (Flow has no API) | `nk_agents/agents/video_creator.py`, `docs/video_creator_runbook.md` |
| 4 | Audio Mixer — Gemini TTS (Achird) per line, trim, ducking | Cloud | `nk_agents/agents/audio_mixer.py` |
| 5 | Final Mixer — 1080x1920, hook text, subtitles, -14 LUFS | Cloud | `nk_agents/agents/final_mixer.py` |
| 6 | Publisher — Facebook + Instagram (Graph API), YouTube (Data API) | Cloud | `nk_agents/agents/publisher.py` |
| 7 | Orchestrator — stages, retries, scheduling | Cloud | `nk_agents/orchestrator.py` |
| 8 | Guardrailer — script policy gate + final video gate | Cloud | `nk_agents/agents/guardrailer.py` |

Steer the channel by editing **`playbook.md`** (what works, hard rules) and the
`ideas_queue` in **`history.json`**.

## Daily timeline (IST)
- 09:00 `plan` workflow: story → script → guardrail (up to 3 rewrites) → voice → `flow_job.json`
- 13:00 Mac: scheduled Claude session runs the Video Creator in Chrome, pushes clips to the `media` branch
- on push: `produce` workflow fits clips, renders, runs the video guardrail (early warning)
- 19:10 `produce` workflow: renders again if needed and publishes to every target in `NK_TARGETS`

Nothing is published while the repository variable `NK_DRY_RUN` is `true` (the default).

## One-time setup

### GitHub (Settings → Secrets and variables → Actions)
Secrets: `GEMINI_API_KEY`, `META_PAGE_TOKEN`, later `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
Variables: `FB_PAGE_ID` = `1403825419488618`, `IG_USER_ID`, `NK_TARGETS` = `facebook,instagram`,
`NK_DRY_RUN` = `true` (switch to `false` after the first good dry run).

### Gemini API key (free tier)
aistudio.google.com/apikey → Create API key → save as `GEMINI_API_KEY`.

### Meta token (Facebook Page + Instagram)
1. developers.facebook.com → My Apps → Create app → use case "Other" → type "Business".
2. Tools → Graph API Explorer → choose the app → "Get User Access Token" with
   `pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic,
   instagram_content_publish, business_management` → Generate, approve for the Nattile Kadhakal Page.
3. Tools → Access Token Debugger → paste the token → "Extend Access Token" (long-lived).
4. In Graph API Explorer with the long-lived token: `GET me/accounts` → copy the Page's
   `access_token` (a Page token from a long-lived user token does not expire) → secret `META_PAGE_TOKEN`.
5. `GET 1403825419488618?fields=instagram_business_account` → the id → variable `IG_USER_ID`.
The app can stay in Development mode because you only post to your own Page/account.

### YouTube (public uploads need Google's API audit)
1. console.cloud.google.com → new project → enable "YouTube Data API v3".
2. OAuth consent screen: External, add your email as a user, then "Publish app"
   (testing-mode refresh tokens expire after 7 days).
3. Credentials → OAuth client ID → Desktop app → download `client_secret.json`.
4. `python scripts/get_youtube_token.py client_secret.json` → store the 3 secrets.
5. Submit the YouTube API Services Audit form (support.google.com/youtube/contact/yt_api_form).
6. After approval add `youtube` to `NK_TARGETS`. Until then uploads would be locked private.

## Local use
```
pip install -r requirements.txt   # plus ffmpeg and libraqm
cp .env.example .env              # fill in keys
python -m nk_agents plan --publish-at 2026-12-08T19:00
python -m nk_agents ingest <job_id> ~/Downloads/clips
python -m nk_agents render <job_id>
python -m nk_agents status
python -m pytest -q               # offline tests, no keys needed
```
