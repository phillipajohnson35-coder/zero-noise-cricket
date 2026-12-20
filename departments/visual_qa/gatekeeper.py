"""
Zero Noise Cricket v2.0 — Dept 5: 3-Worker Visual QA Gatekeeper
Inspects EVERY rendered image/poster/cover against the caption and verified story facts
BEFORE Auto-Publish. Fails fast with exact structured fix instructions for auto-regeneration.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from core.key_pool import call_json
from core.schemas import ClassifiedStory, CopyPackage, QADimensionScore, VisualQAVerdict


PASS_THRESHOLD = 8.0


def _run_inspector(
    worker_name: str,
    rubric: str,
    image_path: Path,
    story: ClassifiedStory,
    copy: CopyPackage,
) -> QADimensionScore:
    prompt = (
        f"You are {worker_name} in the Visual QA Gatekeeper Department of @zeronoisecricket.\n"
        "Inspect the attached rendered Instagram graphic carefully.\n\n"
        f"VERIFIED STORY FACTS:\n{story.model_dump_json(indent=2)}\n\n"
        f"INTENDED CAPTION:\n{copy.caption[:600]}\n\n"
        f"YOUR STRICT INSPECTION RUBRIC:\n{rubric}\n\n"
        "Return strict JSON:\n"
        '{"score": 0.0 to 10.0, "critical_fail": true|false, '
        '"issues": ["concise issue 1"], "fix_instruction": "exact instruction to fix if score < 8 or critical_fail"}'
    )
    data = call_json(prompt, role="auditor", image_path=str(image_path))
    return QADimensionScore(
        worker_name=worker_name,
        score=max(0.0, min(10.0, float(data.get("score", 0.0)))),
        critical_fail=bool(data.get("critical_fail", False)),
        issues=[str(i) for i in data.get("issues", [])][:5],
        fix_instruction=str(data.get("fix_instruction", "")).strip(),
    )


def inspect_before_publish(image_path: Path, story: ClassifiedStory, copy: CopyPackage) -> VisualQAVerdict:
    """
    Runs 3 independent Visual QA workers on the rendered graphic:
      1. Fact & Caption Consistency Inspector
      2. Action, Player & Jersey Match Inspector
      3. Layout, Cutout & Typography Inspector
    """
    inspectors = [
        (
            "FactCaptionConsistencyInspector",
            "1. Does EVERY stat, score, player name, and team shown ON THE IMAGE match the caption and verified facts? "
            "(CRITICAL FAIL if e.g. image says '100' or 'RECORD KNOCK' when caption says 5-wicket haul!)\n"
            "2. Is there any placeholder text like 'CRICKET UPDATE' or blank headline/subline? (CRITICAL FAIL)\n"
            "3. For match results, are both teams and the exact margin clearly shown?",
        ),
        (
            "ActionJerseyMatchInspector",
            f"1. Expected photo type: {story.action_photo_type.value}. Expected jersey/format: {story.jersey_context or story.tournament_or_format}.\n"
            "2. If batting_milestone: player MUST be celebrating a batting milestone (bat raised / helmet off / batting gear) — CRITICAL FAIL if fielding or bowling!\n"
            "3. If bowling_milestone: player MUST be bowling or celebrating a wicket — CRITICAL FAIL if batting!\n"
            "4. Photo must be modern full-color (CRITICAL FAIL if black-and-white archival or clearly wrong player/wrong format jersey).",
        ),
        (
            "LayoutTypographyInspector",
            "1. Check for ANY overlapping text (e.g. first name colliding with last name or stat colliding with cutout face) -> CRITICAL FAIL.\n"
            "2. Check for clipped/cut-off words, unreadable low-contrast text, or broken/missing cutout on milestone posters.\n"
            "3. Does it look studio-grade, clean, and scroll-stopping for Instagram?",
        ),
    ]

    dimensions: List[QADimensionScore] = []
    for name, rubric in inspectors:
        try:
            dim = _run_inspector(name, rubric, image_path, story, copy)
        except Exception as exc:
            # Fail-closed: if Vision QA cannot inspect, NEVER blindly auto-publish
            dim = QADimensionScore(
                worker_name=name,
                score=0.0,
                critical_fail=True,
                issues=[f"Vision QA unavailable: {exc}"],
                fix_instruction="Hold post until Vision API recovers.",
            )
        dimensions.append(dim)

    overall = round(sum(d.score for d in dimensions) / max(1, len(dimensions)), 2)
    has_critical = any(d.critical_fail for d in dimensions)
    all_above_bar = all(d.score >= PASS_THRESHOLD for d in dimensions)
    passed = (not has_critical) and all_above_bar

    feedback_parts = [
        f"[{d.worker_name} {d.score}/10] {d.fix_instruction or '; '.join(d.issues)}"
        for d in dimensions
        if d.critical_fail or d.score < PASS_THRESHOLD
    ]

    return VisualQAVerdict(
        passed=passed,
        overall_score=overall,
        dimensions=dimensions,
        regeneration_feedback=" | ".join(feedback_parts),
    )


def inspect_carousel_before_publish(cover_png: Path, topic: str, caption: str) -> VisualQAVerdict:
    """Runs Visual QA Gatekeeper specifically on a rendered Carousel cover slide + caption."""
    prompt = (
        "You are the Carousel Visual QA Gatekeeper for @zeronoisecricket.\n"
        f"TOPIC: {topic}\nCAPTION:\n{caption[:600]}\n\n"
        "Inspect the attached Carousel Cover Slide strictly:\n"
        "1. Fact & Topic Consistency: Does the cover headline match the topic & caption?\n"
        "2. Visual Quality: Is the player/photo sharp, color, and non-broken?\n"
        "3. Typography & Layout: Zero overlapping text, zero clipped words, readable high contrast.\n\n"
        'Return strict JSON: {"score": 0.0 to 10.0, "critical_fail": true|false, '
        '"issues": ["..."], "fix_instruction": "..."}'
    )
    try:
        data = call_json(prompt, role="auditor", image_path=str(cover_png))
        dim = QADimensionScore(
            worker_name="CarouselCoverQAInspector",
            score=max(0.0, min(10.0, float(data.get("score", 0.0)))),
            critical_fail=bool(data.get("critical_fail", False)),
            issues=[str(i) for i in data.get("issues", [])][:5],
            fix_instruction=str(data.get("fix_instruction", "")).strip(),
        )
    except Exception as exc:
        dim = QADimensionScore(
            worker_name="CarouselCoverQAInspector",
            score=0.0,
            critical_fail=True,
            issues=[f"Vision QA unavailable: {exc}"],
            fix_instruction="Hold carousel until Vision API recovers.",
        )

    passed = (not dim.critical_fail) and dim.score >= PASS_THRESHOLD
    return VisualQAVerdict(
        passed=passed,
        overall_score=dim.score,
        dimensions=[dim],
        regeneration_feedback=dim.fix_instruction or "; ".join(dim.issues),
    )
