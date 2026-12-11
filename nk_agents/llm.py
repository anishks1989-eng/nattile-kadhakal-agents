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


def _post_any(models: list[str], body: dict) -> dict:
    """Try each model in order; skip ones Google has retired (404) or not enabled (403)."""
    last = None
    for m in models:
        try:
            return _post(m, body)
        except LLMError as e:
            last = e
            msg = str(e)
            if any(f" HTTP {c}" in msg for c in (404, 403, 429, 500, 503)) or (" HTTP 400" in msg and "model" in msg.lower()):
                continue   # retired, not enabled, or still overloaded after retries: try the next model
            raise
    raise last or LLMError("no model available")


def _post(model: str, body: dict, retries: int = 5) -> dict:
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
    data = _post_any(SETTINGS.text_models, body)
    try:
        text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]
                       if not p.get("thought"))
    except (KeyError, IndexError) as e:
        raise LLMError(f"Unexpected Gemini response: {json.dumps(data)[:500]}") from e
    return json.loads(text)


def json_from_audio(prompt: str, wav: Path, schema: dict) -> dict:
    """Ask the text model about an audio file (inline WAV) and get JSON back."""
    body = {
        "contents": [{"role": "user", "parts": [
            {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(Path(wav).read_bytes()).decode()}},
            {"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "responseSchema": schema},
    }
    data = _post_any(SETTINGS.text_models, body)
    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))
    return json.loads(text)


def tts(text: str, out_wav: Path, voice: str, style: str) -> Path:
    """Synthesize one line of narration to a 24 kHz mono WAV."""
    gen = {"responseModalities": ["AUDIO"],
           "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}
    data, last = None, None
    for model in SETTINGS.tts_models:
        # Gemini 3.8 TTS reads text verbatim: style goes in speech_metadata.
        # Older TTS models take the style as a spoken-instruction prefix.
        if "3.8" in model:
            part = {"text": text, "speech_metadata": {"style": style}}
        else:
            part = {"text": f"{style}\n\n{text}"}
        try:
            data = _post(model, {"contents": [{"parts": [part]}], "generationConfig": gen})
            break
        except LLMError as e:
            last = e
            if any(c in str(e) for c in (" HTTP 404", " HTTP 403", " HTTP 400", " HTTP 429")):
                continue   # retired, not enabled, or this model's free quota is used up: try the next one
            raise
    if data is None:
        raise last or LLMError("no TTS model available")
    try:
        inline = next(p["inlineData"] for p in data["candidates"][0]["content"]["parts"] if "inlineData" in p)
    except (KeyError, IndexError, StopIteration) as e:
        raise LLMError(f"No audio in TTS response: {json.dumps(data)[:300]}") from e
    raw = base64.b64decode(inline["data"])
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if raw[:4] == b"RIFF":                      # already a WAV file
        out_wav.write_bytes(raw)
        return out_wav
    mime = inline.get("mimeType", "")
    rate = 24000
    for piece in mime.split(";"):
        if piece.strip().startswith("rate="):
            rate = int(piece.split("=")[1])
    if "l16" in mime.lower():                   # big-endian PCM per RFC 2586
        raw = bytes(b for i in range(0, len(raw) - 1, 2) for b in (raw[i + 1], raw[i]))
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(raw)
    return out_wav


def image(prompt: str, out_path: Path, refs: list[Path] | None = None, aspect: str = "9:16") -> Path:
    """Nano Banana (Gemini image) -> PNG/JPG file. `refs` = earlier scene images to keep
    characters looking the same."""
    parts = []
    for ref in refs or []:
        mime = "image/png" if ref.suffix == ".png" else "image/jpeg"
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(ref.read_bytes()).decode()}})
    if refs:
        prompt = ("Keep every character exactly as they look in the reference image(s): same face, hair, "
                  "clothes and colours, same art style. New scene: " + prompt)
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}}}
    data = _post_any(SETTINGS.image_models, body)
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            blob = p.get("inlineData") or p.get("inline_data")
            if blob and blob.get("data"):
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(base64.b64decode(blob["data"]))
                return out_path
    reason = (data.get("promptFeedback") or {}).get("blockReason") or \
        [c.get("finishReason") for c in data.get("candidates", [])]
    raise LLMError(f"no image returned ({reason})")
