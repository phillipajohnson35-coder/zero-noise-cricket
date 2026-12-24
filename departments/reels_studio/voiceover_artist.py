"""
Zero Noise Cricket v2.0 — Dept 3B: Human-Like Hinglish Voiceover Artist & Audio Mastering
4-Tier Expressive Hinglish Voice Engine (₹0/month, Zero Credit Card):
  Tier 1 (PRIMARY — Already connected via GEMINI_API_KEYS!):
    Google Gemini Native Audio TTS (`gemini-2.5-flash-preview-tts` / `gemini-3.1-flash-tts-preview`)
    using expressive voice `Fenrir` with natural Indian cricket Reels creator style direction
    and `temperature: 1.0`. Produces genuinely human, non-robotic Hinglish storytelling!
  Tier 2 (Optional — if SARVAM_API_KEY is set in GitHub Secrets):
    Sarvam.ai Bulbul v2 (Indian-built Hinglish voice engine, ₹1000 free credits, zero card).
  Tier 3 (Optional — if ELEVENLABS_API_KEY is set in GitHub Secrets):
    ElevenLabs `eleven_multilingual_v2` creator voice.
  Tier 4 (Zero-fail fallback):
    Microsoft Edge-TTS (`hi-IN-MadhurNeural` -> `en-IN-PrabhatNeural`) only if all Tier 1-3 keys are busy.

Also mixes a subtle, 100% copyright-free procedural mood BGM bed + soft scene-cut SFX and
masters the final audio to broadcast -14 LUFS.
"""

from __future__ import annotations

import asyncio
import base64
import os
import re
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import requests

from core.schemas import ReelScene


CRICKET_PHONETIC_MAP = {
    r"\bBumrah\b": "बूमराह",
    r"\bShubman\b": "शुभमन",
    r"\bChinnaswamy\b": "चिन्नास्वामी",
    r"\bWankhede\b": "वानखेड़े",
    r"\bChepauk\b": "चेपॉक",
    r"\bSuryakumar\b": "सूर्यकुमार",
    r"\bIPL\b": "आई पी एल",
    r"\bODI\b": "ओ डी आई",
    r"\bT20\b": "टी-ट्वेंटी",
    r"\bBCCI\b": "बी सी सी आई",
    r"\bICC\b": "आई सी सी",
    r"\bRCB\b": "आर सी बी",
    r"\bCSK\b": "सी एस के",
    r"\bPBKS\b": "पंजाब किंग्स",
    r"\bMI\b": "एम आई",
    r"\bKKR\b": "के के आर",
    r"\bLSG\b": "एल एस जी",
    r"\bPSL\b": "पी एस एल",
}

GEMINI_TTS_MODELS = [
    "gemini-2.5-flash-preview-tts",
    "gemini-3.1-flash-tts-preview",
]
GEMINI_VOICE_NAME = os.environ.get("GEMINI_TTS_VOICE", "Fenrir").strip() or "Fenrir"
HINGLISH_FALLBACK_VOICE = "hi-IN-MadhurNeural"
ENGLISH_FALLBACK_VOICE = "en-IN-PrabhatNeural"


def _get_gemini_keys() -> List[str]:
    raw = os.environ.get("GEMINI_API_KEYS", "") or os.environ.get("GEMINI_API_KEY", "")
    return [k.strip() for k in re.split(r"[,;\n\s]+", raw) if k.strip()]


def prepare_tts_text(scene: ReelScene) -> str:
    """Prefers natural Devanagari/Hinglish `spoken_tts` when present so pronunciation is crisp."""
    raw = (scene.spoken_tts or scene.narration or "").strip()
    txt = re.sub(r"\[[^\]]+\]", "", raw)
    txt = re.sub(r"[🔥⚡🏏🤯👇🚀💥🎯]", "", txt)
    for pat, repl in CRICKET_PHONETIC_MAP.items():
        txt = re.sub(pat, repl, txt, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", txt).strip()


def _probe_duration(media_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return max(2.0, float(res.stdout.strip()))


def _synth_gemini_native_tts(
    text: str,
    out_mp3: Path,
    mood: str,
    key_offset: int = 0,
    locked_model: Optional[List[str]] = None,
) -> bool:
    """Synthesizes ultra-human expressive Hinglish speech via Google Gemini Native Audio TTS."""
    keys = _get_gemini_keys()
    if not keys:
        return False

    mood_cue = {
        "hype": "high-energy, punchy young Indian male cricket Reels creator",
        "suspense": "engaging, dramatic young Indian male cricket storyteller",
        "triumph": "passionate, confident young Indian male sports narrator",
        "debate": "sharp, conversational young Indian male cricket YouTuber",
    }.get(mood, "energetic, conversational young Indian male cricket Reels creator")

    prompt = (
        f"You are a steady, confident young Indian male sports presenter ({mood_cue}) with a clear baritone male voice. "
        "Maintain the exact same baritone male timbre, pace, and studio mic tone on every line. "
        "Deliver crisp, punchy Hinglish cricket commentary with natural human emphasis. "
        f"Read ONLY the exact text below aloud:\n{text}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "temperature": 0.25,
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": GEMINI_VOICE_NAME,
                    }
                }
            },
        },
    }

    # Prefer locked model from Scene 1 so timbre stays 100% consistent across all scenes
    models_to_try = list(GEMINI_TTS_MODELS)
    if locked_model and locked_model[0] in models_to_try:
        models_to_try = [locked_model[0]] + [m for m in models_to_try if m != locked_model[0]]

    for model in models_to_try:
        for i in range(len(keys)):
            api_key = keys[(key_offset + i) % len(keys)]
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            try:
                r = requests.post(url, json=payload, timeout=35)
                if r.status_code != 200:
                    continue
                data = r.json()
                cands = data.get("candidates") or []
                if not cands:
                    continue
                parts = (cands[0].get("content") or {}).get("parts") or []
                audio_b64 = ""
                mime_type = ""
                for p in parts:
                    inline = p.get("inlineData") or p.get("inline_data") or {}
                    if inline.get("data"):
                        audio_b64 = inline["data"]
                        mime_type = str(inline.get("mimeType") or inline.get("mime_type") or "")
                        break
                if not audio_b64:
                    continue

                raw_bytes = base64.b64decode(audio_b64)
                if len(raw_bytes) < 2000:
                    continue

                raw_file = out_mp3.with_suffix(".raw_audio")
                raw_file.write_bytes(raw_bytes)

                # Gemini TTS returns 24kHz 16-bit signed LE mono PCM (audio/L16;rate=24000) or wav/mp3
                if "pcm" in mime_type.lower() or "l16" in mime_type.lower() or not mime_type:
                    m_rate = re.search(r"rate=(\d+)", mime_type)
                    rate = m_rate.group(1) if m_rate else "24000"
                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-f", "s16le", "-ar", rate, "-ac", "1",
                            "-i", str(raw_file),
                            "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,atempo=1.06",
                            "-b:a", "192k", str(out_mp3),
                        ],
                        check=True,
                        capture_output=True,
                    )
                else:
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-i", str(raw_file),
                            "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,atempo=1.06",
                            "-b:a", "192k", str(out_mp3),
                        ],
                        check=True,
                        capture_output=True,
                    )
                raw_file.unlink(missing_ok=True)
                if out_mp3.exists() and out_mp3.stat().st_size > 2000:
                    if locked_model is not None and not locked_model:
                        locked_model.append(model)
                    return True
            except Exception:
                continue
    return False


def _synth_sarvam_tts(text: str, out_mp3: Path) -> bool:
    """Optional Tier 2: Sarvam.ai Bulbul v2 native Indian Hinglish voice (if SARVAM_API_KEY is set)."""
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        return False
    try:
        r = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
            json={
                "inputs": [text[:480]],
                "target_language_code": "hi-IN",
                "speaker": os.environ.get("SARVAM_SPEAKER", "abhilash"),
                "model": "bulbul:v2",
                "pace": 1.12,
                "enable_preprocessing": True,
            },
            timeout=25,
        )
        if r.status_code != 200:
            return False
        audios = r.json().get("audios") or []
        if not audios:
            return False
        wav_path = out_mp3.with_suffix(".sarvam.wav")
        wav_path.write_bytes(base64.b64decode(audios[0]))
        subprocess.run(["ffmpeg", "-y", "-i", str(wav_path), "-b:a", "192k", str(out_mp3)], check=True, capture_output=True)
        wav_path.unlink(missing_ok=True)
        return out_mp3.exists() and out_mp3.stat().st_size > 2000
    except Exception:
        return False


def _synth_elevenlabs_tts(text: str, out_mp3: Path) -> bool:
    """Optional Tier 3: ElevenLabs Multilingual v2 (if ELEVENLABS_API_KEY is set)."""
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return False
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()  # Adam (deep creator male)
    try:
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.42, "similarity_boost": 0.78, "style": 0.55},
            },
            timeout=25,
        )
        if r.status_code != 200 or len(r.content) < 2000:
            return False
        out_mp3.write_bytes(r.content)
        return True
    except Exception:
        return False


async def _synth_edge_fallback(text: str, out_mp3: Path) -> None:
    import edge_tts  # type: ignore

    try:
        comm = edge_tts.Communicate(text=text, voice=HINGLISH_FALLBACK_VOICE, rate="+12%", pitch="+2Hz")
        await comm.save(str(out_mp3))
    except Exception:
        comm = edge_tts.Communicate(text=text, voice=ENGLISH_FALLBACK_VOICE, rate="+8%")
        await comm.save(str(out_mp3))


def _generate_procedural_bgm(total_sec: float, mood: str, out_wav: Path) -> bool:
    """Synthesizes a subtle, copyright-free mood-matched background music pulse purely via FFmpeg."""
    dur = max(5.0, total_sec + 0.5)
    mood_exprs = {
        "suspense": (
            "0.22*sin(2*PI*55*t)*(0.6+0.4*sin(2*PI*1.5*t))"
            "+0.12*sin(2*PI*82.41*t)*(0.5+0.5*sin(2*PI*0.75*t))"
            "+0.08*sin(2*PI*130.81*t)*exp(-2*mod(t,1.0))"
        ),
        "hype": (
            "0.25*sin(2*PI*65.41*t)*exp(-4*mod(t,0.5))"
            "+0.14*sin(2*PI*130.81*t)*exp(-6*mod(t,0.25))"
            "+0.10*sin(2*PI*196.0*t)*(0.5+0.5*sin(2*PI*2.0*t))"
        ),
        "triumph": (
            "0.22*sin(2*PI*73.42*t)*(0.7+0.3*sin(2*PI*1.0*t))"
            "+0.14*sin(2*PI*146.83*t)*(0.6+0.4*sin(2*PI*0.5*t))"
            "+0.10*sin(2*PI*220.0*t)*exp(-2.5*mod(t,1.0))"
        ),
        "debate": (
            "0.22*sin(2*PI*61.74*t)*exp(-3.5*mod(t,0.5))"
            "+0.12*sin(2*PI*123.47*t)*(0.6+0.4*sin(2*PI*1.5*t))"
            "+0.08*sin(2*PI*185.0*t)*exp(-4*mod(t,1.0))"
        ),
    }
    expr = mood_exprs.get(mood, mood_exprs["debate"])
    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", f"aevalsrc='{expr}':s=44100:d={dur:.2f}",
                "-af", f"lowpass=f=480,highpass=f=38,afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.5, dur - 1.2):.2f}:d=1.2,volume=0.22",
                str(out_wav),
            ],
            check=True,
            capture_output=True,
        )
        return out_wav.exists() and out_wav.stat().st_size > 2000
    except Exception:
        return False


def _generate_transition_sfx(out_wav: Path) -> bool:
    """Creates a crisp 0.18s soft whoosh/pop SFX for scene transitions via FFmpeg."""
    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", "aevalsrc='0.35*sin(2*PI*(240+420*t)*t)*exp(-14*t)':s=44100:d=0.18",
                "-af", "lowpass=f=1200,volume=0.20",
                str(out_wav),
            ],
            check=True,
            capture_output=True,
        )
        return out_wav.exists() and out_wav.stat().st_size > 500
    except Exception:
        return False


def produce_mastered_voiceover(
    scenes: List[ReelScene],
    work_dir: Path,
    bgm_mood: str = "debate",
) -> Tuple[Path, List[float]]:
    """
    Synthesizes per-scene human-like Hinglish voiceover clips (Gemini Native Audio TTS -> Sarvam -> ElevenLabs -> Edge),
    mixes subtle mood-matched BGM + scene transition SFX, and returns (mastered_audio_mp3, per_scene_durations).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    scene_mp3s: List[Path] = []
    durations: List[float] = []
    engine_used = "edge"

    locked_model: List[str] = []
    for idx, scene in enumerate(scenes):
        spoken = prepare_tts_text(scene)
        mp3_path = work_dir / f"vo_scene_{scene.scene_number:02d}.mp3"

        ok = False
        if _synth_gemini_native_tts(spoken, mp3_path, mood=bgm_mood, key_offset=0, locked_model=locked_model):
            ok = True
            engine_used = f"gemini-tts ({GEMINI_VOICE_NAME})"
        elif _synth_sarvam_tts(spoken, mp3_path):
            ok = True
            engine_used = "sarvam-bulbul-v2"
        elif _synth_elevenlabs_tts(spoken, mp3_path):
            ok = True
            engine_used = "elevenlabs-v2"

        if not ok:
            asyncio.run(_synth_edge_fallback(spoken, mp3_path))
            engine_used = "edge-tts-fallback"

        scene_mp3s.append(mp3_path)

    print(f"[REEL] Voiceover synthesized {len(scenes)} Hinglish scenes via {engine_used}", flush=True)

    # Normalize to 44.1kHz stereo WAV + trim dead silence cleanly with crisp 0.12s breath pad
    concat_list = work_dir / "vo_concat.txt"
    norm_wavs: List[Path] = []
    for i, p in enumerate(scene_mp3s):
        nw = work_dir / f"vo_norm_{i:02d}.wav"
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(p),
                    "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-42dB:stop_periods=-1:stop_silence=0.14:stop_threshold=-42dB,apad=pad_dur=0.12",
                    "-ar", "44100", "-ac", "2", str(nw),
                ],
                check=True,
                capture_output=True,
            )
        except Exception:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(p), "-ar", "44100", "-ac", "2", str(nw)],
                check=True,
                capture_output=True,
            )
        norm_wavs.append(nw)
        durations.append(round(_probe_duration(nw), 2))

    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in norm_wavs) + "\n",
        encoding="utf-8",
    )
    raw_full = work_dir / "vo_raw_full.wav"
    vo_clean = work_dir / "vo_clean.wav"
    mastered = work_dir / "vo_mastered.mp3"

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw_full)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_full),
            "-af", "highpass=f=85,acompressor=threshold=-18dB:ratio=3:attack=8:release=90,loudnorm=I=-14:TP=-1.5:LRA=8",
            "-ar", "44100", "-ac", "2", str(vo_clean),
        ],
        check=True,
        capture_output=True,
    )

    total_sec = sum(durations)
    bgm_wav = work_dir / "bgm_bed.wav"
    sfx_wav = work_dir / "whoosh_sfx.wav"
    has_bgm = _generate_procedural_bgm(total_sec, bgm_mood, bgm_wav)
    has_sfx = _generate_transition_sfx(sfx_wav)

    if has_bgm:
        try:
            cmd = ["ffmpeg", "-y", "-i", str(vo_clean), "-i", str(bgm_wav)]
            filter_parts = ["[0:a]volume=1.0[vo]", "[1:a]volume=0.68[bgm]"]
            mix_inputs = ["[vo]", "[bgm]"]

            if has_sfx and len(durations) > 1:
                cursor_ms = 0
                for cut_idx, d in enumerate(durations[:-1], start=1):
                    cursor_ms += int(round(d * 1000))
                    cmd.extend(["-i", str(sfx_wav)])
                    in_idx = cut_idx + 1
                    filter_parts.append(f"[{in_idx}:a]adelay={cursor_ms}|{cursor_ms}[sfx{cut_idx}]")
                    mix_inputs.append(f"[sfx{cut_idx}]")

            fc = (
                ";".join(filter_parts)
                + f";{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0,"
                + "loudnorm=I=-14:TP=-1.5:LRA=9[out]"
            )
            cmd.extend(["-filter_complex", fc, "-map", "[out]", "-b:a", "192k", str(mastered)])
            subprocess.run(cmd, check=True, capture_output=True)
            return mastered, durations
        except Exception:
            pass

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(vo_clean), "-b:a", "192k", str(mastered)],
        check=True,
        capture_output=True,
    )
    return mastered, durations
