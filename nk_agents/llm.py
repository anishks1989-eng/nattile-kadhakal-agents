"""Thin Gemini REST client: structured JSON text and text-to-speech.
Uses plain HTTPS so the cloud runner needs no SDK beyond `requests`."""
from __future__ import annotations

import base64
import json
import time
import wave
from pathlib import Path

import requests

from .config import SETTINGS

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class LLMError(RuntimeError):
    pass


def _post(model: str, body: dict, retries: int = 4) -> dict:
    if not SETTINGS.gemini_api_key:
        raise LLMError("GEMINI_API_KEY is not set")
    url = API.format(model=model)
    headers = {"x-goog-api-key": SETTINGS.gemini_api_key, "Content-Type": "application/json"}
    delay = 8.0
    for attempt in range(retries):
        r = requests.post(url, headers=headers, json=body, timeout=180)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 503) and attempt < retries - 1:
            time.sleep(delay)   # free tier is rate limited: back off and retry
            delay *= 2
            continue
        raise LLMError(f"Gemini {model} HTTP {r.status_code}: {r.text[:500]}")
    raise LLMError("unreachable")


def generate_json(system: str, prompt: str, schema: dict, temperature: float = 0.9) -> dict:
    """Ask the text model for JSON that matches `schema` (OpenAPI subset)."""
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "responseSchema": schema,
        },
    }
    data = _post(SETTINGS.text_model, body)
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as e:
        raise LLMError(f"Unexpected Gemini response: {json.dumps(data)[:500]}") from e
    return json.loads(text)


def tts(text: str, out_wav: Path, voice: str, style: str) -> Path:
    """Synthesize one line of narration to a 24 kHz mono WAV."""
    body = {
        "contents": [{"parts": [{"text": f"{style}\n\n{text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    data = _post(SETTINGS.tts_model, body)
    try:
        b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    except (KeyError, IndexError) as e:
        raise LLMError(f"No audio in TTS response: {json.dumps(data)[:300]}") from e
    pcm = base64.b64decode(b64)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(pcm)
    return out_wav
