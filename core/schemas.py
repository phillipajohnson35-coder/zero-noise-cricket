"""
Zero Noise Cricket v2.0 — Strict Typed Schemas (Pydantic v2)
Every department exchanges validated data contracts. Missing required facts
abort cleanly instead of inventing placeholder defaults like "100" or "CRICKET UPDATE".
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


BANNED_PLACEHOLDERS = {
    "cricket update",
    "breaking news",
    "breaking",
    "latest news",
    "update",
    "news update",
    "match update",
    "record knock",
}

DISMISSAL_RE = re.compile(
    r"\b(out for|dismissed|golden duck|first[- ]ball|duck|bowled for|lbw for|caught for|injured|ruled out)\b",
    re.IGNORECASE,
)


class StoryCategory(str, Enum):
    BREAKING_NEWS = "breaking_news"
    BATTING_MILESTONE = "batting_milestone"
    BOWLING_MILESTONE = "bowling_milestone"
    MATCH_RESULT = "match_result"
    INNINGS_BREAK = "innings_break"
    REPORT_RUMOUR = "report_rumour"
    QUOTE_PRESSER = "quote_presser"
    STAT_RECORD = "stat_record"
    BIRTHDAY_TRIBUTE = "birthday_tribute"


class ActionPhotoType(str, Enum):
    BATTING_CELEBRATION = "batting_celebration"
    BOWLING_CELEBRATION = "bowling_celebration"
    MATCH_ACTION = "match_action"
    PRESS_CONFERENCE = "press_conference"
    PORTRAIT = "portrait"


class RawFeedItem(BaseModel):
    title: str
    summary: str = ""
    source_url: str
    source_domain: str
    source_tier: Literal[1, 2] = 1
    published_at: datetime
    is_live_scorecard: bool = False

    def age_hours(self, now: Optional[datetime] = None) -> float:
        ref = now or datetime.now(timezone.utc)
        pub = self.published_at
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=timezone.utc)
        return max(0.0, (ref - pub).total_seconds() / 3600.0)


class ClassifiedStory(BaseModel):
    category: StoryCategory
    badge_label: str = Field(..., min_length=2, max_length=24)
    context_eyebrow: str = Field(..., min_length=2, max_length=48)
    raw_headline: str = Field(..., min_length=12, max_length=160)
    summary_fact: str = Field(..., min_length=16, max_length=240)
    source_domain: str = Field(..., min_length=3, max_length=60)
    source_url: str = ""
    source_tier: Literal[1, 2] = 1

    # Structured cricket entities
    player_name: str = ""
    team_a: str = ""
    team_b: str = ""
    tournament_or_format: str = ""
    venue: str = ""

    # Category-specific mandatory fields
    stat_value: str = ""          # e.g. "172*" for batting, "5/24" or "5W" for bowling
    stat_label: str = ""          # e.g. "UNBEATEN ODI TON" or "5-WICKET HAUL"
    match_margin: str = ""        # e.g. "by 6 wickets" or "by 42 runs"
    innings_score: str = ""       # e.g. "IND 284/5 (50 ov)"
    top_performer_line: str = ""  # e.g. "Gill 94*, Hasaranga 3/48"
    speaker: str = ""
    exact_quote: str = ""

    # Strict visual direction
    action_photo_type: ActionPhotoType = ActionPhotoType.MATCH_ACTION
    jersey_context: str = ""      # e.g. "India ODI blue jersey", "Perth Scorchers BBL orange jersey"

    @field_validator("raw_headline", "summary_fact", "context_eyebrow")
    @classmethod
    def reject_placeholders(cls, v: str) -> str:
        clean = re.sub(r"\s+", " ", v).strip()
        if clean.lower() in BANNED_PLACEHOLDERS:
            raise ValueError(f"Placeholder text rejected: {clean!r}")
        return clean

    @model_validator(mode="after")
    def enforce_category_contracts(self) -> "ClassifiedStory":
        if self.category == StoryCategory.BATTING_MILESTONE:
            if not self.player_name or not self.stat_value:
                raise ValueError("batting_milestone requires player_name and stat_value")
            if DISMISSAL_RE.search(f"{self.raw_headline} {self.summary_fact}"):
                raise ValueError("Dismissal/duck/injury story cannot be classified as batting_milestone")
            if re.search(r"\b(wicket|5w|fifer|hat[- ]?trick)\b", f"{self.stat_value} {self.stat_label}", re.I):
                raise ValueError("Bowling stat detected inside batting_milestone")
            self.action_photo_type = ActionPhotoType.BATTING_CELEBRATION
            self.badge_label = "MILESTONE"

        elif self.category == StoryCategory.BOWLING_MILESTONE:
            if not self.player_name or not self.stat_value:
                raise ValueError("bowling_milestone requires player_name and stat_value")
            if "knock" in self.stat_label.lower() or self.stat_value.strip() == "100":
                raise ValueError("Invalid batting default ('100'/'knock') inside bowling_milestone")
            self.action_photo_type = ActionPhotoType.BOWLING_CELEBRATION
            self.badge_label = "MILESTONE"

        elif self.category == StoryCategory.MATCH_RESULT:
            if not self.team_a or not self.team_b or not self.match_margin:
                raise ValueError("match_result requires team_a, team_b, and match_margin")

        elif self.category == StoryCategory.INNINGS_BREAK:
            if not self.innings_score or not self.team_a:
                raise ValueError("innings_break requires team_a and innings_score")
            self.badge_label = "INNINGS BREAK"

        elif self.category == StoryCategory.REPORT_RUMOUR:
            if self.badge_label.upper() not in {"REPORT", "RUMOUR", "BUZZ"}:
                self.badge_label = "REPORT" if self.source_tier == 1 else "RUMOUR"

        elif self.category == StoryCategory.QUOTE_PRESSER:
            if not self.speaker or not self.exact_quote:
                raise ValueError("quote_presser requires speaker and exact_quote")
            self.action_photo_type = ActionPhotoType.PRESS_CONFERENCE

        return self


class TrendItem(BaseModel):
    trend_name: str
    category: Literal["cricket", "meme", "pop_culture", "audio_hook"] = "meme"
    format_hint: str
    cricket_angle: str
    comment_joke_hook: str


class TrendBrief(BaseModel):
    updated_at: str
    trends: List[TrendItem] = Field(default_factory=list)


class HeadlineCandidate(BaseModel):
    headline: str = Field(..., min_length=10, max_length=110)
    highlight_phrase: str = ""
    subline: str = Field(..., min_length=12, max_length=180)
    angle: str = ""


class HeadlineAuditResult(BaseModel):
    winner_index: int = Field(..., ge=0, le=2)
    scores: List[float] = Field(..., min_length=1, max_length=3)
    rationale: str = ""


class CopyPackage(BaseModel):
    headline: str = Field(..., min_length=10, max_length=110)
    highlight_phrase: str = ""
    subline: str = Field(..., min_length=12, max_length=180)
    cta_pill: str = "DROP YOUR TAKE BELOW!"
    caption: str = Field(..., min_length=40, max_length=1800)
    hashtags: List[str] = Field(default_factory=list)
    headline_score: float = Field(default=8.0, ge=0.0, le=10.0)
    trend_used: str = ""


class QADimensionScore(BaseModel):
    worker_name: str
    score: float = Field(..., ge=0.0, le=10.0)
    critical_fail: bool = False
    issues: List[str] = Field(default_factory=list)
    fix_instruction: str = ""


class VisualQAVerdict(BaseModel):
    passed: bool
    overall_score: float = Field(..., ge=0.0, le=10.0)
    dimensions: List[QADimensionScore] = Field(default_factory=list)
    regeneration_feedback: str = ""


class CarouselSlide(BaseModel):
    slide_number: int = Field(..., ge=1, le=8)
    role: Literal["cover", "stat_card", "breakdown", "comparison", "cta"] = "breakdown"
    eyebrow: str = Field(..., min_length=2, max_length=42)
    headline: str = Field(..., min_length=6, max_length=95)
    highlight_phrase: str = ""
    stat_callout: str = ""
    stat_caption: str = ""
    body_points: List[str] = Field(default_factory=list, max_length=3)
    player_query: str = ""
    jersey_context: str = ""


class CarouselDeck(BaseModel):
    topic: str = Field(..., min_length=8, max_length=140)
    theme_accent: str = "#F5B800"
    slides: List[CarouselSlide] = Field(..., min_length=5, max_length=7)
    caption: str = Field(..., min_length=40, max_length=1800)
    hashtags: List[str] = Field(default_factory=list)
    deck_score: float = Field(default=8.0, ge=0.0, le=10.0)
    trend_used: str = ""


class SniperCommentDraft(BaseModel):
    target_title: str
    niche: Literal["cricket", "out_of_niche_meme", "brand_or_athlete"] = "cricket"
    target_url: str = ""
    best_comment: str = Field(..., min_length=6, max_length=220)
    humor_score: float = Field(default=8.0, ge=0.0, le=10.0)
    trend_reference: str = ""


class ReelScene(BaseModel):
    scene_number: int = Field(..., ge=1, le=24)
    narration: str = Field(..., min_length=4, max_length=320)
    spoken_tts: str = ""  # Optional Devanagari/Hinglish phonetic line for natural hi-IN-MadhurNeural / Gemini TTS
    on_screen_text: str = Field(..., min_length=3, max_length=72)
    animation_style: Literal[
        "zoom_punch", "ken_burns_pan", "stat_counter_pop", "scoreboard_slide",
        "cutout_reveal", "split_compare", "kinetic_quote", "timeline_flash"
    ] = "zoom_punch"
    visual_type: Literal[
        "photo_polaroid", "photo_cutout", "photo_frame", "vs_split",
        "stat_bar", "scoreboard", "timeline", "trophy_grid",
        "ball_tiles", "jersey_2d", "poll_end",
        "locked_reveal_card", "round_battle_card", "dot_matrix_counter",
        "bidding_bar_break", "stamp_polaroid", "checklist_card",
        "leaderboard_circle", "balance_scale", "combined_grid_2x2",
        "pixel_mystery_reveal", "podium_cutout_bars", "comment_bubble_poll",
        "silhouette_clue_constellation", "playing_xi_grid", "odometer_stat_tiles",
        "dimming_icon_row", "editorial_letterbox", "procedural_motion_canvas",
        "audio_waveform_quote", "photo_filmstrip_collage", "pattern_interrupt_stop",
        "bw_color_flip", "redacted_proof_card",
        "obsidian_split_score", "cumulative_line_race", "dual_arc_speedometer",
        "dot_vs_dot_grid", "over_block_grid", "donut_share_ring",
        "reddit_hook_card", "stacked_triptych_3panel",
        "milestone_ladder_strip", "stumps_ball_shatter",
        "motion_graphic_studio",
        "full_bleed_cinematic",
        "split_top_bottom",
        "three_stack_collage",
        "legend_elimination_grid",
        "news_quote_card",
        "maiden_over_counter",
        "pop_art_cutout",
        "abc_poll_card"
    ] = "photo_polaroid"
    stat_badge: str = ""
    player_name_tag: str = ""
    badge_tag: str = ""
    compare_left: str = ""
    compare_right: str = ""
    compare_left_val: str = ""
    compare_right_val: str = ""
    player_query: str = ""
    jersey_context: str = ""
    # Modular motion-graphics payload fields (all optional for backward compatibility)
    visual_items: List[str] = Field(default_factory=list, max_length=12)
    stamp_text: str = ""
    grid_count: int = Field(default=0, ge=0, le=40)
    threshold_label: str = ""
    round_label: str = ""
    round_winner: Literal["", "left", "right", "tie"] = ""
    reveal_locked: bool = False
    chapter_index: int = Field(default=0, ge=0, le=2)
    custom_motion: Dict[str, Any] = Field(default_factory=dict)
    motion_graphic: Dict[str, Any] = Field(default_factory=dict)
    bw_setback: bool = False
    visual_sub_cuts: List[Dict[str, Any]] = Field(default_factory=list, max_length=6)
    sfx_cue: str = ""
    quote_speaker: str = ""
    quote_source: str = ""
    quote_highlight: str = ""
    mid_follow_cta: str = ""
    duration_sec: float = Field(default=4.5, ge=2.0, le=14.0)


class ReelScriptPackage(BaseModel):
    mode: Literal["live_explainer", "evergreen_history"] = "live_explainer"
    topic: str = Field(..., min_length=8, max_length=140)
    cover_headline: str = Field(..., min_length=6, max_length=72)
    cover_highlight: str = ""
    cover_eyebrow: str = "ZERO NOISE REEL"
    cover_stamp: str = ""
    cover_stat_pill: str = ""
    theme_accent: str = "#F5B800"
    visual_template: Literal[
        "scrapbook_board", "broadcast_dataviz", "cinematic_doc", "stadium_cutout_2d",
        "obsidian_breakdown", "notebook_paper", "maroon_stripe"
    ] = "scrapbook_board"
    cover_template: Literal[
        "scrapbook_polaroid", "dramatic_cutout", "broadcast_gold"
    ] = "scrapbook_polaroid"
    caption_style: Literal["pill_red", "bold_yellow"] = "pill_red"
    bgm_mood: Literal["hype", "suspense", "debate", "triumph", "emotional"] = "debate"
    script_archetype: Literal[
        "standard_explainer",
        "four_vs_one_mystery",
        "stat_ladder_reveal",
        "deadpan_sarcasm",
        "over_by_over_story",
        "strawman_flip",
        "three_hint_quiz",
        "countdown_4_to_1",
        "reddit_aura_proof",
        "rule_of_physics_exception",
        "reverse_psych_praise",
        "double_standard_callout",
        "revenge_comeback_arc",
        "legend_elimination_grid",
        "modern_stars_rewind",
        "tribal_contrarian_arc",
        "upcoming_records_countdown",
        "squad_weakness_poll",
    ] = "standard_explainer"
    voice_pacing: Literal[
        "documentary_slow",
        "metronomic_ladder",
        "high_energy",
        "balanced",
    ] = "balanced"
    chapter_tabs: List[str] = Field(default_factory=list, max_length=3)
    motion_seed: int = Field(default=0, ge=0, le=999999)
    competitor_inspiration: str = ""
    scenes: List[ReelScene] = Field(..., min_length=3, max_length=24)
    caption: str = Field(..., min_length=40, max_length=1800)
    hashtags: List[str] = Field(default_factory=list)
    seo_keywords: List[str] = Field(default_factory=list)
    poll_cta: str = ""
    series_badge: str = ""
    ending_style: Literal[
        "named_poll", "music_swell_outro", "mic_drop_callback", "prediction_cta", "tribal_follow"
    ] = "named_poll"
    script_score: float = Field(default=8.0, ge=0.0, le=10.0)
    template_blueprint: Dict[str, Any] = Field(default_factory=dict)
    trend_used: str = ""


class HypeEditPackage(BaseModel):
    mode: Literal["hype_velocity", "podcast_interview"] = "hype_velocity"
    edit_archetype: Literal[
        "pressure_innings",
        "commentary_drop",
        "contrast_comeback",
        "emotional_montage",
        "shots_compilation",
        "dialogue_drop",
        "ego_flip",
        "one_word_flip",
        "stump_mic_drop",
        "signature_shot_loop",
        "noir_commentary_percussion",
    ] = "pressure_innings"
    cover_style: Literal[
        "text_behind_neon",
        "gta_mission_passed",
        "gta_red_triptych",
        "venom_metallic",
        "dominance_bw_strips",
        "comic_panels",
    ] = "text_behind_neon"
    audio_treatment: Literal["bass_boost", "slowed_reverb", "clean_mix", "contrast_switch"] = "bass_boost"
    player_name: str = Field(..., min_length=3, max_length=60)
    mood: Literal[
        "cold_attitude",
        "triumph_roar",
        "clutch_ice",
        "emotional_legacy",
        "punjabi_banger",
        "retro_perfection",
        "podcast_real_talk",
    ] = "cold_attitude"
    cover_headline: str = Field(..., min_length=3, max_length=56)
    cover_subline: str = ""
    center_title: str = ""
    use_original_dialogue: bool = False
    original_dialogue_query: str = ""
    dialogue_line: str = ""
    dialogue_power_word: str = ""
    flip_word: str = ""
    aura_bottom_line: str = ""
    hook_context_lines: List[str] = Field(default_factory=list)
    stat_lines: List[str] = Field(default_factory=list)
    color_grade: Literal["auto", "sepia_noir", "cool_desat_film", "moody_contrast", "raw_archive"] = "auto"
    muffled_intro_sec: float = Field(default=0.0, ge=0.0, le=8.0)
    keep_match_ambience: bool = True
    echo_outro_sec: float = Field(default=2.5, ge=0.0, le=4.5)
    preserve_scorebar: bool = False
    clip_queries: List[str] = Field(..., min_length=1, max_length=6)
    caption: str = Field(..., min_length=30, max_length=1800)
    seo_keywords: List[str] = Field(default_factory=list)
    hashtags: List[str] = Field(default_factory=list)


class AnalystReport(BaseModel):
    generated_at: str
    report_type: Literal["midweek_pulse", "weekly_audit"] = "weekly_audit"
    followers_count: int = 0
    avg_reach_per_post: float = 0.0
    engagement_rate_pct: float = 0.0
    target_summary: str = ""
    pace_status: Literal["ahead", "on_track", "behind"] = "on_track"
    top_format: str = ""
    bottleneck: str = ""
    ceo_action_items: List[str] = Field(default_factory=list)
    founder_digest: str = ""


class CEODirectives(BaseModel):
    updated_at: str
    active_target: str = ""
    carousels_per_week: int = Field(default=5, ge=3, le=7)
    evergreen_reels_per_week: int = Field(default=2, ge=1, le=5)
    hype_edits_per_week: int = Field(default=3, ge=1, le=5)
    priority_hooks: List[str] = Field(default_factory=list)
    qa_min_score: float = Field(default=8.0, ge=7.5, le=9.5)
    monetization_stage: Literal["audience_building", "micro_affiliates", "brand_outreach_active"] = "audience_building"
    board_memo: str = ""
