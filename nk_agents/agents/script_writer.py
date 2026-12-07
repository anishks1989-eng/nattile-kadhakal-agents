"""Agent 2 — Script Writer.
Turns the story into a shot list: per scene an image prompt (start frame), a
video motion prompt, a Malayalam narration line, plus hook text, titles,
captions, tags and the pinned-comment question."""
from __future__ import annotations

from ..config import BRAND, PLAYBOOK_PATH, SETTINGS
from ..job import Job
from ..llm import generate_json

SYSTEM = (
    "You are a script writer for 25-35 second Malayalam comedy reels made with AI images and "
    "8-second AI video clips. You write natural, spoken Kerala Malayalam (not formal), short lines, "
    "and visual prompts in English that an image model and a video model can follow."
)

SCENE = {
    "type": "OBJECT",
    "properties": {
        "id": {"type": "STRING", "description": "S1..S5"},
        "purpose": {"type": "STRING", "description": "hook / setup / reveal / plan / twist"},
        "image_prompt": {"type": "STRING", "description": "Full English prompt for the start frame. "
                         "Starts with the visual style, repeats each character's fixed look, describes "
                         "setting, action and expressions. Ends with 'vertical 9:16 composition'."},
        "video_prompt": {"type": "STRING", "description": "English motion prompt for an 8s clip from that "
                         "frame: what moves, camera, ambient sound, 'no dialogue'. Gentle, playful actions only."},
        "line_ml": {"type": "STRING", "description": "Malayalam narration for this scene, max ~14 words"},
        "on_screen_text": {"type": "STRING", "description": "Optional extra big text, else empty"},
    },
    "required": ["id", "purpose", "image_prompt", "video_prompt", "line_ml"],
}

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "hook_text": {"type": "STRING", "description": "Malayalam hook shown in big text in the first 3s, max 30 characters"},
        "scenes": {"type": "ARRAY", "items": SCENE},
        "yt_title": {"type": "STRING", "description": "Malayalam title with 1-2 emojis, under 70 characters, no hashtags"},
        "caption_ml": {"type": "STRING", "description": "2-3 short Malayalam lines that tease without spoiling the twist"},
        "question_ml": {"type": "STRING", "description": "Malayalam question inviting comments, ends with an emoji and 👇"},
        "hashtags": {"type": "ARRAY", "items": {"type": "STRING"}},
        "tags": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "YouTube tags, lowercase, no #"},
    },
    "required": ["hook_text", "scenes", "yt_title", "caption_ml", "question_ml", "hashtags", "tags"],
}


def run(job: Job, feedback: str = "") -> Job:
    s = job.story
    chars = "\n".join(f"- {c['name']}: {c['look']}" for c in s.get("characters", []))
    prompt = (
        f"PLAYBOOK:\n{PLAYBOOK_PATH.read_text()}\n\n"
        f"STORY: {s['title_en']} / {s['title_ml']}\nPremise: {s['premise']}\n"
        f"Hook: {s['hook']}\nTwist: {s['twist']}\nCharacters (copy these looks into every image prompt):\n{chars}\n\n"
        f"Visual style to start every image prompt with: {BRAND.visual_style}.\n"
        f"Write exactly {SETTINGS.scenes} scenes. Scene S1 is the hook and must show the funniest/most "
        "surprising moment immediately. The last scene is the twist and should visually echo S1 so the "
        "reel loops. Total narration should be about 22-30 seconds when spoken.\n"
        + (f"\nGUARDRAIL FEEDBACK ON THE LAST DRAFT — fix all of it:\n{feedback}\n" if feedback else "")
    )
    script = generate_json(SYSTEM, prompt, SCHEMA, temperature=0.8)
    # Standard brand lines are added in code so they can never be forgotten.
    tags = [h if h.startswith("#") else f"#{h}" for h in script.get("hashtags", [])]
    hashtags = " ".join(dict.fromkeys(tags + BRAND.base_hashtags))
    script["caption_full"] = (
        f"{script['yt_title']}\n\n{script['caption_ml']}\n\n👉 {script['question_ml']}\n"
        f"{BRAND.follow_line}\n{BRAND.ai_disclosure}\n\n{hashtags} #reels"
    )
    script["yt_description"] = (
        f"{script['caption_ml']}\n\n{script['question_ml']}\n\n{BRAND.subscribe_line}\n\n"
        f"{BRAND.ai_disclosure}\n\n{hashtags} #shorts"
    )
    script["yt_full_title"] = f"{script['yt_title']} #shorts #malayalam #comedy"[:100]
    job.script = script
    job.advance("scripted")
    return job
