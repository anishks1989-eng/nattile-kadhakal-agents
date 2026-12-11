"""Agent 4 — Audio Mixer (narration half).
Generates one narration take per scene with Gemini TTS (voice Achird), trims
leading/trailing silence and records exact durations so the Final Mixer can time
subtitles and clip lengths. The ambience/ducking half lives in final_mixer.mix_audio()."""
from __future__ import annotations

import subprocess
import time

from ..config import BRAND
from ..job import Job
from ..llm import tts


def duration(path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def trim(src, dst) -> None:
    # remove silence at both ends (reverse trick), keep a tiny 60 ms tail
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
        "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.06,areverse",
        "-ar", "44100", "-ac", "1", str(dst)], check=True)


def run(job: Job) -> Job:
    voice = {}
    for i, sc in enumerate(job.script["scenes"]):
        raw = job.path("vo", f"{sc['id']}_raw.wav")
        out = job.path("vo", f"{sc['id']}.wav")
        tts(sc["line_ml"], raw, BRAND.voice, BRAND.voice_style)
        trim(raw, out)
        raw.unlink(missing_ok=True)
        voice[sc["id"]] = {"file": f"vo/{sc['id']}.wav", "duration": round(duration(out), 3)}
        if i < len(job.script["scenes"]) - 1:
            time.sleep(7)   # stay well inside the free-tier requests-per-minute limit
    job.voice = voice
    job.advance("voiced")
    return job


COMIC_STYLE = ("Narrate in Malayalam like a funny friend telling a hilarious true childhood story: lively, "
               "expressive, quick comic timing, exaggerated surprise on the twist, and a clear one-second pause "
               "between sentences. Read the quoted dialogue in character.")


def split_on_pauses(wav_path, n: int, out_dir, weights: list | None = None) -> list:
    """Cut one narration take into n parts. Candidate cuts are pauses (>= 0.12 s); the n-1 cuts are
    chosen by dynamic programming so each part's length matches its line's share of the text
    (weights = characters per line), preferring longer pauses."""
    import wave as _w
    import numpy as np
    with _w.open(str(wav_path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if ch > 1:
        a = a.reshape(-1, ch).mean(1).astype(np.int16)
    hop = sr // 100
    e = np.array([np.abs(a[i:i + hop].astype(float)).mean() for i in range(0, len(a) - hop, hop)])
    if not len(e):
        return []
    thr = max(120.0, np.percentile(e, 25) * 1.3)
    quiet = e < thr
    voiced = np.where(~quiet)[0]
    if not len(voiced):
        return []
    v0, v1 = voiced[0], voiced[-1]
    cands, start = [], None
    for i in range(v0, v1 + 1):
        q = quiet[i]
        if q and start is None:
            start = i
        if not q and start is not None:
            if i - start >= 12:
                cands.append(((start + i) // 2, (i - start) / 100.0))
            start = None
    m = n - 1
    if len(cands) < m:
        return []
    w_ = np.array(weights if weights else [1.0] * n, dtype=float)
    cum = np.cumsum(w_)[:-1] / w_.sum()
    span = v1 - v0
    exp = v0 + cum * span
    pos = np.array([c[0] for c in cands], dtype=float)
    sil = np.array([c[1] for c in cands])
    # cost of using candidate j as cut k: distance to the expected position minus a bonus for long pauses
    INF = 1e18
    M = len(cands)
    cost = np.full((m, M), INF)
    back = np.zeros((m, M), dtype=int)
    for j in range(M):
        cost[0, j] = (abs(pos[j] - exp[0]) / span) ** 2 * 40 - min(sil[j], 1.2)
    for k in range(1, m):
        best, arg = INF, -1
        for j in range(M):
            if j - 1 >= 0 and cost[k - 1, j - 1] < best:
                best, arg = cost[k - 1, j - 1], j - 1
            if arg >= 0:
                cost[k, j] = best + (abs(pos[j] - exp[k]) / span) ** 2 * 40 - min(sil[j], 1.2)
                back[k, j] = arg
    j = int(np.argmin(cost[m - 1]))
    if cost[m - 1, j] >= INF / 2:
        return []
    picks = [j]
    for k in range(m - 1, 0, -1):
        j = back[k, j]
        picks.append(j)
    picks = sorted(picks)
    bounds = [0] + [int(pos[p]) * hop for p in picks] + [len(a)]
    files = []
    for i in range(n):
        seg = a[bounds[i]:bounds[i + 1]]
        pth = out_dir / f"S{i + 1}_raw.wav"
        with _w.open(str(pth), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(seg.tobytes())
        files.append(pth)
    return files


def run_full(job: Job) -> Job:
    """Cartoon reels: the whole narration in ONE TTS call (free-tier friendly), then split per beat.
    Falls back to one call per line if the pauses cannot be found."""
    scenes = job.script["scenes"]
    raw = job.path("vo", "full_raw.wav")
    tts("\n\n".join(sc["line_ml"] for sc in scenes), raw, BRAND.voice, COMIC_STYLE)
    parts = split_on_pauses(raw, len(scenes), raw.parent, [len(sc["line_ml"]) for sc in scenes])
    if not parts:
        job.note("could not split the narration on pauses; voicing line by line")
        return run(job)
    voice = {}
    for sc, p in zip(scenes, parts):
        out = job.path("vo", f"{sc['id']}.wav")
        trim(p, out)
        p.unlink(missing_ok=True)
        voice[sc["id"]] = {"file": f"vo/{sc['id']}.wav", "duration": round(duration(out), 3)}
    raw.unlink(missing_ok=True)
    job.voice = voice
    job.advance("voiced")
    try:
        align(job)
    except Exception as e:   # keep the pause-based cut; the align step retries later
        job.note(f"align failed, will retry: {e}"[:300]); job.save()
    return job


def _read16(path):
    import wave as _w
    import numpy as np
    with _w.open(str(path)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if ch > 1:
        a = a.reshape(-1, ch).mean(1).astype(np.int16)
    return a, sr


def _write16(path, a, sr):
    import wave as _w
    with _w.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())


def align(job: Job) -> Job:
    """Re-cut a one-take narration at the true line starts: Gemini listens to the take and returns where
    each line begins; each cut is then snapped to the nearest pause. Marks voice['aligned']."""
    import numpy as np
    from ..llm import json_from_audio
    scenes = job.script["scenes"]
    parts = [_read16(job.dir / job.voice[sc["id"]]["file"]) for sc in scenes]
    sr = parts[0][1]
    gap = np.zeros(int(sr * 0.45), dtype=np.int16)
    full = np.concatenate([x for a, _ in parts for x in (a, gap)])
    take = job.path("vo", "take.wav")
    _write16(take, full, sr)
    lines = "\n".join(f"{i + 1}. {sc['line_ml']}" for i, sc in enumerate(scenes))
    schema = {"type": "OBJECT", "properties": {"starts": {"type": "ARRAY", "items": {"type": "NUMBER"}}},
              "required": ["starts"]}
    res = json_from_audio(
        "This audio is a Malayalam narrator reading these numbered lines in order:\n" + lines +
        f"\n\nReturn JSON {{\"starts\": [...]}} with exactly {len(scenes)} numbers: the time in seconds "
        "(with decimals) at which each line starts being spoken. Listen carefully to the words.", take, schema)
    starts = [float(x) for x in res.get("starts", [])]
    if len(starts) != len(scenes) or any(b <= a for a, b in zip(starts, starts[1:])):
        raise RuntimeError(f"alignment returned unusable starts: {starts}")
    hop = sr // 100
    e = np.array([np.abs(full[i:i + hop].astype(float)).mean() for i in range(0, len(full) - hop, hop)])
    quiet = e < max(120.0, np.percentile(e, 25) * 1.3)
    cuts = []
    for t0 in starts[1:]:
        c = int(t0 * 100)
        lo, hi = max(1, c - 70), min(len(quiet) - 1, c + 20)     # pauses come just before a line starts
        q = [i for i in range(lo, hi) if quiet[i]]
        best = min(q, key=lambda i: abs(i - (c - 15))) if q else c
        cuts.append(best * hop)
    bounds = [0] + cuts + [len(full)]
    voice = {}
    for i, sc in enumerate(scenes):
        raw = job.path("vo", f"{sc['id']}_raw.wav")
        _write16(raw, full[bounds[i]:bounds[i + 1]], sr)
        out = job.path("vo", f"{sc['id']}.wav")
        trim(raw, out)
        raw.unlink(missing_ok=True)
        voice[sc["id"]] = {"file": f"vo/{sc['id']}.wav", "duration": round(duration(out), 3)}
    take.unlink(missing_ok=True)
    job.voice = voice
    job.story["voice_aligned"] = True
    job.note(f"narration re-cut at line starts {['%.1f' % x for x in starts]}")
    job.save()
    return job
