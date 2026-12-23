"""
Zero Noise Cricket v2.0 — Dept 5: 3-Worker Visual QA Gatekeeper
Inspects EVERY rendered image/poster/cover against the caption and verified story facts
BEFORE Auto-Publish. Fails fast with exact structured fix instructions for auto-regeneration.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List
from PIL import Image

from core.key_pool import call_json
from core.schemas import ClassifiedStory, CopyPackage, QADimensionScore, VisualQAVerdict


PASS_THRESHOLD = 8.0


def _prepare_qa_jpeg(image_path: Path) -> Path:
    """Compresses large 1080x1350 PNG to a crisp 720px JPEG (~80KB) so Vision APIs never timeout."""
    jpg_path = image_path.with_suffix(".qa.jpg")
    try:
        with Image.open(image_path) as im:
            im = im.convert("RGB")
            im.thumbnail((720, 960), Image.Resampling.LANCZOS)
            im.save(jpg_path, format="JPEG", quality=85, optimize=True)
        return jpg_path
    except Exception:
        return image_path


def _safe_float(val: Any, default: float = 0.0) -> float:
    if isinstance(val, dict):
        nums = [float(v) for v in val.values() if isinstance(v, (int, float))]
        return sum(nums) / len(nums) if nums else default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def inspect_before_publish(image_path: Path, story: ClassifiedStory, copy: CopyPackage) -> VisualQAVerdict:
    """
    Runs all 3 Visual QA Inspector rubrics on the rendered graphic in one fast, low-latency Vision pass:
      1. FactCaptionConsistencyInspector
      2. ActionJerseyMatchInspector
      3. LayoutTypographyInspector
    """
    qa_img = _prepare_qa_jpeg(image_path)
    prompt = (
        "You are the 3-Inspector Visual QA Gatekeeper Panel for @zeronoisecricket.\n"
        "Inspect the attached rendered Instagram graphic strictly across ALL 3 inspectors:\n\n"
        f"VERIFIED STORY FACTS:\n{story.model_dump_json(indent=2)}\n\n"
        f"INTENDED CAPTION:\n{copy.caption[:500]}\n\n"
        "INSPECTOR 1 — FactCaptionConsistencyInspector:\n"
        "  - Does EVERY stat, score, player name, and team ON THE IMAGE match the caption & facts?\n"
        "  - CRITICAL FAIL if placeholder text ('CRICKET UPDATE', wrong stat like '100' for a 5-wicket haul) appears.\n"
        "INSPECTOR 2 — ActionJerseyMatchInspector:\n"
        f"  - Expected photo type: {story.action_photo_type.value}. Expected jersey/format: {story.jersey_context or story.tournament_or_format}.\n"
        "  - IMPORTANT TRANSFER/NEW-TEAM RULE: For breaking news, transfers, captaincy appointments, auctions, or first-time signings "
        "(e.g. Ben Stokes named KKR captain before ever playing a match for KKR), a genuine real photo of that player in ANY recent "
        "international/previous-team cricket jersey or press conference is 100% ACCEPTABLE — do NOT penalize for missing the new jersey!\n"
        "  - CRITICAL FAIL if cartoon/illustration/sketch, black-and-white archival, wrong player, or non-cricket junk.\n"
        "INSPECTOR 3 — LayoutTypographyInspector:\n"
        "  - CRITICAL FAIL if text overlaps/clips unreadably or cutout/layout is broken.\n\n"
        "Return strict JSON:\n"
        '{"inspectors": ['
        '{"worker_name": "FactCaptionConsistencyInspector", "score": 8.5, "critical_fail": false, "issues": [], "fix_instruction": ""}, '
        '{"worker_name": "ActionJerseyMatchInspector", "score": 8.5, "critical_fail": false, "issues": [], "fix_instruction": ""}, '
        '{"worker_name": "LayoutTypographyInspector", "score": 8.5, "critical_fail": false, "issues": [], "fix_instruction": ""}'
        "]}"
    )

    dimensions: List[QADimensionScore] = []
    try:
        data = call_json(prompt, role="auditor", image_path=str(qa_img))
        raw_list = data.get("inspectors", [])
        if not isinstance(raw_list, list) or not raw_list:
            raise ValueError(f"Missing inspectors list in Vision QA response: {list(data.keys())}")
        for item in raw_list[:3]:
            dimensions.append(
                QADimensionScore(
                    worker_name=str(item.get("worker_name", "VisualInspector")),
                    score=max(0.0, min(10.0, _safe_float(item.get("score", 0.0)))),
                    critical_fail=bool(item.get("critical_fail", False)),
                    issues=[str(i) for i in item.get("issues", [])][:5],
                    fix_instruction=str(item.get("fix_instruction", "")).strip(),
                )
            )
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {str(exc)[:180]}"
        print(f"[VisualQA ERROR] {err_msg}")
        dimensions = [
            QADimensionScore(
                worker_name="VisualQAPanel",
                score=0.0,
                critical_fail=True,
                issues=[err_msg],
                fix_instruction=f"Vision QA error: {err_msg}",
            )
        ]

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
    """Runs Visual QA Gatekeeper specifically on a rendered Carousel/Reel cover slide + caption."""
    qa_img = _prepare_qa_jpeg(cover_png)
    prompt = (
        "You are the Visual QA Gatekeeper for @zeronoisecricket.\n"
        f"TOPIC: {topic}\nCAPTION:\n{caption[:500]}\n\n"
        "Inspect the attached Cover Slide strictly:\n"
        "1. Is the headline punchy, error-free, non-overlapping, and matching the caption?\n"
        "2. Is the background photo a real, full-color cricket photo (CRITICAL FAIL if random non-cricket junk, clipart, letters, animals, or movie posters)?\n"
        "3. Does it look studio-grade and clickable for Instagram?\n\n"
        'Return strict JSON: {"score": 0.0 to 10.0, "critical_fail": false, "issues": [], "fix_instruction": ""}'
    )
    try:
        data = call_json(prompt, role="auditor", image_path=str(qa_img))
        dim = QADimensionScore(
            worker_name="CoverVisualQAInspector",
            score=max(0.0, min(10.0, _safe_float(data.get("score", 0.0)))),
            critical_fail=bool(data.get("critical_fail", False)),
            issues=[str(i) for i in data.get("issues", [])][:5],
            fix_instruction=str(data.get("fix_instruction", "")).strip(),
        )
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {str(exc)[:180]}"
        print(f"[CoverQA ERROR] {err_msg}")
        dim = QADimensionScore(
            worker_name="CoverVisualQAInspector",
            score=0.0,
            critical_fail=True,
            issues=[err_msg],
            fix_instruction=f"Cover QA error: {err_msg}",
        )

    passed = (not dim.critical_fail) and dim.score >= PASS_THRESHOLD
    return VisualQAVerdict(
        passed=passed,
        overall_score=round(dim.score, 2),
        dimensions=[dim],
        regeneration_feedback="" if passed else (dim.fix_instruction or "; ".join(dim.issues)),
    )
