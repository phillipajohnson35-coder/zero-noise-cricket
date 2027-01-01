"""
Zero Noise Cricket v2.0 — Dept 3B: Human-Like Hinglish Voiceover Artist & Audio Mastering
Strict 3-Voice Gemini Native Audio TTS Engine (₹0/month, Zero Credit Card):
  Locked Gemini Native Audio TTS voice priority: #1 Achird -> #2 Orus -> #3 Fenrir
  across GEMINI_API_KEYS + 3 Gemini TTS models (gemini-2.5-flash-preview-tts,
  gemini-3.1-flash-tts-preview, gemini-2.5-pro-preview-tts) with fast-fail
  model circuit breaker (2 consecutive timeouts -> immediate model switch) and
  ZERO robotic MadhurNeural / Edge TTS fallback.

Also mixes a subtle, 100% copyright-free procedural mood BGM bed + soft scene-cut SFX and
masters the final audio to broadcast -14 LUFS.
"""

from __future__ import annotations

import asyncio
import base64
import os
import re
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

from core.schemas import ReelScene


CRICKET_PHONETIC_MAP = {
    r"@zeronoisecricket": "जीरो नॉइज़ क्रिकेट",
    r"\bage\b": "एज",
    r"\barchives?\b": "आर्काइव्स",
    r"\bdaily\b": "डेली",
    r"\blegendary\b": "लेजेंडरी",
    r"\bbatsman\b": "बैट्समैन",
    r"\bbatsmen\b": "बैट्समैन",
    r"\bsingle[- ]digit\b": "सिंगल डिजिट",
    r"\bcareer\b": "करियर",
    r"\bparticular\b": "पर्टिकुलर",
    r"\bmodern\b": "मॉडर्न",
    r"\brecord\b": "रिकॉर्ड",
    r"\bdominance\b": "डॉमिनेन्स",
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
    r"\bBazball\b": "बैज़बॉल",
    r"\bAshes\b": "ऐशेज़",
    r"\bHeadingley\b": "हेडिंग्ले",
    r"\bLord'?s\b": "लॉर्ड्स",
    r"\bGabba\b": "गाबा",
    r"\bYorker\b": "यॉर्कर",
    r"\bClutch\b": "क्लच",
    r"\bAura\b": "ऑरा",
    r"\bHarsha\s+Bhogle\b": "हर्षा भोगले",
    r"\bShubh?man\s+Gill\b": "शुभमन गिल",
    r"\bShubh?man\b": "शुभमन",
    r"शुभम\s+गिल": "शुभमन गिल",
    r"शुबमन": "शुभमन",
    r"\bShreyas\s+Iyer\b": "श्रेयस अय्यर",
    r"\bSuryakumar\s+Yadav\b": "सूर्यकुमार यादव",
    r"\bSanju\s+Samson\b": "संजू सैमसन",
    r"\bRishabh\s+Pant\b": "ऋषभ पंत",
    r"\bYashasvi\s+Jaiswal\b": "यशस्वी जायसवाल",
    r"\bJasprit\s+Bumrah\b": "जसप्रीत बुमराह",
    r"सेंचुरी\s+बनाया": "सेंचुरी बनाई",
    r"ट्रिपल\s+सेंचुरी\s+बनाया": "ट्रिपल सेंचुरी बनाई",
    r"\bbolari\b": "बॉलिंग",
    r"बॉलरी": "बॉलिंग",
    r"बोलरी": "बॉलिंग",
    r"\bHarsha\b": "हर्षा",
    r"\bVaibhav\s+Sooryavanshi\b": "वैभव सूर्यवंशी",
    r"\bchudve\b": "चौदह",
}

GEMINI_TTS_MODELS = [
    "gemini-2.5-flash-preview-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-pro-preview-tts",
]
GEMINI_DEFAULT_VOICES: List[str] = ["Achird", "Orus", "Fenrir"]
_env_gemini_voice = os.environ.get("GEMINI_TTS_VOICE", "").strip()
GEMINI_VOICE_PRIORITY: List[str] = (
    [_env_gemini_voice] + [v for v in GEMINI_DEFAULT_VOICES if v.lower() != _env_gemini_voice.lower()]
    if _env_gemini_voice
    else list(GEMINI_DEFAULT_VOICES)
)
GEMINI_VOICE_NAME = GEMINI_VOICE_PRIORITY[0]
HINGLISH_FALLBACK_VOICE = "hi-IN-MadhurNeural"
ENGLISH_FALLBACK_VOICE = "en-IN-PrabhatNeural"

PACING_PROFILES: Dict[str, Dict[str, object]] = {
    "breaking_news": {
        "atempo": 1.03,
        "edge_rate": "+4%",
        "sarvam_pace": 1.03,
        "pad_sec": 0.22,
        "style_cue": "crisp, natural young Indian male breaking cricket news creator speaking with calm confident clarity and unhurried diction",
    },
    "documentary_slow": {
        "atempo": 1.00,
        "edge_rate": "+0%",
        "sarvam_pace": 1.00,
        "pad_sec": 0.26,
        "style_cue": "warm, engaging young Indian male cricket history storyteller speaking smoothly and clearly at a natural relaxed storytelling pace",
    },
    "metronomic_ladder": {
        "atempo": 1.04,
        "edge_rate": "+4%",
        "sarvam_pace": 1.04,
        "pad_sec": 0.20,
        "style_cue": "sharp, clear young Indian male cricket stats creator delivering clues at a crisp, punchy conversational pace",
    },
    "high_energy": {
        "atempo": 1.06,
        "edge_rate": "+6%",
        "sarvam_pace": 1.06,
        "pad_sec": 0.18,
        "style_cue": "energetic, expressive young Indian male cricket Reels creator speaking clearly at an upbeat, punchy creator cadence without rushing",
    },
    "balanced": {
        "atempo": 1.03,
        "edge_rate": "+3%",
        "sarvam_pace": 1.03,
        "pad_sec": 0.20,
        "style_cue": "confident, natural young Indian male cricket YouTuber with smooth, unhurried conversational Hinglish flow",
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
    raw = re.sub(r"\bउत्तर\s*[:\-–]?", "सही जवाब है ", raw)
    raw = raw.replace("दशमलव", "पॉइंट")
    raw = re.sub(r"(?<!\d)(\d+)\.(\d+)(?!\d)", r"\1 पॉइंट \2", raw)
    raw = (
        raw.replace("कप्तानी", "कैप्टेंसी")
        .replace("पुनरागमन", "कमबैक")
        .replace("दुर्घटना", "एक्सीडेंट")
        .replace("बाज़बॉल", "बैज़बॉल")
        .replace("बाजबॉल", "बैज़बॉल")
        .replace("बाज बॉल", "बैज़बॉल")
        .replace("बाज़ बॉल", "बैज़बॉल")
        .replace("आक्रामक", "अग्रैसिव")
        .replace("गेंदबाज़", "बॉलर")
        .replace("गेंदबाज", "बॉलर")
        .replace("हर्ष भोगले", "हर्षा भोगले")
        .replace("हर्ष ", "हर्षा ")
    )
    txt = re.sub(r"\[[^\]]+\]", "", raw)
    txt = re.sub(r"[🔥⚡🏏🤯👇🚀💥🎯🔒]", "", txt)
    for pat, repl in CRICKET_PHONETIC_MAP.items():
        txt = re.sub(pat, repl, txt, flags=re.IGNORECASE)
    # Pronounce 'GOAT' as a word ('goat' / 'गोट') instead of spelling out G-O-A-T letter-by-letter
    txt = re.sub(r"\bG\.?O\.?A\.?T\.?\b", "गोट" if re.search(r"[\u0900-\u097F]", txt) else "goat", txt)
    txt = re.sub(r"स्टेट[\s-]*वाइज", "स्टैट-वाइज", txt)
    txt = re.sub(r"\bstat[- ]wise\b", "स्टैट-वाइज" if re.search(r"[\u0900-\u097F]", txt) else "stat-wise", txt, flags=re.IGNORECASE)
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
    forced_voice: Optional[str] = None,
) -> bool:
    """Synthesizes ultra-human expressive Hinglish speech via Google Gemini Native Audio TTS."""
    keys = _get_gemini_keys()
    if not keys:
        return False

    profile = PACING_PROFILES.get(voice_pacing, PACING_PROFILES["balanced"])
    atempo = float(profile["atempo"])
    pacing_cue = str(profile["style_cue"])

    archetype_hint = {
        "deadpan_sarcasm": "Use sharp dry comedy, playful sarcasm, and a crisp comedic beat before the punchline.",
        "reverse_psych_praise": "Start with mock-serious playful disbelief, then flip into impressed, energetic punchy praise.",
        "four_vs_one_mystery": "Build thriller-level suspense like a viral cricket mystery before dropping the big reveal.",
        "three_hint_quiz": "Sound like an exciting, charismatic quiz host building real suspense on each clue.",
        "stat_ladder_reveal": "Deliver each stat clue with rising tension like a thriller countdown leading to one unforgettable name.",
        "over_by_over_story": "Narrate like a nail-biting live thriller unfolding ball-by-ball with rising drama and goosebumps.",
        "revenge_comeback_arc": "Start tense and cinematic during the setback, then swell with goosebumps pride on the comeback payoff.",
        "strawman_flip": "State the popular myth with playful skepticism, then flip it dramatically with crisp authority.",
    }.get(script_archetype, "Deliver dramatic, expressive Hinglish cricket storytelling with real suspense, punchy emphasis, and zero robotic flatness.")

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

    state = tts_state if isinstance(tts_state, dict) else {}
    if state.get("gemini_disabled"):
        return False
    dead_models = state.setdefault("dead_models", set())
    dead_keys = state.setdefault("dead_keys", set())
    dead_voices = state.setdefault("dead_voices", set())
    cooldown_keys: Dict[str, float] = state.setdefault("cooldown_keys", {})
    cooldown_models: Dict[str, float] = state.setdefault("cooldown_models", {})
    deadline_ts = float(state.get("deadline_ts") or 0.0)

    # Strict Single-Voice Lock: when forced_voice is passed by the all-or-nothing waterfall, use ONLY that voice
    if forced_voice:
        if forced_voice in dead_voices:
            return False
        voices_to_try = [forced_voice]
    else:
        locked_voice = str(state.get("locked_voice") or "").strip()
        if locked_voice and locked_voice not in dead_voices:
            voices_to_try = [locked_voice]
        else:
            voices_to_try = [v for v in GEMINI_VOICE_PRIORITY if v not in dead_voices]

    now = time.time()
    models_to_try = [m for m in GEMINI_TTS_MODELS if m not in dead_models and cooldown_models.get(m, 0.0) <= now]
    if not models_to_try:
        # If all models are on brief timeout cooldown, try the least-recently-cooled models
        models_to_try = [m for m in GEMINI_TTS_MODELS if m not in dead_models]
    if locked_model and locked_model[0] in models_to_try:
        models_to_try = [locked_model[0]] + [m for m in models_to_try if m != locked_model[0]]

    attempts = 0
    max_attempts = min(10, max(6, len(keys) * max(1, len(models_to_try))))
    for voice_name in voices_to_try:
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "temperature": 0.05,
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {
                            "voiceName": voice_name,
                        }
                    }
                },
            },
        }
        for model in models_to_try:
            if model in dead_models:
                continue
            if deadline_ts and time.time() >= deadline_ts:
                print(f"[REEL] Gemini TTS wall-clock budget reached for voice={voice_name}.", flush=True)
                return False
            consec_model_timeouts = 0
            for i in range(len(keys)):
                if attempts >= max_attempts:
                    break
                if deadline_ts and time.time() >= deadline_ts:
                    return False
                api_key = keys[(key_offset + i) % len(keys)]
                if api_key in dead_keys:
                    continue
                if cooldown_keys.get(api_key, 0.0) > time.time():
                    continue
                attempts += 1
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                try:
                    r = requests.post(url, json=payload, timeout=(8, 22))
                    if r.status_code == 404:
                        dead_models.add(model)
                        print(f"[REEL] Gemini TTS model {model} returned HTTP 404 — skipping model", flush=True)
                        break
                    if r.status_code == 400:
                        err_txt = (r.text or "").lower()
                        if "voice" in err_txt or "voicename" in err_txt:
                            dead_voices.add(voice_name)
                            print(f"[REEL] Gemini TTS voice {voice_name} rejected (HTTP 400) — trying next priority voice", flush=True)
                            break
                        dead_models.add(model)
                        print(f"[REEL] Gemini TTS model {model} returned HTTP 400 — skipping model", flush=True)
                        break
                    if r.status_code in (401, 403):
                        dead_keys.add(api_key)
                        print(f"[REEL] Gemini TTS key #{(key_offset + i) % len(keys) + 1} invalid (HTTP {r.status_code}) — disabling key", flush=True)
                        continue
                    if r.status_code == 429:
                        cooldown_keys[api_key] = time.time() + 35.0
                        print(f"[REEL] Gemini TTS key #{(key_offset + i) % len(keys) + 1} hit HTTP 429 — 35s cooldown, rotating key", flush=True)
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
                        state["locked_voice"] = voice_name
                        state["_gemini_used_count"] = int(state.get("_gemini_used_count", 0)) + 1
                        return True
                except Exception as exc:
                    consec_model_timeouts += 1
                    print(f"[REEL] Gemini TTS timeout/error on {model} ({voice_name}): {str(exc)[:80]}", flush=True)
                    if consec_model_timeouts >= 2:
                        cooldown_models[model] = time.time() + 90.0
                        print(f"[REEL] Model {model} timed out 2x in a row — switching immediately to next Gemini TTS model!", flush=True)
                        break
                    continue
            if voice_name in dead_voices:
                break
    if not forced_voice:
        state["gemini_disabled"] = True
    print(f"[REEL] Gemini TTS failed for voice={forced_voice or GEMINI_VOICE_NAME} — triggering clean full-Reel fallback.", flush=True)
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
    """Synthesizes a rich, copyright-free cinematic & emotional BGM bed purely via FFmpeg (v2.0 ₹0/mo)."""
    dur = max(5.0, total_sec + 0.5)
    # Multi-harmonic detuned chordal pads + rhythmic sub-bass heartbeat + subtle upper shimmer
    mood_exprs = {
        "suspense": (
            "0.22*sin(2*PI*55*t)*(0.55+0.45*sin(2*PI*1.25*t))"
            "+0.12*sin(2*PI*82.41*t)*(0.5+0.5*sin(2*PI*0.625*t))"
            "+0.09*sin(2*PI*110.0*t)*exp(-2.2*mod(t,1.0))"
            "+0.06*sin(2*PI*164.81*t)*(0.4+0.6*sin(2*PI*0.25*t))"
            "+0.05*sin(2*PI*220.5*t)*exp(-3.5*mod(t,0.5))"
        ),
        "hype": (
            "0.26*sin(2*PI*65.41*t)*exp(-4.2*mod(t,0.5))"
            "+0.15*sin(2*PI*130.81*t)*exp(-5.5*mod(t,0.25))"
            "+0.10*sin(2*PI*196.0*t)*(0.5+0.5*sin(2*PI*2.0*t))"
            "+0.07*sin(2*PI*261.63*t)*exp(-4.0*mod(t,0.5))"
            "+0.05*sin(2*PI*329.63*t)*(0.4+0.6*sin(2*PI*1.0*t))"
        ),
        "triumph": (
            "0.22*sin(2*PI*73.42*t)*(0.7+0.3*sin(2*PI*0.8*t))"
            "+0.15*sin(2*PI*146.83*t)*(0.6+0.4*sin(2*PI*0.4*t))"
            "+0.11*sin(2*PI*185.0*t)*(0.55+0.45*sin(2*PI*0.25*t))"
            "+0.09*sin(2*PI*220.0*t)*exp(-2.0*mod(t,1.0))"
            "+0.06*sin(2*PI*293.66*t)*(0.5+0.5*sin(2*PI*0.5*t))"
        ),
        "emotional": (
            "0.22*sin(2*PI*65.41*t)*(0.72+0.28*sin(2*PI*0.35*t))"
            "+0.16*sin(2*PI*130.81*t)*(0.65+0.35*sin(2*PI*0.22*t))"
            "+0.12*sin(2*PI*155.56*t)*(0.6+0.4*sin(2*PI*0.18*t))"
            "+0.09*sin(2*PI*196.0*t)*(0.55+0.45*sin(2*PI*0.3*t))"
            "+0.06*sin(2*PI*261.63*t)*exp(-1.4*mod(t,2.0))"
        ),
        "debate": (
            "0.22*sin(2*PI*61.74*t)*exp(-3.5*mod(t,0.5))"
            "+0.13*sin(2*PI*123.47*t)*(0.6+0.4*sin(2*PI*1.5*t))"
            "+0.09*sin(2*PI*185.0*t)*exp(-3.8*mod(t,1.0))"
            "+0.06*sin(2*PI*246.94*t)*(0.5+0.5*sin(2*PI*0.75*t))"
        ),
    }
    expr = mood_exprs.get(mood, mood_exprs["debate"])
    lp_freq = 780 if mood in ("emotional", "triumph") else 620
    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi",
                "-i", f"aevalsrc='{expr}':s=44100:d={dur:.2f}",
                "-af", f"lowpass=f={lp_freq},highpass=f=36,afade=t=in:st=0:d=0.65,afade=t=out:st={max(0.5, dur - 1.2):.2f}:d=1.2,volume=0.25",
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
                "-af", "lowpass=f=1200,volume=0.22",
                str(out_wav),
            ],
            check=True,
            capture_output=True,
        )
        return out_wav.exists() and out_wav.stat().st_size > 500
    except Exception:
        return False


def _generate_sfx_bank(work_dir: Path) -> Dict[str, Path]:
    """Synthesizes a 5-piece punchy viral SFX bank purely via FFmpeg (v2.0 ₹0/mo)."""
    bank: Dict[str, Path] = {}
    specs = {
        "whoosh": ("0.35*sin(2*PI*(240+420*t)*t)*exp(-14*t)", 0.18, "lowpass=f=1200,volume=0.22"),
        "bass_thud": ("0.65*sin(2*PI*(95-55*t)*t)*exp(-7.5*t)+0.25*sin(2*PI*48*t)*exp(-5.0*t)", 0.32, "lowpass=f=240,volume=0.34"),
        "red_x_stamp": ("0.55*sin(2*PI*(180-110*t)*t)*exp(-16*t)+0.28*sin(2*PI*520*t)*exp(-24*t)", 0.16, "lowpass=f=1800,volume=0.30"),
        "maiden_tick": ("0.40*sin(2*PI*1320*t)*exp(-42*t)+0.20*sin(2*PI*660*t)*exp(-30*t)", 0.08, "highpass=f=350,lowpass=f=2600,volume=0.24"),
        "whoosh_riser": ("0.32*sin(2*PI*(180+680*t)*t)*(t/0.36)*exp(-2.5*max(0,t-0.30))", 0.36, "lowpass=f=1600,volume=0.26"),
    }
    for name, (expr, dur, af) in specs.items():
        wav = work_dir / f"sfx_{name}.wav"
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi",
                    "-i", f"aevalsrc='{expr}':s=44100:d={dur:.2f}",
                    "-af", af,
                    str(wav),
                ],
                check=True,
                capture_output=True,
            )
            if wav.exists() and wav.stat().st_size > 400:
                bank[name] = wav
        except Exception:
            pass
    return bank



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

    # Strict Gemini 3-Voice Only Waterfall (ZERO MadhurNeural / Edge fallback!):
    # Priority: #1 Achird -> #2 Orus -> #3 Fenrir (up to 2 resilient passes with per-scene retry & cooldown).
    # If ANY scene still fails after retry, discard partial clips and re-record the ENTIRE Reel
    # from Scene 1 in the next Gemini studio voice so the video NEVER switches voices midway!
    voice_candidates: List[Tuple[str, str]] = [("gemini", v) for v in GEMINI_VOICE_PRIORITY]
    voice_candidates += [("gemini", v) for v in GEMINI_VOICE_PRIORITY]  # Pass 2 after transient congestion clears

    shared_dead_keys: set = set()
    shared_dead_models: set = set()
    shared_dead_voices: set = set()
    shared_cooldown_keys: Dict[str, float] = {}
    shared_cooldown_models: Dict[str, float] = {}
    tts_deadline_ts = time.time() + 240.0  # Hard 4-min TTS ceiling so GitHub Actions never hits job timeout

    for pass_idx, (provider, voice_label) in enumerate(voice_candidates):
        if time.time() >= tts_deadline_ts:
            print("[REEL] Reached 4-minute Gemini TTS budget ceiling — stopping retries cleanly.", flush=True)
            break
        if pass_idx == len(GEMINI_VOICE_PRIORITY):
            print("[REEL] Pass 1 hit transient Gemini TTS congestion — waiting 8s before Pass 2 (Achird -> Orus -> Fenrir)...", flush=True)
            shared_cooldown_keys.clear()
            shared_cooldown_models.clear()
            time.sleep(8.0)
        elif pass_idx > 0:
            time.sleep(2.5)
        attempt_mp3s: List[Path] = []
        locked_model: List[str] = []
        tts_state: Dict[str, object] = {
            "dead_keys": shared_dead_keys,
            "dead_models": shared_dead_models,
            "dead_voices": shared_dead_voices,
            "cooldown_keys": shared_cooldown_keys,
            "cooldown_models": shared_cooldown_models,
            "deadline_ts": tts_deadline_ts,
        }
        all_ok = True
        print(
            f"[REEL] Recording full Reel ({len(scenes)} scenes) in single locked voice: {provider}:{voice_label} (pass {1 if pass_idx < len(GEMINI_VOICE_PRIORITY) else 2})...",
            flush=True,
        )
        for idx, scene in enumerate(scenes):
            spoken = prepare_tts_text(scene)
            mp3_path = work_dir / f"vo_scene_{scene.scene_number:02d}.mp3"
            mp3_path.unlink(missing_ok=True)
            print(f"[REEL] Synthesizing VO scene {idx + 1}/{len(scenes)} ({provider}:{voice_label})...", flush=True)
            scene_ok = _synth_gemini_native_tts(
                spoken,
                mp3_path,
                mood=bgm_mood,
                voice_pacing=voice_pacing,
                script_archetype=script_archetype,
                key_offset=idx + pass_idx,
                locked_model=locked_model,
                tts_state=tts_state,
                forced_voice=voice_label,
            )
            if not scene_ok and idx > 0 and time.time() < tts_deadline_ts:
                # Save already-recorded scenes by giving this single scene one clean 5s retry on rotated keys!
                print(f"[REEL] Scene {idx + 1}/{len(scenes)} timed out in {voice_label} — waiting 5s for clean single-scene retry...", flush=True)
                time.sleep(5.0)
                scene_ok = _synth_gemini_native_tts(
                    spoken,
                    mp3_path,
                    mood=bgm_mood,
                    voice_pacing=voice_pacing,
                    script_archetype=script_archetype,
                    key_offset=idx + pass_idx + 2,
                    locked_model=locked_model,
                    tts_state=tts_state,
                    forced_voice=voice_label,
                )

            if not scene_ok:
                all_ok = False
                print(
                    f"[REEL] Voice {provider}:{voice_label} broke at scene {idx + 1}/{len(scenes)} — "
                    "discarding partial scenes and re-recording ENTIRE Reel in next Gemini voice!",
                    flush=True,
                )
                for p_old in attempt_mp3s:
                    p_old.unlink(missing_ok=True)
                mp3_path.unlink(missing_ok=True)
                break
            attempt_mp3s.append(mp3_path)
            if idx < len(scenes) - 1:
                # Faster inter-scene cadence for 10-20 fast-cut scenes (rotates across 6 GEMINI_API_KEYS)
                time.sleep(0.8 if len(scenes) >= 10 else 1.3)

        if all_ok and len(attempt_mp3s) == len(scenes):
            scene_mp3s = attempt_mp3s
            engine_used = f"{provider}-tts ({voice_label})"
            break

    if not scene_mp3s or len(scene_mp3s) != len(scenes):
        raise RuntimeError(
            "Gemini TTS (Achird -> Orus -> Fenrir) could not complete all scenes after 2 full passes; "
            "aborting instead of falling back to robotic MadhurNeural."
        )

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
        is_final_scene = (i == len(scenes) - 1)
        pad_dur = 0.68 if is_final_scene else (0.24 if next_is_reveal else base_pad_sec)
        # v2.0 Anti-Freeze Audio Trim: strip BOTH leading AND trailing Gemini TTS silence hallucinations
        # plus a generous word-count ceiling so a 10-word sentence NEVER stretches to 20-50s of dead air!
        _wc = max(4, len((scene.narration or "").split()))
        _max_vo_sec = max(8.0, min(14.5, _wc * 0.78 + 2.5))
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", str(p),
                    "-af", (
                        "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-46dB,"
                        "areverse,silenceremove=start_periods=1:start_silence=0.06:start_threshold=-40dB,areverse,"
                        f"atrim=0:{_max_vo_sec:.2f},apad=pad_dur={pad_dur:.2f}"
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
    sfx_bank = _generate_sfx_bank(work_dir)
    if "whoosh" not in sfx_bank:
        fallback_sfx = work_dir / "whoosh_sfx.wav"
        if _generate_transition_sfx(fallback_sfx):
            sfx_bank["whoosh"] = fallback_sfx
    has_bgm = _generate_procedural_bgm(total_sec + 0.5, bgm_mood, bgm_wav)

    if has_bgm:
        try:
            cmd = ["ffmpeg", "-y", "-i", str(vo_clean), "-i", str(bgm_wav)]
            # v2.0 Dynamic Emotional BGM Arc:
            # 1) Brief 0.35s silence drop right before Scene 1 hook punchline
            # 2) Emotional crescendo swell in final 35% of the reel
            # 3) Full-volume emotional music swell during outro_swell_sec if ending_style == 'music_swell_outro'
            s1_end = max(1.6, float(durations[0]) if durations else 3.2)
            dip_start = max(0.8, s1_end - 0.55)
            dip_end = max(dip_start + 0.30, s1_end - 0.18)
            climax_t = max(s1_end + 1.0, total_sec * 0.65)
            vo_end_t = max(2.0, total_sec - outro_swell_sec)
            # v2.0 Viral Audio Presence: +2.5 dB warmer cinematic BGM bed while keeping hook dip crisp
            if outro_swell_sec > 0.0:
                bgm_vol_expr = (
                    f"if(between(t,{dip_start:.2f},{dip_end:.2f}),0.08,"
                    f"if(gte(t,{vo_end_t:.2f}),1.38,"
                    f"if(gte(t,{climax_t:.2f}),0.98,0.78)))"
                )
            else:
                bgm_vol_expr = (
                    f"if(between(t,{dip_start:.2f},{dip_end:.2f}),0.08,"
                    f"if(gte(t,{climax_t:.2f}),0.96,0.78))"
                )
            vo_filter = f"[0:a]apad=pad_dur={outro_swell_sec:.2f},volume=1.0[vo]" if outro_swell_sec > 0.0 else "[0:a]volume=1.0[vo]"
            filter_parts = [
                vo_filter,
                f"[1:a]atrim=0:{total_sec:.2f},volume='{bgm_vol_expr}':eval=frame,afade=t=out:st={max(1.0, total_sec - 0.9):.2f}:d=0.9[bgm]",
            ]
            mix_inputs = ["[vo]", "[bgm]"]

            # Place context-matched punchy SFX on scene cuts (bass_thud, red_x_stamp, maiden_tick, whoosh_riser, whoosh)
            if sfx_bank and len(durations) > 1:
                cursor_ms = 0
                sfx_events: List[Tuple[int, Path]] = []
                for cut_idx, d in enumerate(durations[:-1], start=1):
                    cursor_ms += int(round(d * 1000))
                    nxt = scenes[cut_idx] if cut_idx < len(scenes) else None
                    cue = str(getattr(nxt, "sfx_cue", "") or "").strip().lower() if nxt else ""
                    nxt_vt = str(getattr(nxt, "visual_type", "") or "").strip().lower() if nxt else ""
                    if cue in sfx_bank:
                        picked_sfx = sfx_bank[cue]
                    elif nxt_vt == "legend_elimination_grid" or (nxt and getattr(nxt, "stamp_text", "")):
                        picked_sfx = sfx_bank.get("red_x_stamp") or sfx_bank.get("whoosh")
                    elif nxt_vt == "maiden_over_counter":
                        picked_sfx = sfx_bank.get("maiden_tick") or sfx_bank.get("whoosh")
                    elif nxt_vt in ("locked_reveal_card", "pixel_mystery_reveal"):
                        picked_sfx = sfx_bank.get("whoosh_riser") or sfx_bank.get("whoosh")
                    elif nxt_vt in ("full_bleed_cinematic", "split_top_bottom", "three_stack_collage") or cut_idx >= len(durations) - 2:
                        picked_sfx = sfx_bank.get("bass_thud") or sfx_bank.get("whoosh")
                    else:
                        picked_sfx = sfx_bank.get("whoosh")
                    if picked_sfx:
                        sfx_events.append((cursor_ms, picked_sfx))

                # Cap at 18 SFX overlays so FFmpeg amix stays fast & crisp
                for sfx_i, (delay_ms, sfx_path) in enumerate(sfx_events[:18], start=1):
                    cmd.extend(["-i", str(sfx_path)])
                    in_idx = sfx_i + 1
                    filter_parts.append(f"[{in_idx}:a]adelay={delay_ms}|{delay_ms}[sfx{sfx_i}]")
                    mix_inputs.append(f"[sfx{sfx_i}]")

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
