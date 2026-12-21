"""
Zero Noise Cricket v2.0 — Dept 3B: Dedicated Voiceover Artist & Audio Mastering Worker
Works strictly separately from the Scriptwriter:
  1. Applies cricket-name phonetic pronunciation normalization so TTS never mispronounces names.
  2. Synthesizes each scene separately via Edge-TTS to capture exact per-scene audio duration.
  3. Concatenates and masters audio to broadcast loudness (-14 LUFS) via FFmpeg.
"""

from __future__ import annotations

import asyncio
import re
import subprocess
from pathlib import Path
from typing import List, Tuple

from core.schemas import ReelScene


CRICKET_PHONETIC_MAP = {
    r"\bBumrah\b": "Boom-rah",
    r"\bShubman\b": "Shubh-man",
    r"\bChinnaswamy\b": "Chinna-swaami",
    r"\bWankhede\b": "Waan-khe-day",
    r"\bChepauk\b": "Che-pawk",
    r"\bMuttiah\b": "Mut-tai-ya",
    r"\bMuralitharan\b": "Murali-tharan",
    r"\bSuryakumar\b": "Surya-kumar",
    r"\bBBL\b": "B B L",
    r"\bIPL\b": "I P L",
    r"\bODI\b": "O D I",
    r"\bBCCI\b": "B C C I",
    r"\bICC\b": "I C C",
    r"\bLBW\b": "L B W",
}

DEFAULT_VOICE = "en-IN-PrabhatNeural"  # Crisp Indian-English sports narrator


def prepare_tts_text(narration: str) -> str:
    txt = re.sub(r"\[[^\]]+\]", "", narration)  # strip any stray stage directions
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


async def _synth_scene_mp3(text: str, out_mp3: Path, voice: str = DEFAULT_VOICE, rate: str = "+10%") -> None:
    import edge_tts  # type: ignore

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_mp3))


def produce_mastered_voiceover(scenes: List[ReelScene], work_dir: Path) -> Tuple[Path, List[float]]:
    """
    Synthesizes per-scene voiceover clips, returns (mastered_voice_mp3, per_scene_durations).
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    scene_mp3s: List[Path] = []
    durations: List[float] = []

    for scene in scenes:
        spoken = prepare_tts_text(scene.narration)
        mp3_path = work_dir / f"vo_scene_{scene.scene_number:02d}.mp3"
        asyncio.run(_synth_scene_mp3(spoken, mp3_path))
        dur = _probe_duration(mp3_path)
        scene_mp3s.append(mp3_path)
        durations.append(round(dur, 2))

    # Concatenate scene clips cleanly and master to broadcast -14 LUFS
    concat_list = work_dir / "vo_concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in scene_mp3s) + "\n",
        encoding="utf-8",
    )
    raw_full = work_dir / "vo_raw_full.mp3"
    mastered = work_dir / "vo_mastered.mp3"

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw_full)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_full),
            "-af", "highpass=f=80,acompressor=threshold=-18dB:ratio=3:attack=10:release=100,loudnorm=I=-14:TP=-1.5:LRA=9",
            "-b:a", "192k", str(mastered),
        ],
        check=True,
        capture_output=True,
    )
    return mastered, durations