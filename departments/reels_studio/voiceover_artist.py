"""
Zero Noise Cricket v2.0 — Dept 3B: Hinglish Voiceover Artist & Procedural BGM/SFX Mastering Worker
Upgraded from stiff English to energetic Indian Hinglish narration:
  1. Uses hi-IN-MadhurNeural (energetic Indian male Hindi/Hinglish narrator) on Devanagari/Hinglish
     `spoken_tts` (falling back cleanly to `narration` or en-IN-PrabhatNeural if needed).
  2. Synthesizes each scene separately via Edge-TTS (₹0) to capture exact per-scene audio duration.
  3. Generates a 100% copyright-free procedural ambient BGM bed (mood-matched: hype/suspense/debate/triumph)
     + crisp subtle whoosh/pop transition SFX at every scene cut via FFmpeg.
  4. Ducks BGM cleanly beneath voice (-21dB) and masters final track to broadcast -14 LUFS.
"""

from __future__ import annotations

import asyncio
import re
import subprocess
from pathlib import Path
from typing import List, Tuple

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
    r"\bMI\b": "एम आई",
    r"\bKKR\b": "के के आर",
    r"\bLSG\b": "एल एस जी",
    r"\bPSL\b": "पी एस एल",
}

HINGLISH_VOICE = "hi-IN-MadhurNeural"      # Energetic Indian male Hindi/Hinglish creator voice
FALLBACK_VOICE = "en-IN-PrabhatNeural"     # Fallback Indian English narrator


def prepare_tts_text(scene: ReelScene) -> str:
    """Prefers natural Devanagari/Hinglish `spoken_tts` when present so hi-IN-MadhurNeural sounds native."""
    raw = (scene.spoken_tts or scene.narration or "").strip()
    txt = re.sub(r"\[[^\]]+\]", "", raw)  # strip any stage directions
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


async def _synth_scene_mp3(
    text: str,
    out_mp3: Path,
    voice: str = HINGLISH_VOICE,
    rate: str = "+10%",
    pitch: str = "+2Hz",
) -> None:
    import edge_tts  # type: ignore

    try:
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
        await comm.save(str(out_mp3))
    except Exception:
        comm = edge_tts.Communicate(text=text, voice=FALLBACK_VOICE, rate="+8%")
        await comm.save(str(out_mp3))


def _generate_procedural_bgm(total_sec: float, mood: str, out_wav: Path) -> bool:
    """Synthesizes a subtle, copyright-free mood-matched background music pulse purely via FFmpeg."""
    dur = max(5.0, total_sec + 0.5)
    # Warm sub-bass + rhythmic pulse chords tuned per mood (zero harsh beeps, heavily low-passed)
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
                "-af", f"lowpass=f=480,highpass=f=38,afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.5, dur - 1.2):.2f}:d=1.2,volume=0.14",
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


def produce_mastered_voiceover(
    scenes: List[ReelScene],
    work_dir: Path,
    bgm_mood: str = "debate",
) -> Tuple[Path, List[float]]:
    """
    Synthesizes per-scene Hinglish voiceover clips, mixes subtle mood-matched BGM + scene transition SFX,
    and returns (mastered_audio_mp3, per_scene_durations).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    scene_mp3s: List[Path] = []
    durations: List[float] = []

    for scene in scenes:
        spoken = prepare_tts_text(scene)
        mp3_path = work_dir / f"vo_scene_{scene.scene_number:02d}.mp3"
        asyncio.run(_synth_scene_mp3(spoken, mp3_path, voice=HINGLISH_VOICE))
        dur = _probe_duration(mp3_path)
        scene_mp3s.append(mp3_path)
        durations.append(round(dur, 2))

    # Concatenate scene clips cleanly
    concat_list = work_dir / "vo_concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in scene_mp3s) + "\n",
        encoding="utf-8",
    )
    raw_full = work_dir / "vo_raw_full.mp3"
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
            filter_parts = ["[0:a]volume=1.0[vo]", "[1:a]volume=0.55[bgm]"]
            mix_inputs = ["[vo]", "[bgm]"]

            # Add subtle transition SFX at each scene cut (scenes 2..N)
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

    # Fallback if BGM mix failed: encode clean broadcast-mastered voiceover
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(vo_clean), "-b:a", "192k", str(mastered)],
        check=True,
        capture_output=True,
    )
    return mastered, durations
