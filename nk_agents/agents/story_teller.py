"""Agent 1 — Story Teller.
Picks one fresh, relatable middle-class comedy premise that follows the playbook
and has not been used before."""
from __future__ import annotations

import json

from ..config import HISTORY_PATH, PLAYBOOK_PATH
from ..job import Job
from ..llm import generate_json

SYSTEM = (
    "You are the head writer of a Malayalam YouTube Shorts / Instagram Reels channel. "
    "You invent short, warm, very relatable middle-class Kerala family comedies with a "
    "hook in the first 2 seconds and a twist at the end. You follow the playbook exactly."
)

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title_en": {"type": "STRING", "description": "Short English working title"},
        "title_ml": {"type": "STRING", "description": "Short Malayalam title"},
        "premise": {"type": "STRING", "description": "2-3 sentence premise in English"},
        "universal_truth": {"type": "STRING", "description": "The middle-class truth everyone recognises"},
        "hook": {"type": "STRING", "description": "What we see and read in the first 2 seconds"},
        "twist": {"type": "STRING", "description": "The ending that loops back to the hook"},
        "characters": {
            "type": "ARRAY",
            "items": {"type": "OBJECT", "properties": {
                "name": {"type": "STRING"},
                "look": {"type": "STRING", "description": "Fixed visual description reused in every prompt"},
            }, "required": ["name", "look"]},
        },
        "why_it_works": {"type": "STRING"},
    },
    "required": ["title_en", "title_ml", "premise", "universal_truth", "hook", "twist", "characters"],
}


def load_history() -> dict:
    if HISTORY_PATH.exists():
        return json.loads(HISTORY_PATH.read_text())
    return {"titles": [], "ideas_queue": []}


def save_history(h: dict) -> None:
    HISTORY_PATH.write_text(json.dumps(h, ensure_ascii=False, indent=2))


def run(job: Job, idea: str | None = None, feedback: str = "") -> Job:
    history = load_history()
    if idea is None and history.get("ideas_queue"):
        idea = history["ideas_queue"].pop(0)
    playbook = PLAYBOOK_PATH.read_text()
    prompt = (
        f"PLAYBOOK:\n{playbook}\n\n"
        f"ALREADY MADE (do not repeat or closely copy): {', '.join(history.get('titles', []))}\n\n"
        + (f"Use this idea as the starting point: {idea}\n\n" if idea else
           "Invent a new idea from the playbook's list of universal truths or a similar one.\n\n")
        + (f"Feedback from the guardrail on the previous attempt, fix it: {feedback}\n\n" if feedback else "")
        + "Characters: at most 3, each with a fixed look (age, hair, clothes) so images stay consistent. "
          "Kids should be clever and mischievous, adults lovable and funny."
    )
    story = generate_json(SYSTEM, prompt, SCHEMA, temperature=1.0)
    story["source_idea"] = idea or ""
    job.story = story
    history.setdefault("titles", []).append(story["title_en"])
    save_history(history)
    job.advance("storied")
    return job
