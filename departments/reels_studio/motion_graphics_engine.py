"""
Zero Noise Cricket v2.0 — Context-Aware Motion Graphics Engine (120+ Presets)

Analyzes each Reel scene's narration, headline, metrics, comparison pairs, and cricket context
(stats, data, form, matches, players, narrative_debate), then selects the highest-relevance
programmatic Remotion motion graphic preset from a catalog of 120 distinct presets while
preventing back-to-back repetition across scenes and across recent Reels.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

RECENT_MG_STATE_PATH = Path("data/recent_motion_graphics.json")

# ---------------------------------------------------------------------------
# 120 Cricket-Native Motion Graphics & Animation Presets
# 6 Categories x 20 Distinct Presets = 120 Total
# Each preset specifies:
#   id, name, category, renderer_family, layout_variant, entrance_motion,
#   accent_fx, keywords, requires_photo, safe_when_locked
# ---------------------------------------------------------------------------

_RAW_PRESET_SPECS: List[Tuple[str, str, str, str, str, str, str, Tuple[str, ...], bool, bool]] = [
    # ===================== 1. STATS (MG_001 - MG_020) =====================
    ("MG_001", "Hero KPI Odometer", "stats", "hero_kpi_engine", "odometer_counter", "odometer_roll", "gold_shimmer", ("runs", "wickets", "average", "record", "total", "career", "stat"), False, True),
    ("MG_002", "Strike-Rate Speedometer", "stats", "radial_gauge_engine", "speedometer_arc", "radial_sweep", "neon_pulse", ("strike rate", "sr", "pace", "speed", "kmph", "fast", "explosive"), False, True),
    ("MG_003", "Milestone Ring Burst", "stats", "radial_gauge_engine", "milestone_ring", "spring_pop", "floodlight_pulse", ("century", "100", "50", "milestone", "500", "1000", "10000"), False, True),
    ("MG_004", "Record-Breaker Stamp Plaque", "stats", "news_fact_cutout_engine", "record_plaque", "glitch_snap", "crimson_flash", ("world record", "all-time", "highest", "fastest", "first ever", "unbroken", "history"), False, True),
    ("MG_005", "Career Century Counter", "stats", "hero_kpi_engine", "split_flap_counter", "odometer_roll", "amber_glow", ("centuries", "hundreds", "tons", "50s", "fifties", "duck"), False, True),
    ("MG_006", "Economy Rate Control Dial", "stats", "radial_gauge_engine", "economy_dial", "radial_sweep", "emerald_glow", ("economy", "econ", "economy rate", "maiden", "dot ball", "tight spell", "rpo"), False, True),
    ("MG_007", "Bowling Speed Radar Arc", "stats", "radial_gauge_engine", "speed_radar", "diagonal_slash", "electric_cyan", ("kmph", "mph", "yorker", "bouncer", "pace", "express", "fast bowler"), False, True),
    ("MG_008", "Batting Average Thermometer", "stats", "bar_chart_engine", "thermometer_bar", "kinetic_wipe", "gold_shimmer", ("average", "avg", "batting", "consistent", "bradman"), False, True),
    ("MG_009", "Percentile Rank Bar", "stats", "bar_chart_engine", "percentile_bar", "broadcast_slide", "electric_cyan", ("top", "percent", "%", "rank", "best", "elite", "tier"), False, True),
    ("MG_010", "Trophy Stack Tower", "stats", "hero_kpi_engine", "trophy_tower", "spring_pop", "gold_shimmer", ("trophy", "trophies", "icc", "title", "cup", "ipl", "champion"), False, True),
    ("MG_011", "Triple Telemetry HUD", "stats", "hero_kpi_engine", "triple_telemetry", "broadcast_slide", "glass_sheen", ("matches", "runs", "wickets", "stats", "numbers", "figures"), False, True),
    ("MG_012", "Stat Pill Constellation", "stats", "hero_kpi_engine", "pill_constellation", "glass_float", "amber_glow", ("facts", "stats", "numbers", "clues", "highlights"), False, True),
    ("MG_013", "Split-Flap Record Board", "stats", "hero_kpi_engine", "split_flap_board", "odometer_roll", "floodlight_pulse", ("years", "days", "innings", "streak", "span", "era"), False, True),
    ("MG_014", "Run-Rate Booster Bar", "stats", "bar_chart_engine", "booster_bar", "diagonal_slash", "neon_pulse", ("run rate", "rpo", "sixes", "fours", "boundaries", "power"), False, True),
    ("MG_015", "Golden Era Stat Plaque", "stats", "hero_kpi_engine", "golden_plaque", "flip_3d", "gold_shimmer", ("era", "decade", "90s", "2000s", "classic", "legendary"), False, True),
    ("MG_016", "Dominance Ratio Meter", "stats", "radial_gauge_engine", "dominance_meter", "radial_sweep", "crimson_flash", ("dominance", "ratio", "win", "impact", "unstoppable"), False, True),
    ("MG_017", "World Cup Record Crest", "stats", "hero_kpi_engine", "world_cup_crest", "spring_pop", "gold_shimmer", ("world cup", "wc", "odi wc", "t20 wc", "tournament", "final"), False, True),
    ("MG_018", "Strike-Zone Target KPI", "stats", "radar_grid_engine", "strike_target", "glitch_snap", "electric_cyan", ("accuracy", "yorker", "stumps", "bowled", "lbw", "dismissal"), False, True),
    ("MG_019", "Impact Index Dial", "stats", "radial_gauge_engine", "impact_dial", "radial_sweep", "amber_glow", ("impact", "mvp", "player of", "clutch", "value", "rating"), False, True),
    ("MG_020", "All-Time Rank Podium", "stats", "checklist_rank_engine", "rank_podium", "spring_pop", "gold_shimmer", ("#1", "number 1", "top 3", "podium", "greatest", "all-time"), False, True),

    # ===================== 2. DATA (MG_021 - MG_040) =====================
    ("MG_021", "Animated Vertical Bar Chart", "data", "bar_chart_engine", "vertical_bars", "kinetic_wipe", "electric_cyan", ("compare", "bars", "data", "breakdown", "chart", "across"), False, True),
    ("MG_022", "Horizontal Bar Race", "data", "bar_chart_engine", "horizontal_race", "broadcast_slide", "gold_shimmer", ("race", "ranking", "leaders", "most", "top", "leaderboard"), False, True),
    ("MG_023", "Cumulative Line Curve", "data", "line_wave_engine", "cumulative_curve", "kinetic_wipe", "neon_pulse", ("growth", "cumulative", "over time", "progression", "rise", "climb"), False, True),
    ("MG_024", "Area Momentum Chart", "data", "line_wave_engine", "area_momentum", "glass_float", "emerald_glow", ("surge", "momentum", "trend", "jump", "spike", "curve"), False, True),
    ("MG_025", "Donut Share Breakdown", "data", "radial_gauge_engine", "donut_share", "radial_sweep", "amber_glow", ("share", "percentage", "split", "contribution", "out of", "portion"), False, True),
    ("MG_026", "Stacked Proportion Bar", "data", "bar_chart_engine", "stacked_proportion", "broadcast_slide", "crimson_flash", ("home", "away", "format", "test", "odi", "t20", "split"), False, True),
    ("MG_027", "Six-Axis Skill Radar Web", "data", "radar_grid_engine", "skill_radar_hex", "radial_sweep", "electric_cyan", ("all-round", "skills", "attributes", "complete", "versatile", "profile"), False, True),
    ("MG_028", "Wagon-Wheel Shot Sector", "data", "radar_grid_engine", "wagon_wheel", "radial_sweep", "gold_shimmer", ("off side", "leg side", "cover drive", "pull", "360", "shots", "zones"), False, True),
    ("MG_029", "Pitch-Map Bounce Grid", "data", "radar_grid_engine", "pitch_map_grid", "glitch_snap", "crimson_flash", ("length", "yorker", "good length", "short", "swing", "seam", "spin"), False, True),
    ("MG_030", "Phase Breakdown Bars (PP/Mid/Death)", "data", "bar_chart_engine", "phase_bars", "kinetic_wipe", "amber_glow", ("powerplay", "middle overs", "death overs", "phase", "overs"), False, True),
    ("MG_031", "Dot-Ball Matrix Grid", "data", "radar_grid_engine", "dot_matrix", "spring_pop", "electric_cyan", ("dots", "dot balls", "pressure", "maiden", "economy", "balls"), False, True),
    ("MG_032", "Boundary Split Ring", "data", "radial_gauge_engine", "boundary_ring", "radial_sweep", "neon_pulse", ("fours", "sixes", "boundaries", "6s", "4s", "hitting"), False, True),
    ("MG_033", "Venue Performance Bars", "data", "bar_chart_engine", "venue_bars", "broadcast_slide", "emerald_glow", ("stadium", "venue", "australia", "england", "india", "sena", "away"), False, True),
    ("MG_034", "Yearly Trend Sparkline", "data", "line_wave_engine", "yearly_sparkline", "kinetic_wipe", "gold_shimmer", ("2023", "2024", "2025", "2026", "year", "season", "since"), False, True),
    ("MG_035", "Era-Adjusted Comparison Bars", "data", "bar_chart_engine", "era_adjusted_bars", "diagonal_slash", "glass_sheen", ("era", "modern", "old", "inflation", "adjusted", "pitch"), False, True),
    ("MG_036", "Win-Probability Wave", "data", "line_wave_engine", "win_prob_wave", "glass_float", "crimson_flash", ("win probability", "chance", "odds", "impossible", "turned"), False, True),
    ("MG_037", "Run-Distribution Histogram", "data", "bar_chart_engine", "histogram_bars", "spring_pop", "electric_cyan", ("distribution", "scores", "innings", "frequency", "spread"), False, True),
    ("MG_038", "Efficiency Quadrant Plot", "data", "radar_grid_engine", "quadrant_plot", "glass_float", "gold_shimmer", ("average vs strike rate", "quadrant", "outlier", "efficiency", "matrix"), False, True),
    ("MG_039", "Multi-Stat Telemetry Grid", "data", "hero_kpi_engine", "telemetry_2x2", "flip_3d", "electric_cyan", ("four", "metrics", "breakdown", "data", "sheet"), False, True),
    ("MG_040", "Percentile Bell Curve", "data", "line_wave_engine", "bell_curve", "kinetic_wipe", "amber_glow", ("outlier", "freak", "rare", "1%", "percentile", "abnormal"), False, True),

    # ===================== 3. FORM (MG_041 - MG_060) =====================
    ("MG_041", "Last-5 Innings Form Strip", "in form", "form_strip_engine", "last5_strip", "broadcast_slide", "emerald_glow", ("last 5", "recent", "form", "innings", "streak", "scores"), False, True),
    ("MG_042", "Last-10 Momentum Ribbon", "form", "form_strip_engine", "last10_ribbon", "kinetic_wipe", "gold_shimmer", ("last 10", "run of form", "consistent", "sequence", "stretch"), False, True),
    ("MG_043", "Hot & Cold Streak Meter", "form", "form_strip_engine", "hot_cold_meter", "diagonal_slash", "crimson_flash", ("hot", "cold", "slump", "purple patch", "fire", "form"), False, True),
    ("MG_044", "Comeback Trajectory Arrow", "form", "line_wave_engine", "comeback_arrow", "spring_pop", "gold_shimmer", ("comeback", "return", "injury", "rehab", "dropped", "back", "revenge"), False, True),
    ("MG_045", "Pressure Index Gauge", "form", "radial_gauge_engine", "pressure_gauge", "radial_sweep", "crimson_flash", ("pressure", "clutch", "knockout", "nerves", "under fire"), False, True),
    ("MG_046", "Peak-vs-Slump Split Card", "form", "h2h_split_engine", "peak_vs_slump", "flip_3d", "amber_glow", ("before", "after", "slump", "peak", "prime", "decline", "dip"), False, True),
    ("MG_047", "Consistency Band Chart", "form", "line_wave_engine", "consistency_band", "glass_float", "emerald_glow", ("consistent", "steady", "reliable", "machine", "never fails"), False, True),
    ("MG_048", "Strike-Rate Surge Wave", "form", "line_wave_engine", "sr_surge_wave", "diagonal_slash", "neon_pulse", ("intent", "aggressive", "transformed", "new version", "2.0"), False, True),
    ("MG_049", "Clutch-Moments Timeline", "form", "timeline_arc_engine", "clutch_timeline", "broadcast_slide", "gold_shimmer", ("clutch", "big match", "final", "semi-final", "delivered"), False, True),
    ("MG_050", "Form Pulse Heartbeat", "form", "line_wave_engine", "form_heartbeat", "floodlight_pulse", "crimson_flash", ("alive", "pulse", "rhythm", "touch", "zone", "flow"), False, True),
    ("MG_051", "Confidence Arc Dial", "form", "radial_gauge_engine", "confidence_arc", "radial_sweep", "emerald_glow", ("confidence", "mentality", "mindset", "fearless", "calm"), False, True),
    ("MG_052", "Bounce-Back Ladder", "form", "checklist_rank_engine", "bounce_ladder", "spring_pop", "gold_shimmer", ("dropped", "domestic", "ranji", "comeback", "proved", "silenced"), False, True),
    ("MG_053", "Season-by-Season Form Bars", "form", "bar_chart_engine", "season_bars", "kinetic_wipe", "electric_cyan", ("ipl 2024", "ipl 2025", "ipl 2026", "season", "seasons", "yearly"), False, True),
    ("MG_054", "Match-Winner Streak Pills", "form", "form_strip_engine", "winner_pills", "spring_pop", "gold_shimmer", ("win", "won", "unbeaten", "streak", "consecutive", "row"), False, True),
    ("MG_055", "Run-Drought Break Stamp", "form", "verdict_stamp_engine", "drought_break", "glitch_snap", "crimson_flash", ("drought", "wait", "finally", "ended", "years", "century"), False, True),
    ("MG_056", "Rising-Star Trajectory", "form", "line_wave_engine", "rising_star_arc", "spring_pop", "neon_pulse", ("young", "debut", "teen", "rising", "future", "breakout", "age"), False, True),
    ("MG_057", "Captaincy Form Split", "form", "h2h_split_engine", "captain_split", "broadcast_slide", "amber_glow", ("captain", "captaincy", "leader", "skipper", "leadership"), False, True),
    ("MG_058", "Home-vs-Away Form Grid", "form", "h2h_split_engine", "home_away_grid", "flip_3d", "electric_cyan", ("home", "away", "overseas", "sena", "foreign", "abroad"), False, True),
    ("MG_059", "ICC Knockout Form Badge", "form", "hero_kpi_engine", "knockout_badge", "spring_pop", "gold_shimmer", ("knockout", "final", "semi", "icc", "champions", "trophy"), False, True),
    ("MG_060", "Pressure-Cooker Meter", "form", "form_strip_engine", "pressure_meter", "glitch_snap", "crimson_flash", ("collapse", "rescue", "pressure", "choke", "nerves", "under"), False, True),

    # ===================== 4. MATCHES (MG_061 - MG_080) =====================
    ("MG_061", "Broadcast Scorecard Board", "matches", "match_board_engine", "scorecard_board", "broadcast_slide", "glass_sheen", ("score", "scorecard", "match", "innings", "runs for", "all out"), False, True),
    ("MG_062", "Over-by-Over Manhattan Bars", "matches", "match_board_engine", "manhattan_overs", "kinetic_wipe", "amber_glow", ("over by over", "death overs", "manhattan", "powerplay overs", "last over", "final over"), False, True),
    ("MG_063", "Chase Equation Ticker", "matches", "match_board_engine", "chase_equation", "glitch_snap", "crimson_flash", ("needed", "balls", "chase", "target", "last over", "finish"), False, True),
    ("MG_064", "Worm Comparison Curve", "matches", "line_wave_engine", "worm_curve", "kinetic_wipe", "electric_cyan", ("chase", "innings", "ahead", "behind", "worm", "comparison"), False, True),
    ("MG_065", "Partnership Bridge Graphic", "matches", "checklist_rank_engine", "partnership_bridge", "broadcast_slide", "gold_shimmer", ("partnership", "stand", "together", "added", "duo", "pair"), False, True),
    ("MG_066", "Final-Over Ball-by-Ball Strip", "matches", "match_board_engine", "ball_by_ball", "spring_pop", "neon_pulse", ("last over", "6 balls", "six balls", "ball by ball", "thriller", "20th over"), False, True),
    ("MG_067", "Series Scoreboard Banner", "matches", "match_board_engine", "series_banner", "broadcast_slide", "gold_shimmer", ("series", "test series", "bgt", "ashes", "3-0", "2-1", "whitewash"), False, True),
    ("MG_068", "Knockout Bracket Path", "matches", "timeline_arc_engine", "knockout_bracket", "kinetic_wipe", "electric_cyan", ("quarter", "semi", "final", "playoffs", "qualifier", "eliminator"), False, True),
    ("MG_069", "Turning-Point Match Clock", "matches", "timeline_arc_engine", "turning_clock", "glitch_snap", "crimson_flash", ("turning point", "moment", "changed", "catch", "run out", "wicket"), False, True),
    ("MG_070", "Powerplay vs Death Split", "matches", "h2h_split_engine", "pp_vs_death", "diagonal_slash", "amber_glow", ("powerplay", "death", "first 6", "last 4", "overs"), False, True),
    ("MG_071", "Fall-of-Wickets Timeline", "matches", "match_board_engine", "fow_timeline", "broadcast_slide", "crimson_flash", ("collapse", "wickets", "hat-trick", "tumble", "fow", "for"), False, True),
    ("MG_072", "Toss-to-Result Flow", "matches", "timeline_arc_engine", "toss_to_result", "glass_float", "emerald_glow", ("toss", "bat first", "chase", "dew", "pitch", "result"), False, True),
    ("MG_073", "Venue Pitch Report Card", "matches", "radar_grid_engine", "pitch_report", "glass_float", "amber_glow", ("pitch", "ground", "stadium", "spin", "pace", "bounce", "wankhede", "mcg"), False, True),
    ("MG_074", "Super-Over Thriller Board", "matches", "match_board_engine", "super_over_board", "glitch_snap", "crimson_flash", ("super over", "tie", "tied", "last ball", "dramatic", "thriller"), False, True),
    ("MG_075", "Chase-Master Run-Rate Meter", "matches", "radial_gauge_engine", "rrr_meter", "radial_sweep", "neon_pulse", ("required rate", "rrr", "chase", "target", "run chase"), False, True),
    ("MG_076", "Collapse-Alert Red Strip", "matches", "verdict_stamp_engine", "collapse_alert", "glitch_snap", "crimson_flash", ("collapse", "36 all out", "shock", "disaster", "crumbled", "bundle"), False, True),
    ("MG_077", "Winning-Shot Replay Frame", "matches", "player_dossier_engine", "winning_frame", "spring_pop", "gold_shimmer", ("winning shot", "six", "finishes off", "celebration", "victory"), True, False),
    ("MG_078", "Match-Summary Telemetry", "matches", "match_board_engine", "match_telemetry", "broadcast_slide", "electric_cyan", ("match", "summary", "win by", "margin", "man of the match"), False, True),
    ("MG_079", "Team Matchup Banner", "matches", "h2h_split_engine", "team_matchup", "diagonal_slash", "gold_shimmer", ("india vs", "ind vs", "csk vs", "rcb vs", "mi vs", "aus vs", "pak vs"), False, True),
    ("MG_080", "Thriller Margin Stamp", "matches", "verdict_stamp_engine", "margin_stamp", "spring_pop", "amber_glow", ("by 1 run", "by 1 wicket", "last ball", "nail-biter", "narrow"), False, True),

    # ===================== 5. PLAYERS (MG_081 - MG_100) =====================
    ("MG_081", "Player Spotlight Bio Card", "players", "player_dossier_engine", "spotlight_bio", "spring_pop", "gold_shimmer", ("player", "star", "legend", "hero", "cricketer", "spotlight"), True, False),
    ("MG_082", "Head-to-Head Dual Split", "players", "h2h_split_engine", "player_h2h", "diagonal_slash", "crimson_flash", ("vs", "versus", "better", "compare", "rivalry", "head to head"), True, False),
    ("MG_083", "Jersey Number Tribute Frame", "players", "player_dossier_engine", "jersey_tribute", "flip_3d", "gold_shimmer", ("jersey", "number 7", "number 18", "number 10", "number 45", "iconic"), True, False),
    ("MG_084", "Career Era Timeline Ribbon", "players", "timeline_arc_engine", "career_ribbon", "broadcast_slide", "amber_glow", ("debut", "career", "journey", "from", "to", "years"), True, False),
    ("MG_085", "Scouting Attribute Bars", "players", "bar_chart_engine", "scouting_bars", "kinetic_wipe", "electric_cyan", ("technique", "temperament", "power", "timing", "skill", "scout"), True, False),
    ("MG_086", "Mystery Silhouette Vault", "players", "player_dossier_engine", "mystery_vault", "glitch_snap", "amber_glow", ("hint", "guess", "mystery", "pehchaano", "who is", "clue"), False, True),
    ("MG_087", "Hall-of-Fame Gold Plaque", "players", "player_dossier_engine", "hof_plaque", "flip_3d", "gold_shimmer", ("goat", "hall of fame", "greatest", "immortal", "god of cricket", "legend"), True, False),
    ("MG_088", "Captaincy Record Crest", "players", "player_dossier_engine", "captain_crest", "spring_pop", "gold_shimmer", ("captaincy record", "win rate as captain", "as captain", "captaincy era", "icc trophies as captain"), True, False),
    ("MG_089", "Debut-to-Legend Arc", "players", "timeline_arc_engine", "debut_to_legend", "kinetic_wipe", "emerald_glow", ("debut", "first match", "rise", "journey", "story"), True, False),
    ("MG_090", "Signature Shot Callout", "players", "player_dossier_engine", "signature_shot", "diagonal_slash", "neon_pulse", ("cover drive", "helicopter", "pull shot", "yorker", "doosra", "googly"), True, False),
    ("MG_091", "Rival Face-Off Split", "players", "h2h_split_engine", "rival_faceoff", "glitch_snap", "crimson_flash", ("battle", "bowler vs", "batter vs", "rivalry", "duel", "contest"), True, False),
    ("MG_092", "All-Rounder Dual Balance", "players", "h2h_split_engine", "allrounder_balance", "glass_float", "emerald_glow", ("all-rounder", "bat and ball", "batting", "bowling", "both"), True, False),
    ("MG_093", "IPL Franchise Journey Strip", "players", "timeline_arc_engine", "ipl_journey", "broadcast_slide", "amber_glow", ("ipl", "auction", "franchise", "csk", "mi", "rcb", "kkr", "srh"), True, False),
    ("MG_094", "World-Cup Hero Spotlight", "players", "player_dossier_engine", "wc_hero_card", "floodlight_pulse", "gold_shimmer", ("world cup", "hero", "2011", "2023", "2024", "2007", "1983", "champion"), True, False),
    ("MG_095", "Unsung-Hero Dossier", "players", "player_dossier_engine", "unsung_dossier", "glass_float", "electric_cyan", ("underrated", "forgotten", "unsung", "nobody talks", "hidden", "silent"), True, False),
    ("MG_096", "Clutch-Finisher Badge", "players", "player_dossier_engine", "finisher_badge", "spring_pop", "neon_pulse", ("finisher", "chase", "last over", "ice", "cool", "clutch"), True, False),
    ("MG_097", "Pace-vs-Spin Archetype Card", "players", "h2h_split_engine", "pace_vs_spin", "kinetic_wipe", "electric_cyan", ("pace vs spin", "against spin", "against pace", "vs pace", "vs spin", "pacer", "spinner"), False, True),
    ("MG_098", "Generation-Bridge Split", "players", "h2h_split_engine", "gen_bridge", "flip_3d", "gold_shimmer", ("generation", "old vs new", "legacy", "successor", "next", "torch"), True, False),
    ("MG_099", "Playing-XI Role Badge", "players", "player_dossier_engine", "xi_role_badge", "broadcast_slide", "emerald_glow", ("playing xi", "opener", "number 3", "middle order", "squad", "selection"), True, False),
    ("MG_100", "Legend Tribute Frame", "players", "player_dossier_engine", "tribute_frame", "glass_float", "gold_shimmer", ("retire", "retirement", "farewell", "tribute", "end of an era", "salute"), True, False),

    # ===================== 6. NARRATIVE / DEBATE (MG_101 - MG_120) =====================
    ("MG_101", "Hot-Take Verdict Stamp", "narrative_debate", "verdict_stamp_engine", "hot_take_stamp", "glitch_snap", "crimson_flash", ("truth", "reality", "hot take", "overrated", "underrated", "debate"), False, True),
    ("MG_102", "Myth-vs-Fact Split Card", "narrative_debate", "h2h_split_engine", "myth_vs_fact", "flip_3d", "emerald_glow", ("myth", "fact", "lie", "actually", "wrong", "truth", "fake"), False, True),
    ("MG_103", "Three-Point Evidence Checklist", "narrative_debate", "checklist_rank_engine", "evidence_checklist", "broadcast_slide", "gold_shimmer", ("reasons", "points", "proof", "why", "three", "3"), False, True),
    ("MG_104", "Viral Quote Spotlight", "narrative_debate", "verdict_stamp_engine", "quote_spotlight", "glass_float", "amber_glow", ("said", "quote", "interview", "comment", "statement", "revealed"), False, True),
    ("MG_105", "Poll Vote Battle Card", "narrative_debate", "checklist_rank_engine", "poll_battle", "spring_pop", "crimson_flash", ("comment", "vote", "yes ya no", "aap batao", "follow", "opinion"), False, True),
    ("MG_106", "Countdown Rank Tower", "narrative_debate", "checklist_rank_engine", "countdown_tower", "spring_pop", "gold_shimmer", ("number 4", "number 3", "number 2", "number 1", "countdown", "rank"), False, True),
    ("MG_107", "Unpopular-Opinion Banner", "narrative_debate", "verdict_stamp_engine", "unpopular_banner", "diagonal_slash", "crimson_flash", ("unpopular", "controversial", "bold", "nobody admits", "harsh"), False, True),
    ("MG_108", "Controversy Timeline Strip", "narrative_debate", "timeline_arc_engine", "controversy_strip", "glitch_snap", "crimson_flash", ("controversy", "ban", "drama", "clash", "spat", "rift"), False, True),
    ("MG_109", "Fact-Check Proof Stamp", "narrative_debate", "news_fact_cutout_engine", "fact_check_stamp", "spring_pop", "emerald_glow", ("verified", "proved", "proof", "numbers don't lie", "stat check"), False, True),
    ("MG_110", "Debate-Scale Balance", "narrative_debate", "h2h_split_engine", "debate_balance", "glass_float", "amber_glow", ("better", "or", "choice", "pick", "debate", "who wins"), False, True),
    ("MG_111", "Breaking-News Lower-Third", "narrative_debate", "news_fact_cutout_engine", "breaking_ticker", "broadcast_slide", "crimson_flash", ("breaking", "just in", "official", "announced", "confirmed", "update"), False, True),
    ("MG_112", "Behind-the-Numbers Callout", "narrative_debate", "news_fact_cutout_engine", "behind_numbers", "kinetic_wipe", "electric_cyan", ("hidden", "secret", "nobody noticed", "deep", "insane", "crazy"), False, True),
    ("MG_113", "Redacted Proof Reveal", "narrative_debate", "news_fact_cutout_engine", "redacted_reveal", "glitch_snap", "amber_glow", ("secret", "exposed", "revealed", "clue", "mystery", "archive"), False, True),
    ("MG_114", "Fan-Verdict Comment Prompt", "narrative_debate", "checklist_rank_engine", "fan_verdict", "spring_pop", "gold_shimmer", ("comment", "batao", "agree", "disagree", "follow", "@zeronoisecricket"), False, True),
    ("MG_115", "Legacy-Meter Bar", "narrative_debate", "bar_chart_engine", "legacy_meter", "kinetic_wipe", "gold_shimmer", ("legacy", "greatest", "impact", "forever", "history"), False, True),
    ("MG_116", "What-If Scenario Split", "narrative_debate", "h2h_split_engine", "what_if_split", "flip_3d", "electric_cyan", ("what if", "imagine", "agar", "if", "alternate"), False, True),
    ("MG_117", "Selection-Snub Dossier", "narrative_debate", "verdict_stamp_engine", "snub_dossier", "diagonal_slash", "crimson_flash", ("dropped", "ignored", "snub", "unfair", "selectors", "bench"), False, True),
    ("MG_118", "Record-Alert Flash Banner", "narrative_debate", "verdict_stamp_engine", "record_alert", "floodlight_pulse", "gold_shimmer", ("alert", "shattered", "broken", "record", "historic"), False, True),
    ("MG_119", "GOAT-Tier Pyramid", "narrative_debate", "checklist_rank_engine", "goat_pyramid", "spring_pop", "gold_shimmer", ("tier", "goat", "elite", "league of his own", "top"), False, True),
    ("MG_120", "Zero-Noise Final Verdict", "narrative_debate", "verdict_stamp_engine", "final_verdict", "broadcast_slide", "gold_shimmer", ("verdict", "conclusion", "bottom line", "zero noise", "final"), False, True),
    # ===================== 7. EDITORIAL VIRAL METAPHORS (MG_121 - MG_123) =====================
    ("MG_121", "Milestone Square Grid", "stats", "milestone_grid_engine", "square_grid", "spring_pop", "gold_shimmer", ("consecutive", "streak", "matches", "seasons", "in a row", "straight", "first ever", "record"), False, True),
    ("MG_122", "Legend Strikethrough Proof", "narrative_debate", "legend_strikethrough_engine", "strikethrough_proof", "kinetic_wipe", "gold_shimmer", ("never", "only", "kohli", "rohit", "dhoni", "alone", "unmatched", "exceptional", "greater"), False, True),
    ("MG_123", "35mm Filmstrip Contact Sheet", "players", "filmstrip_sheet_engine", "contact_sheet_3x3", "glass_float", "gold_shimmer", ("legacy", "era", "favourite", "moment", "journey", "iconic", "career", "goat", "aura"), True, False),
]

MOTION_GRAPHICS_CATALOG: List[Dict[str, Any]] = [
    {
        "id": pid,
        "name": name,
        "category": cat,
        "renderer_family": family,
        "layout_variant": variant,
        "entrance_motion": entrance,
        "accent_fx": fx,
        "keywords": list(kws),
        "requires_photo": req_photo,
        "safe_when_locked": safe_locked,
    }
    for (pid, name, cat, family, variant, entrance, fx, kws, req_photo, safe_locked) in _RAW_PRESET_SPECS
]

PRESET_BY_ID: Dict[str, Dict[str, Any]] = {p["id"]: p for p in MOTION_GRAPHICS_CATALOG}

_CATEGORY_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "form": (
        "form", "streak", "last 5", "last 10", "comeback", "slump", "drought", "rehab",
        "injury", "dropped", "purple patch", "recent", "consistent", "clutch", "pressure",
        "prime", "decline", "bounce back", "in-form", "out of form",
    ),
    "matches": (
        "match", "innings", "chase", "target", "over", "overs", "powerplay", "death overs",
        "scorecard", "partnership", "super over", "final", "semi-final", "series", "bgt",
        "ashes", "collapse", "all out", "wicket", "last ball", "thriller", "toss", "pitch",
        "venue", "stadium", "turning point", "run rate",
    ),
    "data": (
        "chart", "graph", "breakdown", "percentage", "%", "ratio", "distribution", "split",
        "phase", "wagon", "radar", "quadrant", "trend", "yearly", "season", "era-adjusted",
        "win probability", "dot ball", "boundary", "comparison", "across", "data",
    ),
    "stats": (
        "runs", "wickets", "average", "strike rate", "economy", "century", "centuries",
        "hundreds", "fifties", "record", "milestone", "trophy", "trophies", "fastest",
        "highest", "most", "all-time", "world cup", "stat", "numbers", "figures", "kmph",
    ),
    "players": (
        "player", "legend", "goat", "captain", "jersey", "debut", "career", "retire",
        "underrated", "unsung", "finisher", "opener", "all-rounder", "rivalry", "vs",
        "versus", "head to head", "playing xi", "hero", "star", "batsman", "bowler",
    ),
    "narrative_debate": (
        "comment", "yes ya no", "follow", "vote", "debate", "myth", "fact", "truth",
        "hot take", "unpopular", "controversy", "quote", "what if", "verdict", "snub",
        "breaking", "announced", "reasons", "proof", "countdown", "tier",
    ),
}

# Specialized Remotion visual types that should stay untouched when already explicitly chosen
_PRESERVE_SPECIALIZED_VISUAL_TYPES = {
    "locked_reveal_card",
    "silhouette_clue_constellation",
    "pixel_mystery_reveal",
    "comment_bubble_poll",
    "poll_end",
    "playing_xi_grid",
    "stumps_ball_shatter",
    "reddit_hook_card",
    "full_bleed_cinematic",
    "split_top_bottom",
    "three_stack_collage",
    "legend_elimination_grid",
    "news_quote_card",
    "maiden_over_counter",
    "pop_art_cutout",
    "abc_poll_card",
}


def _load_recent_preset_ids() -> List[str]:
    try:
        if RECENT_MG_STATE_PATH.exists():
            data = json.loads(RECENT_MG_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [str(x) for x in data[-60:]]
    except Exception:
        pass
    return []


def _save_recent_preset_ids(recent_ids: List[str]) -> None:
    try:
        RECENT_MG_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECENT_MG_STATE_PATH.write_text(
            json.dumps(recent_ids[-60:], indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _extract_numeric_metrics(text: str, stat_badge: str = "") -> List[Dict[str, Any]]:
    """Extracts up to 4 real numeric metrics from scene text/badge (zero invented data)."""
    combined = f"{stat_badge} {text}".strip()
    found: List[Dict[str, Any]] = []
    seen: set[str] = set()
    seen_nums: Dict[str, int] = {}
    # Preserve hyphenated bowling figures like '8-0-39-0' or '3-0-12-1' so '0' maidens NEVER becomes the hero KPI on a dial!
    hyphen_bowl_pat = re.compile(r"\b(\d{1,2}(?:\.\d)?)-(\d{1,2})-(\d{1,3})-(\d{1,2})\b")
    def _strip_hyphen_bowl(m: re.Match) -> str:
        ov_s, md_s, rn_s, wk_s = m.group(1), m.group(2), m.group(3), m.group(4)
        fig = f"{wk_s}/{rn_s} ({ov_s} OV)"
        if fig not in seen:
            seen.add(fig)
            found.append({"display": f"{wk_s}/{rn_s}", "value": max(1.0, float(wk_s) * 10.0), "label": f"IN {ov_s} OVERS"})
        return " "
    combined = hyphen_bowl_pat.sub(_strip_hyphen_bowl, combined)
    # Preserve team innings scores like '362/9', '284/5', '359/9' intact so '359/9' NEVER splits into '359' + stray '9'!
    team_score_pat = re.compile(r"\b(\d{2,3})\s*/\s*(\d{1,2})\b")
    def _strip_team_scores(m: re.Match) -> str:
        runs_s, wkts_s = m.group(1), m.group(2)
        if int(runs_s) >= 30 and int(wkts_s) <= 10:
            sc_tok = f"{runs_s}/{wkts_s}"
            if sc_tok not in seen:
                seen.add(sc_tok)
                seen_nums[runs_s] = len(found)
                found.append({"display": sc_tok, "value": float(runs_s), "label": "SCORE"})
            return " "
        return m.group(0)
    combined = team_score_pat.sub(_strip_team_scores, combined)
    # Preserve bowling figures like '3/35', '3 / 35 WICKETS', '6/19' intact so '3/35' NEVER becomes '35 WICKETS'!
    bowl_pat = re.compile(r"\b(\d{1,2})\s*/\s*(\d{1,3})\s*(?:wickets?|wkts?)?\b", re.IGNORECASE)
    for bm in bowl_pat.finditer(combined):
        w, r_con = bm.group(1), bm.group(2)
        if int(w) <= 10:
            fig = f"{w}/{r_con}"
            if fig not in seen:
                seen.add(fig)
                found.append({"display": fig, "value": float(w), "label": "FIGURES"})
    combined = bowl_pat.sub(" ", combined)
    # Match patterns like '15,921 runs', '200 matches', '53.78 avg', '142.5 SR', '24 wickets', '88%'
    pattern = re.compile(
        r"\b(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(%|runs?|wickets?|wkts?|matches?|innings?|centuries|hundreds|fifties|years?|overs?|balls?|kmph|mph|sr|avg|econ|titles?|trophies|sixes|fours|cr)?\b",
        re.IGNORECASE,
    )
    for m in pattern.finditer(combined):
        raw_num = m.group(1)
        unit = (m.group(2) or "").strip()
        num_clean = raw_num.replace(",", "")
        try:
            val = float(num_clean)
        except ValueError:
            continue
        # Skip plain scene-index numbers (1, 2, 3) and bare 4-digit calendar years (1900-2035) so years never tower on bar charts!
        if not unit and (val in (1.0, 2.0, 3.0) or (1900.0 <= val <= 2035.0 and "." not in num_clean)):
            continue
        _norm_u = re.sub(r"s$", "", unit.lower()) if len(unit) > 2 else unit.lower()
        key = f"{num_clean}:{_norm_u}"
        if key in seen:
            continue
        display_str = f"{raw_num}{unit if unit == '%' else (' ' + unit.upper() if unit else '')}".strip()
        if num_clean in seen_nums:
            prev_idx = seen_nums[num_clean]
            if unit and not found[prev_idx].get("label"):
                found[prev_idx]["display"] = display_str
                found[prev_idx]["label"] = unit.upper()
                seen.add(key)
            continue
        seen.add(key)
        seen_nums[num_clean] = len(found)
        found.append({
            "display": display_str,
            "value": val,
            "label": unit.upper() if unit else "",
        })
        if len(found) >= 4:
            break
    return found


def _extract_form_tokens(text: str, visual_items: List[str]) -> List[str]:
    """Extracts real form tokens (W/L/50/100/etc.) if present in visual_items or narration."""
    tokens: List[str] = []
    for item in visual_items:
        clean = str(item).strip().upper()
        if clean and len(clean) <= 10:
            tokens.append(clean)
    if tokens:
        return tokens[:6]
    # Look for explicit score sequences like "102, 45, 88, 12, 76" or "W W L W W"
    wl = re.findall(r"\b([WLDT])\b", text)
    if len(wl) >= 3:
        return wl[:6]
    scores = re.findall(r"\b(\d{1,3}\*?)\b", text)
    if len(scores) >= 3:
        return scores[:5]
    return []


def analyze_scene_visual_need(
    scene_dict: Dict[str, Any],
    script_archetype: str = "standard_explainer",
    scene_index: int = 0,
    total_scenes: int = 6,
) -> Dict[str, Any]:
    """
    Analyzes a Reel scene to determine what visual category is genuinely required
    ('stats', 'data', 'form', 'matches', 'players', 'narrative_debate') and extracts
    only grounded scene data for rendering.
    """
    narration = str(scene_dict.get("narration") or "")
    headline = str(scene_dict.get("onScreenText") or "")
    stat_badge = str(scene_dict.get("statBadge") or "")
    badge_tag = str(scene_dict.get("badgeTag") or "")
    player_tag = str(scene_dict.get("playerNameTag") or "")
    compare_left = str(scene_dict.get("compareLeft") or "").strip()
    compare_right = str(scene_dict.get("compareRight") or "").strip()
    compare_left_val = str(scene_dict.get("compareLeftVal") or "").strip()
    compare_right_val = str(scene_dict.get("compareRightVal") or "").strip()
    visual_items = [str(x).strip() for x in (scene_dict.get("visualItems") or []) if str(x).strip()]
    vtype = str(scene_dict.get("visualType") or "")
    is_locked = bool(scene_dict.get("revealLocked")) or (
        script_archetype == "three_hint_quiz" and int(scene_dict.get("sceneNumber", scene_index + 1)) <= 3
    )
    has_photo = bool(scene_dict.get("bgDataUri") or scene_dict.get("cutoutDataUri"))

    blob = f"{headline} {narration} {stat_badge} {badge_tag} {' '.join(visual_items)}".lower()
    metrics = _extract_numeric_metrics(f"{headline} {narration}", stat_badge)
    form_tokens = _extract_form_tokens(f"{headline} {narration}", visual_items)

    # Guard against nonsensical 'MATCHES VS RUNS' compare pairs
    _NON_VS_TOKENS = {"MATCHES", "RUNS", "INNINGS", "WICKETS", "AVERAGE", "NETS", "TRIALS", "DEAL", "BID", "AUCTION", "DOMESTIC", "GULLY"}
    bad_vs_pair = (
        {compare_left.upper(), compare_right.upper()}.issubset(_NON_VS_TOKENS)
        or compare_left.upper() in _NON_VS_TOKENS
        or compare_right.upper() in _NON_VS_TOKENS
    )
    has_valid_compare = bool(compare_left and compare_right and not bad_vs_pair)

    scores: Dict[str, float] = {cat: 0.0 for cat in _CATEGORY_KEYWORDS}
    for cat, kws in _CATEGORY_KEYWORDS.items():
        for kw in kws:
            if kw in blob:
                scores[cat] += 2.0 if len(kw) > 5 else 1.2

    # Structural boosts based on actual scene data
    if is_locked:
        scores["players"] += 2.5  # Will pick safe_when_locked mystery vault or stat clue
    if scene_index == total_scenes - 1 and any(k in blob for k in ("comment", "follow", "yes", "vote", "batao")):
        scores["narrative_debate"] += 4.5
    if has_valid_compare:
        scores["players"] += 2.5
        scores["data"] += 1.5
    if len(metrics) >= 2:
        scores["data"] += 2.2
        scores["stats"] += 1.8
    elif len(metrics) == 1:
        scores["stats"] += 2.6
    if len(form_tokens) >= 3:
        scores["form"] += 3.0
    if vtype in ("scoreboard", "over_block_grid", "ball_tiles"):
        scores["matches"] += 3.0
    elif vtype in ("stat_bar", "odometer_stat_tiles", "dot_matrix_counter", "trophy_grid"):
        scores["stats"] += 2.5
    elif vtype in ("cumulative_line_race", "donut_share_ring", "dual_arc_speedometer", "dot_vs_dot_grid"):
        scores["data"] += 2.5
    elif vtype in ("timeline", "milestone_ladder_strip"):
        scores["form"] += 1.8
        scores["players"] += 1.5

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    primary_category = ranked[0][0] if ranked[0][1] > 0 else ("stats" if metrics else "players")

    return {
        "category": primary_category,
        "scores": {k: round(v, 2) for k, v in ranked},
        "metrics": metrics,
        "form_tokens": form_tokens,
        "has_valid_compare": has_valid_compare,
        "bad_vs_pair": bad_vs_pair,
        "is_locked": is_locked,
        "has_photo": has_photo,
        "visual_items": visual_items,
        "player_tag": player_tag,
        "blob": blob,
    }


def select_motion_graphic_for_scene(
    scene_dict: Dict[str, Any],
    *,
    script_archetype: str = "standard_explainer",
    scene_index: int = 0,
    total_scenes: int = 6,
    used_preset_ids: Optional[set[str]] = None,
    used_families: Optional[List[str]] = None,
    recent_global_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Selects the single most relevant, non-repeating preset from the 120-preset catalog
    for the given scene and returns a complete, Remotion-ready motionGraphic config dict.
    """
    analysis = analyze_scene_visual_need(
        scene_dict,
        script_archetype=script_archetype,
        scene_index=scene_index,
        total_scenes=total_scenes,
    )
    target_cat = analysis["category"]
    blob = analysis["blob"]
    is_locked = analysis["is_locked"]
    has_photo = analysis["has_photo"]
    has_valid_compare = analysis["has_valid_compare"]
    used_ids = used_preset_ids or set()
    used_fams = used_families or []
    recent_ids = set(recent_global_ids or [])

    best_preset: Optional[Dict[str, Any]] = None
    best_score = -1e9

    for preset in MOTION_GRAPHICS_CATALOG:
        # Strict relevance & spoiler guards
        if is_locked and not preset["safe_when_locked"]:
            continue
        if preset["requires_photo"] and not has_photo:
            continue
        if preset["renderer_family"] == "h2h_split_engine" and not has_valid_compare:
            # Never show a VS card (e.g. NETS VS 4.0 CR) unless there is a true valid comparison
            if target_cat != "narrative_debate" or preset["layout_variant"] not in ("myth_vs_fact", "peak_vs_slump", "what_if_split"):
                continue
        if preset["renderer_family"] == "line_wave_engine" and len(analysis["metrics"]) < 2:
            # Never render a 6-dot cumulative line curve for a single scalar stat
            continue
        if preset["renderer_family"] == "radial_gauge_engine":
            if "speedometer" in str(preset.get("title", "")).lower() and any(k in blob for k in ("wicket", "wkts", "test matches", "career runs")) and "strike rate" not in blob:
                continue
            if "economy" in preset["name"].lower() and any(k in blob for k in ("crore", "cr ", "pay gap", "salary", "auction", "financial", "contract", "market")):
                continue
        if preset["renderer_family"] == "radial_gauge_engine" and not analysis["metrics"]:
            # Never stuff plain text (e.g. GUJARAT DOMESTIC) into a circular radial dial
            continue
        if preset["renderer_family"] == "match_board_engine":
            if any(k in blob for k in ("no. 4", "no. 3", "no. 2", "no. 1", "number 4", "number 3", "number 2", "number 1", "net bowler", "auction", "contract", "crore deal", "crorepat")):
                continue
            _has_over_ctx = any(k in blob for k in ("over", "ball", "chase", "target", "run rate", "powerplay", "innings", "scorecard"))
            if not (_has_over_ctx and analysis["metrics"]):
                continue

        score = 0.0
        if preset["category"] == target_cat:
            score += 10.0
        else:
            # Allow secondary category only if strong keyword match
            score += analysis["scores"].get(preset["category"], 0.0) * 0.6

        # Keyword relevance inside this preset
        for kw in preset["keywords"]:
            if kw in blob:
                score += 3.2

        # Anti-repetition penalties (same Reel + cross-Reel freshness)
        if preset["id"] in used_ids:
            score -= 50.0
        if used_fams and preset["renderer_family"] == used_fams[-1]:
            score -= 8.0
        elif preset["renderer_family"] in used_fams:
            score -= 3.0
        if preset["id"] in recent_ids:
            score -= 7.5
        if preset["renderer_family"] == "checklist_rank_engine" and recent_ids:
            score -= 3.5
        if preset["renderer_family"] == "form_strip_engine" and not analysis.get("form_tokens"):
            score -= 40.0

        # Deterministic tie-breaker spread across the 120 catalog
        tie_hash = (sum(ord(c) for c in (preset["id"] + str(scene_dict.get("onScreenText", "")))) + scene_index * 17) % 100
        score += tie_hash * 0.01

        if score > best_score:
            best_score = score
            best_preset = preset

    if best_preset is None:
        best_preset = MOTION_GRAPHICS_CATALOG[0]

    # Build grounded visual payload from real scene data (no fabricated stats)
    metrics = analysis["metrics"]
    primary_metric = metrics[0]["display"] if metrics else (str(scene_dict.get("statBadge") or "").strip() or str(scene_dict.get("onScreenText") or "")[:18])
    raw_lbl = (metrics[0]["label"] if metrics else "").strip()
    _VAGUE_METRIC_LABELS = {"MYSTERY", "NUMBERS", "METRIC", "STORY", "FACT", "FACTS", "UPDATE", "INFO", "STATS", "STAT", "REEL", "VIRAL", "ARCHIVE"}
    badge_clean = str(scene_dict.get("badgeTag") or "").strip()
    if badge_clean.upper() in _VAGUE_METRIC_LABELS:
        badge_clean = ""
    # Extract real unit from statBadge if raw_lbl is vague (e.g., "241 TEST WICKETS" -> "TEST WICKETS")
    _stat_unit = re.sub(r"^[\d.,+/%\s-]+", "", str(scene_dict.get("statBadge") or "")).strip()
    # Never display generic "METRIC"/"MYSTERY"/"NUMBERS" or repeat a unit already inside primary_metric
    if not raw_lbl or raw_lbl.upper() in _VAGUE_METRIC_LABELS or raw_lbl.upper() in primary_metric.upper():
        if _stat_unit and _stat_unit.upper() not in primary_metric.upper() and _stat_unit.upper() not in _VAGUE_METRIC_LABELS:
            primary_label = _stat_unit[:26]
        elif badge_clean and badge_clean.upper() not in primary_metric.upper():
            primary_label = badge_clean[:26]
        else:
            primary_label = ""
    else:
        primary_label = raw_lbl
    secondary_metric = metrics[1]["display"] if len(metrics) > 1 else ""
    secondary_label = metrics[1]["label"] if len(metrics) > 1 else ""

    data_points: List[Dict[str, Any]] = []
    if metrics:
        max_val = max(m["value"] for m in metrics) or 1.0
        for m in metrics:
            data_points.append({
                "label": m["label"],
                "display": m["display"],
                "value": m["value"],
                "pct": round(min(100.0, max(12.0, (m["value"] / max_val) * 100.0)), 1),
            })
    elif analysis["visual_items"]:
        for idx_i, item in enumerate(analysis["visual_items"][:5]):
            data_points.append({
                "label": item[:28],
                "display": item[:28],
                "value": max(20, 100 - idx_i * 15),
                "pct": max(25, 95 - idx_i * 14),
            })

    return {
        "presetId": best_preset["id"],
        "presetName": best_preset["name"],
        "category": best_preset["category"],
        "rendererFamily": best_preset["renderer_family"],
        "layoutVariant": best_preset["layout_variant"],
        "entranceMotion": best_preset["entrance_motion"],
        "accentFx": best_preset["accent_fx"],
        "primaryMetric": primary_metric,
        "primaryLabel": primary_label,
        "secondaryMetric": secondary_metric,
        "secondaryLabel": secondary_label,
        "dataPoints": data_points,
        "formTokens": analysis["form_tokens"],
        "catalogSize": len(MOTION_GRAPHICS_CATALOG),
    }


def assign_motion_graphics_for_reel(
    remotion_scenes: List[Dict[str, Any]],
    script_archetype: str = "standard_explainer",
) -> List[Dict[str, Any]]:
    """
    Runs the 120-preset analyzer across every scene in a Reel, attaches a tailored
    `motionGraphic` spec to every scene, and upgrades repetitive stat/data/form/match/player
    cards to `motion_graphic_studio` while preserving specialized quiz/poll templates.
    """
    recent_global = _load_recent_preset_ids()
    used_ids: set[str] = set()
    used_families: List[str] = []
    newly_used: List[str] = []
    total = len(remotion_scenes)

    # Visual types that commonly repeat the same static/generic look and benefit most from the 120-preset studio
    _UPGRADEABLE_TYPES = {
        "stat_bar", "odometer_stat_tiles", "dot_matrix_counter", "scoreboard",
        "timeline", "trophy_grid", "ball_tiles", "jersey_2d",
        "cumulative_line_race", "dual_arc_speedometer", "dot_vs_dot_grid",
        "over_block_grid", "donut_share_ring", "milestone_ladder_strip",
        "procedural_motion_canvas", "vs_split", "checklist_card", "balance_scale",
    }

    for idx, sc in enumerate(remotion_scenes):
        mg = select_motion_graphic_for_scene(
            sc,
            script_archetype=script_archetype,
            scene_index=idx,
            total_scenes=total,
            used_preset_ids=used_ids,
            used_families=used_families,
            recent_global_ids=recent_global,
        )
        sc["motionGraphic"] = mg
        used_ids.add(mg["presetId"])
        used_families.append(mg["rendererFamily"])
        newly_used.append(mg["presetId"])

        vtype = str(sc.get("visualType") or "")
        is_locked = bool(sc.get("revealLocked")) or (
            script_archetype == "three_hint_quiz" and int(sc.get("sceneNumber", idx + 1)) <= 3
        )
        # v2.0 Applicable-Only Data Guard: only upgrade to dark motion-graphic dashboards when
        # the scene actually carries numeric stats/comparisons; keep pure narrative story beats visual!
        _scene_num_probe = " ".join([
            str(sc.get("statBadge") or ""),
            str(sc.get("compareLeftVal") or ""),
            str(sc.get("compareRightVal") or ""),
            str(sc.get("onScreenText") or ""),
        ])
        _has_real_number = bool(re.search(r"\d", _scene_num_probe))
        _family = str(mg.get("rendererFamily") or "")
        if not is_locked and vtype not in _PRESERVE_SPECIALIZED_VISUAL_TYPES:
            if vtype in _UPGRADEABLE_TYPES:
                if _has_real_number or _family not in ("checklist_rank_engine", "radar_grid_engine"):
                    sc["visualType"] = "motion_graphic_studio"
                elif sc.get("bgDataUri"):
                    sc["visualType"] = "full_bleed_cinematic"

    _save_recent_preset_ids(recent_global + newly_used)
    return remotion_scenes
