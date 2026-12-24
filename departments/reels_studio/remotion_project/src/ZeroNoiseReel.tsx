import React from "react";
import {
  AbsoluteFill,
  Img,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface SceneItem {
  sceneNumber: number;
  onScreenText: string;
  narration: string;
  animationStyle: string;
  visualType?: string;
  statBadge: string;
  playerNameTag?: string;
  badgeTag?: string;
  compareLeft?: string;
  compareRight?: string;
  compareLeftVal?: string;
  compareRightVal?: string;
  durationSec: number;
  bgDataUri: string;
  cutoutDataUri: string;
  leftPhotoDataUri?: string;
  rightPhotoDataUri?: string;
}

export interface ZeroNoiseReelProps {
  eyebrow: string;
  themeAccent: string;
  visualTemplate?: "scrapbook_board" | "broadcast_dataviz" | "cinematic_doc" | "stadium_cutout_2d";
  captionStyle?: "pill_red" | "bold_yellow";
  seoKeywords?: string[];
  pollCta?: string;
  totalFrames: number;
  fps: number;
  scenes: SceneItem[];
}

const parseNumeric = (val?: string): number => {
  if (!val) return 0;
  const cleaned = val.replace(/[^0-9.]/g, "");
  const n = parseFloat(cleaned);
  return Number.isFinite(n) ? n : 0;
};

/** 2D Illustrated Jersey Card — clean zero-junk cricket visual when a player photo isn't verified */
const IllustratedJerseyCard: React.FC<{
  name: string;
  badge: string;
  accent: string;
  sceneNumber: number;
  lightMode?: boolean;
}> = ({ name, badge, accent, sceneNumber, lightMode = false }) => {
  const upperName = (name || "CRICKET").toUpperCase();
  const JERSEY_MAP: Record<string, { num: string; color: string }> = {
    KOHLI: { num: "18", color: "#DC2626" },
    ROHIT: { num: "45", color: "#1D4ED8" },
    DHONI: { num: "07", color: "#CA8A04" },
    BUMRAH: { num: "93", color: "#1D4ED8" },
    GILL: { num: "77", color: "#1E3A8A" },
    HARDIK: { num: "33", color: "#1D4ED8" },
    PANDYA: { num: "33", color: "#1D4ED8" },
    SURYAKUMAR: { num: "63", color: "#1D4ED8" },
    PANT: { num: "17", color: "#0284C7" },
    JADEJA: { num: "08", color: "#CA8A04" },
    SHREYAS: { num: "96", color: "#DC2626" },
    IYER: { num: "96", color: "#DC2626" },
    RAHUL: { num: "01", color: "#2563EB" },
    JAISWAL: { num: "64", color: "#DB2777" },
    SAMSON: { num: "09", color: "#DB2777" },
    ARSHDEEP: { num: "02", color: "#DC2626" },
    SIRAJ: { num: "73", color: "#1E3A8A" },
    ABHISHEK: { num: "04", color: "#EA580C" },
    RINKU: { num: "35", color: "#6D28D9" },
    SACHIN: { num: "10", color: "#1D4ED8" },
    TENDULKAR: { num: "10", color: "#1D4ED8" },
    YUVRAJ: { num: "12", color: "#1D4ED8" },
    GAMBHIR: { num: "05", color: "#1D4ED8" },
    SHAMI: { num: "11", color: "#1D4ED8" },
    KULDEEP: { num: "23", color: "#2563EB" },
    AXAR: { num: "20", color: "#2563EB" },
    JANSEN: { num: "70", color: "#DC2626" },
    CUMMINS: { num: "30", color: "#EA580C" },
    HEAD: { num: "62", color: "#EA580C" },
    PATIDAR: { num: "97", color: "#DC2626" },
    RASHID: { num: "19", color: "#1E3A8A" },
    NARINE: { num: "74", color: "#6D28D9" },
    STARC: { num: "56", color: "#2563EB" },
    HAZLEWOOD: { num: "38", color: "#DC2626" },
  };
  let matched = null as { num: string; color: string } | null;
  for (const key of Object.keys(JERSEY_MAP)) {
    if (upperName.includes(key)) {
      matched = JERSEY_MAP[key];
      break;
    }
  }
  const fallbackNums = ["18", "45", "07", "77", "93", "33", "63", "17"];
  const fallbackColors = ["#1D4ED8", "#DC2626", "#CA8A04", "#0284C7", "#1E3A8A"];
  const num = matched ? matched.num : fallbackNums[(sceneNumber - 1) % fallbackNums.length];
  const jColor = matched ? matched.color : fallbackColors[(sceneNumber - 1) % fallbackColors.length];
  const label = (name || "TEAM INDIA").toUpperCase().slice(0, 18);

  return (
    <div
      style={{
        width: 560,
        height: 580,
        borderRadius: lightMode ? 12 : 28,
        background: lightMode
          ? "linear-gradient(180deg, #DBEAFE 0%, #BFDBFE 100%)"
          : "linear-gradient(180deg, rgba(15,23,42,0.92) 0%, rgba(7,11,20,0.98) 100%)",
        border: lightMode ? "none" : `3px solid ${accent}88`,
        position: "relative",
        overflow: "hidden",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        boxShadow: lightMode ? "none" : `0 24px 60px rgba(0,0,0,0.7), 0 0 36px ${accent}2E`,
      }}
    >
      <svg viewBox="0 0 420 420" style={{ width: "100%", height: "100%" }}>
        <defs>
          <linearGradient id={`jg-${sceneNumber}`} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor={jColor} />
            <stop offset="100%" stopColor="#0F172A" />
          </linearGradient>
        </defs>
        <circle cx="210" cy="128" r="56" fill={lightMode ? "#1E293B" : "#334155"} />
        <path
          d="M 78 420 L 106 238 Q 210 198 314 238 L 342 420 Z"
          fill={`url(#jg-${sceneNumber})`}
        />
        <path
          d="M 164 222 L 210 260 L 256 222"
          fill="none"
          stroke={accent}
          strokeWidth="10"
          strokeLinecap="round"
        />
        <text
          x="210"
          y="335"
          textAnchor="middle"
          fill="#FFFFFF"
          fontFamily="Impact, Arial Black, sans-serif"
          fontSize="82"
          fontWeight="900"
        >
          {num}
        </text>
        <text
          x="210"
          y="386"
          textAnchor="middle"
          fill={accent}
          fontFamily="Montserrat, Arial, sans-serif"
          fontSize="24"
          fontWeight="900"
          letterSpacing="3"
        >
          {label}
        </text>
      </svg>
      {badge ? (
        <div
          style={{
            position: "absolute",
            top: 22,
            right: 22,
            background: accent,
            color: "#090D16",
            fontSize: 24,
            fontWeight: 900,
            padding: "8px 18px",
            borderRadius: 10,
            letterSpacing: 1.5,
          }}
        >
          {badge}
        </div>
      ) : null}
    </div>
  );
};

/** 3D Perspective Stadium Pitch + Animated Cricket Ball Arc */
const Stadium3DBackdrop: React.FC<{
  accent: string;
  frame: number;
  durationFrames: number;
  sceneNumber: number;
}> = ({ accent, frame, durationFrames, sceneNumber }) => {
  const progress = frame / Math.max(1, durationFrames);
  const gridShift = (frame * 3.0) % 120;
  const ballT = (progress * 1.1 + (sceneNumber % 3) * 0.14) % 1;
  const ballX = interpolate(ballT, [0, 1], [110, 970]);
  const ballY = 900 - Math.sin(ballT * Math.PI) * 410;

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 24%, ${accent}2A 0%, #0B1426 52%, #050811 100%)`,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          left: -240,
          right: -240,
          bottom: -140,
          height: 920,
          perspective: "820px",
        }}
      >
        <div
          style={{
            width: "100%",
            height: "100%",
            transform: "rotateX(64deg)",
            transformOrigin: "center bottom",
            backgroundImage: `linear-gradient(to right, ${accent}26 2px, transparent 2px), linear-gradient(to bottom, ${accent}26 2px, transparent 2px)`,
            backgroundSize: "120px 120px",
            backgroundPosition: `0px ${gridShift}px`,
          }}
        />
      </div>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        <path
          d="M 110 900 Q 540 340 970 900"
          fill="none"
          stroke={accent}
          strokeWidth="6"
          strokeDasharray="16 12"
          opacity="0.45"
        />
        <circle cx={ballX} cy={ballY} r="20" fill={accent} stroke="#FFFFFF" strokeWidth="3" />
      </svg>
    </AbsoluteFill>
  );
};

/** Animated VS Comparison Bars (for vs_split / stat_bar scenes) */
const VsComparisonModule: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const grow = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 14, stiffness: 110 } });
  const leftName = scene.compareLeft || scene.playerNameTag || "OPTION A";
  const rightName = scene.compareRight || "OPTION B";
  const leftValStr = (scene.compareLeftVal || scene.statBadge || "").trim();
  const rightValStr = (scene.compareRightVal || "").trim();
  const rawL = parseNumeric(leftValStr);
  const rawR = parseNumeric(rightValStr);
  const hasNumeric = rawL > 0 && rawR > 0;
  const maxN = Math.max(rawL, rawR, 1);
  const lPct = Math.max(22, Math.round((rawL / maxN) * 100));
  const rPct = Math.max(22, Math.round((rawR / maxN) * 100));

  if (!hasNumeric) {
    const kbZoom = interpolate(frame, [0, Math.max(60, fps * 6)], [1.0, 1.09], { extrapolateRight: "clamp" });
    return (
      <div
        style={{
          width: 940,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 24,
          position: "relative",
        }}
      >
        {[
          { label: leftName, sub: leftValStr || "CONTENDER 1", photo: scene.leftPhotoDataUri, tiltDeg: -2.5, pillBg: accent, pillFg: "#111111" },
          { label: rightName, sub: rightValStr || "CONTENDER 2", photo: scene.rightPhotoDataUri, tiltDeg: 2.5, pillBg: "#0284C7", pillFg: "#FFFFFF" },
        ].map((side, idxSide) => (
          <div
            key={idxSide}
            style={{
              flex: 1,
              background: isLight ? "#FFFFFF" : "rgba(15,23,42,0.92)",
              borderRadius: 22,
              padding: "18px 18px 24px",
              border: isLight ? "4px solid #111111" : `3px solid ${idxSide === 0 ? accent : "#38BDF8"}88`,
              boxShadow: isLight ? "0 20px 44px rgba(0,0,0,0.18)" : "0 24px 56px rgba(0,0,0,0.75)",
              transform: `rotate(${isLight ? side.tiltDeg : 0}deg) scale(${0.92 + 0.08 * grow})`,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
            }}
          >
            <div style={{ width: "100%", height: 420, borderRadius: 14, overflow: "hidden", background: isLight ? "#DBEAFE" : "#0F172A", marginBottom: 16 }}>
              {side.photo ? (
                <Img
                  src={side.photo}
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    objectPosition: "top center",
                    transform: `scale(${kbZoom})`,
                  }}
                />
              ) : (
                <IllustratedJerseyCard
                  name={side.label}
                  badge=""
                  accent={idxSide === 0 ? accent : "#38BDF8"}
                  sceneNumber={scene.sceneNumber + idxSide}
                  lightMode={isLight}
                />
              )}
            </div>
            <div style={{ fontSize: 30, fontWeight: 900, color: isLight ? "#111111" : "#FFFFFF", letterSpacing: 1, textAlign: "center" }}>
              {side.label}
            </div>
            <div
              style={{
                marginTop: 10,
                background: side.pillBg,
                color: side.pillFg,
                fontSize: 22,
                fontWeight: 900,
                padding: "7px 20px",
                borderRadius: 999,
                letterSpacing: 1,
                textAlign: "center",
              }}
            >
              {side.sub}
            </div>
          </div>
        ))}
        <div
          style={{
            position: "absolute",
            left: "50%",
            top: "42%",
            transform: `translate(-50%, -50%) scale(${0.7 + 0.35 * grow})`,
            width: 96,
            height: 96,
            borderRadius: "50%",
            background: "#DC2626",
            border: "6px solid #FFFFFF",
            color: "#FFFFFF",
            fontSize: 34,
            fontWeight: 900,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            boxShadow: "0 14px 32px rgba(220,38,38,0.55)",
          }}
        >
          VS
        </div>
      </div>
    );
  }

  return (
    <div
      style={{
        width: 920,
        padding: "36px 40px",
        borderRadius: 28,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.88)",
        border: isLight ? "4px solid #111111" : `3px solid ${accent}66`,
        boxShadow: isLight ? "0 18px 40px rgba(0,0,0,0.16)" : "0 24px 54px rgba(0,0,0,0.75)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 28,
        }}
      >
        <div style={{ fontSize: 34, fontWeight: 900, color: isLight ? "#111" : "#FFF" }}>{leftName}</div>
        <div
          style={{
            background: "#DC2626",
            color: "#FFF",
            fontSize: 26,
            fontWeight: 900,
            padding: "8px 22px",
            borderRadius: 999,
          }}
        >
          VS
        </div>
        <div style={{ fontSize: 34, fontWeight: 900, color: isLight ? "#111" : "#FFF" }}>{rightName}</div>
      </div>

      {/* Left bar */}
      <div style={{ marginBottom: 24 }}>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
          <span style={{ fontSize: 24, fontWeight: 800, color: isLight ? "#334155" : "#CBD5E1" }}>{leftName}</span>
          <span style={{ fontSize: 32, fontWeight: 900, color: isLight ? "#DC2626" : accent }}>{leftValStr}</span>
        </div>
        <div style={{ height: 34, borderRadius: 12, background: isLight ? "#E2E8F0" : "#1E293B", overflow: "hidden" }}>
          <div
            style={{
              height: "100%",
              width: `${lPct * grow}%`,
              background: `linear-gradient(90deg, ${accent}, #F97316)`,
              borderRadius: 12,
            }}
          />
        </div>
      </div>

      {/* Right bar */}
      <div>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
          <span style={{ fontSize: 24, fontWeight: 800, color: isLight ? "#334155" : "#CBD5E1" }}>{rightName}</span>
          <span style={{ fontSize: 32, fontWeight: 900, color: "#38BDF8" }}>{rightValStr}</span>
        </div>
        <div style={{ height: 34, borderRadius: 12, background: isLight ? "#E2E8F0" : "#1E293B", overflow: "hidden" }}>
          <div
            style={{
              height: "100%",
              width: `${rPct * grow}%`,
              background: "linear-gradient(90deg, #0284C7, #38BDF8)",
              borderRadius: 12,
            }}
          />
        </div>
      </div>
    </div>
  );
};


/** Animated Big-Number Scoreboard Counter Card (visualType === "scoreboard") */
const ScoreboardCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const pop = spring({ frame: Math.max(0, frame - 2), fps, config: { damping: 12, stiffness: 130 } });
  const badgeStr = (scene.statBadge || scene.compareLeftVal || "100%").toUpperCase();
  const numVal = parseNumeric(badgeStr);
  const animatedVal = numVal > 0 ? Math.round(numVal * Math.min(1, pop)) : 0;
  const displayStat = numVal > 0 ? badgeStr.replace(String(Math.round(numVal)), String(animatedVal)) : badgeStr;
  const subChips = [
    scene.playerNameTag || "",
    scene.badgeTag || "",
    scene.compareRightVal || "",
  ].filter(Boolean);

  return (
    <div
      style={{
        width: 920,
        padding: "44px 42px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "linear-gradient(145deg, rgba(15,23,42,0.95), rgba(7,11,20,0.98))",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: isLight ? "0 20px 44px rgba(0,0,0,0.18)" : `0 26px 60px rgba(0,0,0,0.8), 0 0 40px ${accent}33`,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        transform: `scale(${0.9 + 0.1 * pop})`,
      }}
    >
      <div style={{ fontSize: 28, fontWeight: 900, letterSpacing: 4, color: isLight ? "#DC2626" : accent, marginBottom: 14 }}>
        {scene.playerNameTag || "OFFICIAL STAT"}
      </div>
      <div
        style={{
          fontSize: displayStat.length > 10 ? 96 : 132,
          fontWeight: 900,
          lineHeight: 1.0,
          color: isLight ? "#111111" : "#FFFFFF",
          textShadow: isLight ? "none" : `0 8px 28px ${accent}55`,
          textAlign: "center",
        }}
      >
        {displayStat}
      </div>
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", justifyContent: "center", marginTop: 28 }}>
        {(subChips.length ? subChips : [scene.onScreenText]).slice(0, 3).map((ch, idxC) => (
          <div
            key={idxC}
            style={{
              background: idxC === 0 ? "#DC2626" : isLight ? "#111111" : "rgba(255,255,255,0.12)",
              color: "#FFFFFF",
              fontSize: 24,
              fontWeight: 900,
              padding: "10px 24px",
              borderRadius: 999,
              letterSpacing: 1.5,
            }}
          >
            {ch.toUpperCase().slice(0, 22)}
          </div>
        ))}
      </div>
    </div>
  );
};

/** Glowing 3-Node Career / Match Timeline Card (visualType === "timeline") */
const TimelineMilestoneCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const prog = spring({ frame: Math.max(0, frame - 3), fps, config: { damping: 14, stiffness: 95 } });
  const nodes = [
    { tag: "PHASE 1", label: (scene.compareLeft || scene.playerNameTag || "START").toUpperCase().slice(0, 18) },
    { tag: "KEY STAT", label: (scene.statBadge || scene.compareLeftVal || "PEAK").toUpperCase().slice(0, 18) },
    { tag: "IMPACT", label: (scene.compareRight || scene.badgeTag || "LEGACY").toUpperCase().slice(0, 18) },
  ];
  return (
    <div
      style={{
        width: 920,
        padding: "40px 36px",
        borderRadius: 28,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.92)",
        border: isLight ? "4px solid #111111" : `3px solid ${accent}88`,
        boxShadow: isLight ? "0 18px 40px rgba(0,0,0,0.16)" : "0 24px 56px rgba(0,0,0,0.78)",
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 4, color: isLight ? "#DC2626" : accent, textAlign: "center", marginBottom: 34 }}>
        MATCH TIMELINE • {scene.playerNameTag || "BREAKDOWN"}
      </div>
      <div style={{ position: "relative", display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0 16px" }}>
        <div style={{ position: "absolute", left: 48, right: 48, top: 32, height: 8, background: isLight ? "#E2E8F0" : "#1E293B", borderRadius: 8 }} />
        <div
          style={{
            position: "absolute",
            left: 48,
            top: 32,
            height: 8,
            width: `${Math.round(84 * Math.min(1, prog))}%`,
            background: `linear-gradient(90deg, ${accent}, #DC2626)`,
            borderRadius: 8,
          }}
        />
        {nodes.map((nd, idxN) => (
          <div key={idxN} style={{ zIndex: 2, display: "flex", flexDirection: "column", alignItems: "center", width: 260 }}>
            <div
              style={{
                width: 68,
                height: 68,
                borderRadius: "50%",
                background: idxN === 1 ? "#DC2626" : accent,
                border: "5px solid #FFFFFF",
                color: idxN === 1 ? "#FFFFFF" : "#111111",
                fontSize: 28,
                fontWeight: 900,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                boxShadow: "0 10px 24px rgba(0,0,0,0.4)",
                transform: `scale(${0.75 + 0.25 * Math.min(1, prog)})`,
              }}
            >
              0{idxN + 1}
            </div>
            <div style={{ marginTop: 14, fontSize: 18, fontWeight: 800, letterSpacing: 2, color: isLight ? "#64748B" : "#94A3B8" }}>
              {nd.tag}
            </div>
            <div style={{ marginTop: 6, fontSize: 26, fontWeight: 900, color: isLight ? "#111111" : "#FFFFFF", textAlign: "center" }}>
              {nd.label}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/** Broadcast Tale-of-the-Tape Trophy Matrix (visualType === "trophy_grid") */
const TrophyMatrixCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const pop = spring({ frame: Math.max(0, frame - 2), fps, config: { damping: 13, stiffness: 120 } });
  const leftName = (scene.compareLeft || scene.playerNameTag || "PLAYER 1").toUpperCase();
  const rightName = (scene.compareRight || "PLAYER 2").toUpperCase();
  const lVal = (scene.compareLeftVal || scene.statBadge || "ELITE").toUpperCase();
  const rVal = (scene.compareRightVal || scene.badgeTag || "PROVEN").toUpperCase();

  return (
    <div
      style={{
        width: 920,
        padding: "36px 38px",
        borderRadius: 28,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.94)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: isLight ? "0 18px 40px rgba(0,0,0,0.18)" : "0 24px 56px rgba(0,0,0,0.8)",
        transform: `scale(${0.92 + 0.08 * pop})`,
      }}
    >
      <div style={{ fontSize: 24, fontWeight: 900, letterSpacing: 4, color: "#DC2626", textAlign: "center", marginBottom: 24 }}>
        TALE OF THE TAPE
      </div>
      <div style={{ display: "flex", gap: 20, justifyContent: "space-between", alignItems: "stretch" }}>
        {[
          { name: leftName, val: lVal, bg: accent, fg: "#111111" },
          { name: rightName, val: rVal, bg: "#0284C7", fg: "#FFFFFF" },
        ].map((col, idxCol) => (
          <div
            key={idxCol}
            style={{
              flex: 1,
              background: isLight ? "#F8FAFC" : "rgba(255,255,255,0.06)",
              borderRadius: 20,
              padding: "28px 20px",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              border: isLight ? "3px solid #CBD5E1" : "2px solid rgba(255,255,255,0.15)",
            }}
          >
            <div style={{ fontSize: 28, fontWeight: 900, color: isLight ? "#111111" : "#FFFFFF", textAlign: "center" }}>
              {col.name}
            </div>
            <div
              style={{
                marginTop: 18,
                background: col.bg,
                color: col.fg,
                fontSize: 42,
                fontWeight: 900,
                padding: "14px 28px",
                borderRadius: 16,
                textAlign: "center",
              }}
            >
              {col.val}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/** Active-Word Hinglish Caption Bar (pill_red OR bold_yellow) */
const HinglishCaptions: React.FC<{
  narration: string;
  frame: number;
  durationFrames: number;
  captionStyle: "pill_red" | "bold_yellow";
  accent: string;
}> = ({ narration, frame, durationFrames, captionStyle, accent }) => {
  const words = narration.split(/\s+/).filter(Boolean);
  if (!words.length) return null;

  const activeWordIdx = Math.min(
    words.length - 1,
    Math.floor((frame / Math.max(1, durationFrames)) * words.length)
  );
  const chunkSize = 3;
  const chunkStart = Math.max(0, activeWordIdx - (activeWordIdx % chunkSize));
  const visibleWords = words.slice(chunkStart, chunkStart + chunkSize);

  if (captionStyle === "pill_red") {
    return (
      <div
        style={{
          display: "inline-flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: 22,
          background: "#FFFFFF",
          borderRadius: 22,
          padding: "16px 32px",
          boxShadow: "0 14px 36px rgba(0,0,0,0.45)",
          maxWidth: "96%",
        }}
      >
        {visibleWords.map((w, i) => {
          const isCurrent = chunkStart + i === activeWordIdx;
          return (
            <span
              key={`${chunkStart}-${i}`}
              style={{
                fontSize: 44,
                fontWeight: 900,
                color: isCurrent ? "#DC2626" : "#111111",
                transform: isCurrent ? "scale(1.05)" : "scale(1)", padding: "0 4px",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    );
  }

  return (
    <div
      style={{
        display: "inline-flex",
        flexWrap: "wrap",
        justifyContent: "center",
        gap: 24,
        maxWidth: "96%",
      }}
    >
      {visibleWords.map((w, i) => {
        const isCurrent = chunkStart + i === activeWordIdx;
        return (
          <span
            key={`${chunkStart}-${i}`}
            style={{
              fontSize: 48,
              fontWeight: 900,
              color: isCurrent ? (accent === "#EF4444" ? "#FACC15" : accent) : "#FFFFFF",
              textShadow: "0 6px 0 #000, 0 -3px 0 #000, 3px 0 0 #000, -3px 0 0 #000, 0 12px 26px rgba(0,0,0,0.9)",
              transform: isCurrent ? "scale(1.06)" : "scale(1)", padding: "0 4px",
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

const AnimatedScene: React.FC<{
  scene: SceneItem;
  accent: string;
  eyebrow: string;
  visualTemplate: "scrapbook_board" | "broadcast_dataviz" | "cinematic_doc" | "stadium_cutout_2d";
  captionStyle: "pill_red" | "bold_yellow";
  seoKeywords: string[];
  pollCta: string;
  isFirstScene: boolean;
  isLastScene: boolean;
  durationFrames: number;
}> = ({
  scene,
  accent,
  eyebrow,
  visualTemplate,
  captionStyle,
  seoKeywords,
  pollCta,
  isFirstScene,
  isLastScene,
  durationFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Instant Frame-0 Hook on Scene 1
  const rawEnter = spring({ frame, fps, config: { damping: 13, stiffness: 140 } });
  const enter = isFirstScene ? 1 : rawEnter;
  const isScrapbook = visualTemplate === "scrapbook_board";
  const isDoc = visualTemplate === "cinematic_doc";

  const zoom = interpolate(frame, [0, durationFrames], [1.02, 1.14], { extrapolateRight: "clamp" });
  const panX = interpolate(frame, [0, durationFrames], [scene.sceneNumber % 2 === 0 ? -12 : 12, scene.sceneNumber % 2 === 0 ? 12 : -12], { extrapolateRight: "clamp" });
  const tilt = isScrapbook ? (scene.sceneNumber % 2 === 0 ? 3.2 : -3.2) : 0;
  const cardScale = isFirstScene ? 1 : interpolate(rawEnter, [0, 1], [0.86, 1]);
  const stampPop = spring({ frame: Math.max(0, frame - 6), fps, config: { damping: 9, stiffness: 180 } });

  const showVs =
    (scene.visualType === "vs_split" || scene.visualType === "stat_bar") &&
    Boolean(scene.compareLeft || scene.compareRight);

  const titleFontSize = scene.onScreenText.length > 28 ? 54 : scene.onScreenText.length > 18 ? 62 : 70;
  const kwLine = seoKeywords.filter(Boolean).slice(0, 4).join("  •  ").toUpperCase();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: isScrapbook ? "#EFE8DC" : isDoc ? "#050608" : "#070B14",
        backgroundImage: isScrapbook
          ? "linear-gradient(to right, rgba(120,108,88,0.14) 2px, transparent 2px), linear-gradient(to bottom, rgba(120,108,88,0.14) 2px, transparent 2px)"
          : undefined,
        backgroundSize: isScrapbook ? "86px 86px" : undefined,
        fontFamily: "Montserrat, Impact, Arial Black, sans-serif",
        color: isScrapbook ? "#111111" : "#FFFFFF",
      }}
    >
      {/* Background Layer */}
      {!isScrapbook ? (
        scene.bgDataUri && !showVs ? (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={scene.bgDataUri}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `scale(${zoom})`,
                filter: isDoc
                  ? "grayscale(45%) brightness(0.32) contrast(1.15)"
                  : "blur(10px) brightness(0.32) saturate(1.15)",
              }}
            />
          </AbsoluteFill>
        ) : (
          <Stadium3DBackdrop
            accent={accent}
            frame={frame}
            durationFrames={durationFrames}
            sceneNumber={scene.sceneNumber}
          />
        )
      ) : null}

      {/* Top Brand & Eyebrow Bar */}
      <div
        style={{
          position: "absolute",
          top: 86,
          left: 56,
          right: 56,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 8,
        }}
      >
        <div
          style={{
            background: isScrapbook ? "#111111" : accent,
            color: isScrapbook ? "#FACC15" : "#090D16",
            fontWeight: 900,
            fontSize: 24,
            letterSpacing: 2,
            padding: "10px 24px",
            borderRadius: 10,
          }}
        >
          {eyebrow}
        </div>
        <div
          style={{
            fontSize: 22,
            fontWeight: 900,
            color: isScrapbook ? "#334155" : "#CBD5E1",
            letterSpacing: 2,
          }}
        >
          @ZERONOISECRICKET
        </div>
      </div>

      {/* Top Punchy Headline (Scrapbook gets Yellow Highlighter Bar!) */}
      <div
        style={{
          position: "absolute",
          top: 190,
          left: 56,
          right: 56,
          textAlign: "center",
          zIndex: 8,
          opacity: enter,
        }}
      >
        {isFirstScene && kwLine ? (
          <div
            style={{
              display: "inline-block",
              marginBottom: 14,
              padding: "7px 20px",
              borderRadius: 999,
              background: isScrapbook ? "rgba(17,17,17,0.08)" : "rgba(12,19,34,0.82)",
              border: `1.5px solid ${isScrapbook ? "#111" : accent}`,
              fontSize: 20,
              fontWeight: 800,
              letterSpacing: 1.8,
              color: isScrapbook ? "#111" : accent,
            }}
          >
            {kwLine}
          </div>
        ) : null}

        <div
          style={{
            display: "inline-block",
            fontSize: titleFontSize,
            fontWeight: 900,
            lineHeight: 1.06,
            textTransform: "uppercase",
            background: isScrapbook ? "#FACC15" : "transparent",
            color: isScrapbook ? "#111111" : "#FFFFFF",
            padding: isScrapbook ? "10px 26px" : "0px",
            borderRadius: isScrapbook ? 14 : 0,
            textShadow: isScrapbook ? "none" : "0 8px 28px rgba(0,0,0,0.95)",
            maxWidth: "100%",
          }}
        >
          {scene.onScreenText}
        </div>
      </div>

      {/* Center Hero Visual Stage */}
      <div
        style={{
          position: "absolute",
          top: 430,
          left: 0,
          right: 0,
          height: 830,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 6,
          transform: `scale(${cardScale})`,
        }}
      >
        {scene.visualType === "scoreboard" ? (
          <ScoreboardCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : scene.visualType === "timeline" ? (
          <TimelineMilestoneCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : scene.visualType === "trophy_grid" ? (
          <TrophyMatrixCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : showVs ? (
          <VsComparisonModule
            scene={scene}
            accent={accent}
            frame={frame}
            fps={fps}
            isLight={isScrapbook}
          />
        ) : isScrapbook ? (
          /* Polaroid Taped Card for Scrapbook Board */
          <div
            style={{
              width: 660,
              background: "#FFFFFF",
              padding: "24px 24px 72px 24px",
              boxShadow: "0 26px 56px rgba(35,28,18,0.28)",
              transform: `rotate(${tilt}deg)`,
              position: "relative",
            }}
          >
            {/* Masking tape */}
            <div
              style={{
                position: "absolute",
                top: -22,
                left: "50%",
                transform: "translateX(-50%) rotate(-2deg)",
                width: 180,
                height: 44,
                background: "rgba(235, 224, 196, 0.9)",
              }}
            />
            <div style={{ width: "100%", height: 590, overflow: "hidden", background: "#DBEAFE" }}>
              {scene.bgDataUri ? (
                <Img
                  src={scene.bgDataUri}
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    objectPosition: "top center",
                    transform: `scale(${zoom}) translateX(${panX}px)`,
                  }}
                />
              ) : (
                <IllustratedJerseyCard
                  name={scene.playerNameTag || scene.onScreenText}
                  badge=""
                  accent="#FACC15"
                  sceneNumber={scene.sceneNumber}
                  lightMode
                />
              )}
            </div>
            <div
              style={{
                position: "absolute",
                left: 24,
                right: 24,
                bottom: 16,
                textAlign: "center",
                fontSize: 34,
                fontWeight: 900,
                letterSpacing: 2,
                color: "#111111",
              }}
            >
              {scene.playerNameTag || scene.statBadge || "CRICKET FACT"}
            </div>
            {scene.badgeTag ? (
              <div
                style={{
                  position: "absolute",
                  top: 36,
                  right: -24,
                  background: scene.badgeTag.includes("IN") ? "#16A34A" : "#DC2626",
                  color: "#FFFFFF",
                  fontSize: 34,
                  fontWeight: 900,
                  padding: "10px 28px",
                  borderRadius: 10,
                  border: "4px solid #FFFFFF",
                  transform: `rotate(8deg) scale(${stampPop})`,
                  boxShadow: "0 12px 26px rgba(0,0,0,0.35)",
                }}
              >
                {scene.badgeTag}
              </div>
            ) : null}
          </div>
        ) : scene.cutoutDataUri ? (
          /* Dramatic Cutout Hero */
          <Img
            src={scene.cutoutDataUri}
            style={{
              maxHeight: 780,
              maxWidth: 880,
              objectFit: "contain",
              filter: "drop-shadow(5px 0 0 #FFFFFF) drop-shadow(-5px 0 0 #FFFFFF) drop-shadow(0 5px 0 #FFFFFF) drop-shadow(0 -5px 0 #FFFFFF) drop-shadow(0 24px 44px rgba(0,0,0,0.92))",
            }}
          />
        ) : scene.bgDataUri ? (
          /* Gold-Bordered Broadcast / Documentary Frame */
          <div
            style={{
              width: 900,
              height: 620,
              borderRadius: 26,
              overflow: "hidden",
              border: `6px solid ${accent}`,
              boxShadow: `0 0 42px ${accent}44, 0 26px 52px rgba(0,0,0,0.85)`,
              position: "relative",
            }}
          >
            <Img
              src={scene.bgDataUri}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                objectPosition: "top center",
                transform: `scale(${zoom})`,
              }}
            />
            {scene.badgeTag ? (
              <div
                style={{
                  position: "absolute",
                  top: 24,
                  right: 24,
                  background: "#DC2626",
                  color: "#FFFFFF",
                  fontSize: 30,
                  fontWeight: 900,
                  padding: "10px 24px",
                  borderRadius: 12,
                  transform: `scale(${stampPop})`,
                }}
              >
                {scene.badgeTag}
              </div>
            ) : null}
          </div>
        ) : (
          /* Zero-Junk 2D Illustrated Jersey Card */
          <IllustratedJerseyCard
            name={scene.playerNameTag || scene.onScreenText}
            badge={scene.badgeTag || scene.statBadge}
            accent={accent}
            sceneNumber={scene.sceneNumber}
          />
        )}

        {/* Crisp Stat Badge Pop below hero when present */}
        {scene.statBadge && !showVs ? (
          <div
            style={{
              marginTop: 26,
              background: isScrapbook ? "#111111" : "rgba(12,19,34,0.94)",
              borderLeft: `8px solid ${accent}`,
              borderRadius: 16,
              padding: "14px 34px",
              transform: `scale(${stampPop})`,
              boxShadow: "0 14px 32px rgba(0,0,0,0.45)",
            }}
          >
            <span style={{ fontSize: 48, fontWeight: 900, color: accent }}>{scene.statBadge}</span>
          </div>
        ) : null}
      </div>

      {/* Bottom Poll CTA (Last Scene) + Active-Word Hinglish Captions */}
      <div
        style={{
          position: "absolute",
          left: 48,
          right: 48,
          bottom: 200,
          textAlign: "center",
          zIndex: 9,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 20,
        }}
      >
        {isLastScene && pollCta ? (
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 22,
              padding: "14px 34px",
              borderRadius: 999,
              background: "#DC2626",
              color: "#FFFFFF",
              fontSize: 30,
              fontWeight: 900,
              letterSpacing: 2,
              boxShadow: "0 14px 32px rgba(0,0,0,0.55)",
            }}
          >
            <span>👇 {pollCta}</span>
          </div>
        ) : null}

        <HinglishCaptions
          narration={scene.narration}
          frame={frame}
          durationFrames={durationFrames}
          captionStyle={captionStyle}
          accent={accent}
        />
      </div>
    </AbsoluteFill>
  );
};

export const ZeroNoiseReel: React.FC<ZeroNoiseReelProps> = ({
  eyebrow,
  themeAccent,
  visualTemplate = "scrapbook_board",
  captionStyle = "pill_red",
  seoKeywords = [],
  pollCta = "",
  scenes,
  fps,
}) => {
  const globalFrame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progressPct = Math.min(100, (globalFrame / Math.max(1, durationInFrames)) * 100);

  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: visualTemplate === "scrapbook_board" ? "#EFE8DC" : "#070B14" }}>
      {scenes.map((scene, idx) => {
        const durFrames = Math.max(45, Math.round(scene.durationSec * (fps || 30)));
        const from = cursor;
        cursor += durFrames;
        return (
          <Sequence key={scene.sceneNumber} from={from} durationInFrames={durFrames}>
            <AnimatedScene
              scene={scene}
              accent={themeAccent}
              eyebrow={eyebrow}
              visualTemplate={visualTemplate}
              captionStyle={captionStyle}
              seoKeywords={seoKeywords}
              pollCta={pollCta}
              isFirstScene={idx === 0}
              isLastScene={idx === scenes.length - 1}
              durationFrames={durFrames}
            />
          </Sequence>
        );
      })}
      <div
        style={{
          position: "absolute",
          left: 0,
          bottom: 0,
          height: 12,
          width: `${progressPct}%`,
          background: visualTemplate === "scrapbook_board" ? "#DC2626" : themeAccent,
        }}
      />
    </AbsoluteFill>
  );
};
