"""
Zero Noise Cricket v2.0 — Dept 7B: Autonomous CEO Agent
Reads Founder weekly/monthly targets + the Data Analyst's direct brief,
updates weekly_directives.json for all 7 departments, and sends the Board Memo to Telegram.
"""

from __future__ import annotations

from datetime import datetime, timezone

from core.key_pool import call_json
from core.schemas import AnalystReport, CEODirectives
from core.state_store import read_json, write_json
from departments.publishing.publisher import notify_telegram


def run_ceo_strategy_update(analyst_report: AnalystReport) -> CEODirectives:
    targets = read_json("ceo_targets.json", {"raw_target": "Grow followers & reach steadily"})
    prev = read_json("weekly_directives.json", {})

    prompt = (
        "You are the CEO Agent of Zero Noise Cricket (@zeronoisecricket).\n"
        f"FOUNDER TARGETS: {targets}\n"
        f"DATA ANALYST DIRECT BRIEF:\n{analyst_report.model_dump_json(indent=2)}\n"
        f"PREVIOUS DIRECTIVES: {prev}\n\n"
        "Set next week's operational directives across News, Carousels, Reels (Live + Evergreen History), "
        "Hype Edits, Visual QA, and Monetization to achieve the Founder's targets as fast as possible.\n"
        "- Monetization stage rule: <1000 followers = 'audience_building'; 1000-4999 = 'micro_affiliates'; >=5000 = 'brand_outreach_active'.\n\n"
        'Return strict JSON: {"carousels_per_week": 5, "evergreen_reels_per_week": 2, "hype_edits_per_week": 3, '
        '"priority_hooks": ["hook 1", "hook 2", "hook 3"], "qa_min_score": 8.0, '
        '"monetization_stage": "audience_building|micro_affiliates|brand_outreach_active", '
        '"board_memo": "crisp 3-4 sentence CEO Board Memo explaining the strategic shifts for next week"}'
    )
    data = call_json(prompt, role="auditor")
    directives = CEODirectives(
        updated_at=datetime.now(timezone.utc).isoformat(),
        active_target=str(targets.get("raw_target", "")),
        carousels_per_week=max(3, min(7, int(data.get("carousels_per_week", 5)))),
        evergreen_reels_per_week=max(1, min(5, int(data.get("evergreen_reels_per_week", 2)))),
        hype_edits_per_week=max(1, min(5, int(data.get("hype_edits_per_week", 3)))),
        priority_hooks=[str(h) for h in data.get("priority_hooks", [])][:5],
        qa_min_score=max(7.5, min(9.5, float(data.get("qa_min_score", 8.0)))),
        monetization_stage=data.get("monetization_stage", "audience_building"),
        board_memo=str(data.get("board_memo", "")),
    )
    write_json("weekly_directives.json", directives.model_dump())

    notify_telegram(
        f"👔 CEO WEEKLY BOARD MEMO\n"
        f"Target: {directives.active_target}\n"
        f"Plan: {directives.carousels_per_week} Carousels | {directives.evergreen_reels_per_week} Evergreen Reels | {directives.hype_edits_per_week} Hype Edits\n"
        f"Monetization Stage: {directives.monetization_stage}\n\n"
        f"{directives.board_memo}"
    )
    return directives
