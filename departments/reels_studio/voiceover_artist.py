"""
Zero Noise Cricket v2.0 — Dept 3B: Human-Like Hinglish Voiceover Artist & Audio Mastering
4-Tier Expressive Hinglish Voice Engine (₹0/month, Zero Credit Card):
  Tier 1 (PRIMARY — Already connected via GEMINI_API_KEYS!):
    Google Gemini Native Audio TTS (`gemini-2.5-flash-preview-tts` / `gemini-3.1-flash-tts-preview`)
    using locked male creator voice `Fenrir` with archetype-driven pacing & natural Hinglish delivery.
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
from typing import Dict, List, Optional, Tuple

import requests

from core.schemas import ReelScene


CRICKET_PHONETIC_MAP = {
    r"\bage\b": "एज",
    r"\bdevastating\b": "डेवास्टेटिंग",
    r"\blethal\b": "लीथल",
    r"\brehab\b": "रीहैब",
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

PACING_PROFILES: Dict[str, Dict[str, object]] = {
    "breaking_news": {
        "atempo": 1.05,
        "edge_rate": "+12%",
        "sarvam_pace": 1.10,
        "pad_sec": 0.14,
        "style_cue": "crisp, natural young Indian male breaking cricket news creator speaking with steady confident energy and clear diction",
    },
    "documentary_slow": {
        "atempo": 1.02,
        "edge_rate": "+8%",
        "sarvam_pace": 1.06,
        "pad_sec": 0.16,
        "style_cue": "warm, engaging young Indian male cricket history storyteller speaking smoothly and clearly at a steady conversational pace",
    },
    "metronomic_ladder": {
        "atempo": 1.04,
        "edge_rate": "+10%",
        "sarvam_pace": 1.08,
        "pad_sec": 0.15,
        "style_cue": "sharp, rhythmic young Indian male cricket stats creator delivering clear clues at a steady consistent pace",
    },
    "high_energy": {
        "atempo": 1.06,
        "edge_rate": "+13%",
        "sarvam_pace": 1.12,
        "pad_sec": 0.12,
        "style_cue": "energetic, punchy young Indian male cricket Reels creator speaking clearly at a steady upbeat tempo",
    },
    "balanced": {
        "atempo": 1.04,
        "edge_rate": "+10%",
        "sarvam_pace": 1.08,
        "pad_sec": 0.14,
        "style_cue": "confident, natural young Indian male cricket YouTuber with smooth conversational Hinglish flow and steady speed",
    },
}


def _get_gemini_keys() -> List[str]:
    raw = os.environ.get("GEMINI_API_KEYS", "") or os.environ.get("GEMINI_API_KEY", "")
    return [k.strip() for k in re.split(r"[,;\n\s]+", raw) if k.strip()]


_XTTS_HINGLISH_FIXES = [
    # Replace formal Shuddh Hindi with everyday spoken Hinglish
    ("दुर्घटना", "एक्सीडेंट्"),
    ("पुनरागमन", "कमबैक्"),
    ("संकेत", "हिंट्"),
    ("चुनौती", "चैलेंज्"),
    # Fix XTTS-v2 trailing schwa ('hinta', 'testa', 'matcha', 'outa', 'shota') using halant
    ("हिंट", "हिंट्"),
    ("टेस्ट", "टेस्ट्"),
    ("मैच", "मैच्"),
    ("कैच", "कैच्"),
    ("बैट", "बैट्"),
    ("शॉट", "शॉट्"),
    ("आउट", "आउट्"),
    ("क्रिकेट", "क्रिकेट्"),
    ("कमबैक", "कमबैक्"),
    ("एक्सीडेंट", "एक्सीडेंट्"),
    ("पॉइंट", "पॉइंट्"),
    ("वर्ल्ड", "वर्ल्ड्"),
    ("कप", "कप्"),
    ("रिकॉर्ड", "रिकॉर्ड्"),
    ("डिबेट", "डिबेट्"),
    ("टॉप", "टॉप्"),
    ("स्टार", "स्टार्"),
    ("फैन", "फैन्"),
    ("पोल", "पोल्"),
    ("कमेंट", "कमेंट्"),
    ("अनमॅचड", "अनमैच्ड्"),
    ("अनमैचड", "अनमैच्ड्"),
    ("ऐज ", "एज "),
    ("ऐज,", "एज,"),
    ("ऐज।", "एज।"),
    ("डेवस्टेटिंग", "डेवास्टेटिंग"),
    ("लीथल", "लीथल्"),
    ("करियर", "करियर्"),
    ("रिहैब", "रीहैब्"),
]


_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_ONES_HI_EN = [
    "जीरो", "वन", "टू", "थ्री", "फोर", "फाइव", "सिक्स", "सेवन", "एट", "नाइन",
    "टेन", "इलेवन", "ट्वेल्व", "थर्टीन", "फोर्टीन", "फिफ्टीन", "सिक्सटीन",
    "सेवनटीन", "एटीन", "नाइनटीन",
]
_TENS_HI_EN = [
    "", "", "ट्वेंटी", "थर्टी", "फोर्टी", "फिफ्टी", "सिक्सटी", "सेवनटी", "एटी", "नाइनटी",
]
_ORDINALS_HI_EN = {
    "1st": "फर्स्ट", "2nd": "सेकंड", "3rd": "थर्ड", "4th": "फोर्थ", "5th": "फिफ्थ",
    "6th": "सिक्स्थ", "7th": "सेवंथ", "8th": "एट्थ", "9th": "नाइंथ", "10th": "टेंथ",
    "11th": "इलेवंथ", "12th": "ट्वेल्थ", "13th": "थर्टींथ", "14th": "फोर्टींथ",
    "15th": "फिफ्टींथ", "16th": "सिक्सटींथ", "17th": "सेवनटींथ", "18th": "एटींथ",
    "19th": "नाइनटींथ", "20th": "ट्वेंटिएथ",
}


def _int_to_hinglish_words(n: int) -> str:
    if n < 0:
        return "माइनस " + _int_to_hinglish_words(-n)
    if n < 20:
        return _ONES_HI_EN[n]
    if n < 100:
        t, r = divmod(n, 10)
        return _TENS_HI_EN[t] + (f" {_ONES_HI_EN[r]}" if r else "")
    if 1900 <= n <= 2099:
        hi, lo = divmod(n, 100)
        if lo == 0:
            return f"{_int_to_hinglish_words(hi)} हंड्रेड"
        if lo < 10:
            return f"{_int_to_hinglish_words(hi)} ओ {_ONES_HI_EN[lo]}"
        return f"{_int_to_hinglish_words(hi)} {_int_to_hinglish_words(lo)}"
    if n < 1000:
        h, r = divmod(n, 100)
        return f"{_ONES_HI_EN[h]} हंड्रेड" + (f" {_int_to_hinglish_words(r)}" if r else "")
    if n < 1_000_000:
        th, r = divmod(n, 1000)
        return f"{_int_to_hinglish_words(th)} थाउजेंड" + (f" {_int_to_hinglish_words(r)}" if r else "")
    return " ".join(_ONES_HI_EN[int(ch)] for ch in str(n))


def _expand_numbers_for_xtts(text: str) -> str:
    """Replaces all ASCII/Devanagari digits, ordinals, decimals, scores, and symbols with spoken words
    so Coqui XTTS-v2 (language='hi') never triggers num2words NotImplementedError."""
    out = (text or "").translate(_DEVANAGARI_DIGITS)
    # Remove thousands commas inside numbers (e.g. 10,000 -> 10000)
    out = re.sub(r"(?<=\d),(?=\d)", "", out)
    # Ordinals (1st, 2nd, 3rd...)
    out = re.sub(
        r"\b(" + "|".join(_ORDINALS_HI_EN.keys()) + r")\b",
        lambda m: _ORDINALS_HI_EN[m.group(1).lower()],
        out,
        flags=re.IGNORECASE,
    )
    # Cricket score format like 349/6 -> 349 for 6
    out = re.sub(r"(\d+)\s*/\s*(\d+)", r"\1 फॉर \2", out)
    # Percentages & currency symbols
    out = out.replace("%", " परसेंट ")
    out = out.replace("₹", " रुपये ").replace("$", " डॉलर ").replace("&", " और ")
    out = out.replace("—", ", ").replace("–", ", ").replace("+", " प्लस ")
    # Decimals (e.g. 145.6)
    def _dec_repl(m: re.Match) -> str:
        whole = _int_to_hinglish_words(int(m.group(1)))
        frac = " ".join(_ONES_HI_EN[int(d)] for d in m.group(2))
        return f"{whole} पॉइंट {frac}"
    out = re.sub(r"(\d+)\.(\d+)", _dec_repl, out)
    # Remaining integers
    out = re.sub(r"\d+", lambda m: _int_to_hinglish_words(int(m.group(0))), out)
    return re.sub(r"\s+", " ", out).strip()


def _fix_xtts_hindi_pronunciation(text: str) -> str:
    out = _expand_numbers_for_xtts(text or "")
    for src, dst in _XTTS_HINGLISH_FIXES:
        out = out.replace(src, dst)
    # Prevent double halants
    out = out.replace("््", "्")
    return out


def prepare_tts_text(scene: ReelScene) -> str:
    """Prefers natural Devanagari/Hinglish `spoken_tts` when present so pronunciation is crisp."""
    raw = (scene.spoken_tts or scene.narration or "").strip()
    txt = re.sub(r"\[[^\]]+\]", "", raw)
    txt = re.sub(r"[🔥⚡🏏🤯👇🚀💥🎯🔒]", "", txt)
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
    voice_pacing: str = "balanced",
    script_archetype: str = "standard_explainer",
    key_offset: int = 0,
    locked_model: Optional[List[str]] = None,
    tts_state: Optional[Dict[str, object]] = None,
) -> bool:
    """Synthesizes ultra-human expressive Hinglish speech via Google Gemini Native Audio TTS."""
    keys = _get_gemini_keys()
    if not keys:
        return False

    profile = PACING_PROFILES.get(voice_pacing, PACING_PROFILES["balanced"])
    atempo = float(profile["atempo"])
    pacing_cue = str(profile["style_cue"])

    archetype_hint = {
        "deadpan_sarcasm": "Use subtle dry irony and deliberate pause before the punchline.",
        "four_vs_one_mystery": "Build mystery like a viral cricket trivia countdown before the big reveal.",
        "stat_ladder_reveal": "Deliver each stat clue cleanly like a tight ladder leading to one unforgettable name.",
        "over_by_over_story": "Narrate like live tension unfolding ball-by-ball with vivid storytelling energy.",
        "strawman_flip": "State the popular myth calmly, then flip it with crisp authority on the real numbers.",
    }.get(script_archetype, "Deliver crisp, punchy Hinglish cricket storytelling with natural human emphasis.")

    mood_cue = {
        "hype": "high-energy, punchy",
        "suspense": "intriguing, dramatic",
        "triumph": "passionate, confident",
        "debate": "sharp, conversational",
    }.get(mood, "energetic, conversational")

    prompt = (
        f"You are a steady, confident young Indian male sports presenter ({mood_cue}; {pacing_cue}) with a clear baritone male voice. "
        "Maintain the EXACT same baritone male timbre, pitch, volume, and studio mic tone on every single line with zero voice shifts. "
        f"{archetype_hint} Respect '...' as a brief natural pause for dramatic effect. "
        f"Read ONLY the exact text below aloud:\n{text}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "temperature": 0.15,
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": GEMINI_VOICE_NAME,
                    }
                }
            },
        },
    }

    state = tts_state if isinstance(tts_state, dict) else {}
    if state.get("gemini_disabled"):
        return False
    dead_models = state.setdefault("dead_models", set())
    dead_keys = state.setdefault("dead_keys", set())

    # Prefer locked model from Scene 1 so timbre stays 100% consistent across all scenes
    models_to_try = [m for m in GEMINI_TTS_MODELS if m not in dead_models]
    if locked_model and locked_model[0] in models_to_try:
        models_to_try = [locked_model[0]] + [m for m in models_to_try if m != locked_model[0]]

    attempts = 0
    max_attempts = 4
    for model in models_to_try:
        for i in range(len(keys)):
            if attempts >= max_attempts:
                break
            api_key = keys[(key_offset + i) % len(keys)]
            if api_key in dead_keys:
                continue
            attempts += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            try:
                r = requests.post(url, json=payload, timeout=(8, 18))
                if r.status_code in (400, 404):
                    dead_models.add(model)
                    print(f"[REEL] Gemini TTS model {model} returned HTTP {r.status_code} — skipping model", flush=True)
                    break
                if r.status_code in (401, 403, 429):
                    dead_keys.add(api_key)
                    print(f"[REEL] Gemini TTS key #{(key_offset + i) % len(keys) + 1} hit HTTP {r.status_code} — skipping key", flush=True)
                    continue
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

                af_chain = f"silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,atempo={atempo:.2f}"
                if "pcm" in mime_type.lower() or "l16" in mime_type.lower() or not mime_type:
                    m_rate = re.search(r"rate=(\d+)", mime_type)
                    rate = m_rate.group(1) if m_rate else "24000"
                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-f", "s16le", "-ar", rate, "-ac", "1",
                            "-i", str(raw_file),
                            "-af", af_chain,
                            "-b:a", "192k", str(out_mp3),
                        ],
                        check=True,
                        capture_output=True,
                    )
                else:
                    subprocess.run(
                        [
                            "ffmpeg", "-y", "-i", str(raw_file),
                            "-af", af_chain,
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
            except Exception as exc:
                print(f"[REEL] Gemini TTS timeout/error on {model}: {str(exc)[:80]}", flush=True)
                continue
    # Circuit-breaker: if Gemini TTS failed across all allowed attempts, disable it for remaining scenes
    state["gemini_disabled"] = True
    print("[REEL] Gemini TTS unavailable/rate-limited — switching remaining scenes directly to fast fallback", flush=True)
    return False


def _synth_sarvam_tts(text: str, out_mp3: Path, voice_pacing: str = "balanced") -> bool:
    """Optional Tier 2: Sarvam.ai Bulbul v2 native Indian Hinglish voice (if SARVAM_API_KEY is set)."""
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        return False
    pace = float(PACING_PROFILES.get(voice_pacing, PACING_PROFILES["balanced"])["sarvam_pace"])
    try:
        r = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
            json={
                "inputs": [text[:480]],
                "target_language_code": "hi-IN",
                "speaker": os.environ.get("SARVAM_SPEAKER", "abhilash"),
                "model": "bulbul:v2",
                "pace": pace,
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


async def _synth_edge_fallback(
    text: str,
    out_mp3: Path,
    voice_pacing: str = "balanced",
    roman_text: str = "",
) -> None:
    import edge_tts  # type: ignore

    rate_str = str(PACING_PROFILES.get(voice_pacing, PACING_PROFILES["balanced"])["edge_rate"])
    # Clean zero-width/emoji/smart-quote characters that cause Edge TTS NoAudioReceived
    clean_primary = re.sub(r"[\u200b-\u200f\u202a-\u202e*#_`~]+", " ", (text or "").strip())
    clean_primary = re.sub(r"\s+", " ", clean_primary).strip()
    clean_roman = re.sub(r"[\u200b-\u200f\u202a-\u202e*#_`~]+", " ", (roman_text or "").strip())
    clean_roman = re.sub(r"[^\x20-\x7E]+", " ", clean_roman)
    clean_roman = re.sub(r"\s+", " ", clean_roman).strip()
    english_safe = clean_roman or re.sub(r"[^\x20-\x7E]+", " ", clean_primary).strip() or "Cricket update."

    attempts = [
        (clean_primary, HINGLISH_FALLBACK_VOICE, rate_str, "+2Hz"),
        (clean_primary, "hi-IN-SwaraNeural", rate_str, "+0Hz"),
        (english_safe, ENGLISH_FALLBACK_VOICE, "+8%", "+0Hz"),
        (english_safe, "en-US-ChristopherNeural", "+6%", "+0Hz"),
    ]
    last_err: Optional[Exception] = None
    for txt, voice, rate, pitch in attempts:
        if not txt:
            continue
        for retry in range(2):
            try:
                comm = edge_tts.Communicate(text=txt, voice=voice, rate=rate, pitch=pitch)
                await comm.save(str(out_mp3))
                if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                    return
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(0.8 * (retry + 1))
    if last_err:
        raise last_err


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



def _normalize_voice_ref_url(raw_url: str) -> str:
    """Converts Google Drive / Dropbox share links into direct-download URLs."""
    url = (raw_url or "").strip()
    if not url:
        return ""
    m = re.search(r"drive\.google\.com/file/d/([A-Za-z0-9_-]+)", url)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    m2 = re.search(r"drive\.google\.com/open\?id=([A-Za-z0-9_-]+)", url)
    if m2:
        return f"https://drive.google.com/uc?export=download&id={m2.group(1)}"
    if "dropbox.com" in url and "dl=0" in url:
        return url.replace("dl=0", "dl=1")
    return url


def _prepare_xtts_reference_wav(work_dir: Path) -> Optional[Path]:
    """Downloads the private VOICE_REF_URL sample (MP3/M4A/WAV) to a temp folder and converts
    it to clean mono 22.05kHz PCM WAV for Coqui XTTS-v2 voice cloning."""
    raw_url = os.environ.get("VOICE_REF_URL", "").strip()
    if not raw_url:
        return None
    dl_url = _normalize_voice_ref_url(raw_url)
    raw_file = work_dir / "_tmp_voice_ref_raw"
    ref_wav = work_dir / "_tmp_voice_ref_22k.wav"
    try:
        r = requests.get(dl_url, timeout=25, allow_redirects=True)
        if r.status_code != 200 or len(r.content) < 4000:
            print(f"[REEL] VOICE_REF_URL download failed (status={r.status_code}, bytes={len(r.content)})", flush=True)
            return None
        # Guard against HTML error/virus-scan pages
        if r.content[:64].lstrip().startswith((b"<!DOCTYPE", b"<html", b"<HTML")):
            print("[REEL] VOICE_REF_URL returned HTML instead of audio — check direct download link.", flush=True)
            return None
        raw_file.write_bytes(r.content)
        conv = subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_file), "-ac", "1", "-ar", "22050", "-t", "28", str(ref_wav)],
            capture_output=True,
            timeout=30,
        )
        raw_file.unlink(missing_ok=True)
        if conv.returncode == 0 and ref_wav.exists() and ref_wav.stat().st_size > 4000:
            return ref_wav
    except Exception as exc:
        print(f"[REEL] VOICE_REF_URL prep skipped ({type(exc).__name__}): {exc}", flush=True)
    return None


def _synth_xtts_voice_clone(
    text: str,
    out_mp3: Path,
    ref_wav: Optional[Path],
    tts_state: Dict[str, object],
    voice_pacing: str = "balanced",
) -> bool:
    """Tier 0 ₹0/month open-source Coqui XTTS-v2 voice clone (runs only when VOICE_REF_URL is set)."""
    if not ref_wav or not ref_wav.exists() or tts_state.get("xtts_disabled"):
        return False
    try:
        os.environ.setdefault("COQUI_TOS_AGREED", "1")
        model = tts_state.get("_xtts_model")
        if model is None:
            from TTS.api import TTS  # type: ignore
            print("[REEL] Loading Coqui XTTS-v2 voice clone model...", flush=True)
            model = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
            tts_state["_xtts_model"] = model
        tmp_wav = out_mp3.with_suffix(".xtts.wav")
        xtts_text = _fix_xtts_hindi_pronunciation(text)
        # Retry once on cleaned text if a single scene hits a transient XTTS tokenizer quirk
        last_err: Optional[Exception] = None
        for attempt_txt in (xtts_text, re.sub(r"[^\w\s\u0900-\u097F.,?!'-]+", " ", xtts_text).strip()):
            if not attempt_txt:
                continue
            try:
                try:
                    model.tts_to_file(
                        text=attempt_txt,
                        speaker_wav=str(ref_wav),
                        language="hi",
                        file_path=str(tmp_wav),
                    )
                except (TypeError, NotImplementedError):
                    model.tts_to_file(
                        text=attempt_txt,
                        speaker_wav=str(ref_wav),
                        language="hi",
                        split_sentences=False,
                        file_path=str(tmp_wav),
                    )
                if tmp_wav.exists() and tmp_wav.stat().st_size >= 1000:
                    last_err = None
                    break
            except Exception as exc:
                last_err = exc
                continue
        if last_err is not None and (not tmp_wav.exists() or tmp_wav.stat().st_size < 1000):
            raise last_err
        if not tmp_wav.exists() or tmp_wav.stat().st_size < 1000:
            return False
        # XTTS-v2 defaults to a slow cadence on Hindi/Hinglish; apply crisp pitch-preserving tempo + dead-air trim
        xtts_tempo_map = {
            "breaking_news": 1.24,
            "high_energy": 1.24,
            "metronomic_ladder": 1.20,
            "balanced": 1.20,
            "documentary_slow": 1.15,
        }
        xtts_tempo = xtts_tempo_map.get(voice_pacing, 1.20)
        af_chain = (
            "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB"
            ":stop_periods=-1:stop_duration=0.28:stop_threshold=-45dB,"
            f"atempo={xtts_tempo:.2f}"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_wav), "-af", af_chain, "-ar", "44100", "-ac", "2", "-b:a", "192k", str(out_mp3)],
            check=True,
            capture_output=True,
            timeout=60,
        )
        tmp_wav.unlink(missing_ok=True)
        return out_mp3.exists() and out_mp3.stat().st_size > 1000
    except Exception as exc:
        print(f"[REEL] XTTS-v2 unavailable ({type(exc).__name__}: {exc}) — falling back to Gemini/Edge TTS.", flush=True)
        tts_state["xtts_disabled"] = True
        return False


def produce_mastered_voiceover(
    scenes: List[ReelScene],
    work_dir: Path,
    bgm_mood: str = "debate",
    voice_pacing: str = "balanced",
    script_archetype: str = "standard_explainer",
    reel_mode: str = "live_explainer",
    ending_style: str = "named_poll",
) -> Tuple[Path, List[float]]:
    """
    Synthesizes per-scene human-like Hinglish voiceover clips (Gemini Native Audio TTS -> Sarvam -> ElevenLabs -> Edge),
    applies archetype-driven pacing & dramatic reveal breath pads, mixes subtle mood-matched BGM + scene transition SFX,
    and returns (mastered_audio_mp3, per_scene_durations).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    scene_mp3s: List[Path] = []
    durations: List[float] = []
    engine_used = "edge"

    # Differentiate voice pacing cleanly between Breaking News vs Evergreen History
    if reel_mode == "live_explainer" and voice_pacing in ("documentary_slow", "balanced"):
        voice_pacing = "breaking_news"
    elif reel_mode == "evergreen_history" and voice_pacing == "breaking_news":
        voice_pacing = "documentary_slow"
    profile = PACING_PROFILES.get(voice_pacing, PACING_PROFILES["balanced"])
    base_pad_sec = float(profile["pad_sec"])

    locked_model: List[str] = []
    tts_state: Dict[str, object] = {}
    voice_ref_wav = _prepare_xtts_reference_wav(work_dir)
    for idx, scene in enumerate(scenes):
        spoken = prepare_tts_text(scene)
        mp3_path = work_dir / f"vo_scene_{scene.scene_number:02d}.mp3"
        print(f"[REEL] Synthesizing VO scene {idx + 1}/{len(scenes)}...", flush=True)

        ok = False
        if _synth_xtts_voice_clone(spoken, mp3_path, voice_ref_wav, tts_state, voice_pacing=voice_pacing):
            ok = True
            engine_used = "coqui-xtts-v2 (custom voice clone)"
            tts_state["_xtts_used_count"] = int(tts_state.get("_xtts_used_count", 0)) + 1
        elif _synth_gemini_native_tts(
            spoken,
            mp3_path,
            mood=bgm_mood,
            voice_pacing=voice_pacing,
            script_archetype=script_archetype,
            key_offset=0,
            locked_model=locked_model,
            tts_state=tts_state,
        ):
            ok = True
            engine_used = f"gemini-tts ({GEMINI_VOICE_NAME})"
        elif _synth_sarvam_tts(spoken, mp3_path, voice_pacing=voice_pacing):
            ok = True
            engine_used = "sarvam-bulbul-v2"
        elif _synth_elevenlabs_tts(spoken, mp3_path):
            ok = True
            engine_used = "elevenlabs-v2"

        if not ok:
            asyncio.run(_synth_edge_fallback(spoken, mp3_path, voice_pacing=voice_pacing, roman_text=scene.narration))
            engine_used = "edge-tts-fallback"

        scene_mp3s.append(mp3_path)

    # Single-Voice Lock: if XTTS succeeded on early scenes but failed mid-reel, re-synth ALL scenes with Edge fallback so voice NEVER switches mid-video!
    if tts_state.get("xtts_disabled") and tts_state.get("_xtts_used_count", 0) > 0:
        print("[REEL] XTTS failed mid-reel — re-synthesizing all scenes with uniform fallback voice (zero mid-video voice switch!)", flush=True)
        for scene, mp3_path in zip(scenes, scene_mp3s):
            spoken_fb = _fix_xtts_hindi_pronunciation(prepare_tts_text(scene))
            asyncio.run(_synth_edge_fallback(spoken_fb, mp3_path, voice_pacing=voice_pacing, roman_text=scene.narration))
        engine_used = "edge-tts-fallback (uniform)"

    if voice_ref_wav and voice_ref_wav.exists():
        voice_ref_wav.unlink(missing_ok=True)
    print(
        f"[REEL] Voiceover synthesized {len(scenes)} Hinglish scenes via {engine_used} "
        f"(pacing={voice_pacing}, archetype={script_archetype})",
        flush=True,
    )

    # Normalize to 44.1kHz stereo WAV + trim dead silence cleanly with archetype-aware breath pad
    concat_list = work_dir / "vo_concat.txt"
    norm_wavs: List[Path] = []
    for i, (scene, p) in enumerate(zip(scenes, scene_mp3s)):
        nw = work_dir / f"vo_norm_{i:02d}.wav"
        # Add slightly longer suspense beat before a locked/mystery reveal scene
        next_is_reveal = (i + 1 < len(scenes)) and (
            scenes[i + 1].visual_type in ("locked_reveal_card", "pixel_mystery_reveal")
            or scenes[i + 1].reveal_locked
        )
        pad_dur = 0.22 if next_is_reveal else base_pad_sec
        # Keep EVERY scene at one uniform speed (zero mid-video speed-up) and NEVER chop sentence tails
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(p),
                    "-af", (
                        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-46dB"
                        f",apad=pad_dur={pad_dur:.2f}"
                    ),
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

    # Batch 2 Upgrade: Optional 2.8s music-takeover swell outro on emotional/revenge stories
    outro_swell_sec = 2.8 if ending_style == "music_swell_outro" else 0.0
    if outro_swell_sec > 0.0 and durations:
        durations[-1] = round(durations[-1] + outro_swell_sec, 2)
    total_sec = sum(durations)
    bgm_wav = work_dir / "bgm_bed.wav"
    sfx_wav = work_dir / "whoosh_sfx.wav"
    has_bgm = _generate_procedural_bgm(total_sec + 0.5, bgm_mood, bgm_wav)
    has_sfx = _generate_transition_sfx(sfx_wav)

    if has_bgm:
        try:
            cmd = ["ffmpeg", "-y", "-i", str(vo_clean), "-i", str(bgm_wav)]
            # Batch 2 Dynamic BGM Arc:
            # 1) Brief 0.35s silence drop right before Scene 1 hook punchline
            # 2) Subtle crescendo in final 35% of the reel
            # 3) Full-volume emotional music swell during outro_swell_sec if ending_style == 'music_swell_outro'
            s1_end = max(1.6, float(durations[0]) if durations else 3.2)
            dip_start = max(0.8, s1_end - 0.55)
            dip_end = max(dip_start + 0.30, s1_end - 0.18)
            climax_t = max(s1_end + 1.0, total_sec * 0.65)
            vo_end_t = max(2.0, total_sec - outro_swell_sec)
            if outro_swell_sec > 0.0:
                bgm_vol_expr = (
                    f"if(between(t,{dip_start:.2f},{dip_end:.2f}),0.08,"
                    f"if(gte(t,{vo_end_t:.2f}),1.18,"
                    f"if(gte(t,{climax_t:.2f}),0.78,0.62)))"
                )
            else:
                bgm_vol_expr = (
                    f"if(between(t,{dip_start:.2f},{dip_end:.2f}),0.08,"
                    f"if(gte(t,{climax_t:.2f}),0.76,0.62))"
                )
            vo_filter = f"[0:a]apad=pad_dur={outro_swell_sec:.2f},volume=1.0[vo]" if outro_swell_sec > 0.0 else "[0:a]volume=1.0[vo]"
            filter_parts = [
                vo_filter,
                f"[1:a]atrim=0:{total_sec:.2f},volume='{bgm_vol_expr}':eval=frame,afade=t=out:st={max(1.0, total_sec - 0.9):.2f}:d=0.9[bgm]",
            ]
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
                + "loudnorm=I=-15.5:TP=-1.2:LRA=8[out]"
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
