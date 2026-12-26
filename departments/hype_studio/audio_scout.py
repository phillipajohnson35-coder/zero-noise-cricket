"""
Zero Noise Cricket v2.0 — Dept 4A: Real Mood-Matched Hype Audio Scout, Drop Detector & Studio Mixer
STRICT RULE: Real mood-matched music ONLY (via yt-dlp SoundCloud + Android YT). ZERO synthetic music!
Features:
  - Expanded 7-mood Indian + Global catalog (phonk, Punjabi bangers, slowed Bollywood, South mass BGM, retro synth-pop, dark ambient).
  - 10-edit cooldown ledger so tracks stay fresh.
  - Automatic peak bass-drop detection via librosa RMS/onset energy jump -> aligns the song so the 4s hook buildup hits DEAD-ON the drop!
  - Studio FFmpeg audio modification: slowed+reverb, bass_boost, contrast_switch (low-pass buildup -> full drop), clean_mix.
  - Real match audio layering: mixes subtle bat-on-ball / crowd roar (18%) or intro commentary (85% for 0-3.5s) under the track.
"""

from __future__ import annotations

import random
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.state_store import read_json, write_json


MOOD_AUDIO_CATALOG: Dict[str, List[str]] = {
    "cold_attitude": [
        "KSLV Override phonk instrumental",
        "INTERWORLD METAMORPHOSIS slowed reverb",
        "PlayaPhonk Phonky Town instrumental",
        "Kordhell Murder in My Mind slowed",
        "Shubh Still Rollin instrumental beat",
        "AP Dhillon Brown Munde instrumental",
        "Eminem Venom instrumental edit",
    ],
    "triumph_roar": [
        "KGF Theme BGM bass boosted",
        "Vikram Title Track BGM instrumental",
        "Leo Badass BGM instrumental",
        "Hans Zimmer Time epic orchestral edit audio",
        "Two Steps From Hell Victory edit audio",
        "Imagine Dragons Believer instrumental edit",
    ],
    "clutch_ice": [
        "DVRST Close Eyes slowed reverb",
        "Hensonn Sahara phonk edit audio",
        "Sidhu Moose Wala Levels instrumental",
        "NF The Search instrumental edit",
        "dark phonk bass drop cricket edit",
    ],
    "emotional_legacy": [
        "Tum Tak Raanjhanaa slowed reverb",
        "Interstellar Main Theme Hans Zimmer slowed",
        "M83 Outro slowed cinematic edit",
        "Arijit Singh emotional piano instrumental",
        "Kun Faya Kun slowed reverb instrumental",
    ],
    "punjabi_banger": [
        "25 Pindan Da Sardar edit audio",
        "Sidhu Moose Wala 295 instrumental beat",
        "Karan Aujla Softly instrumental beat",
        "Shubh Cheques slowed reverb",
        "Punjabi dhol bass boosted edit beat",
    ],
    "retro_perfection": [
        "Modern Talking Cheri Cheri Lady edit audio",
        "synthwave retro cricket edit music",
        "80s retro synth pop upbeat instrumental",
        "The Weeknd Blinding Lights instrumental edit",
    ],
    "podcast_real_talk": [
        "dark motivational ambient background music no copyright",
        "cinematic deep focus piano ambient loop",
        "sigma dark ambient interview background music",
    ],
}

COOLDOWN_SIZE = 10


def fetch_real_mood_audio(mood: str, work_dir: Path) -> Tuple[Optional[Path], str]:
    """
    Downloads a real mood-matched audio track (SoundCloud first for cloud-runner reliability,
    then YouTube with android/tv_embedded client). NEVER generates synthetic audio.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    recent: List[str] = read_json("hype_song_cooldown.json", [])
    recent_set = set(recent[-COOLDOWN_SIZE:])

    primary = list(MOOD_AUDIO_CATALOG.get(mood, MOOD_AUDIO_CATALOG["cold_attitude"]))
    fallback_pool = [
        q for m, qs in MOOD_AUDIO_CATALOG.items() if m != mood and m != "podcast_real_talk" for q in qs
    ]
    random.shuffle(primary)
    random.shuffle(fallback_pool)

    broad_sc_terms = [
        "phonk beat instrumental",
        "epic cinematic orchestral trailer",
        "punjabi hip hop instrumental beat",
        "dark motivation ambient instrumental",
    ]

    candidates = (
        [q for q in primary if q not in recent_set]
        + [q for q in primary if q in recent_set]
        + [q for q in fallback_pool if q not in recent_set][:6]
        + broad_sc_terms
    )

    for idx, query in enumerate(candidates):
        out_tpl = str(work_dir / f"track_{idx}.%(ext)s")
        attempts = [
            [
                "yt-dlp", "--no-playlist", "-f", "bestaudio/best",
                "-x", "--audio-format", "mp3",
                "--match-filter", "duration >= 18 & duration <= 360",
                "-o", out_tpl,
                f"scsearch2:{query}",
            ],
            [
                "yt-dlp", "--no-playlist",
                "--extractor-args", "youtube:player_client=android,tv_embedded",
                "--geo-bypass",
                "-f", "bestaudio/best",
                "-x", "--audio-format", "mp3",
                "--match-filter", "duration >= 18 & duration <= 360",
                "-o", out_tpl,
                f"ytsearch2:{query}",
            ],
        ]
        for cmd in attempts:
            try:
                subprocess.run(cmd, check=True, capture_output=True, timeout=45)
                mp3 = work_dir / f"track_{idx}.mp3"
                if mp3.exists() and mp3.stat().st_size > 35_000:
                    recent.append(query)
                    write_json("hype_song_cooldown.json", recent[-40:])
                    print(f"[Hype Audio] Downloaded real mood track ({mood}): {query}", flush=True)
                    return mp3, query
            except Exception:
                continue

    return None, ""


def find_peak_drop_timestamp(audio_path: Path, buildup_sec: float = 4.2) -> float:
    """
    Locates the song's biggest energy / bass-drop jump using librosa RMS + onset strength,
    then returns the ideal start offset (drop_time - buildup_sec) so the 4s hook lands DEAD-ON the drop!
    """
    try:
        import librosa  # type: ignore

        y, sr = librosa.load(str(audio_path), sr=22050, duration=75.0, mono=True)
        total_dur = len(y) / float(sr)
        if total_dur < 18.0:
            return 0.0

        hop = 512
        rms = librosa.feature.rms(y=y, hop_length=hop)[0]
        times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)

        # Look for the sharpest upward energy jump between 6s and min(48s, total_dur - 16s)
        win = max(1, int(round(1.5 * sr / hop)))
        best_score = -1.0
        best_drop_t = buildup_sec
        max_search_t = min(48.0, total_dur - 16.0)

        for i in range(win, len(rms) - win):
            t = float(times[i])
            if t < 6.0 or t > max_search_t:
                continue
            before = float(np.mean(rms[i - win : i]))
            after = float(np.mean(rms[i : i + win]))
            jump = (after - before) * (after + 0.05)
            if jump > best_score:
                best_score = jump
                best_drop_t = t

        start_offset = max(0.0, round(best_drop_t - buildup_sec, 2))
        print(f"[Hype Audio] Peak bass drop at {best_drop_t:.2f}s -> starting clip at {start_offset:.2f}s", flush=True)
        return start_offset
    except Exception:
        return 0.0


def synthesize_hype_dialogue_tts(dialogue_line: str, work_dir: Path) -> Optional[Path]:
    """₹0 deep dramatic male quote/dialogue voiceover (via edge-tts) layered over the 0-4s buildup before the bass drop."""
    clean = (dialogue_line or "").strip()
    if not clean or len(clean) < 5:
        return None
    out_mp3 = work_dir / "hype_dialogue_tts.mp3"
    try:
        import asyncio
        import edge_tts  # type: ignore

        async def _gen() -> None:
            comm = edge_tts.Communicate(
                clean,
                voice="en-US-ChristopherNeural",
                rate="-10%",
                pitch="-6Hz",
            )
            await comm.save(str(out_mp3))

        asyncio.run(_gen())
        if out_mp3.exists() and out_mp3.stat().st_size > 3_000:
            print(f"[Hype Audio] Synthesized buildup dialogue TTS: {clean[:60]}", flush=True)
            return out_mp3
    except Exception:
        pass
    return None


def prepare_edited_audio(
    raw_audio: Path,
    work_dir: Path,
    treatment: str = "bass_boost",
    duration_sec: float = 18.0,
    buildup_sec: float = 4.2,
    clip_audio_src: Optional[Path] = None,
    commentary_intro: bool = False,
    dialogue_audio: Optional[Path] = None,
) -> Path:
    """
    Slices the real track cleanly around its peak bass drop, applies studio FFmpeg treatment
    (slowed_reverb, bass_boost, contrast_switch, clean_mix), and optionally layers original
    bat-on-ball / crowd roar (18%) or 0-3.5s commentary intro (85%) underneath!
    """
    start_offset = find_peak_drop_timestamp(raw_audio, buildup_sec=buildup_sec)
    treated = work_dir / "audio_treated.mp3"

    # Build studio audio filter chain
    if treatment == "slowed_reverb":
        # Authentic slowed + warm hall reverb edit sound (like Tum Tak / emotional legacy)
        af = (
            "asetrate=44100*0.89,aresample=44100,"
            "aecho=0.8:0.86:55:0.35,"
            f"afade=t=in:st=0:d=0.4,afade=t=out:st={max(2.0, duration_sec - 1.0):.2f}:d=1.0,"
            "loudnorm=I=-13:TP=-1.2:LRA=8"
        )
    elif treatment == "contrast_switch":
        # Muffled low-pass buildup during 0..buildup_sec -> full bass-boosted drop right on the switch!
        af = (
            f"lowpass=f=750:enable='lt(t,{buildup_sec:.2f})',"
            f"equalizer=f=65:t=q:w=1.2:g=6:enable='gte(t,{buildup_sec:.2f})',"
            f"afade=t=in:st=0:d=0.3,afade=t=out:st={max(2.0, duration_sec - 1.0):.2f}:d=1.0,"
            "loudnorm=I=-13:TP=-1.2:LRA=8"
        )
    elif treatment == "clean_mix":
        af = (
            f"afade=t=in:st=0:d=0.3,afade=t=out:st={max(2.0, duration_sec - 1.0):.2f}:d=1.0,"
            "loudnorm=I=-13:TP=-1.2:LRA=8"
        )
    else:  # bass_boost (default hype phonk/BGM punch)
        af = (
            "equalizer=f=62:t=q:w=1.2:g=5.5,"
            "acompressor=threshold=-16dB:ratio=3:attack=8:release=80,"
            f"afade=t=in:st=0:d=0.25,afade=t=out:st={max(2.0, duration_sec - 1.0):.2f}:d=1.0,"
            "loudnorm=I=-13:TP=-1.2:LRA=8"
        )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", f"{start_offset:.2f}",
            "-i", str(raw_audio),
            "-t", f"{duration_sec:.2f}",
            "-af", af,
            "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(treated),
        ],
        check=True,
        capture_output=True,
    )

    # 1. Layer cold spoken quote/dialogue during 0..buildup_sec (ducks music to 34% -> slams to 100% on the drop!)
    if dialogue_audio and dialogue_audio.exists():
        dlg_mix = work_dir / "audio_dialogue_mix.mp3"
        try:
            fc_dlg = (
                f"[0:a]volume='if(lt(t,{buildup_sec:.2f}),0.34,1.0)':eval=frame[m];"
                f"[1:a]highpass=f=120,aecho=0.8:0.7:35:0.22,volume=1.15,atrim=0:{buildup_sec:.2f}[d];"
                "[m][d]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                "loudnorm=I=-13:TP=-1.2:LRA=8[out]"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(treated),
                    "-i", str(dialogue_audio),
                    "-t", f"{duration_sec:.2f}",
                    "-filter_complex", fc_dlg,
                    "-map", "[out]", "-b:a", "192k",
                    str(dlg_mix),
                ],
                check=True,
                capture_output=True,
            )
            if dlg_mix.exists() and dlg_mix.stat().st_size > 20_000:
                treated = dlg_mix
                print("[Hype Audio] Layered buildup quote/dialogue -> bass-drop slam!", flush=True)
        except Exception:
            pass

    # 2. Optionally layer original match audio (bat-on-ball + crowd roar, or 0-3.5s commentary intro!)
    if clip_audio_src and clip_audio_src.exists():
        layered = work_dir / "audio_mastered.mp3"
        try:
            if commentary_intro:
                # Commentary at 90% for 0-3.8s while music is ducked to 32%, then music slams to 100%!
                fc = (
                    f"[0:a]volume='if(lt(t,3.8),0.32,1.0)':eval=frame[m];"
                    f"[1:a]highpass=f=200,volume='if(lt(t,3.8),0.90,0.16)':eval=frame[c];"
                    "[m][c]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                    "loudnorm=I=-13:TP=-1.2:LRA=8[out]"
                )
            else:
                # Subtle bat-crack + crowd roar at 18% under the full-power beat
                fc = (
                    "[0:a]volume=1.0[m];"
                    "[1:a]highpass=f=260,volume=0.18[c];"
                    "[m][c]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                    "loudnorm=I=-13:TP=-1.2:LRA=8[out]"
                )
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(treated),
                    "-i", str(clip_audio_src),
                    "-t", f"{duration_sec:.2f}",
                    "-filter_complex", fc,
                    "-map", "[out]", "-b:a", "192k",
                    str(layered),
                ],
                check=True,
                capture_output=True,
            )
            if layered.exists() and layered.stat().st_size > 20_000:
                print(f"[Hype Audio] Mastered with {treatment} + {'commentary intro' if commentary_intro else 'subtle crowd/bat-crack mix'}", flush=True)
                return layered
        except Exception:
            pass

    print(f"[Hype Audio] Mastered with {treatment}", flush=True)
    return treated


def detect_beat_timestamps(audio_path: Path, max_duration: float = 22.0) -> List[float]:
    """Detects exact beat / bass-drop timestamps in seconds using librosa."""
    try:
        import librosa  # type: ignore

        y, sr = librosa.load(str(audio_path), sr=22050, duration=max_duration, mono=True)
        _, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        times = librosa.frames_to_time(beat_frames, sr=sr).tolist()
        spaced: List[float] = []
        for t in times:
            if not spaced or (t - spaced[-1]) >= 0.55:
                spaced.append(round(float(t), 3))
        if len(spaced) >= 4:
            return spaced
    except Exception:
        pass
    step = 60.0 / 130.0 * 2.0
    return [round(i * step, 3) for i in range(1, int(max_duration / step))]
