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
import { MotionGraphicsStudioCard, MotionGraphicSpec } from "./MotionGraphicsLibrary";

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
  visualItems?: string[];
  stampText?: string;
  gridCount?: number;
  thresholdLabel?: string;
  roundLabel?: string;
  roundWinner?: string;
  revealLocked?: boolean;
  chapterIndex?: number;
  durationSec: number;
  bgDataUri: string;
  cutoutDataUri: string;
  leftPhotoDataUri?: string;
  rightPhotoDataUri?: string;
  clipPath?: string;
  bwSetback?: boolean;
  customMotion?: {
    motion_kind?: string;
    primary_value?: string;
    secondary_label?: string;
    accent_hex?: string;
  };
  motionGraphic?: MotionGraphicSpec;
  visualSubCuts?: Array<{
    photoDataUri: string;
    caption?: string;
    badge?: string;
    weight?: number;
  }>;
  sfxCue?: string;
  quoteSpeaker?: string;
  quoteSource?: string;
  quoteHighlight?: string;
  midFollowCta?: string;
}

export interface ZeroNoiseReelProps {
  eyebrow: string;
  themeAccent: string;
  reelMode?: string;
  visualTemplate?: "scrapbook_board" | "broadcast_dataviz" | "cinematic_doc" | "stadium_cutout_2d" | "obsidian_breakdown" | "notebook_paper" | "maroon_stripe";
  seriesBadge?: string;
  endingStyle?: string;
  captionStyle?: "pill_red" | "bold_yellow";
  scriptArchetype?: string;
  chapterTabs?: string[];
  motionSeed?: number;
  templateBlueprint?: {
    palette_id?: string;
    bg_primary?: string;
    bg_alt?: string;
    surface?: string;
    text_primary?: string;
    accent?: string;
    light_beats?: boolean;
    pattern?: string;
    card_style?: string;
    choreography?: string;
    seed?: number;
  };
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

/** Prevents apples-to-oranges bar charts (e.g. 88 TONS vs NO.1 RANK or 100 WKTS vs 8000 RUNS) */
const hasCompatibleBarUnits = (leftStr: string, rightStr: string): boolean => {
  const lNum = parseNumeric(leftStr);
  const rNum = parseNumeric(rightStr);
  if (lNum <= 0 || rNum <= 0) return false;
  const lUp = leftStr.toUpperCase();
  const rUp = rightStr.toUpperCase();
  const incompatibleGroups = [
    ["RANK", "NO.1", "#1", "#2", "#3"],
    ["WKT", "WICKET"],
    ["RUN", "TON", "100S", "CENTUR"],
    ["ECON", "AVG", "SR", "STRIKE"],
  ];
  const groupOf = (s: string) => incompatibleGroups.findIndex((g) => g.some((tok) => s.includes(tok)));
  const gL = groupOf(lUp);
  const gR = groupOf(rUp);
  if (gL !== -1 && gR !== -1 && gL !== gR) return false;
  if (gL === 0 || gR === 0) return false; // Never plot a Rank on a progress bar!
  const ratio = Math.max(lNum, rNum) / Math.max(0.01, Math.min(lNum, rNum));
  return ratio <= 20;
};

/** Deterministic pseudo-random helper for on-the-spot procedural motion graphics per Reel */
const seededRand = (seed: number, salt: number): number => {
  const x = Math.sin((seed + 17) * 12.9898 + (salt + 31) * 78.233) * 43758.5453;
  return x - Math.floor(x);
};

/** Procedural Confetti / Sparkle Burst Overlay for Reveal Moments */
const ConfettiBurst: React.FC<{ frame: number; triggerFrame: number; seed: number }> = ({
  frame,
  triggerFrame,
  seed,
}) => {
  const dt = frame - triggerFrame;
  if (dt < 0 || dt > 45) return null;
  const colors = ["#FACC15", "#EF4444", "#38BDF8", "#22C55E", "#FFFFFF", "#F97316"];
  const dots = Array.from({ length: 18 }, (_, i) => {
    const angle = seededRand(seed, i * 3 + 1) * Math.PI * 2;
    const speed = 140 + seededRand(seed, i * 3 + 2) * 260;
    const t = dt / 30;
    const x = 540 + Math.cos(angle) * speed * t;
    const y = 380 + Math.sin(angle) * speed * t + 140 * t * t;
    const opacity = Math.max(0, 1 - dt / 42);
    const size = 10 + (i % 3) * 5;
    return { x, y, opacity, size, color: colors[i % colors.length], rot: dt * (8 + (i % 5) * 3) };
  });

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", overflow: "hidden", zIndex: 20 }}>
      {dots.map((d, idx) => (
        <div
          key={idx}
          style={{
            position: "absolute",
            left: d.x,
            top: d.y,
            width: d.size,
            height: d.size * 0.65,
            borderRadius: 3,
            background: d.color,
            opacity: d.opacity,
            transform: `rotate(${d.rot}deg)`,
          }}
        />
      ))}
    </div>
  );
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
    GANGULY: { num: "99", color: "#1D4ED8" },
    DRAVID: { num: "19", color: "#1D4ED8" },
    LAXMAN: { num: "28", color: "#1D4ED8" },
    SEHWAG: { num: "44", color: "#1D4ED8" },
    STOKES: { num: "55", color: "#1E3A8A" },
    ROOT: { num: "66", color: "#1E3A8A" },
    BUTTLER: { num: "63", color: "#1E3A8A" },
    ANDERSON: { num: "09", color: "#1E3A8A" },
    BROAD: { num: "08", color: "#1E3A8A" },
    SMITH: { num: "49", color: "#CA8A04" },
    WARNER: { num: "31", color: "#CA8A04" },
    MAXWELL: { num: "32", color: "#CA8A04" },
    PONTING: { num: "14", color: "#CA8A04" },
    WARNE: { num: "23", color: "#CA8A04" },
    WILLIAMSON: { num: "22", color: "#111827" },
    BOULT: { num: "18", color: "#111827" },
    MCCULLUM: { num: "42", color: "#111827" },
    BABAR: { num: "56", color: "#15803D" },
    SHAHEEN: { num: "10", color: "#15803D" },
    AFRIDI: { num: "10", color: "#15803D" },
    VILLIERS: { num: "17", color: "#15803D" },
    KLAASEN: { num: "45", color: "#15803D" },
    RABADA: { num: "25", color: "#15803D" },
    GAYLE: { num: "333", color: "#7F1D1D" },
    POORAN: { num: "29", color: "#7F1D1D" },
    SANGAKKARA: { num: "11", color: "#1D4ED8" },
    MURALI: { num: "800", color: "#1D4ED8" },
  };
  const isMystery = /MYSTERY|UNKNOWN|\?\?\?|GUESS/.test(upperName);
  let matched = null as { num: string; color: string } | null;
  if (!isMystery) {
    for (const key of Object.keys(JERSEY_MAP)) {
      if (upperName.includes(key)) {
        matched = JERSEY_MAP[key];
        break;
      }
    }
  }
  const fallbackColors = ["#1E293B", "#0F172A", "#1E3A8A", "#334155"];
  const num = isMystery ? "?" : (matched ? matched.num : "★");
  const jColor = isMystery ? "#1E293B" : (matched ? matched.color : fallbackColors[(sceneNumber - 1) % fallbackColors.length]);
  const label = isMystery ? "" : (name || "CRICKET STAR").toUpperCase().slice(0, 26);

  return (
    <div
      style={{
        width: "100%",
        maxWidth: 560,
        height: "100%",
        maxHeight: 580,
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
        {label && !lightMode ? (
          <text
            x="210"
            y="386"
            textAnchor="middle"
            fill={accent}
            fontFamily="Montserrat, Arial, sans-serif"
            fontSize={label.length > 17 ? "18" : "24"}
            fontWeight="900"
            letterSpacing={label.length > 17 ? "1.5" : "3"}
          >
            {label}
          </text>
        ) : null}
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

/** Procedural Animated Backdrop — varies on-the-spot by motionSeed (3D Grid / Tactical Wave / Editorial Dots) */
const Stadium3DBackdrop: React.FC<{
  accent: string;
  frame: number;
  durationFrames: number;
  sceneNumber: number;
  motionSeed: number;
}> = ({ accent, frame, durationFrames, sceneNumber, motionSeed }) => {
  const variant = Math.abs(motionSeed + sceneNumber) % 3;
  const progress = frame / Math.max(1, durationFrames);
  const gridShift = (frame * 3.0) % 120;
  const ballT = (progress * 1.1 + (sceneNumber % 3) * 0.14) % 1;
  const ballX = interpolate(ballT, [0, 1], [110, 970]);
  const ballY = 900 - Math.sin(ballT * Math.PI) * 410;

  if (variant === 1) {
    // Deep Navy Tactical Wave + Floating Data Rings
    const ringScale = 0.92 + Math.sin(frame / 18) * 0.08;
    return (
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 35%, ${accent}24 0%, #091224 55%, #04070E 100%)`,
          overflow: "hidden",
        }}
      >
        <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
          <circle cx="540" cy="840" r={310 * ringScale} fill="none" stroke={`${accent}28`} strokeWidth="3" strokeDasharray="18 14" />
          <circle cx="540" cy="840" r={450 * (2 - ringScale)} fill="none" stroke="rgba(56,189,248,0.16)" strokeWidth="2" />
          <path
            d={`M 0 ${1420 + Math.sin(frame / 16) * 28} Q 270 ${1340 - Math.sin(frame / 14) * 32} 540 ${1420 + Math.sin(frame / 16) * 28} T 1080 ${1420 + Math.sin(frame / 16) * 28} L 1080 1920 L 0 1920 Z`}
            fill={`${accent}14`}
          />
        </svg>
      </AbsoluteFill>
    );
  }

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
      {/* Clean subtle stadium floodlight halo (removed stray orbiting dot) */}
      <div
        style={{
          position: "absolute",
          top: 120,
          left: "50%",
          width: 780,
          height: 360,
          transform: "translateX(-50%)",
          background: `radial-gradient(ellipse at center, ${accent}20 0%, transparent 72%)`,
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};

/** 1. Locked Reveal Card (3D Y-Flip from 🔒 MYSTERY to Reveal + Confetti) */
const LockedRevealCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  motionSeed: number;
}> = ({ scene, accent, frame, fps, durationFrames, motionSeed }) => {
  const flipStart = Math.max(14, Math.round(durationFrames * 0.34));
  const flipProg = spring({ frame: Math.max(0, frame - flipStart), fps, config: { damping: 12, stiffness: 110 } });
  const isFlipped = flipProg > 0.5;
  const rotY = interpolate(flipProg, [0, 1], [0, 180]);

  return (
    <div style={{ position: "relative", width: 880, height: 620, perspective: "1200px" }}>
      <ConfettiBurst frame={frame} triggerFrame={flipStart + 6} seed={motionSeed + scene.sceneNumber} />
      <div
        style={{
          width: "100%",
          height: "100%",
          borderRadius: 32,
          background: isFlipped
            ? "linear-gradient(145deg, rgba(15,23,42,0.97), rgba(7,11,20,0.99))"
            : "linear-gradient(145deg, #1E293B, #0F172A)",
          border: `5px solid ${isFlipped ? accent : "#EF4444"}`,
          boxShadow: `0 28px 64px rgba(0,0,0,0.78), 0 0 46px ${isFlipped ? accent : "#EF4444"}44`,
          transform: `rotateY(${isFlipped ? rotY - 180 : rotY}deg)`,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: 40,
          textAlign: "center",
        }}
      >
        {!isFlipped ? (
          <>
            <div style={{ fontSize: 118, marginBottom: 18 }}>🔒</div>
            <div style={{ fontSize: 34, fontWeight: 900, letterSpacing: 5, color: "#EF4444" }}>
              UNLOCKING SECRET STAT...
            </div>
            <div style={{ marginTop: 18, fontSize: 28, fontWeight: 800, color: "#CBD5E1" }}>
              {scene.badgeTag || "TAP TO GUESS BEFORE REVEAL"}
            </div>
          </>
        ) : (
          <>
            <div
              style={{
                background: "#22C55E",
                color: "#052E16",
                fontSize: 24,
                fontWeight: 900,
                padding: "8px 24px",
                borderRadius: 999,
                letterSpacing: 3,
                marginBottom: 20,
              }}
            >
              🔓 REVEALED
            </div>
            <div style={{ fontSize: 52, fontWeight: 900, color: "#FFFFFF", lineHeight: 1.08 }}>
              {(scene.playerNameTag && !/^(mystery|unknown|secret)\s*(star|player)|top\s*bargain|asli\s*underdog$/i.test(scene.playerNameTag.trim())) ? scene.playerNameTag : (scene.compareLeft || scene.onScreenText)}
            </div>
            <div
              style={{
                marginTop: 22,
                fontSize: 92,
                fontWeight: 900,
                color: accent,
                textShadow: `0 8px 28px ${accent}55`,
              }}
            >
              {scene.statBadge || scene.compareLeftVal || "RECORD"}
            </div>
            {scene.badgeTag ? (
              <div style={{ marginTop: 16, fontSize: 26, fontWeight: 800, color: "#E2E8F0" }}>
                {scene.badgeTag}
              </div>
            ) : null}
          </>
        )}
      </div>
    </div>
  );
};

/** 2. Round Battle Card (Light Editorial Dotted Canvas + Per-Round Tint + Running R1/R2/R3 Footer) */
const RoundBattleCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const pop = spring({ frame: Math.max(0, frame - 2), fps, config: { damping: 13, stiffness: 120 } });
  const tints = ["#FEF3C7", "#DBEAFE", "#FCE7F3", "#DCFCE7", "#EDE9FE"];
  const tintBg = tints[scene.sceneNumber % tints.length];
  const leftName = (scene.compareLeft || scene.playerNameTag || "PLAYER A").toUpperCase();
  const rightName = (scene.compareRight || "PLAYER B").toUpperCase();
  const leftVal = (scene.compareLeftVal || scene.statBadge || "EDGE").toUpperCase();
  const rightVal = (scene.compareRightVal || "TRAIL").toUpperCase();
  const winner = (scene.roundWinner || "").toLowerCase();

  return (
    <div
      style={{
        width: 940,
        borderRadius: 30,
        backgroundColor: tintBg,
        backgroundImage: "radial-gradient(rgba(15,23,42,0.16) 2px, transparent 2px)",
        backgroundSize: "26px 26px",
        border: "5px solid #111111",
        boxShadow: "0 24px 52px rgba(0,0,0,0.34)",
        padding: "30px 32px",
        transform: `scale(${0.92 + 0.08 * pop})`,
        color: "#111111",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <div
          style={{
            background: "#111111",
            color: "#FACC15",
            fontSize: 24,
            fontWeight: 900,
            padding: "8px 22px",
            borderRadius: 10,
            letterSpacing: 2,
          }}
        >
          {scene.roundLabel || `ROUND ${scene.sceneNumber}`}
        </div>
        <div style={{ fontSize: 22, fontWeight: 900, color: "#DC2626", letterSpacing: 2 }}>
          HEAD-TO-HEAD AUDIT
        </div>
      </div>

      <div style={{ display: "flex", gap: 22 }}>
        {[
          { side: "left", name: leftName, val: leftVal, photo: scene.leftPhotoDataUri },
          { side: "right", name: rightName, val: rightVal, photo: scene.rightPhotoDataUri },
        ].map((item, i) => {
          const isWin = winner === item.side;
          return (
            <div
              key={i}
              style={{
                flex: 1,
                background: "#FFFFFF",
                borderRadius: 22,
                padding: "22px 18px",
                border: isWin ? "5px solid #16A34A" : "3px solid #111111",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                position: "relative",
              }}
            >
              {isWin ? (
                <div
                  style={{
                    position: "absolute",
                    top: -18,
                    background: "#16A34A",
                    color: "#FFFFFF",
                    fontSize: 20,
                    fontWeight: 900,
                    padding: "5px 18px",
                    borderRadius: 999,
                    letterSpacing: 1.5,
                  }}
                >
                  👑 ROUND WINNER
                </div>
              ) : null}
              {item.photo ? (
                <div style={{ width: 170, height: 170, borderRadius: "50%", overflow: "hidden", border: `4px solid ${isWin ? "#16A34A" : accent}`, marginBottom: 14 }}>
                  <Img src={item.photo} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
                </div>
              ) : null}
              <div style={{ fontSize: 28, fontWeight: 900, textAlign: "center" }}>{item.name}</div>
              <div
                style={{
                  marginTop: 14,
                  background: isWin ? "#16A34A" : "#111111",
                  color: "#FFFFFF",
                  fontSize: 40,
                  fontWeight: 900,
                  padding: "10px 24px",
                  borderRadius: 14,
                }}
              >
                {item.val}
              </div>
            </div>
          );
        })}
      </div>

      {/* Live Round Tracker Footer (v2.0: synced to roundLabel number, not raw sceneNumber) */}
      <div style={{ marginTop: 22, display: "flex", justifyContent: "center", gap: 14 }}>
        {(() => {
          const rm = String(scene.roundLabel || "").match(/\d+/);
          const activeRound = rm ? Math.min(5, Math.max(1, parseInt(rm[0], 10))) : Math.min(5, Math.max(1, scene.sceneNumber));
          return [1, 2, 3, 4, 5].map((r) => (
            <div
              key={r}
              style={{
                padding: "6px 18px",
                borderRadius: 999,
                background: r === activeRound ? "#DC2626" : r < activeRound ? "#111111" : "rgba(17,17,17,0.12)",
                color: r <= activeRound ? "#FFFFFF" : "#334155",
                fontSize: 20,
                fontWeight: 900,
              }}
            >
              R{r}
            </div>
          ));
        })()}
      </div>
    </div>
  );
};

/** 3. Dot Matrix Counter (Ball / Duck / Six Icon Grid like Cric Zoro) */
const DotMatrixCounter: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const count = Math.max(6, Math.min(36, scene.gridCount || Math.round(parseNumeric(scene.statBadge)) || 12));
  const cols = count <= 12 ? 4 : count <= 24 ? 6 : 8;
  const visibleCount = Math.min(count, Math.floor((frame / Math.max(1, fps * 1.4)) * count) + 1);

  return (
    <div
      style={{
        width: 920,
        padding: "36px 38px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.94)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: "0 24px 56px rgba(0,0,0,0.45)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 3, color: "#DC2626", marginBottom: 14 }}>
        {scene.playerNameTag || "COUNT BREAKDOWN"}
      </div>
      <div style={{ fontSize: 78, fontWeight: 900, color: isLight ? "#111111" : accent, marginBottom: 24 }}>
        {scene.statBadge || `${count} TOTAL`}
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: `repeat(${cols}, 1fr)`,
          gap: 16,
          width: "100%",
          justifyItems: "center",
        }}
      >
        {Array.from({ length: count }, (_, i) => {
          const active = i < visibleCount;
          const isHighlight = i === count - 1;
          return (
            <div
              key={i}
              style={{
                width: cols >= 8 ? 52 : 64,
                height: cols >= 8 ? 52 : 64,
                borderRadius: "50%",
                background: !active
                  ? isLight ? "#E2E8F0" : "#1E293B"
                  : isHighlight
                    ? "#DC2626"
                    : accent,
                border: active ? "3px solid #FFFFFF" : "2px solid transparent",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 22,
                fontWeight: 900,
                color: isHighlight ? "#FFFFFF" : "#111111",
                transform: active ? "scale(1)" : "scale(0.6)",
                opacity: active ? 1 : 0.3,
              }}
            >
              {active ? i + 1 : ""}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** 4. Bidding Bar Break (Rising Vertical Column Smashing Dashed Record Line + Optional Strikethrough Twist) */
const BiddingBarBreak: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const rise = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 14, stiffness: 90 } });
  const barHeight = Math.round(420 * rise);
  const smashed = rise > 0.72;
  const stampPop = spring({ frame: Math.max(0, frame - 22), fps, config: { damping: 9, stiffness: 170 } });

  return (
    <div
      style={{
        width: 900,
        height: 620,
        padding: "32px 40px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.94)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: "0 24px 56px rgba(0,0,0,0.48)",
        position: "relative",
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-end",
        alignItems: "center",
        overflow: "hidden",
      }}
    >
      {/* Dashed Old Record Threshold Line */}
      <div
        style={{
          position: "absolute",
          left: 36,
          right: 36,
          bottom: 310,
          borderTop: "5px dashed #EF4444",
          display: "flex",
          justifyContent: "flex-end",
          zIndex: 6,
          pointerEvents: "none",
        }}
      >
        <span
          style={{
            position: "relative",
            zIndex: 8,
            marginTop: -48,
            background: "#EF4444",
            color: "#FFFFFF",
            fontSize: 20,
            fontWeight: 900,
            padding: "6px 16px",
            borderRadius: 8,
            letterSpacing: 1.2,
            border: "2px solid #FFFFFF",
            boxShadow: "0 6px 18px rgba(0,0,0,0.5)",
            maxWidth: 340,
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {scene.thresholdLabel || "PREVIOUS RECORD LINE"}
        </span>
      </div>

      {/* Rising Column */}
      <div
        style={{
          width: 390,
          height: barHeight,
          borderRadius: "24px 24px 0 0",
          background: smashed
            ? `linear-gradient(180deg, #22C55E 0%, ${accent} 100%)`
            : `linear-gradient(180deg, ${accent} 0%, #F97316 100%)`,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "flex-start",
          padding: "22px 20px 14px",
          textAlign: "center",
          boxSizing: "border-box",
          boxShadow: smashed ? "0 0 42px rgba(34,197,94,0.55)" : "0 14px 32px rgba(0,0,0,0.4)",
          zIndex: 2,
        }}
      >
        <div style={{ fontSize: 38, fontWeight: 900, color: "#090D16", lineHeight: 1.08, wordBreak: "break-word" }}>
          {scene.statBadge || scene.compareLeftVal || "NEW HIGH"}
        </div>
        <div style={{ fontSize: 21, fontWeight: 900, color: "#090D16", marginTop: 8, opacity: 0.88 }}>
          {scene.playerNameTag || "RECORD BREAKER"}
        </div>
      </div>

      {scene.stampText ? (
        <div
          style={{
            position: "absolute",
            top: 38,
            left: 42,
            background: "#DC2626",
            color: "#FFFFFF",
            fontSize: 34,
            fontWeight: 900,
            padding: "10px 26px",
            borderRadius: 12,
            border: "4px solid #FFFFFF",
            transform: `rotate(-8deg) scale(${stampPop})`,
            zIndex: 5,
          }}
        >
          {scene.stampText}
        </div>
      ) : null}
    </div>
  );
};

/** 5. Stamp Polaroid Card (Taped Polaroid + Diagonal Stamp Slam + Hand-Drawn Red SVG Circle) */
const StampPolaroidCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const stampPop = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 8, stiffness: 190 } });
  const drawProg = interpolate(frame, [4, 24], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width: 700,
        background: "#FFFFFF",
        padding: "24px 24px 78px 24px",
        boxShadow: "0 28px 60px rgba(0,0,0,0.42)",
        transform: `rotate(${scene.sceneNumber % 2 === 0 ? 2.5 : -2.5}deg)`,
        position: "relative",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: -22,
          left: "50%",
          transform: "translateX(-50%) rotate(-3deg)",
          width: 190,
          height: 44,
          background: "rgba(235, 224, 196, 0.92)",
        }}
      />
      <div style={{ width: "100%", height: 540, overflow: "hidden", background: "#DBEAFE", position: "relative" }}>
        {scene.bgDataUri ? (
          <Img
            src={scene.bgDataUri}
            style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }}
          />
        ) : (
          <IllustratedJerseyCard
            name={scene.playerNameTag || scene.onScreenText}
            badge=""
            accent={accent}
            sceneNumber={scene.sceneNumber}
            lightMode
          />
        )}
        {/* Hand-drawn animated red SVG circle */}
        <svg viewBox="0 0 650 540" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <ellipse
            cx="325"
            cy="240"
            rx="210"
            ry="150"
            fill="none"
            stroke="#EF4444"
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray="1200"
            strokeDashoffset={1200 * drawProg}
          />
        </svg>
      </div>
      <div
        style={{
          position: "absolute",
          left: 24,
          right: 24,
          bottom: 18,
          textAlign: "center",
          fontSize: 34,
          fontWeight: 900,
          color: "#111111",
          letterSpacing: 2,
        }}
      >
        {scene.playerNameTag || scene.statBadge || "EVIDENCE FILE"}
      </div>
      <div
        style={{
          position: "absolute",
          top: 44,
          right: -28,
          background: "rgba(220,38,38,0.95)",
          color: "#FFFFFF",
          fontSize: 42,
          fontWeight: 900,
          padding: "12px 30px",
          borderRadius: 12,
          border: "5px solid #FFFFFF",
          transform: `rotate(12deg) scale(${stampPop})`,
          boxShadow: "0 14px 30px rgba(0,0,0,0.4)",
        }}
      >
        {scene.stampText || scene.badgeTag || "CONFIRMED!"}
      </div>
    </div>
  );
};

/** 6. Checklist Card (Ruled Notebook Card with Popping Green Checkmarks) */
const ChecklistCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const items = (scene.visualItems && scene.visualItems.length > 0
    ? scene.visualItems
    : [scene.compareLeft, scene.statBadge, scene.compareRight, scene.badgeTag].filter(Boolean)
  ).slice(0, 5);
  const safeItems = items.length ? items : [scene.onScreenText];

  return (
    <div
      style={{
        width: 900,
        borderRadius: 28,
        backgroundColor: "#FFFDF7",
        backgroundImage: "repeating-linear-gradient(transparent, transparent 58px, #CBD5E1 60px)",
        border: "5px solid #111111",
        boxShadow: "0 24px 54px rgba(0,0,0,0.38)",
        padding: "36px 42px",
        color: "#111111",
      }}
    >
      <div style={{ fontSize: 28, fontWeight: 900, letterSpacing: 3, color: "#DC2626", marginBottom: 24 }}>
        📋 {scene.playerNameTag || "CRITERIA CHECKLIST"}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        {safeItems.map((it, i) => {
          const pop = spring({ frame: Math.max(0, frame - i * 8), fps, config: { damping: 12, stiffness: 140 } });
          return (
            <div
              key={i}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 20,
                background: "rgba(255,255,255,0.92)",
                border: "3px solid #111111",
                borderRadius: 16,
                padding: "16px 22px",
                transform: `translateX(${(1 - pop) * -40}px)`,
                opacity: pop,
              }}
            >
              <div
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 10,
                  background: "#16A34A",
                  color: "#FFFFFF",
                  fontSize: 28,
                  fontWeight: 900,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flexShrink: 0,
                }}
              >
                ✓
              </div>
              <div style={{ fontSize: 30, fontWeight: 900, color: "#0F172A" }}>{it.toUpperCase()}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** 7. Leaderboard Circle Card (4-Row Ranked Chart with Hand-Drawn Red Circle around #1) */
const LeaderboardCircleCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const rows = (scene.visualItems && scene.visualItems.length > 0
    ? scene.visualItems
    : [
        `1. ${scene.playerNameTag || "TOP RANK"} — ${scene.statBadge || "NO. 1"}`,
        `2. ${scene.compareLeft || "CONTENDER 2"} — ${scene.compareLeftVal || "2ND"}`,
        `3. ${scene.compareRight || "CONTENDER 3"} — ${scene.compareRightVal || "3RD"}`,
      ]
  ).slice(0, 4);
  const drawProg = interpolate(frame, [10, 30], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width: 920,
        padding: "34px 38px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.95)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: "0 24px 56px rgba(0,0,0,0.45)",
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 4, color: "#DC2626", textAlign: "center", marginBottom: 24 }}>
        🏆 ALL-TIME LEADERBOARD
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {rows.map((row, i) => {
          const isTop = i === 0;
          const slide = spring({ frame: Math.max(0, frame - i * 5), fps, config: { damping: 14, stiffness: 120 } });
          return (
            <div
              key={i}
              style={{
                position: "relative",
                padding: "20px 26px",
                borderRadius: 18,
                background: isTop
                  ? isLight ? "#FEF08A" : `${accent}26`
                  : isLight ? "#F1F5F9" : "rgba(255,255,255,0.06)",
                border: isTop ? `3px solid ${isLight ? "#DC2626" : accent}` : "2px solid transparent",
                fontSize: isTop ? 34 : 28,
                fontWeight: 900,
                color: isLight ? "#111111" : "#FFFFFF",
                transform: `translateY(${(1 - slide) * 24}px)`,
                opacity: slide,
              }}
            >
              {row.toUpperCase()}
              {isTop ? (
                <svg
                  viewBox="0 0 840 96"
                  style={{ position: "absolute", inset: -8, width: "calc(100% + 16px)", height: "calc(100% + 16px)", pointerEvents: "none" }}
                >
                  <rect
                    x="6"
                    y="6"
                    width="828"
                    height="84"
                    rx="22"
                    fill="none"
                    stroke="#EF4444"
                    strokeWidth="6"
                    strokeDasharray="1900"
                    strokeDashoffset={1900 * drawProg}
                  />
                </svg>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** 8. Balance Scale Card (Animated SVG Seesaw Tilting Toward Heavier Side) */
const BalanceScaleCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const leftName = (scene.compareLeft || scene.playerNameTag || "SIDE A").toUpperCase();
  const rightName = (scene.compareRight || "SIDE B").toUpperCase();
  const lNum = parseNumeric(scene.compareLeftVal) || 60;
  const rNum = parseNumeric(scene.compareRightVal) || 40;
  const targetAngle = lNum > rNum ? -11 : rNum > lNum ? 11 : 0;
  const tiltProg = spring({ frame: Math.max(0, frame - 5), fps, config: { damping: 10, stiffness: 80 } });
  const angle = targetAngle * tiltProg;

  return (
    <div
      style={{
        width: 920,
        padding: "36px 38px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.94)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: "0 24px 56px rgba(0,0,0,0.45)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <div style={{ width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
        {scene.leftPhotoDataUri ? (
          <div style={{ width: 92, height: 92, borderRadius: "50%", overflow: "hidden", border: `4px solid ${accent}` }}>
            <Img src={scene.leftPhotoDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
          </div>
        ) : <div style={{ width: 92 }} />}
        <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 4, color: accent }}>
          ⚖️ THE REAL WEIGHT
        </div>
        {scene.rightPhotoDataUri ? (
          <div style={{ width: 92, height: 92, borderRadius: "50%", overflow: "hidden", border: "4px solid #38BDF8" }}>
            <Img src={scene.rightPhotoDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
          </div>
        ) : <div style={{ width: 92 }} />}
      </div>
      <svg viewBox="0 0 800 380" style={{ width: "100%", height: 380 }}>
        <polygon points="400,200 355,340 445,340" fill={isLight ? "#111111" : "#334155"} />
        <rect x="290" y="340" width="220" height="18" rx="9" fill={accent} />
        <g transform={`rotate(${angle}, 400, 200)`}>
          <rect x="110" y="190" width="580" height="18" rx="9" fill={isLight ? "#111111" : "#FFFFFF"} />
          {/* Left Pan */}
          <rect x="85" y="102" width="230" height="84" rx="16" fill={accent} />
          <text x="200" y="140" textAnchor="middle" fill="#111111" fontSize="22" fontWeight="900">{leftName.slice(0, 14)}</text>
          <text x="200" y="172" textAnchor="middle" fill="#111111" fontSize="30" fontWeight="900">{scene.compareLeftVal || "HEAVY"}</text>
          {/* Right Pan */}
          <rect x="485" y="102" width="230" height="84" rx="16" fill="#0284C7" />
          <text x="600" y="140" textAnchor="middle" fill="#FFFFFF" fontSize="22" fontWeight="900">{rightName.slice(0, 14)}</text>
          <text x="600" y="172" textAnchor="middle" fill="#FFFFFF" fontSize="30" fontWeight="900">{scene.compareRightVal || "LIGHT"}</text>
        </g>
        <circle cx="400" cy="200" r="16" fill="#EF4444" stroke="#FFFFFF" strokeWidth="4" />
      </svg>
    </div>
  );
};

/** 9. Combined Grid 2x2 Card (4 Legends Combined vs 1 Mystery/Hero Legend) */
const CombinedGrid2x2Card: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const items = (scene.visualItems && scene.visualItems.length >= 2
    ? scene.visualItems
    : ["LEGEND 1", "LEGEND 2", "LEGEND 3", "LEGEND 4"]
  ).slice(0, 4);

  return (
    <div
      style={{
        width: 920,
        padding: "32px 36px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.95)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        boxShadow: "0 24px 56px rgba(0,0,0,0.5)",
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 3, color: "#EF4444", textAlign: "center", marginBottom: 22 }}>
        4 LEGENDS COMBINED
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
        {items.map((it, i) => {
          const pop = spring({ frame: Math.max(0, frame - i * 5), fps, config: { damping: 12, stiffness: 130 } });
          return (
            <div
              key={i}
              style={{
                background: isLight ? "#F8FAFC" : "rgba(255,255,255,0.08)",
                border: `3px solid ${isLight ? "#111111" : `${accent}88`}`,
                borderRadius: 18,
                padding: "24px 18px",
                textAlign: "center",
                fontSize: 30,
                fontWeight: 900,
                color: isLight ? "#111111" : "#FFFFFF",
                transform: `scale(${0.85 + 0.15 * pop})`,
                opacity: pop,
              }}
            >
              {it.toUpperCase()}
            </div>
          );
        })}
      </div>
      <div
        style={{
          marginTop: 22,
          background: "#DC2626",
          color: "#FFFFFF",
          borderRadius: 18,
          padding: "16px 24px",
          textAlign: "center",
          fontSize: 38,
          fontWeight: 900,
          letterSpacing: 1.5,
        }}
      >
        TOTAL = {scene.statBadge || scene.compareLeftVal || "STILL LESS THAN 1 MAN!"}
      </div>
    </div>
  );
};

/** 10. Pixel Mystery Reveal Card (Blurred Silhouette Face -> Crisp Reveal + Confetti) */
const PixelMysteryRevealCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  motionSeed: number;
}> = ({ scene, accent, frame, fps, durationFrames, motionSeed }) => {
  const revealAt = Math.max(18, Math.round(durationFrames * 0.62));
  const revealed = !scene.revealLocked && frame >= revealAt;
  const blurPx = interpolate(frame, [revealAt - 4, revealAt + 6], [26, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pop = spring({ frame: Math.max(0, frame - revealAt), fps, config: { damping: 11, stiffness: 140 } });

  return (
    <div style={{ position: "relative", width: 760, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <ConfettiBurst frame={frame} triggerFrame={revealAt} seed={motionSeed + 77} />
      <div
        style={{
          width: 620,
          height: 620,
          borderRadius: 32,
          overflow: "hidden",
          border: `6px solid ${revealed ? accent : "#EF4444"}`,
          boxShadow: `0 0 54px ${revealed ? accent : "#EF4444"}55`,
          position: "relative",
          background: "#0F172A",
        }}
      >
        {scene.bgDataUri ? (
          <Img
            src={scene.bgDataUri}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: "top center",
              filter: `blur(${blurPx}px) brightness(${revealed ? 1.05 : 0.45})`,
              transform: `scale(${revealed ? 1.0 + 0.04 * pop : 1.08})`,
            }}
          />
        ) : revealed ? (
          <IllustratedJerseyCard
            name={scene.playerNameTag || "LEGEND"}
            badge=""
            accent={accent}
            sceneNumber={scene.sceneNumber}
          />
        ) : (
          <div style={{ width: "100%", height: "100%", background: "radial-gradient(circle at 50% 40%, #1E293B 0%, #090D16 75%)" }} />
        )}
        {!revealed ? (
          <div
            style={{
              position: "absolute",
              inset: 0,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <div style={{ fontSize: 180, fontWeight: 900, color: accent, textShadow: "0 10px 30px rgba(0,0,0,0.9)" }}>
              ?
            </div>
            <div style={{ fontSize: 28, fontWeight: 900, color: "#FFFFFF", letterSpacing: 3 }}>
              GUESS THE LEGEND
            </div>
          </div>
        ) : (
          <div
            style={{
              position: "absolute",
              left: 20,
              right: 20,
              bottom: 20,
              background: "rgba(9,13,22,0.92)",
              border: `3px solid ${accent}`,
              borderRadius: 18,
              padding: "14px 20px",
              textAlign: "center",
              transform: `scale(${0.85 + 0.15 * pop})`,
            }}
          >
            <div style={{ fontSize: 38, fontWeight: 900, color: "#FFFFFF" }}>
              {scene.playerNameTag || scene.onScreenText}
            </div>
            {scene.statBadge && scene.statBadge.trim().toUpperCase() !== (scene.playerNameTag || scene.onScreenText || "").trim().toUpperCase() ? (
              <div style={{ fontSize: 30, fontWeight: 900, color: accent, marginTop: 4 }}>
                {scene.statBadge}
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
};

/** 11. Podium Cutout Bars Card (3 Rising Podium Columns #2, #1, #3) */
const PodiumCutoutBarsCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const _isDummySlot = (s: string) =>
    /\b(NEW ZEALAND LEGEND|INDIA LEGEND|CRICKET LEGEND|WORLD LEGEND|OTHER LEGEND|PLAYER\s*3|NO\.?\s*3|3RD)\b/i.test(s || "");
  const cleanedItems = (scene.visualItems || []).filter((it) => it && !_isDummySlot(it));
  const raw = (cleanedItems.length >= 2
    ? cleanedItems
    : [
        `${scene.playerNameTag || "NO. 1"} ${scene.statBadge || ""}`.trim(),
        `${scene.compareLeft || "NO. 2"} ${scene.compareLeftVal || ""}`.trim(),
        scene.compareRight ? `${scene.compareRight} ${scene.compareRightVal || ""}`.trim() : "",
      ].filter((x) => x && !_isDummySlot(x))
  ).slice(0, 3);
  const grow = spring({ frame: Math.max(0, frame - 3), fps, config: { damping: 13, stiffness: 100 } });

  const cols =
    raw.length === 2
      ? [
          { rank: "#1", label: raw[0] || "1ST", maxH: 410, bg: accent, fg: "#111111" },
          { rank: "#2", label: raw[1] || "2ND", maxH: 310, bg: "#0284C7", fg: "#FFFFFF" },
        ]
      : [
          { rank: "#2", label: raw[1] || "2ND", maxH: 290, bg: "#0284C7", fg: "#FFFFFF" },
          { rank: "#1", label: raw[0] || "1ST", maxH: 410, bg: accent, fg: "#111111" },
          { rank: "#3", label: raw[2] || "3RD", maxH: 220, bg: "#64748B", fg: "#FFFFFF" },
        ];

  return (
    <div
      style={{
        width: 920,
        height: 600,
        padding: "30px 32px 24px",
        borderRadius: 30,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.94)",
        border: isLight ? "5px solid #111111" : `3px solid ${accent}`,
        display: "flex",
        alignItems: "flex-end",
        justifyContent: "space-around",
        gap: 20,
      }}
    >
      {cols.map((c, idx) => (
        <div key={idx} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div
            style={{
              fontSize: idx === 1 ? 26 : 22,
              fontWeight: 900,
              color: isLight ? "#111111" : "#FFFFFF",
              textAlign: "center",
              marginBottom: 12,
            }}
          >
            {c.label.toUpperCase()}
          </div>
          <div
            style={{
              width: "100%",
              height: Math.round(c.maxH * grow),
              borderRadius: "20px 20px 0 0",
              background: c.bg,
              color: c.fg,
              display: "flex",
              alignItems: "flex-start",
              justifyContent: "center",
              paddingTop: 20,
              fontSize: idx === 1 ? 54 : 42,
              fontWeight: 900,
              boxShadow: "0 12px 26px rgba(0,0,0,0.3)",
            }}
          >
            {c.rank}
          </div>
        </div>
      ))}
    </div>
  );
};

/** 12. Comment Bubble Poll Card (Floating Fan Debate Bubbles + Fake IG Comment Bar) */
const CommentBubblePollCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  pollCta: string;
}> = ({ scene, accent, frame, fps, pollCta }) => {
  const bubbles = (scene.visualItems && scene.visualItems.length >= 2
    ? scene.visualItems
    : [
        scene.compareLeft ? `Team ${scene.compareLeft} all day! 🔥` : "Pure clutch numbers win finals! 🔥",
        scene.compareRight ? `No chance, ${scene.compareRight} clears easily!` : "Consistency over 10 seasons matters more!",
      ]
  ).slice(0, 3);

  return (
    <div style={{ width: 900, display: "flex", flexDirection: "column", gap: 22, alignItems: "center" }}>
      {bubbles.map((txt, i) => {
        const pop = spring({ frame: Math.max(0, frame - i * 9), fps, config: { damping: 12, stiffness: 130 } });
        const alignRight = i % 2 === 1;
        return (
          <div
            key={i}
            style={{
              alignSelf: alignRight ? "flex-end" : "flex-start",
              maxWidth: "82%",
              background: alignRight ? accent : "#FFFFFF",
              color: "#111111",
              borderRadius: 24,
              padding: "20px 28px",
              fontSize: 30,
              fontWeight: 900,
              boxShadow: "0 14px 32px rgba(0,0,0,0.38)",
              transform: `translateY(${(1 - pop) * 28}px) scale(${0.9 + 0.1 * pop})`,
              opacity: pop,
            }}
          >
            💬 {txt}
          </div>
        );
      })}
      {/* Fake IG Comment Bar */}
      <div
        style={{
          marginTop: 14,
          width: "100%",
          background: "rgba(15,23,42,0.94)",
          border: `3px solid ${accent}`,
          borderRadius: 999,
          padding: "20px 32px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          color: "#CBD5E1",
          fontSize: 28,
          fontWeight: 800,
        }}
      >
        <span>{pollCta || "Drop your take in comments..."}{Math.floor(frame / 10) % 2 === 0 ? " |" : "  "}</span>
        <span style={{ color: accent, fontWeight: 900 }}>POST ➤</span>
      </div>
    </div>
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
  const hasNumeric = hasCompatibleBarUnits(leftValStr, rightValStr);
  const maxN = Math.max(rawL, rawR, 1);
  const lPct = Math.max(22, Math.round((rawL / maxN) * 100));
  const rPct = Math.max(22, Math.round((rawR / maxN) * 100));

  if (!hasNumeric) {
    const kbZoom = interpolate(frame, [0, Math.max(60, fps * 6)], [1.0, 1.09], { extrapolateRight: "clamp" });
    return (
      <div
        style={{
          width: 880,
          maxWidth: "100%",
          boxSizing: "border-box",
          display: "flex",
          alignItems: "stretch",
          justifyContent: "center",
          gap: 18,
          position: "relative",
          margin: "0 auto",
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
              minWidth: 0,
              boxSizing: "border-box",
              overflow: "hidden",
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
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          {scene.leftPhotoDataUri ? (
            <div style={{ width: 78, height: 78, borderRadius: "50%", overflow: "hidden", border: `4px solid ${accent}`, flexShrink: 0 }}>
              <Img src={scene.leftPhotoDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
            </div>
          ) : null}
          <div style={{ fontSize: 30, fontWeight: 900, color: isLight ? "#111" : "#FFF" }}>{leftName}</div>
        </div>
        {(() => {
          const isProgression = /\b(OLD|NEW|BEFORE|AFTER|PREV|CURRENT|2024|2025|2026|2027)\b/i.test(`${leftName} ${rightName}`);
          return (
            <div
              style={{
                background: isProgression ? "#16A34A" : "#DC2626",
                color: "#FFF",
                fontSize: 26,
                fontWeight: 900,
                padding: "8px 22px",
                borderRadius: 999,
              }}
            >
              {isProgression ? "→" : "VS"}
            </div>
          );
        })()}
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div style={{ fontSize: 30, fontWeight: 900, color: isLight ? "#111" : "#FFF", textAlign: "right" }}>{rightName}</div>
          {scene.rightPhotoDataUri ? (
            <div style={{ width: 78, height: 78, borderRadius: "50%", overflow: "hidden", border: "4px solid #38BDF8", flexShrink: 0 }}>
              <Img src={scene.rightPhotoDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
            </div>
          ) : null}
        </div>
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



/** v2.0 Dynamic Template Backdrop: Procedural per-Reel visual world (never repeats the same static navy grid) */
const DynamicTemplateBackdrop: React.FC<{
  blueprint?: ZeroNoiseReelProps["templateBlueprint"];
  sceneNumber: number;
  frame: number;
  accent: string;
}> = ({ blueprint, sceneNumber, frame, accent }) => {
  if (!blueprint || !blueprint.pattern) return null;
  const pat = blueprint.pattern;
  const useLightBeat = Boolean(blueprint.light_beats) && sceneNumber % 2 === 1;
  const bgColor = useLightBeat ? (blueprint.bg_primary || "#F8FAFC") : (blueprint.bg_alt || blueprint.bg_primary || "#070B14");
  const strokeCol = useLightBeat ? "rgba(15,23,42,0.08)" : `${blueprint.accent || accent}22`;
  const drift = (frame * 1.4) % 120;

  return (
    <AbsoluteFill style={{ backgroundColor: bgColor, pointerEvents: "none", zIndex: 0 }}>
      <svg viewBox="0 0 1080 1920" style={{ width: "100%", height: "100%", opacity: 0.9 }}>
        {pat === "diagonal_stripes" ? (
          Array.from({ length: 18 }, (_, i) => (
            <line
              key={i}
              x1={-200 + i * 110 + drift}
              y1={0}
              x2={-600 + i * 110 + drift}
              y2={1920}
              stroke={strokeCol}
              strokeWidth="26"
            />
          ))
        ) : pat === "stadium_skyline" ? (
          <g stroke={strokeCol} fill="none" strokeWidth="3">
            <path d="M 0 1560 Q 540 1440 1080 1560" />
            <path d="M 0 1640 Q 540 1520 1080 1640" />
            <rect x="110" y="1320" width="32" height="220" />
            <rect x="938" y="1320" width="32" height="220" />
            <circle cx="126" cy="1310" r="24" />
            <circle cx="954" cy="1310" r="24" />
          </g>
        ) : pat === "halftone_dots" ? (
          Array.from({ length: 72 }, (_, i) => {
            const col = i % 9;
            const row = Math.floor(i / 9);
            return <circle key={i} cx={70 + col * 118} cy={120 + row * 220} r={5 + (row % 3) * 2} fill={strokeCol} />;
          })
        ) : pat === "speed_lines" ? (
          Array.from({ length: 14 }, (_, i) => (
            <line
              key={i}
              x1={0}
              y1={120 + i * 130}
              x2={1080}
              y2={60 + i * 130}
              stroke={strokeCol}
              strokeWidth={i % 3 === 0 ? "10" : "4"}
              strokeDasharray="160 70"
              strokeDashoffset={-frame * (3 + (i % 4))}
            />
          ))
        ) : pat === "pitch_contours" ? (
          <g stroke={strokeCol} fill="none" strokeWidth="3">
            <ellipse cx="540" cy="960" rx="460" ry="720" />
            <ellipse cx="540" cy="960" rx="340" ry="540" strokeDasharray="18 14" />
            <rect x="485" y="760" width="110" height="400" rx="8" />
          </g>
        ) : pat === "spotlight_cones" ? (
          <g fill={strokeCol}>
            <polygon points="140,0 480,1920 180,1920" />
            <polygon points="940,0 900,1920 600,1920" />
          </g>
        ) : pat === "corkboard_grid" ? (
          Array.from({ length: 16 }, (_, i) => (
            <g key={i} stroke={strokeCol} strokeWidth="2">
              <line x1={i * 72} y1={0} x2={i * 72} y2={1920} />
              <line x1={0} y1={i * 120} x2={1080} y2={i * 120} />
            </g>
          ))
        ) : null}
      </svg>
    </AbsoluteFill>
  );
};

/** v2.0 Procedural Relatable Motion Graphics Canvas (visualType === "procedural_motion_canvas") */
const ProceduralMotionCanvasCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  motionSeed: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, durationFrames, motionSeed, isLight }) => {
  const cm = scene.customMotion || {};
  const modes = ["shot_arc_parabola", "radial_gauge_ring", "tension_meter_bar", "multi_stat_burst", "split_timeline_wipe"];
  const kind = modes.includes(String(cm.motion_kind || ""))
    ? String(cm.motion_kind)
    : modes[Math.abs(motionSeed + scene.sceneNumber * 3) % modes.length];
  const primaryVal = String(cm.primary_value || scene.statBadge || "148.5").toUpperCase();
  const secondaryLbl = String(cm.secondary_label || scene.badgeTag || scene.playerNameTag || "KEY CRICKET METRIC").toUpperCase();
  const ac = String(cm.accent_hex || accent || "#FACC15");
  const numVal = parseNumeric(primaryVal);
  const prog = interpolate(frame, [4, Math.max(20, Math.round(durationFrames * 0.55))], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const pop = spring({ frame, fps, config: { damping: 12, stiffness: 160 } });
  const surfaceBg = isLight ? "#FFFFFF" : "rgba(12, 19, 34, 0.92)";
  const textCol = isLight ? "#0F172A" : "#FFFFFF";

  if (kind === "shot_arc_parabola" && numVal > 0) {
    const ballX = interpolate(prog, [0, 1], [120, 780]);
    const ballY = 390 - Math.sin(prog * Math.PI) * 260;
    return (
      <div style={{ width: 920, padding: "40px 36px", borderRadius: 28, background: surfaceBg, border: `3.5px solid ${ac}`, boxShadow: "0 24px 60px rgba(0,0,0,0.45)", display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
        <div style={{ fontSize: 24, fontWeight: 900, letterSpacing: 2, color: ac }}>{secondaryLbl}</div>
        <svg viewBox="0 0 900 440" style={{ width: "100%", height: 340 }}>
          <line x1="60" y1="395" x2="840" y2="395" stroke={isLight ? "#CBD5E1" : "#334155"} strokeWidth="5" />
          <path d="M 120 390 Q 450 -130 780 390" fill="none" stroke={ac} strokeWidth="7" strokeDasharray="16 12" opacity="0.7" />
          <circle cx={ballX} cy={ballY} r="20" fill="#EF4444" stroke="#FFFFFF" strokeWidth="4" />
          <text x="450" y="255" textAnchor="middle" fill={textCol} fontSize="92" fontWeight="900">
            {numVal > 0 ? Math.round(numVal * prog) : primaryVal}
          </text>
        </svg>
        <div style={{ fontSize: 32, fontWeight: 900, color: textCol }}>{primaryVal}</div>
      </div>
    );
  }

  if (kind === "radial_gauge_ring") {
    const pct = numVal > 0 && numVal <= 100 ? numVal / 100 : 0.78;
    const radius = 155;
    const circ = 2 * Math.PI * radius;
    const dashOffset = circ * (1 - pct * prog);
    return (
      <div style={{ width: 880, padding: "44px 36px", borderRadius: 28, background: surfaceBg, border: `3.5px solid ${ac}`, boxShadow: "0 24px 60px rgba(0,0,0,0.45)", display: "flex", flexDirection: "column", alignItems: "center", gap: 20 }}>
        <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 2, color: ac }}>{secondaryLbl}</div>
        <svg viewBox="0 0 400 400" style={{ width: 380, height: 380 }}>
          <circle cx="200" cy="200" r={radius} fill="none" stroke={isLight ? "#E2E8F0" : "#1E293B"} strokeWidth="28" />
          <circle cx="200" cy="200" r={radius} fill="none" stroke={ac} strokeWidth="28" strokeLinecap="round" strokeDasharray={circ} strokeDashoffset={dashOffset} transform="rotate(-90 200 200)" />
          <text x="200" y="218" textAnchor="middle" fill={textCol} fontSize="72" fontWeight="900">{primaryVal}</text>
        </svg>
        {scene.playerNameTag ? <div style={{ fontSize: 28, fontWeight: 900, color: textCol }}>{scene.playerNameTag}</div> : null}
      </div>
    );
  }

  if (kind === "tension_meter_bar") {
    const fillPct = Math.round(prog * 88);
    return (
      <div style={{ width: 920, padding: "50px 44px", borderRadius: 28, background: surfaceBg, border: `3.5px solid ${ac}`, boxShadow: "0 24px 60px rgba(0,0,0,0.45)", display: "flex", flexDirection: "column", alignItems: "center", gap: 26 }}>
        <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 2, color: ac }}>{secondaryLbl}</div>
        <div style={{ fontSize: 82, fontWeight: 900, color: textCol, transform: `scale(${pop})` }}>{primaryVal}</div>
        <div style={{ width: "100%", height: 52, borderRadius: 999, background: isLight ? "#E2E8F0" : "#1E293B", overflow: "hidden", border: `2px solid ${ac}` }}>
          <div style={{ width: `${fillPct}%`, height: "100%", background: `linear-gradient(90deg, #22C55E 0%, ${ac} 55%, #EF4444 100%)`, borderRadius: 999 }} />
        </div>
        <div style={{ width: "100%", display: "flex", justifyContent: "space-between", fontSize: 20, fontWeight: 800, color: isLight ? "#475569" : "#94A3B8" }}>
          <span>NORMAL</span><span>HIGH PRESSURE</span><span>CLUTCH ZONE</span>
        </div>
      </div>
    );
  }

  // multi_stat_burst / split_timeline_wipe (pairs real player photo with orbiting kinetic stat tiles)
  const items = (scene.visualItems && scene.visualItems.length > 0 ? scene.visualItems : [primaryVal, secondaryLbl, scene.playerNameTag || "CRICKET"]).slice(0, 4);
  return (
    <div style={{ width: 940, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 28 }}>
      <div style={{ width: 410, height: 560, borderRadius: 26, overflow: "hidden", border: `4px solid ${ac}`, background: "#0F172A", boxShadow: "0 22px 54px rgba(0,0,0,0.6)", flexShrink: 0 }}>
        {scene.cutoutDataUri || scene.bgDataUri ? (
          <Img src={scene.bgDataUri || scene.cutoutDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
        ) : (
          <IllustratedJerseyCard name={scene.playerNameTag || scene.onScreenText} badge={primaryVal} accent={ac} sceneNumber={scene.sceneNumber} />
        )}
      </div>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 20 }}>
        {items.map((it, idx) => {
          const itemPop = spring({ frame: Math.max(0, frame - idx * 7), fps, config: { damping: 12, stiffness: 170 } });
          return (
            <div key={idx} style={{ background: surfaceBg, borderLeft: `8px solid ${ac}`, borderRadius: 18, padding: "22px 26px", color: textCol, fontSize: 30, fontWeight: 900, boxShadow: "0 14px 30px rgba(0,0,0,0.38)", transform: `translateX(${interpolate(itemPop, [0, 1], [48, 0])}px)`, opacity: itemPop }}>
              {it.toUpperCase()}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: Subtle Floating Dust Motes (stadium stage ambiance) */
const AmbientDustLayer: React.FC<{ frame: number; seed: number; color?: string }> = ({
  frame,
  seed,
  color = "#FFFFFF",
}) => {
  const motes = Array.from({ length: 14 }, (_, i) => {
    const baseX = seededRand(seed, i * 5 + 1) * 1080;
    const baseY = seededRand(seed, i * 5 + 2) * 1920;
    const r = 2 + seededRand(seed, i * 5 + 3) * 4;
    const speed = 0.4 + seededRand(seed, i * 5 + 4) * 0.9;
    const y = (baseY - frame * speed + 1920 * 4) % 1920;
    const x = baseX + Math.sin(frame / 28 + i) * 16;
    const op = 0.14 + seededRand(seed, i * 5 + 5) * 0.24;
    return { x, y, r, op };
  });
  return (
    <svg
      viewBox="0 0 1080 1920"
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none", zIndex: 1 }}
    >
      {motes.map((m, i) => (
        <circle key={i} cx={m.x} cy={m.y} r={m.r} fill={color} opacity={m.op} />
      ))}
    </svg>
  );
};

/** v2.0 Additive Module: Mystery Silhouette + 6-Clue Constellation (visualType === "silhouette_clue_constellation") */
const SilhouetteClueConstellationCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  motionSeed: number;
}> = ({ scene, accent, frame, fps, durationFrames, motionSeed }) => {
  const clues = (scene.visualItems && scene.visualItems.length > 0
    ? scene.visualItems
    : [scene.statBadge || "CLUE #1", "BIG RECORD", "MATCH WINNER"]
  ).slice(0, 6);
  const leftClues = clues.filter((_, idx) => idx % 2 === 0);
  const rightClues = clues.filter((_, idx) => idx % 2 === 1);
  const revealFrame = Math.round(durationFrames * 0.26);
  const isRevealed = !scene.revealLocked && frame >= revealFrame && Boolean(scene.bgDataUri || scene.cutoutDataUri);
  const revealSpring = spring({ frame: Math.max(0, frame - revealFrame), fps, config: { damping: 12, stiffness: 160 } });
  const rimPulse = 0.65 + Math.sin(frame / 10) * 0.25;

  const renderClueBox = (label: string, idx: number) => {
    const pop = spring({ frame: Math.max(0, frame - idx * 8), fps, config: { damping: 12, stiffness: 170 } });
    return (
      <div
        key={`${idx}-${label}`}
        style={{
          background: "rgba(15, 23, 42, 0.9)",
          border: `2.5px solid ${accent}`,
          borderRadius: 16,
          padding: "16px 18px",
          color: "#FFFFFF",
          fontSize: 22,
          fontWeight: 900,
          letterSpacing: 1,
          textAlign: "center",
          lineHeight: 1.2,
          boxShadow: `0 10px 28px rgba(0,0,0,0.55), 0 0 18px ${accent}22`,
          transform: `scale(${pop})`,
          opacity: pop,
        }}
      >
        {label.toUpperCase()}
      </div>
    );
  };

  return (
    <div
      style={{
        width: 960,
        height: 760,
        position: "relative",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      {/* Subtle Spotlight Cones */}
      <svg viewBox="0 0 960 760" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" }}>
        <polygon points="180,0 440,760 220,760" fill={accent} opacity="0.06" />
        <polygon points="780,0 740,760 520,760" fill={accent} opacity="0.06" />
      </svg>

      {/* 3-Left / Center Silhouette / 3-Right Grid */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", width: "100%", gap: 22, zIndex: 2 }}>
        <div style={{ width: 250, display: "flex", flexDirection: "column", gap: 26 }}>
          {leftClues.map((c, i) => renderClueBox(c, i * 2))}
        </div>

        <div
          style={{
            width: 390,
            height: 540,
            borderRadius: 28,
            position: "relative",
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "center",
            overflow: "hidden",
            background: "radial-gradient(circle at 50% 35%, rgba(56,189,248,0.22), rgba(7,11,20,0.95) 75%)",
            border: `3px solid rgba(56,189,248,${rimPulse})`,
            boxShadow: `0 22px 60px rgba(0,0,0,0.8), 0 0 42px rgba(56,189,248,${rimPulse * 0.45})`,
          }}
        >
          {isRevealed ? (
            <Img
              src={scene.cutoutDataUri || scene.bgDataUri}
              style={{
                width: "100%",
                height: "100%",
                objectFit: scene.cutoutDataUri ? "contain" : "cover",
                objectPosition: "top center",
                opacity: revealSpring,
                transform: `scale(${interpolate(revealSpring, [0, 1], [1.08, 1])})`,
              }}
            />
          ) : (
            <svg viewBox="0 0 260 360" style={{ width: "86%", height: "92%" }}>
              <defs>
                <filter id="rimGlow">
                  <feDropShadow dx="0" dy="0" stdDeviation="6" floodColor="#38BDF8" floodOpacity="0.9" />
                </filter>
              </defs>
              <g filter="url(#rimGlow)" fill="#030712" stroke="#38BDF8" strokeWidth="3">
                <circle cx="130" cy="86" r="44" />
                <path d="M 38 356 L 56 196 Q 130 144 204 196 L 222 356 Z" />
              </g>
              <text x="130" y="260" textAnchor="middle" fill={accent} fontSize="86" fontWeight="900">?</text>
            </svg>
          )}
        </div>

        <div style={{ width: 250, display: "flex", flexDirection: "column", gap: 26 }}>
          {rightClues.map((c, i) => renderClueBox(c, i * 2 + 1))}
        </div>
      </div>

      {/* Nickname / Reveal Banner */}
      <div
        style={{
          marginTop: 28,
          background: isRevealed ? accent : "rgba(15,23,42,0.92)",
          color: isRevealed ? "#111111" : accent,
          border: `3px solid ${accent}`,
          borderRadius: 16,
          padding: "14px 40px",
          fontSize: 36,
          fontWeight: 900,
          letterSpacing: 2.5,
          textTransform: "uppercase",
          boxShadow: "0 14px 36px rgba(0,0,0,0.6)",
          zIndex: 3,
        }}
      >
        {isRevealed ? (scene.playerNameTag || scene.badgeTag || "REVEALED!") : (scene.badgeTag || "GUESS THE PLAYER")}
      </div>
      {isRevealed ? <ConfettiBurst frame={frame} triggerFrame={revealFrame} seed={motionSeed} /> : null}
    </div>
  );
};

/** v2.0 Additive Module: Numbered Playing XI / XII Grid (visualType === "playing_xi_grid") */
const PlayingXiGridCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const rawList = scene.visualItems && scene.visualItems.length > 0 ? scene.visualItems : [];
  const totalSlots = scene.gridCount === 12 || rawList.length > 11 ? 12 : 11;
  const cols = totalSlots === 12 ? 4 : 4;
  const slots = Array.from({ length: totalSlots }, (_, idx) => rawList[idx] || "");

  return (
    <div style={{ width: 960, display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
      <div
        style={{
          background: isLight ? "#111111" : "rgba(15,23,42,0.9)",
          color: accent,
          border: `2px solid ${accent}`,
          borderRadius: 999,
          padding: "8px 26px",
          fontSize: 20,
          fontWeight: 900,
          letterSpacing: 2,
        }}
      >
        {scene.thresholdLabel || `PROBABLE PLAYING ${totalSlots === 12 ? "XII" : "XI"} • NOT OFFICIAL`}
      </div>

      <div
        style={{
          width: "100%",
          display: "grid",
          gridTemplateColumns: `repeat(${cols}, 1fr)`,
          gap: 16,
        }}
      >
        {slots.map((entry, idx) => {
          const clean = entry.replace(/^\d+\.\s*/, "").trim();
          const hasEntry = Boolean(clean);
          const isOverseas = clean.includes("✈") || clean.toUpperCase().includes("(OS)");
          const display = clean.replace(/✈|\(OS\)/gi, "").trim();
          const isSplit = display.includes("/");
          const pop = spring({
            frame: Math.max(0, frame - idx * 4),
            fps,
            config: { damping: 12, stiffness: 180 },
          });

          return (
            <div
              key={idx}
              style={{
                height: 170,
                borderRadius: 18,
                background: hasEntry
                  ? isLight
                    ? "#FFFFFF"
                    : "linear-gradient(180deg, rgba(30,58,138,0.88) 0%, rgba(15,23,42,0.96) 100%)"
                  : isLight
                  ? "rgba(0,0,0,0.06)"
                  : "rgba(255,255,255,0.05)",
                border: hasEntry
                  ? `2.5px solid ${isSplit ? "#F97316" : accent}`
                  : `2px dashed ${isLight ? "rgba(0,0,0,0.18)" : "rgba(255,255,255,0.18)"}`,
                position: "relative",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                padding: "16px 12px 12px 12px",
                transform: hasEntry ? `scale(${pop})` : "scale(1)",
                opacity: hasEntry ? pop : 0.75,
                boxShadow: hasEntry ? "0 12px 26px rgba(0,0,0,0.38)" : "none",
              }}
            >
              <div
                style={{
                  position: "absolute",
                  top: 10,
                  left: 10,
                  width: 34,
                  height: 34,
                  borderRadius: 999,
                  background: hasEntry ? accent : "rgba(148,163,184,0.3)",
                  color: hasEntry ? "#111111" : "#FFFFFF",
                  fontSize: 18,
                  fontWeight: 900,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {idx + 1}
              </div>
              {isOverseas ? (
                <div
                  style={{
                    position: "absolute",
                    top: 10,
                    right: 10,
                    fontSize: 20,
                    color: "#FFFFFF",
                    background: "rgba(0,0,0,0.45)",
                    borderRadius: 999,
                    padding: "2px 8px",
                  }}
                >
                  ✈
                </div>
              ) : null}
              <div
                style={{
                  fontSize: hasEntry ? (display.length > 16 ? 20 : 23) : 44,
                  fontWeight: 900,
                  color: hasEntry ? (isLight ? "#111111" : "#FFFFFF") : "rgba(148,163,184,0.35)",
                  textAlign: "center",
                  lineHeight: 1.15,
                  textTransform: "uppercase",
                  marginTop: hasEntry ? 18 : 0,
                }}
              >
                {hasEntry ? display : idx + 1}
              </div>
              {isSplit ? (
                <div style={{ marginTop: 6, fontSize: 14, fontWeight: 800, color: "#FDBA74", letterSpacing: 1 }}>
                  CONTESTED
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: Mechanical Odometer Digit Tiles (visualType === "odometer_stat_tiles") */
const OdometerStatTilesCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const newVal = (scene.compareRightVal || scene.statBadge || "₹18 CR").toUpperCase();
  const rawOldVal = (scene.compareLeftVal || "").toUpperCase();
  const oldValIsNumeric = /\d/.test(rawOldVal);
  const oldVal = oldValIsNumeric ? rawOldVal : "";
  const oldContextLabel = !oldValIsNumeric ? rawOldVal : "";
  const dotCount = scene.gridCount && scene.gridCount >= 2 ? Math.min(12, scene.gridCount) : 0;
  const pop = spring({ frame, fps, config: { damping: 11, stiffness: 160 } });
  const strikePct = interpolate(frame, [8, 22], [0, 100], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  const renderTileRow = (text: string, crossed: boolean) => (
    <div style={{ position: "relative", display: "inline-flex", gap: 10, alignItems: "center", justifyContent: "center" }}>
      {text.split("").map((ch, i) => {
        const chPop = spring({ frame: Math.max(0, frame - i * 2), fps, config: { damping: 12, stiffness: 200 } });
        if (ch === " ") return <div key={i} style={{ width: 16 }} />;
        return (
          <div
            key={i}
            style={{
              minWidth: 66,
              height: 98,
              borderRadius: 14,
              background: crossed ? "#334155" : "#0F172A",
              border: `3.5px solid ${crossed ? "#EF4444" : accent}`,
              color: crossed ? "#CBD5E1" : "#FFFFFF",
              fontSize: 60,
              fontWeight: 900,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              padding: "0 10px",
              boxShadow: "0 12px 26px rgba(0,0,0,0.45)",
              transform: `scale(${chPop})`,
            }}
          >
            {ch}
          </div>
        );
      })}
      {crossed && text.length >= 2 && /[₹$%A-Za-z]/.test(text) ? (
        <div
          style={{
            position: "absolute",
            left: -8,
            top: "50%",
            height: 8,
            width: `${strikePct}%`,
            background: "#EF4444",
            borderRadius: 4,
            transform: "translateY(-50%)",
          }}
        />
      ) : null}
    </div>
  );

  return (
    <div
      style={{
        width: 900,
        padding: "56px 40px",
        borderRadius: 28,
        background: isLight ? "#FFFFFF" : "rgba(15,23,42,0.88)",
        border: `4px solid ${isLight ? "#111111" : accent}`,
        boxShadow: "0 24px 60px rgba(0,0,0,0.45)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 28,
        transform: `scale(${pop})`,
      }}
    >
      {scene.playerNameTag ? (
        <div style={{ fontSize: 28, fontWeight: 900, letterSpacing: 2, color: isLight ? "#1E293B" : "#CBD5E1" }}>
          {scene.playerNameTag}
        </div>
      ) : null}
      {oldContextLabel ? (
        <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: 2.5, color: accent, background: "rgba(255,255,255,0.08)", padding: "8px 22px", borderRadius: 999 }}>
          {oldContextLabel}
        </div>
      ) : null}
      {oldVal ? (
        <>
          {renderTileRow(oldVal, true)}
          <div style={{ fontSize: 52, fontWeight: 900, color: "#EF4444", lineHeight: 0.8 }}>↓</div>
        </>
      ) : null}
      {renderTileRow(newVal, false)}
      {scene.badgeTag ? (
        <div
          style={{
            background: accent,
            color: "#111111",
            borderRadius: 999,
            padding: "10px 28px",
            fontSize: 24,
            fontWeight: 900,
            letterSpacing: 1.5,
          }}
        >
          {scene.badgeTag}
        </div>
      ) : null}
      {dotCount > 0 ? (
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", justifyContent: "center", marginTop: 6 }}>
          {Array.from({ length: dotCount }, (_, i) => {
            const dPop = spring({ frame: Math.max(0, frame - 10 - i * 3), fps, config: { damping: 10, stiffness: 200 } });
            return (
              <div
                key={i}
                style={{
                  width: 46,
                  height: 46,
                  borderRadius: 999,
                  background: "#1D4ED8",
                  border: "2.5px solid #FFFFFF",
                  color: "#FFFFFF",
                  fontSize: 22,
                  fontWeight: 900,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  transform: `scale(${dPop})`,
                }}
              >
                {i + 1}
              </div>
            );
          })}
        </div>
      ) : null}
    </div>
  );
};

/** v2.0 Additive Module: Lit-vs-Dimmed Trophy / Icon Filter Row (visualType === "dimming_icon_row") */
const DimmingIconRowCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const totalIcons = Math.max(4, Math.min(15, scene.gridCount || 9));
  const litRaw = parseNumeric(scene.compareRightVal || (scene.visualItems && scene.visualItems[0]) || "");
  const litCount = litRaw > 0 ? Math.min(totalIcons, Math.round(litRaw)) : Math.max(1, Math.floor(totalIcons / 2));
  const dimPhase = interpolate(frame, [26, 44], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width: 920,
        padding: "56px 40px",
        borderRadius: 28,
        background: isLight ? "#FFFFFF" : "rgba(12,19,34,0.92)",
        border: `3.5px solid ${accent}`,
        boxShadow: "0 24px 58px rgba(0,0,0,0.5)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 34,
      }}
    >
      <div style={{ fontSize: 32, fontWeight: 900, letterSpacing: 2, color: isLight ? "#111111" : accent, textTransform: "uppercase" }}>
        {scene.thresholdLabel || `${totalIcons} TOTAL → ${litCount} ELITE`}
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 22, paddingBottom: 18, borderBottom: `4px solid ${accent}` }}>
        {Array.from({ length: totalIcons }, (_, i) => {
          const isLit = i < litCount;
          const op = isLit ? 1 : interpolate(dimPhase, [0, 1], [1, 0.16]);
          const pop = spring({ frame: Math.max(0, frame - i * 3), fps, config: { damping: 12, stiffness: 170 } });
          return (
            <div
              key={i}
              style={{
                fontSize: totalIcons > 10 ? 54 : 68,
                opacity: op,
                transform: `scale(${pop * (isLit && dimPhase > 0.5 ? 1.12 : 1)})`,
                filter: isLit ? `drop-shadow(0 0 18px ${accent})` : "grayscale(100%)",
              }}
            >
              🏆
            </div>
          );
        })}
      </div>

      <div style={{ fontSize: 52, fontWeight: 900, color: isLight ? "#111111" : "#FFFFFF", textAlign: "center" }}>
        {scene.statBadge || `${litCount} OUT OF ${totalIcons}`}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: Editorial Documentary Letterbox (visualType === "editorial_letterbox") */
const EditorialLetterboxCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  durationFrames: number;
}> = ({ scene, accent, frame, durationFrames }) => {
  const zoom = interpolate(frame, [0, durationFrames], [1.0, 1.1], { extrapolateRight: "clamp" });
  const panX = interpolate(frame, [0, durationFrames], [scene.sceneNumber % 2 === 0 ? -10 : 10, scene.sceneNumber % 2 === 0 ? 10 : -10], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width: 960,
        background: "#050608",
        borderRadius: 22,
        overflow: "hidden",
        border: `2.5px solid rgba(250,204,21,0.35)`,
        boxShadow: "0 26px 64px rgba(0,0,0,0.85)",
        display: "flex",
        flexDirection: "column",
      }}
    >
      {/* Top Dark Editorial Bar */}
      <div style={{ padding: "22px 30px 18px 30px", textAlign: "center", background: "#050608" }}>
        <div style={{ fontSize: 21, fontWeight: 800, letterSpacing: 3, color: accent, textTransform: "uppercase" }}>
          {scene.thresholdLabel || scene.badgeTag || "CRICKET ARCHIVE"}
        </div>
        <div style={{ fontSize: 40, fontWeight: 900, color: "#FFFFFF", marginTop: 4, textTransform: "uppercase", letterSpacing: 1 }}>
          {scene.playerNameTag || scene.onScreenText}
        </div>
        <div style={{ width: 96, height: 5, background: accent, borderRadius: 4, margin: "10px auto 0 auto" }} />
      </div>

      {/* Archival Still Frame (Zero copyrighted video clips — Ken Burns pan/zoom) */}
      <div style={{ width: "100%", height: 500, overflow: "hidden", background: "#0F172A" }}>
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
          <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <IllustratedJerseyCard
              name={scene.playerNameTag || scene.onScreenText}
              badge=""
              accent={accent}
              sceneNumber={scene.sceneNumber}
            />
          </div>
        )}
      </div>

      {/* Bottom Dark Gold Stat Bar */}
      <div style={{ padding: "20px 30px 24px 30px", textAlign: "center", background: "#050608" }}>
        <div style={{ fontSize: 54, fontWeight: 900, color: accent, letterSpacing: 2, textTransform: "uppercase" }}>
          {scene.statBadge || scene.badgeTag || "UNFORGETTABLE MOMENT"}
        </div>
      </div>
    </div>
  );
};

/** v2.0 Additive Module: Pulsing Audio Waveform Quote Card (visualType === "audio_waveform_quote") */
const AudioWaveformQuoteCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const pop = spring({ frame, fps, config: { damping: 13, stiffness: 150 } });
  const bars = Array.from({ length: 28 }, (_, i) => {
    const wave = Math.abs(Math.sin(frame * 0.24 + i * 0.55) * Math.cos(frame * 0.11 + i * 0.25));
    const centerBias = 1 - Math.abs(i - 13.5) / 16;
    return Math.max(18, Math.round((26 + wave * 170) * (0.45 + centerBias * 0.75)));
  });

  return (
    <div
      style={{
        width: 920,
        padding: "56px 44px",
        borderRadius: 28,
        background: "linear-gradient(180deg, #06090F 0%, #0F172A 100%)",
        border: `3px solid ${accent}88`,
        boxShadow: "0 28px 64px rgba(0,0,0,0.85)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 34,
        transform: `scale(${0.92 + 0.08 * pop})`,
      }}
    >
      <div style={{ fontSize: 38, fontWeight: 900, letterSpacing: 2.5, color: "#FFFFFF", textAlign: "center", textTransform: "uppercase" }}>
        {scene.playerNameTag || "DIRECT QUOTE"}
      </div>
      <div style={{ height: 210, display: "flex", alignItems: "center", justifyContent: "center", gap: 11 }}>
        {bars.map((h, i) => (
          <div
            key={i}
            style={{
              width: 14,
              height: h,
              borderRadius: 999,
              background: i % 4 === 0 ? accent : "#FFFFFF",
              boxShadow: i % 4 === 0 ? `0 0 18px ${accent}99` : "none",
            }}
          />
        ))}
      </div>
      {scene.statBadge ? (
        <div style={{ fontSize: 28, fontWeight: 800, color: "#E2E8F0", textAlign: "center", fontStyle: "italic", maxWidth: 780 }}>
          "{scene.statBadge}"
        </div>
      ) : null}
      <div style={{ fontSize: 26, fontWeight: 900, letterSpacing: 3, color: accent, textTransform: "uppercase" }}>
        {scene.thresholdLabel || scene.badgeTag || "ARCHIVAL AUDIO"}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: 3-Panel Stacked Photo Filmstrip Collage (visualType === "photo_filmstrip_collage") */
const PhotoFilmstripCollageCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  durationFrames: number;
}> = ({ scene, accent, frame, durationFrames }) => {
  const photos = [
    scene.bgDataUri || scene.leftPhotoDataUri,
    scene.leftPhotoDataUri || scene.bgDataUri,
    scene.rightPhotoDataUri || scene.bgDataUri,
  ].filter(Boolean);
  const stripCount = photos.length >= 2 ? 3 : 2;
  const strips = Array.from({ length: stripCount }, (_, i) => photos[i % Math.max(1, photos.length)] || "");
  const objectPositions = ["center 18%", "center 42%", "center 24%"];

  return (
    <div
      style={{
        width: 940,
        height: 760,
        borderRadius: 24,
        overflow: "hidden",
        background: "#050608",
        border: `3px solid ${accent}66`,
        boxShadow: "0 28px 64px rgba(0,0,0,0.85)",
        display: "flex",
        flexDirection: "column",
        gap: 8,
        padding: 8,
        position: "relative",
      }}
    >
      {strips.map((src, idx) => {
        const dir = idx % 2 === 0 ? 1 : -1;
        const pan = interpolate(frame, [0, durationFrames], [-16 * dir, 16 * dir], { extrapolateRight: "clamp" });
        const zm = interpolate(frame, [0, durationFrames], [1.06, 1.18], { extrapolateRight: "clamp" });
        return (
          <div key={idx} style={{ flex: 1, overflow: "hidden", borderRadius: 12, background: "#0F172A", position: "relative" }}>
            {src ? (
              <Img
                src={src}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  objectPosition: objectPositions[idx % objectPositions.length],
                  transform: `scale(${zm}) translateX(${pan}px)`,
                  filter: "contrast(1.12) saturate(0.95)",
                }}
              />
            ) : (
              <IllustratedJerseyCard name={scene.playerNameTag || scene.onScreenText} badge="" accent={accent} sceneNumber={scene.sceneNumber + idx} />
            )}
          </div>
        );
      })}
      {scene.badgeTag ? (
        <div
          style={{
            position: "absolute",
            bottom: 24,
            left: "50%",
            transform: "translateX(-50%)",
            background: "rgba(5,6,8,0.88)",
            border: `2.5px solid ${accent}`,
            color: accent,
            padding: "8px 28px",
            borderRadius: 999,
            fontSize: 24,
            fontWeight: 900,
            letterSpacing: 2.5,
          }}
        >
          {scene.badgeTag}
        </div>
      ) : null}
    </div>
  );
};

/** v2.0 Additive Module: Mid-Reel Pattern Interrupt STOP Sign (visualType === "pattern_interrupt_stop") */
const PatternInterruptStopCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const slam = spring({ frame, fps, config: { damping: 9, stiffness: 210 } });
  const pulse = 1 + Math.sin(frame / 4) * 0.03;
  const label = (scene.stampText || scene.badgeTag || "RUKO!").toUpperCase();

  return (
    <div style={{ width: 920, display: "flex", flexDirection: "column", alignItems: "center", gap: 30 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 34 }}>
        <div style={{ fontSize: 88, color: "#FACC15", transform: `rotate(-14deg) scale(${slam})`, filter: "drop-shadow(0 0 22px rgba(250,204,21,0.7))" }}>⚡</div>
        <div
          style={{
            width: 390,
            height: 390,
            background: "#DC2626",
            clipPath: "polygon(30% 0%, 70% 0%, 100% 30%, 100% 70%, 70% 100%, 30% 100%, 0% 70%, 0% 30%)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${slam * pulse})`,
            boxShadow: "0 24px 60px rgba(220,38,38,0.65)",
            border: "10px solid #FFFFFF",
          }}
        >
          <div style={{ fontSize: label.length > 6 ? 62 : 84, fontWeight: 900, color: "#FFFFFF", letterSpacing: 2, textAlign: "center" }}>
            {label}
          </div>
        </div>
        <div style={{ fontSize: 88, color: "#FACC15", transform: `rotate(14deg) scale(${slam})`, filter: "drop-shadow(0 0 22px rgba(250,204,21,0.7))" }}>⚡</div>
      </div>
      <div
        style={{
          fontSize: 44,
          fontWeight: 900,
          color: accent,
          textAlign: "center",
          textTransform: "uppercase",
          letterSpacing: 2,
          textShadow: "0 8px 24px rgba(0,0,0,0.9)",
        }}
      >
        {scene.statBadge || scene.thresholdLabel || "ASLI TWIST ABHI BAAKI HAI!"}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: B&W -> Golden Full Color Emotional Flip Card (visualType === "bw_color_flip") */
const BwColorFlipCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const flipFrame = Math.round(durationFrames * 0.45);
  const isColor = frame >= flipFrame;
  const pop = spring({ frame: Math.max(0, frame - flipFrame), fps, config: { damping: 11, stiffness: 170 } });
  const zoom = interpolate(frame, [0, durationFrames], [1.0, 1.12], { extrapolateRight: "clamp" });

  return (
    <div style={{ width: 760, display: "flex", flexDirection: "column", alignItems: "center", gap: 22 }}>
      <div
        style={{
          width: 680,
          height: 620,
          borderRadius: 28,
          overflow: "hidden",
          border: `8px solid ${isColor ? accent : "#94A3B8"}`,
          boxShadow: isColor ? `0 0 54px ${accent}77, 0 24px 60px rgba(0,0,0,0.85)` : "0 20px 44px rgba(0,0,0,0.75)",
          background: isColor ? `radial-gradient(circle, ${accent}55, #0F172A)` : "#1E293B",
          transform: `scale(${isColor ? 1 + pop * 0.04 : 0.96})`,
          position: "relative",
        }}
      >
        {scene.bgDataUri ? (
          <Img
            src={scene.bgDataUri}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: "top center",
              transform: `scale(${zoom})`,
              filter: isColor ? "saturate(1.25) contrast(1.12)" : "grayscale(100%) contrast(1.22) brightness(0.85)",
            }}
          />
        ) : (
          <IllustratedJerseyCard name={scene.playerNameTag || scene.onScreenText} badge="" accent={accent} sceneNumber={scene.sceneNumber} />
        )}
      </div>
      <div
        style={{
          background: isColor ? "#DC2626" : "rgba(15,23,42,0.92)",
          color: "#FFFFFF",
          border: `3px solid ${isColor ? "#FFFFFF" : "#64748B"}`,
          borderRadius: 14,
          padding: "12px 34px",
          fontSize: 34,
          fontWeight: 900,
          letterSpacing: 2,
          textTransform: "uppercase",
        }}
      >
        {scene.statBadge || scene.badgeTag || scene.playerNameTag || "GAME CHANGER"}
      </div>
    </div>
  );
};

/** v2.0 Additive Module: Redacted-Name Mystery Proof Card (visualType === "redacted_proof_card") */
const RedactedProofCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const rows = (scene.visualItems && scene.visualItems.length > 0
    ? scene.visualItems
    : [scene.statBadge || "UNMATCHED CAREER RECORD", "HIGHER AVG THAN LEGENDS", "ICONIC ALL-ROUNDER"]
  ).slice(0, 4);

  return (
    <div
      style={{
        width: 920,
        padding: "40px 38px",
        borderRadius: 28,
        background: "rgba(10, 15, 28, 0.95)",
        border: `3.5px solid ${accent}`,
        boxShadow: "0 26px 64px rgba(0,0,0,0.85)",
        display: "flex",
        flexDirection: "column",
        gap: 22,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "2px solid rgba(255,255,255,0.14)", paddingBottom: 16 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div style={{ width: 220, height: 40, borderRadius: 8, background: "linear-gradient(90deg, #475569, #94A3B8, #475569)", filter: "blur(5px)" }} />
          <span style={{ fontSize: 22, fontWeight: 900, color: accent, letterSpacing: 2 }}>REDACTED FILE</span>
        </div>
        <div style={{ fontSize: 22, fontWeight: 900, color: "#94A3B8" }}>VERIFIED PROOF</div>
      </div>

      {rows.map((row, idx) => {
        const pop = spring({ frame: Math.max(0, frame - idx * 6), fps, config: { damping: 13, stiffness: 170 } });
        return (
          <div
            key={idx}
            style={{
              background: idx === 0 ? `${accent}22` : "rgba(255,255,255,0.06)",
              borderLeft: `7px solid ${idx === 0 ? accent : "#38BDF8"}`,
              borderRadius: 14,
              padding: "18px 24px",
              color: "#FFFFFF",
              fontSize: 30,
              fontWeight: 900,
              letterSpacing: 0.8,
              transform: `translateX(${interpolate(pop, [0, 1], [44, 0])}px)`,
              opacity: pop,
            }}
          >
            {row.toUpperCase()}
          </div>
        );
      })}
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
      {scene.bgDataUri ? (
        <div style={{ width: 148, height: 148, borderRadius: "50%", overflow: "hidden", border: `5px solid ${accent}`, marginBottom: 18, boxShadow: "0 12px 28px rgba(0,0,0,0.5)" }}>
          <Img src={scene.bgDataUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top center" }} />
        </div>
      ) : null}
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

/** Persistent Bottom 3-Chapter Progress Bar (inspired by Cric Zoro's 01 | 02 | 03 bar) */
const ChapterProgressBar: React.FC<{
  tabs: string[];
  activeChapter: number;
  accent: string;
  isLight: boolean;
}> = ({ tabs, activeChapter, accent, isLight }) => {
  if (!tabs || tabs.length === 0) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 48,
        right: 48,
        bottom: 42,
        display: "flex",
        gap: 12,
        zIndex: 12,
      }}
    >
      {tabs.slice(0, 3).map((tab, i) => {
        const active = i === activeChapter;
        const done = i < activeChapter;
        return (
          <div
            key={i}
            style={{
              flex: 1,
              padding: "12px 14px",
              borderRadius: 14,
              background: active
                ? accent
                : done
                  ? isLight ? "#111111" : "rgba(255,255,255,0.18)"
                  : isLight ? "rgba(17,17,17,0.1)" : "rgba(15,23,42,0.82)",
              color: active ? "#090D16" : done ? "#FFFFFF" : isLight ? "#334155" : "#94A3B8",
              border: active ? "2px solid #FFFFFF" : "2px solid transparent",
              fontSize: 20,
              fontWeight: 900,
              textAlign: "center",
              letterSpacing: 1,
              boxShadow: active ? "0 8px 20px rgba(0,0,0,0.4)" : "none",
            }}
          >
            {tab}
          </div>
        );
      })}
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
                transform: isCurrent ? "scale(1.05)" : "scale(1)",
                padding: "0 4px",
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
              transform: isCurrent ? "scale(1.06)" : "scale(1)",
              padding: "0 4px",
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};


const ObsidianSplitScoreCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 150 } });
  const leftLabel = scene.compareLeft || "SIDE A";
  const rightLabel = scene.compareRight || "SIDE B";
  const leftVal = scene.compareLeftVal || scene.statBadge || "—";
  const rightVal = scene.compareRightVal || "—";
  const leftImg = scene.leftPhotoDataUri || scene.bgDataUri;
  const rightImg = scene.rightPhotoDataUri || scene.cutoutDataUri || scene.bgDataUri;

  return (
    <div
      style={{
        width: 940,
        height: 680,
        borderRadius: 28,
        overflow: "hidden",
        background: "#0B0D12",
        border: `2px solid rgba(255,255,255,0.14)`,
        boxShadow: "0 24px 60px rgba(0,0,0,0.65)",
        display: "flex",
        flexDirection: "column",
        transform: `scale(${interpolate(enter, [0, 1], [0.94, 1])})`,
      }}
    >
      <div style={{ flex: 1, display: "flex", position: "relative" }}>
        {/* Left Split */}
        <div style={{ flex: 1, position: "relative", overflow: "hidden", background: "#111622" }}>
          {leftImg ? (
            <Img
              src={leftImg}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                objectPosition: "top center",
                filter: "contrast(1.08) brightness(0.86)",
              }}
            />
          ) : (
            <div
              style={{
                width: "100%",
                height: "100%",
                background: `radial-gradient(circle at 50% 35%, ${accent}33 0%, #0F172A 72%)`,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                paddingBottom: 90,
              }}
            >
              <div
                style={{
                  width: 148,
                  height: 148,
                  borderRadius: "50%",
                  border: `4px solid ${accent}88`,
                  background: "rgba(15,23,42,0.85)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 56,
                  fontWeight: 900,
                  color: "#FFFFFF",
                  letterSpacing: 2,
                }}
              >
                {leftLabel.split(/\s+/).map((w) => w[0] || "").join("").slice(0, 2).toUpperCase()}
              </div>
            </div>
          )}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: "linear-gradient(180deg, rgba(11,13,18,0.12) 0%, rgba(11,13,18,0.88) 100%)",
            }}
          />
          <div style={{ position: "absolute", bottom: 24, left: 24, right: 24 }}>
            <div style={{ fontSize: 22, fontWeight: 800, color: "#94A3B8", letterSpacing: 1.5, textTransform: "uppercase" }}>
              {leftLabel}
            </div>
            <div style={{ fontSize: 52, fontWeight: 900, color: "#FFFFFF", marginTop: 4 }}>{leftVal}</div>
          </div>
        </div>

        {/* Center Glowing Divider */}
        <div
          style={{
            width: 5,
            background: `linear-gradient(180deg, transparent 0%, ${accent} 50%, transparent 100%)`,
            boxShadow: `0 0 22px ${accent}`,
            zIndex: 3,
          }}
        />

        {/* Right Split */}
        <div style={{ flex: 1, position: "relative", overflow: "hidden", background: "#14101A" }}>
          {rightImg ? (
            <Img
              src={rightImg}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                objectPosition: "top center",
                filter: "contrast(1.08) brightness(0.86)",
              }}
            />
          ) : (
            <div
              style={{
                width: "100%",
                height: "100%",
                background: "radial-gradient(circle at 50% 35%, rgba(239,68,68,0.28) 0%, #14101A 72%)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                paddingBottom: 90,
              }}
            >
              <div
                style={{
                  width: 148,
                  height: 148,
                  borderRadius: "50%",
                  border: "4px solid rgba(239,68,68,0.7)",
                  background: "rgba(20,16,26,0.85)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 56,
                  fontWeight: 900,
                  color: accent,
                  letterSpacing: 2,
                }}
              >
                {rightLabel.split(/\s+/).map((w) => w[0] || "").join("").slice(0, 2).toUpperCase()}
              </div>
            </div>
          )}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: "linear-gradient(180deg, rgba(11,13,18,0.12) 0%, rgba(11,13,18,0.88) 100%)",
            }}
          />
          <div style={{ position: "absolute", bottom: 24, left: 24, right: 24, textAlign: "right" }}>
            <div style={{ fontSize: 22, fontWeight: 800, color: "#94A3B8", letterSpacing: 1.5, textTransform: "uppercase" }}>
              {rightLabel}
            </div>
            <div style={{ fontSize: 52, fontWeight: 900, color: accent, marginTop: 4 }}>{rightVal}</div>
          </div>
        </div>
      </div>

      {/* Live Scoreboard Strip */}
      <div
        style={{
          height: 92,
          background: "#07090E",
          borderTop: `2px solid ${accent}`,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 30px",
        }}
      >
        <span style={{ fontSize: 20, fontWeight: 900, color: "#FACC15", letterSpacing: 2 }}>
          ● MATCH SNAPSHOT
        </span>
        <span style={{ fontSize: 28, fontWeight: 900, color: "#FFFFFF" }}>
          {scene.statBadge || `${leftLabel} vs ${rightLabel}`}
        </span>
      </div>
    </div>
  );
};

const CumulativeLineRaceCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  isLight: boolean;
}> = ({ scene, accent, frame, durationFrames, isLight }) => {
  const prog = interpolate(frame, [4, Math.max(24, Math.round(durationFrames * 0.72))], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const items = (scene.visualItems && scene.visualItems.length >= 2
    ? scene.visualItems.slice(0, 6)
    : ["Start", "Phase 2", "Mid", "Peak", "Finish"]);
  const leftVal = parseNumeric(scene.compareLeftVal) || 85;
  const rightVal = parseNumeric(scene.compareRightVal) || 62;
  const maxV = Math.max(leftVal, rightVal, 10);

  const w = 820;
  const h = 360;
  const padX = 48;
  const padY = 36;
  const steps = Math.max(4, items.length);

  const buildPts = (target: number, curveBias: number) => {
    const pts: Array<[number, number]> = [];
    for (let i = 0; i < steps; i++) {
      const t = i / (steps - 1);
      const val = target * Math.pow(t, curveBias);
      const x = padX + t * (w - padX * 2);
      const y = h - padY - (val / maxV) * (h - padY * 2);
      pts.push([x, y]);
    }
    return pts;
  };

  const ptsA = buildPts(leftVal, 0.85);
  const ptsB = buildPts(rightVal, 1.25);

  const toPath = (pts: Array<[number, number]>, pFrac: number) => {
    const maxIdx = pFrac * (pts.length - 1);
    const out: string[] = [];
    for (let i = 0; i < pts.length; i++) {
      if (i <= maxIdx) {
        out.push(`${i === 0 ? "M" : "L"}${pts[i][0].toFixed(1)},${pts[i][1].toFixed(1)}`);
      } else if (i - 1 < maxIdx) {
        const seg = maxIdx - (i - 1);
        const nx = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * seg;
        const ny = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * seg;
        out.push(`L${nx.toFixed(1)},${ny.toFixed(1)}`);
      }
    }
    return out.join(" ");
  };

  const tipOf = (pts: Array<[number, number]>, pFrac: number) => {
    const maxIdx = pFrac * (pts.length - 1);
    const lo = Math.min(pts.length - 1, Math.floor(maxIdx));
    const hi = Math.min(pts.length - 1, Math.ceil(maxIdx));
    const seg = maxIdx - lo;
    return [
      pts[lo][0] + (pts[hi][0] - pts[lo][0]) * seg,
      pts[lo][1] + (pts[hi][1] - pts[lo][1]) * seg,
    ];
  };

  const tipA = tipOf(ptsA, prog);
  const tipB = tipOf(ptsB, prog);
  const fg = isLight ? "#111827" : "#F8FAFC";
  const sub = isLight ? "#475569" : "#94A3B8";
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";

  return (
    <div
      style={{
        width: 920,
        padding: "32px 36px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
        boxShadow: "0 20px 52px rgba(0,0,0,0.35)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
        <div style={{ display: "flex", gap: 22, alignItems: "center" }}>
          <span style={{ fontSize: 24, fontWeight: 900, color: accent }}>● {scene.compareLeft || "LEADER"} ({scene.compareLeftVal || leftVal})</span>
          <span style={{ fontSize: 24, fontWeight: 800, color: "#38BDF8" }}>● {scene.compareRight || "RIVAL"} ({scene.compareRightVal || rightVal})</span>
        </div>
        <span style={{ fontSize: 20, fontWeight: 800, color: sub }}>{scene.statBadge || "CUMULATIVE RACE"}</span>
      </div>

      <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ display: "block", margin: "0 auto" }}>
        {[0.25, 0.5, 0.75, 1].map((g, i) => {
          const y = h - padY - g * (h - padY * 2);
          return (
            <line
              key={i}
              x1={padX}
              y1={y}
              x2={w - padX}
              y2={y}
              stroke={isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.12)"}
              strokeDasharray="6 6"
              strokeWidth={2}
            />
          );
        })}
        <path d={toPath(ptsB, prog)} fill="none" stroke="#38BDF8" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />
        <path d={toPath(ptsA, prog)} fill="none" stroke={accent} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
        <circle cx={tipB[0]} cy={tipB[1]} r={11} fill="#38BDF8" stroke={fg} strokeWidth={3} />
        <circle cx={tipA[0]} cy={tipA[1]} r={13} fill={accent} stroke="#FFFFFF" strokeWidth={3} />
      </svg>

      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 14, padding: "0 20px" }}>
        {items.map((lbl, idx) => (
          <span key={idx} style={{ fontSize: 18, fontWeight: 800, color: sub }}>
            {lbl}
          </span>
        ))}
      </div>
    </div>
  );
};

const DualArcSpeedometerCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const v1 = parseNumeric(scene.compareLeftVal) || 142;
  const v2 = parseNumeric(scene.compareRightVal) || 118;
  const ceiling = Math.max(v1, v2, 100) * 1.15;
  const p1 = Math.min(1, (v1 / ceiling) * enter);
  const p2 = Math.min(1, (v2 / ceiling) * enter);
  const arcLen = Math.PI * 140;
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";
  const sub = isLight ? "#475569" : "#94A3B8";

  const renderGauge = (label: string, rawVal: string, pct: number, color: string) => (
    <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <svg width={340} height={210} viewBox="0 0 340 210">
        <path
          d="M 30 180 A 140 140 0 0 1 310 180"
          fill="none"
          stroke={isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}
          strokeWidth={28}
          strokeLinecap="round"
        />
        <path
          d="M 30 180 A 140 140 0 0 1 310 180"
          fill="none"
          stroke={color}
          strokeWidth={28}
          strokeLinecap="round"
          strokeDasharray={`${arcLen}`}
          strokeDashoffset={`${arcLen * (1 - pct)}`}
        />
        <text x="170" y="158" textAnchor="middle" fill={fg} fontSize="54" fontWeight="900">
          {rawVal}
        </text>
      </svg>
      <div style={{ fontSize: 26, fontWeight: 900, color: fg, textTransform: "uppercase", marginTop: 6 }}>
        {label}
      </div>
    </div>
  );

  return (
    <div
      style={{
        width: 920,
        padding: "36px 32px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
        boxShadow: "0 20px 52px rgba(0,0,0,0.35)",
      }}
    >
      <div style={{ textAlign: "center", fontSize: 22, fontWeight: 900, color: sub, letterSpacing: 2, marginBottom: 20 }}>
        {scene.statBadge || "HEAD-TO-HEAD GAUGE"}
      </div>
      <div style={{ display: "flex", gap: 24, alignItems: "center" }}>
        {renderGauge(scene.compareLeft || "LEFT", scene.compareLeftVal || String(v1), p1, accent)}
        {renderGauge(scene.compareRight || "RIGHT", scene.compareRightVal || String(v2), p2, "#38BDF8")}
      </div>
    </div>
  );
};

const DotVsDotGridCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const n1 = Math.max(1, Math.min(50, Math.round(parseNumeric(scene.compareLeftVal) || 28)));
  const n2 = Math.max(1, Math.min(50, Math.round(parseNumeric(scene.compareRightVal) || 14)));
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";
  const sub = isLight ? "#475569" : "#94A3B8";

  const renderDots = (count: number, color: string, label: string, rawVal: string) => (
    <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ fontSize: 26, fontWeight: 900, color: fg, marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 48, fontWeight: 900, color, marginBottom: 18 }}>{rawVal}</div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(5, 1fr)",
          gap: 14,
          padding: 18,
          borderRadius: 20,
          background: isLight ? "rgba(15,23,42,0.05)" : "rgba(255,255,255,0.05)",
        }}
      >
        {Array.from({ length: count }).map((_, i) => {
          const pop = spring({ frame: Math.max(0, frame - i * 0.7), fps, config: { damping: 12, stiffness: 200 } });
          return (
            <div
              key={i}
              style={{
                width: 28,
                height: 28,
                borderRadius: 999,
                background: color,
                transform: `scale(${pop})`,
                boxShadow: `0 0 10px ${color}66`,
              }}
            />
          );
        })}
      </div>
    </div>
  );

  return (
    <div
      style={{
        width: 920,
        padding: "32px 34px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
      }}
    >
      <div style={{ textAlign: "center", fontSize: 20, fontWeight: 900, color: sub, letterSpacing: 2, marginBottom: 18 }}>
        {scene.statBadge || "VISUAL COUNT COMPARISON"}
      </div>
      <div style={{ display: "flex", gap: 36, alignItems: "flex-start" }}>
        {renderDots(n1, accent, scene.compareLeft || "SIDE A", scene.compareLeftVal || String(n1))}
        {renderDots(n2, "#38BDF8", scene.compareRight || "SIDE B", scene.compareRightVal || String(n2))}
      </div>
    </div>
  );
};

const OverBlockGridCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const total = Math.max(10, Math.min(50, scene.gridCount || 50));
  const highlight = Math.max(1, Math.min(total, Math.round(parseNumeric(scene.statBadge) || Math.round(total * 0.36))));
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";
  const sub = isLight ? "#475569" : "#94A3B8";

  return (
    <div
      style={{
        width: 920,
        padding: "32px 36px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 22 }}>
        <span style={{ fontSize: 28, fontWeight: 900, color: fg }}>{scene.statBadge || `${highlight} / ${total} OVERS`}</span>
        <span style={{ fontSize: 20, fontWeight: 800, color: sub }}>{scene.thresholdLabel || "OVER-BY-OVER PHASE MAP"}</span>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 12 }}>
        {Array.from({ length: total }).map((_, idx) => {
          const isActive = idx < highlight;
          const pop = spring({ frame: Math.max(0, frame - idx * 0.55), fps, config: { damping: 14, stiffness: 180 } });
          return (
            <div
              key={idx}
              style={{
                height: 62,
                borderRadius: 12,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 20,
                fontWeight: 900,
                background: isActive ? accent : isLight ? "rgba(15,23,42,0.08)" : "rgba(255,255,255,0.08)",
                color: isActive ? "#0B0D12" : sub,
                transform: `scale(${pop})`,
              }}
            >
              {idx + 1}
            </div>
          );
        })}
      </div>
      {scene.visualItems && scene.visualItems.length > 0 ? (
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginTop: 22 }}>
          {scene.visualItems.slice(0, 4).map((it, i) => (
            <span
              key={i}
              style={{
                padding: "8px 16px",
                borderRadius: 999,
                fontSize: 18,
                fontWeight: 800,
                background: isLight ? "rgba(15,23,42,0.08)" : "rgba(255,255,255,0.10)",
                color: fg,
              }}
            >
              {it}
            </span>
          ))}
        </div>
      ) : null}
    </div>
  );
};

const DonutShareRingCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 110 } });
  const rawPct = parseNumeric(scene.compareLeftVal || scene.statBadge) || 68;
  const pct = Math.max(5, Math.min(98, rawPct > 100 ? 68 : rawPct));
  const r = 155;
  const circ = 2 * Math.PI * r;
  const dash = circ * (pct / 100) * enter;
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";
  const sub = isLight ? "#475569" : "#94A3B8";

  return (
    <div
      style={{
        width: 880,
        padding: "36px 40px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 36,
      }}
    >
      <svg width={380} height={380} viewBox="0 0 380 380">
        <circle
          cx="190"
          cy="190"
          r={r}
          fill="none"
          stroke={isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.12)"}
          strokeWidth={36}
        />
        <circle
          cx="190"
          cy="190"
          r={r}
          fill="none"
          stroke={accent}
          strokeWidth={36}
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circ}`}
          transform="rotate(-90 190 190)"
        />
        <text x="190" y="182" textAnchor="middle" fill={fg} fontSize="64" fontWeight="900">
          {Math.round(pct * enter)}%
        </text>
        <text x="190" y="224" textAnchor="middle" fill={sub} fontSize="22" fontWeight="800">
          {scene.compareLeft || "SHARE"}
        </text>
      </svg>

      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 18 }}>
        <div style={{ fontSize: 34, fontWeight: 900, color: fg }}>{scene.statBadge || `${pct}% DOMINANCE`}</div>
        {(scene.visualItems && scene.visualItems.length > 0
          ? scene.visualItems.slice(0, 4)
          : [`${scene.compareLeft || "Primary"}: ${pct}%`, `${scene.compareRight || "Rest"}: ${100 - pct}%`]
        ).map((row, idx) => (
          <div
            key={idx}
            style={{
              padding: "14px 20px",
              borderRadius: 16,
              background: isLight ? "rgba(15,23,42,0.06)" : "rgba(255,255,255,0.08)",
              borderLeft: `6px solid ${idx === 0 ? accent : "#38BDF8"}`,
              fontSize: 24,
              fontWeight: 800,
              color: fg,
            }}
          >
            {row}
          </div>
        ))}
      </div>
    </div>
  );
};

const RedditHookCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const enter = spring({ frame, fps, config: { damping: 13, stiffness: 160 } });
  const upvotes = Math.round(interpolate(enter, [0, 1], [120, 4800]));
  const body = (scene.visualItems && scene.visualItems[0]) || scene.statBadge || scene.narration.slice(0, 120);

  return (
    <div
      style={{
        width: 900,
        padding: "36px 40px",
        borderRadius: 28,
        background: "#1A1A1B",
        border: "2px solid #343536",
        boxShadow: "0 24px 64px rgba(0,0,0,0.65)",
        color: "#D7DADC",
        transform: `scale(${interpolate(enter, [0, 1], [0.92, 1])})`,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div
            style={{
              width: 48,
              height: 48,
              borderRadius: 999,
              background: "#FF4500",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 26,
              fontWeight: 900,
              color: "#FFFFFF",
            }}
          >
            r/
          </div>
          <div>
            <div style={{ fontSize: 24, fontWeight: 900, color: "#FFFFFF" }}>r/Cricket • Viral Thread</div>
            <div style={{ fontSize: 18, color: "#818384", fontWeight: 700 }}>Posted by Cricket Fan • Trending</div>
          </div>
        </div>
        <div
          style={{
            padding: "8px 18px",
            borderRadius: 999,
            background: "rgba(255,69,0,0.18)",
            border: "1.5px solid #FF4500",
            color: "#FF6A33",
            fontSize: 22,
            fontWeight: 900,
          }}
        >
          ▲ {(upvotes / 1000).toFixed(1)}k
        </div>
      </div>

      <div style={{ fontSize: 40, fontWeight: 900, lineHeight: 1.18, color: "#FFFFFF", marginBottom: 20 }}>
        {scene.onScreenText}
      </div>

      <div
        style={{
          padding: "20px 24px",
          borderRadius: 18,
          background: "#272729",
          borderLeft: `6px solid ${accent}`,
          fontSize: 26,
          lineHeight: 1.35,
          fontWeight: 700,
          color: "#E2E8F0",
        }}
      >
        “{body}”
      </div>
    </div>
  );
};

const StackedTriptych3Panel: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const imgs = [
    scene.leftPhotoDataUri || scene.bgDataUri,
    scene.bgDataUri || scene.cutoutDataUri,
    scene.rightPhotoDataUri || scene.cutoutDataUri || scene.bgDataUri,
  ];
  const labels = scene.visualItems && scene.visualItems.length >= 3
    ? scene.visualItems.slice(0, 3)
    : ["BEAT 01", "BEAT 02", "BEAT 03"];

  return (
    <div style={{ width: 920, height: 700, display: "flex", flexDirection: "column", gap: 16 }}>
      {imgs.map((srcImg, idx) => {
        const enter = spring({ frame: Math.max(0, frame - idx * 5), fps, config: { damping: 14, stiffness: 150 } });
        const shift = interpolate(enter, [0, 1], [idx % 2 === 0 ? -90 : 90, 0]);
        return (
          <div
            key={idx}
            style={{
              flex: 1,
              borderRadius: 22,
              overflow: "hidden",
              position: "relative",
              background: "#111827",
              border: `2px solid ${idx === 1 ? accent : "rgba(255,255,255,0.18)"}`,
              transform: `translateX(${shift}px)`,
              opacity: enter,
            }}
          >
            {srcImg ? (
              <Img
                src={srcImg}
                style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 22%" }}
              />
            ) : null}
            <div
              style={{
                position: "absolute",
                inset: 0,
                background: "linear-gradient(90deg, rgba(7,11,20,0.82) 0%, rgba(7,11,20,0.12) 60%)",
                display: "flex",
                alignItems: "center",
                paddingLeft: 28,
              }}
            >
              <span
                style={{
                  padding: "8px 20px",
                  borderRadius: 12,
                  background: idx === 1 ? accent : "rgba(15,23,42,0.85)",
                  color: idx === 1 ? "#0B0D12" : "#FFFFFF",
                  fontSize: 24,
                  fontWeight: 900,
                }}
              >
                {labels[idx]}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

const MilestoneLadderStripCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const rungs = (scene.visualItems && scene.visualItems.length >= 2
    ? scene.visualItems.slice(0, 5)
    : ["STEP 1 • DEBUT", "STEP 2 • BREAKOUT", "STEP 3 • PEAK", "STEP 4 • LEGEND"]);
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";

  return (
    <div
      style={{
        width: 900,
        padding: "32px 36px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
        display: "flex",
        flexDirection: "column",
        gap: 16,
      }}
    >
      {rungs.map((rung, idx) => {
        const isTop = idx === rungs.length - 1;
        const pop = spring({ frame: Math.max(0, frame - idx * 6), fps, config: { damping: 13, stiffness: 160 } });
        return (
          <div
            key={idx}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 20,
              padding: "18px 24px",
              borderRadius: 18,
              background: isTop
                ? `linear-gradient(90deg, ${accent}33, ${accent}11)`
                : isLight
                ? "rgba(15,23,42,0.06)"
                : "rgba(255,255,255,0.06)",
              border: `2px solid ${isTop ? accent : "transparent"}`,
              transform: `translateY(${interpolate(pop, [0, 1], [28, 0])}px)`,
              opacity: pop,
            }}
          >
            <div
              style={{
                width: 48,
                height: 48,
                borderRadius: 999,
                background: isTop ? accent : isLight ? "#1E293B" : "#334155",
                color: isTop ? "#0B0D12" : "#FFFFFF",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 22,
                fontWeight: 900,
                flexShrink: 0,
              }}
            >
              {idx + 1}
            </div>
            <div style={{ fontSize: 28, fontWeight: 900, color: fg }}>{rung}</div>
          </div>
        );
      })}
    </div>
  );
};

const StumpsBallShatterCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  isLight: boolean;
}> = ({ scene, accent, frame, fps, isLight }) => {
  const impactFrame = 18;
  const ballX = interpolate(frame, [0, impactFrame], [60, 440], { extrapolateRight: "clamp" });
  const hit = frame >= impactFrame;
  const shatter = hit ? spring({ frame: frame - impactFrame, fps, config: { damping: 10, stiffness: 150 } }) : 0;
  const cardBg = isLight ? "rgba(255,255,255,0.92)" : "rgba(11,15,25,0.92)";
  const fg = isLight ? "#111827" : "#FFFFFF";

  return (
    <div
      style={{
        width: 900,
        padding: "32px 36px",
        borderRadius: 28,
        background: cardBg,
        border: `2px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)"}`,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <svg width={760} height={360} viewBox="0 0 760 360">
        {/* Pitch Line */}
        <line x1="40" y1="310" x2="720" y2="310" stroke={isLight ? "#94A3B8" : "#334155"} strokeWidth={6} />
        {/* 3 Stumps */}
        <rect x="450" y="120" width="18" height="190" rx="6" fill="#F59E0B" transform={`rotate(${-shatter * 14} 459 310)`} />
        <rect x="488" y="120" width="18" height="190" rx="6" fill="#FBBF24" transform={`translate(${shatter * 38}, ${-shatter * 16}) rotate(${shatter * 32} 497 220)`} />
        <rect x="526" y="120" width="18" height="190" rx="6" fill="#F59E0B" transform={`rotate(${shatter * 18} 535 310)`} />
        {/* Bails flying */}
        <rect x="454" y="106" width="42" height="11" rx="5" fill="#FDE047" transform={`translate(${shatter * 40}, ${-shatter * 65}) rotate(${-shatter * 45} 475 111)`} />
        <rect x="500" y="106" width="42" height="11" rx="5" fill="#FDE047" transform={`translate(${shatter * 85}, ${-shatter * 55}) rotate(${shatter * 60} 521 111)`} />
        {/* Incoming Leather Ball */}
        <circle cx={ballX} cy={225} r={22} fill="#DC2626" stroke="#FCA5A5" strokeWidth={4} />
        {hit ? (
          <circle cx={472} cy={220} r={24 + shatter * 52} fill="none" stroke={accent} strokeWidth={5} opacity={Math.max(0, 1 - shatter)} />
        ) : null}
      </svg>
      <div style={{ fontSize: 38, fontWeight: 900, color: fg, marginTop: 10 }}>
        {scene.statBadge || "TIMBER!"}
      </div>
    </div>
  );
};


/** v2.0 Viral Helper: Picks active decoupled visual sub-cut for rapid 1.5-2.5s visual cuts under smooth VO */
const pickActiveSubCut = (
  scene: SceneItem,
  frame: number,
  durationFrames: number
): {
  photoUri: string;
  caption: string;
  badge: string;
  cutIdx: number;
  localFrame: number;
  cutFrames: number;
  cutFlashOpacity: number;
} => {
  const cuts = (scene.visualSubCuts || []).filter((c) => c && c.photoDataUri);
  if (cuts.length < 2) {
    return {
      photoUri: scene.bgDataUri || "",
      caption: scene.playerNameTag || "",
      badge: scene.badgeTag || "",
      cutIdx: 0,
      localFrame: frame,
      cutFrames: Math.max(1, durationFrames),
      cutFlashOpacity: 0,
    };
  }
  // v2.0 Dopamine Pacing: on longer scenes (>= 4.0s), cycle sub-cuts every ~2.2s (66 frames) to avoid static holds
  const maxBeatFrames = 66;
  if (durationFrames >= 120 && durationFrames / cuts.length > maxBeatFrames) {
    const beatIdx = Math.floor(frame / maxBeatFrames);
    const i = beatIdx % cuts.length;
    const localFrame = frame - beatIdx * maxBeatFrames;
    const cutFlashOpacity =
      beatIdx > 0 && localFrame < 4
        ? interpolate(localFrame, [0, 3], [0.38, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
        : 0;
    return {
      photoUri: cuts[i].photoDataUri,
      caption: cuts[i].caption || scene.playerNameTag || "",
      badge: cuts[i].badge || scene.badgeTag || "",
      cutIdx: beatIdx,
      localFrame,
      cutFrames: maxBeatFrames,
      cutFlashOpacity,
    };
  }
  const totalW = cuts.reduce((acc, c) => acc + Math.max(0.35, Number(c.weight || 1)), 0);
  let accFrames = 0;
  for (let i = 0; i < cuts.length; i++) {
    const w = Math.max(0.35, Number(cuts[i].weight || 1));
    const sliceFrames =
      i === cuts.length - 1
        ? Math.max(1, durationFrames - accFrames)
        : Math.max(12, Math.round((w / totalW) * durationFrames));
    if (frame < accFrames + sliceFrames || i === cuts.length - 1) {
      const localFrame = Math.max(0, frame - accFrames);
      const cutFlashOpacity =
        i > 0 && localFrame < 4
          ? interpolate(localFrame, [0, 3], [0.42, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
          : 0;
      return {
        photoUri: cuts[i].photoDataUri,
        caption: cuts[i].caption || scene.playerNameTag || "",
        badge: cuts[i].badge || scene.badgeTag || "",
        cutIdx: i,
        localFrame,
        cutFrames: Math.max(1, sliceFrames),
        cutFlashOpacity,
      };
    }
    accFrames += sliceFrames;
  }
  return {
    photoUri: cuts[0].photoDataUri,
    caption: cuts[0].caption || scene.playerNameTag || "",
    badge: cuts[0].badge || scene.badgeTag || "",
    cutIdx: 0,
    localFrame: frame,
    cutFrames: Math.max(1, durationFrames),
    cutFlashOpacity: 0,
  };
};


/** v2.0 Viral Engagement Stage: Pop-Art Sunburst Cutout (@crictalk.viru style) */
const PopArtSunburstCutoutStage: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const sub = pickActiveSubCut(scene, frame, durationFrames);
  const activePhoto = scene.cutoutDataUri || sub.photoUri || scene.bgDataUri;
  const popScale = spring({ frame, fps, config: { damping: 11, stiffness: 190 } });
  const slowZoom = interpolate(sub.localFrame, [0, sub.cutFrames], [1.0, 1.09], { extrapolateRight: "clamp" });
  const spinDeg = interpolate(frame, [0, Math.max(30, durationFrames)], [0, 18]);
  const burstColor = accent && accent !== "#000000" ? accent : "#FACC15";

  return (
    <AbsoluteFill
      style={{
        overflow: "hidden",
        zIndex: 2,
        background: `radial-gradient(circle at 50% 54%, ${burstColor} 0%, #EA580C 48%, #0F172A 100%)`,
      }}
    >
      {/* Spinning Comic Sunburst Rays */}
      <div
        style={{
          position: "absolute",
          inset: -380,
          background: `repeating-conic-gradient(from ${spinDeg}deg, rgba(255,255,255,0.22) 0deg 10deg, rgba(0,0,0,0.0) 10deg 22deg)`,
          opacity: 0.78,
        }}
      />
      {/* Subtle Halftone Dot Overlay */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          backgroundImage: "radial-gradient(rgba(15,23,42,0.24) 2px, transparent 2px)",
          backgroundSize: "18px 18px",
          opacity: 0.55,
        }}
      />
      {/* Full-Height Player Portrait / Cutout */}
      {activePhoto ? (
        <div
          style={{
            position: "absolute",
            left: 36,
            right: 36,
            top: 310,
            bottom: 240,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${(0.92 + popScale * 0.08) * slowZoom})`,
          }}
        >
          <Img
            src={activePhoto}
            style={{
              width: "100%",
              height: "100%",
              objectFit: scene.cutoutDataUri ? "contain" : "cover",
              objectPosition: "center 18%",
              borderRadius: scene.cutoutDataUri ? 0 : 28,
              border: scene.cutoutDataUri ? "none" : "6px solid #FFFFFF",
              boxShadow: scene.cutoutDataUri
                ? "none"
                : "0 24px 54px rgba(0,0,0,0.65)",
              filter: scene.cutoutDataUri
                ? "drop-shadow(0 0 10px #FFFFFF) drop-shadow(0 18px 28px rgba(0,0,0,0.75))"
                : "contrast(1.08) saturate(1.12)",
            }}
          />
        </div>
      ) : null}
      {/* Crisp 3-Frame Cut Flash */}
      {sub.cutFlashOpacity > 0.01 ? (
        <AbsoluteFill style={{ background: "#FFFFFF", opacity: sub.cutFlashOpacity, zIndex: 5 }} />
      ) : null}
      {/* Bottom High-Impact Stat Stamp */}
      {scene.statBadge ? (
        <div
          style={{
            position: "absolute",
            left: 64,
            right: 64,
            bottom: 280,
            display: "flex",
            justifyContent: "center",
            zIndex: 6,
            transform: `scale(${0.86 + popScale * 0.14}) rotate(-2deg)`,
          }}
        >
          <div
            style={{
              background: "#FACC15",
              color: "#0F172A",
              border: "5px solid #0F172A",
              boxShadow: "0 10px 0 #0F172A",
              padding: "14px 34px",
              borderRadius: 16,
              fontSize: 44,
              fontWeight: 900,
              letterSpacing: 1.5,
              textTransform: "uppercase",
              textAlign: "center",
            }}
          >
            {scene.statBadge}
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

/** v2.0 Viral Engagement Card: Visual A / B / C Poll (TCB style) */
const AbcVisualPollCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
}> = ({ scene, accent, frame, fps }) => {
  const rawItems = (scene.visualItems && scene.visualItems.length >= 2
    ? scene.visualItems
    : [
        scene.compareLeft || "OPTION A",
        scene.compareRight || "OPTION B",
        scene.playerNameTag || "OPTION C",
      ]
  ).slice(0, 3);
  const letters = ["A", "B", "C"];
  const pillColor = accent && accent !== "#000000" ? accent : "#FACC15";

  return (
    <div
      style={{
        width: "100%",
        background: "linear-gradient(155deg, #0F172A 0%, #1E293B 100%)",
        borderRadius: 30,
        border: `4px solid ${pillColor}`,
        padding: "34px 30px",
        boxShadow: "0 26px 60px rgba(0,0,0,0.62)",
        display: "flex",
        flexDirection: "column",
        gap: 22,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 14 }}>
        <div
          style={{
            background: pillColor,
            color: "#0F172A",
            padding: "8px 20px",
            borderRadius: 999,
            fontSize: 22,
            fontWeight: 900,
            letterSpacing: 1.6,
          }}
        >
          AB BATAO • VOTE NOW
        </div>
        {scene.statBadge ? (
          <div
            style={{
              color: "#E2E8F0",
              fontSize: 21,
              fontWeight: 800,
              letterSpacing: 1.0,
              textTransform: "uppercase",
            }}
          >
            {scene.statBadge}
          </div>
        ) : null}
      </div>

      {rawItems.map((item, idx) => {
        const slideIn = spring({
          frame: Math.max(0, frame - idx * 7),
          fps,
          config: { damping: 12, stiffness: 165 },
        });
        const cleanLabel = String(item || "")
          .replace(/^[A-C]\s*[:.)-]\s*/i, "")
          .trim()
          .toUpperCase();
        return (
          <div
            key={idx}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 20,
              background: "rgba(255,255,255,0.08)",
              border: "2px solid rgba(255,255,255,0.22)",
              borderRadius: 20,
              padding: "18px 22px",
              transform: `translateX(${interpolate(slideIn, [0, 1], [-80, 0])}px)`,
              opacity: interpolate(slideIn, [0, 1], [0, 1]),
            }}
          >
            <div
              style={{
                width: 62,
                height: 62,
                borderRadius: 16,
                background: pillColor,
                color: "#0F172A",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 34,
                fontWeight: 900,
                flexShrink: 0,
                boxShadow: "0 6px 14px rgba(0,0,0,0.35)",
              }}
            >
              {letters[idx]}
            </div>
            <div
              style={{
                color: "#FFFFFF",
                fontSize: 34,
                fontWeight: 900,
                letterSpacing: 0.6,
                lineHeight: 1.15,
              }}
            >
              {cleanLabel}
            </div>
          </div>
        );
      })}

      <div
        style={{
          marginTop: 6,
          textAlign: "center",
          color: pillColor,
          fontSize: 25,
          fontWeight: 900,
          letterSpacing: 1.8,
        }}
      >
        COMMENT A, B YA C • FOLLOW @ZERONOISECRICKET
      </div>
    </div>
  );
};

/** v2.0 Upgrade #1A: Edge-to-Edge Full-Bleed Cinematic Stage (zero cramped frame box!) */
const FullBleedCinematicStage: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const sub = pickActiveSubCut(scene, frame, durationFrames);
  const activePhoto = sub.photoUri || scene.bgDataUri;
  const subZoom = interpolate(sub.localFrame, [0, sub.cutFrames], [1.04, 1.16], { extrapolateRight: "clamp" });
  const subPan = interpolate(
    sub.localFrame,
    [0, sub.cutFrames],
    [sub.cutIdx % 2 === 0 ? -16 : 16, sub.cutIdx % 2 === 0 ? 16 : -16],
    { extrapolateRight: "clamp" }
  );
  const statPop = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 10, stiffness: 170 } });

  return (
    <AbsoluteFill style={{ overflow: "hidden", zIndex: 2 }}>
      {activePhoto ? (
        <Img
          src={activePhoto}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition: "center 20%",
            transform: `scale(${subZoom}) translateX(${subPan}px)`,
            filter: scene.bwSetback ? "grayscale(100%) contrast(1.22) brightness(0.84)" : "contrast(1.08) saturate(1.12)",
          }}
        />
      ) : (
        <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 35%, #1E293B 0%, #050811 100%)" }} />
      )}
      {/* Deep top & bottom cinema vignettes for crisp headline + caption legibility */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(4,7,14,0.86) 0%, rgba(4,7,14,0.22) 26%, rgba(4,7,14,0.12) 55%, rgba(4,7,14,0.88) 84%, rgba(4,7,14,0.96) 100%)",
        }}
      />
      {sub.cutFlashOpacity > 0.01 ? (
        <AbsoluteFill style={{ backgroundColor: "#FFFFFF", opacity: sub.cutFlashOpacity, pointerEvents: "none" }} />
      ) : null}
      {/* Giant Kinetic Stat Slam & Sub-Cut Label directly over full-bleed action */}
      <div
        style={{
          position: "absolute",
          left: 56,
          right: 56,
          bottom: 430,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 14,
          zIndex: 6,
        }}
      >
        {sub.caption ? (
          <div
            style={{
              background: "rgba(10,15,28,0.82)",
              border: `2px solid ${accent}`,
              color: "#FFFFFF",
              fontSize: 28,
              fontWeight: 900,
              letterSpacing: 2.5,
              padding: "8px 26px",
              borderRadius: 999,
              textTransform: "uppercase",
              boxShadow: "0 10px 28px rgba(0,0,0,0.6)",
            }}
          >
            {sub.caption}
          </div>
        ) : null}
        {scene.statBadge && scene.statBadge.trim().toUpperCase() !== (scene.onScreenText || "").trim().toUpperCase() ? (
          <div
            style={{
              fontSize: scene.statBadge.length > 14 ? 64 : 88,
              fontWeight: 900,
              color: accent,
              letterSpacing: 2,
              textTransform: "uppercase",
              textAlign: "center",
              lineHeight: 1.0,
              transform: `scale(${statPop})`,
              textShadow: "0 10px 34px rgba(0,0,0,0.95), 0 0 28px rgba(245,184,0,0.35)",
            }}
          >
            {scene.statBadge}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

/** v2.0 Upgrade #1B: Full-Bleed Dual Stacked Top/Bottom Split Comparison */
const SplitTopBottomStage: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const topPhoto = scene.leftPhotoDataUri || scene.bgDataUri;
  const cuts = (scene.visualSubCuts || []).filter((c) => c && c.photoDataUri);
  const bottomPhoto = scene.rightPhotoDataUri || (cuts.length >= 2 ? cuts[1].photoDataUri : scene.bgDataUri);
  const topZoom = interpolate(frame, [0, durationFrames], [1.03, 1.12], { extrapolateRight: "clamp" });
  const botZoom = interpolate(frame, [0, durationFrames], [1.12, 1.03], { extrapolateRight: "clamp" });
  const vsPop = spring({ frame: Math.max(0, frame - 5), fps, config: { damping: 9, stiffness: 190 } });

  return (
    <AbsoluteFill style={{ overflow: "hidden", zIndex: 2 }}>
      {/* Top 50% */}
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: "50%", overflow: "hidden" }}>
        {topPhoto ? (
          <Img
            src={topPhoto}
            style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 22%", transform: `scale(${topZoom})` }}
          />
        ) : (
          <AbsoluteFill style={{ background: "#0F172A" }} />
        )}
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,8,16,0.82) 0%, rgba(5,8,16,0.18) 45%, rgba(5,8,16,0.65) 100%)" }} />
        {(scene.compareLeft || scene.compareLeftVal) ? (
          <div
            style={{
              position: "absolute",
              left: 44,
              bottom: 34,
              background: "rgba(10,15,28,0.88)",
              borderLeft: `6px solid ${accent}`,
              padding: "10px 24px",
              borderRadius: 12,
              display: "flex",
              alignItems: "center",
              gap: 16,
            }}
          >
            <span style={{ fontSize: 30, fontWeight: 900, color: "#FFFFFF" }}>{scene.compareLeft || "SIDE A"}</span>
            {scene.compareLeftVal ? <span style={{ fontSize: 34, fontWeight: 900, color: accent }}>{scene.compareLeftVal}</span> : null}
          </div>
        ) : null}
      </div>

      {/* Bottom 50% */}
      <div style={{ position: "absolute", top: "50%", left: 0, right: 0, height: "50%", overflow: "hidden" }}>
        {bottomPhoto ? (
          <Img
            src={bottomPhoto}
            style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 22%", transform: `scale(${botZoom})` }}
          />
        ) : (
          <AbsoluteFill style={{ background: "#1E1B4B" }} />
        )}
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,8,16,0.55) 0%, rgba(5,8,16,0.20) 35%, rgba(5,8,16,0.92) 100%)" }} />
        {(scene.compareRight || scene.compareRightVal) ? (
          <div
            style={{
              position: "absolute",
              right: 44,
              top: 34,
              background: "rgba(10,15,28,0.88)",
              borderRight: `6px solid #EF4444`,
              padding: "10px 24px",
              borderRadius: 12,
              display: "flex",
              alignItems: "center",
              gap: 16,
            }}
          >
            {scene.compareRightVal ? <span style={{ fontSize: 34, fontWeight: 900, color: "#F87171" }}>{scene.compareRightVal}</span> : null}
            <span style={{ fontSize: 30, fontWeight: 900, color: "#FFFFFF" }}>{scene.compareRight || "SIDE B"}</span>
          </div>
        ) : null}
      </div>

      {/* Glowing Center Divider + VS Pill */}
      <div
        style={{
          position: "absolute",
          top: "50%",
          left: 0,
          right: 0,
          height: 8,
          marginTop: -4,
          background: accent,
          boxShadow: `0 0 26px ${accent}`,
          zIndex: 5,
        }}
      />
      <div
        style={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: `translate(-50%, -50%) scale(${vsPop})`,
          background: "#DC2626",
          color: "#FFFFFF",
          border: "4px solid #FFFFFF",
          borderRadius: 999,
          padding: "10px 28px",
          fontSize: 34,
          fontWeight: 900,
          letterSpacing: 3,
          boxShadow: "0 12px 30px rgba(0,0,0,0.75)",
          zIndex: 6,
        }}
      >
        {scene.badgeTag || "VS"}
      </div>
    </AbsoluteFill>
  );
};

/** v2.0 Upgrade #1C: 3-Row Full-Bleed Horizontal Proof Stack Collage */
const ThreeStackCollageStage: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const cuts = (scene.visualSubCuts || []).filter((c) => c && c.photoDataUri);
  const photos = [
    cuts[0]?.photoDataUri || scene.bgDataUri || "",
    cuts[1]?.photoDataUri || scene.leftPhotoDataUri || scene.bgDataUri || "",
    cuts[2]?.photoDataUri || scene.rightPhotoDataUri || scene.bgDataUri || "",
  ];
  const labels = [
    cuts[0]?.caption || scene.visualItems?.[0] || scene.playerNameTag || "",
    cuts[1]?.caption || scene.visualItems?.[1] || "",
    cuts[2]?.caption || scene.visualItems?.[2] || scene.statBadge || "",
  ];

  return (
    <AbsoluteFill style={{ overflow: "hidden", zIndex: 2, background: "#050811" }}>
      {[0, 1, 2].map((rowIdx) => {
        const delay = rowIdx * 6;
        const slide = spring({ frame: Math.max(0, frame - delay), fps, config: { damping: 14, stiffness: 150 } });
        const shiftX = interpolate(slide, [0, 1], [rowIdx % 2 === 0 ? -120 : 120, 0]);
        const rowZoom = interpolate(frame, [0, durationFrames], [1.02, 1.11], { extrapolateRight: "clamp" });
        return (
          <div
            key={rowIdx}
            style={{
              position: "absolute",
              top: `${rowIdx * 33.333}%`,
              left: 0,
              right: 0,
              height: "33.333%",
              overflow: "hidden",
              borderBottom: rowIdx < 2 ? "6px solid #FFFFFF" : "none",
              transform: `translateX(${shiftX}px)`,
            }}
          >
            {photos[rowIdx] ? (
              <Img
                src={photos[rowIdx]}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                  objectPosition: "center 20%",
                  transform: `scale(${rowZoom})`,
                }}
              />
            ) : (
              <AbsoluteFill style={{ background: rowIdx % 2 === 0 ? "#0F172A" : "#1E293B" }} />
            )}
            <AbsoluteFill
              style={{
                background:
                  rowIdx === 0
                    ? "linear-gradient(180deg, rgba(4,7,14,0.82) 0%, rgba(4,7,14,0.18) 100%)"
                    : rowIdx === 2
                    ? "linear-gradient(180deg, rgba(4,7,14,0.18) 0%, rgba(4,7,14,0.90) 100%)"
                    : "rgba(4,7,14,0.18)",
              }}
            />
            {labels[rowIdx] ? (
              <div
                style={{
                  position: "absolute",
                  left: 36,
                  bottom: rowIdx === 2 ? 320 : 22,
                  background: "rgba(10,15,28,0.88)",
                  borderLeft: `6px solid ${accent}`,
                  color: "#FFFFFF",
                  fontSize: 26,
                  fontWeight: 900,
                  letterSpacing: 1.5,
                  padding: "8px 20px",
                  borderRadius: 10,
                  textTransform: "uppercase",
                }}
              >
                {labels[rowIdx]}
              </div>
            ) : null}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/** v2.0 Upgrade #3A: 8-Legend Red-X Elimination Grid (@cricmystery_by_amit viral format) */
const LegendEliminationGridCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const rawNames = (scene.visualItems && scene.visualItems.length >= 4
    ? scene.visualItems
    : ["SACHIN", "KOHLI", "PONTING", "DHONI", "GAYLE", "DE VILLIERS", "ROHIT", "LARA"]
  ).slice(0, 8);
  const survivorName = (scene.playerNameTag || "").trim().toUpperCase();
  const isRevealed = !scene.revealLocked && Boolean(survivorName) && !/MYSTERY|UNKNOWN/.test(survivorName);

  // Determine how many non-survivor cards have been Red-X eliminated by current frame
  const totalCards = rawNames.length;
  const elimProgress = interpolate(frame, [6, Math.max(18, durationFrames - 12)], [0, totalCards], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: 960,
        padding: "26px 28px",
        borderRadius: 28,
        background: "rgba(8, 12, 24, 0.94)",
        border: `3px solid ${accent}66`,
        boxShadow: "0 26px 60px rgba(0,0,0,0.75)",
        display: "flex",
        flexDirection: "column",
        gap: 18,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span style={{ fontSize: 24, fontWeight: 900, color: accent, letterSpacing: 2 }}>
          {scene.badgeTag || "ELIMINATION ROUND"}
        </span>
        <span style={{ fontSize: 22, fontWeight: 800, color: "#94A3B8" }}>
          {scene.statBadge || `${totalCards} LEGENDS`}
        </span>
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 16,
        }}
      >
        {rawNames.map((name, idx) => {
          const clean = String(name || "").toUpperCase();
          const isWinner = isRevealed && (clean.includes(survivorName) || survivorName.includes(clean));
          const isEliminated = !isWinner && idx < Math.floor(elimProgress);
          const xPop = spring({
            frame: Math.max(0, frame - (6 + idx * Math.max(4, Math.floor((durationFrames - 18) / Math.max(1, totalCards))))),
            fps,
            config: { damping: 9, stiffness: 220 },
          });
          return (
            <div
              key={idx}
              style={{
                position: "relative",
                height: 126,
                borderRadius: 18,
                background: isWinner
                  ? `linear-gradient(135deg, ${accent}33, rgba(250,204,21,0.16))`
                  : isEliminated
                  ? "rgba(30,41,59,0.55)"
                  : "rgba(15,23,42,0.92)",
                border: isWinner
                  ? `4px solid ${accent}`
                  : isEliminated
                  ? "2px solid rgba(239,68,68,0.55)"
                  : "2px solid rgba(148,163,184,0.35)",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "0 22px",
                overflow: "hidden",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                <div
                  style={{
                    width: 44,
                    height: 44,
                    borderRadius: 999,
                    background: isWinner ? accent : "rgba(255,255,255,0.1)",
                    color: isWinner ? "#111111" : "#FFFFFF",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: 22,
                    fontWeight: 900,
                  }}
                >
                  {idx + 1}
                </div>
                <span
                  style={{
                    fontSize: clean.length > 14 ? 24 : 28,
                    fontWeight: 900,
                    color: isEliminated ? "#64748B" : isWinner ? accent : "#FFFFFF",
                    textDecoration: isEliminated ? "line-through" : "none",
                  }}
                >
                  {clean}
                </span>
              </div>
              {isEliminated ? (
                <div
                  style={{
                    fontSize: 54,
                    fontWeight: 900,
                    color: "#EF4444",
                    transform: `scale(${xPop}) rotate(-8deg)`,
                    textShadow: "0 4px 16px rgba(239,68,68,0.7)",
                  }}
                >
                  ✕
                </div>
              ) : isWinner ? (
                <div
                  style={{
                    background: accent,
                    color: "#111111",
                    fontSize: 20,
                    fontWeight: 900,
                    padding: "6px 14px",
                    borderRadius: 999,
                  }}
                >
                  ★ WINNER
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** v2.0 Upgrade #5A: Editorial News / Interview Quote Highlight Card */
const NewsQuoteHighlightCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const speaker = (scene.quoteSpeaker || scene.playerNameTag || "CRICKET VOICE").toUpperCase();
  const source = (scene.quoteSource || scene.badgeTag || "VERIFIED INTERVIEW").toUpperCase();
  const quoteText = scene.quoteHighlight || scene.narration || scene.onScreenText;
  const sweepPct = interpolate(frame, [6, Math.min(34, Math.max(16, durationFrames - 8))], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const cardPop = spring({ frame, fps, config: { damping: 14, stiffness: 140 } });

  return (
    <div
      style={{
        width: 920,
        borderRadius: 28,
        background: "#FAF8F3",
        color: "#0F172A",
        padding: "42px 46px",
        boxShadow: "0 28px 64px rgba(0,0,0,0.65)",
        borderTop: `10px solid ${accent}`,
        transform: `scale(${interpolate(cardPop, [0, 1], [0.92, 1])})`,
        display: "flex",
        flexDirection: "column",
        gap: 26,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          {scene.bgDataUri ? (
            <Img
              src={scene.bgDataUri}
              style={{
                width: 86,
                height: 86,
                borderRadius: 999,
                objectFit: "cover",
                objectPosition: "top center",
                border: `4px solid ${accent}`,
              }}
            />
          ) : null}
          <div style={{ display: "flex", flexDirection: "column" }}>
            <span style={{ fontSize: 32, fontWeight: 900, color: "#0F172A" }}>{speaker}</span>
            <span style={{ fontSize: 20, fontWeight: 800, color: "#64748B", letterSpacing: 1.5 }}>{source}</span>
          </div>
        </div>
        <div style={{ fontSize: 78, fontWeight: 900, color: accent, lineHeight: 0.8 }}>“</div>
      </div>

      <div
        style={{
          fontSize: quoteText.length > 90 ? 34 : 42,
          fontWeight: 900,
          lineHeight: 1.28,
          color: "#111827",
          position: "relative",
        }}
      >
        <span
          style={{
            backgroundImage: `linear-gradient(90deg, ${accent}CC ${sweepPct}%, transparent ${sweepPct}%)`,
            padding: "4px 10px",
            borderRadius: 8,
            boxDecorationBreak: "clone",
          }}
        >
          “{quoteText}”
        </span>
      </div>

      {scene.statBadge ? (
        <div
          style={{
            alignSelf: "flex-start",
            background: "#0F172A",
            color: accent,
            fontSize: 24,
            fontWeight: 900,
            padding: "10px 22px",
            borderRadius: 12,
            letterSpacing: 1.5,
          }}
        >
          {scene.statBadge}
        </div>
      ) : null}
    </div>
  );
};

/** v2.0 Upgrade #5B: Live Ticking Maiden / Dot-Ball Counter & Over Progress Bar */
const MaidenOverCounterCard: React.FC<{
  scene: SceneItem;
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
}> = ({ scene, accent, frame, fps, durationFrames }) => {
  const parsedCount = parseNumeric(scene.statBadge) || scene.gridCount || 21;
  const targetCount = Math.max(6, Math.min(30, Math.round(parsedCount)));
  const activeCount = Math.round(
    interpolate(frame, [4, Math.max(16, durationFrames - 10)], [0, targetCount], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );
  const ovPct = interpolate(frame, [4, Math.max(16, durationFrames - 8)], [2, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const tilesCount = Math.min(24, targetCount);

  return (
    <div
      style={{
        width: 940,
        borderRadius: 28,
        background: "rgba(9, 14, 26, 0.95)",
        border: `3px solid ${accent}`,
        padding: "34px 36px",
        boxShadow: `0 24px 60px rgba(0,0,0,0.75), 0 0 40px ${accent}28`,
        display: "flex",
        flexDirection: "column",
        gap: 24,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
        <span style={{ fontSize: 26, fontWeight: 900, color: "#94A3B8", letterSpacing: 2 }}>
          {scene.thresholdLabel || "CONSECUTIVE MAIDENS"}
        </span>
        <span style={{ fontSize: 74, fontWeight: 900, color: accent, lineHeight: 1 }}>
          {activeCount}
        </span>
      </div>

      {/* Ticking 0 0 0 0 0 0 Maiden Ball / Over Tiles */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 14 }}>
        {Array.from({ length: tilesCount }).map((_, i) => {
          const lit = i < activeCount;
          const pop = lit ? spring({ frame: Math.max(0, frame - i * 2), fps, config: { damping: 10, stiffness: 200 } }) : 1;
          return (
            <div
              key={i}
              style={{
                height: 76,
                borderRadius: 14,
                background: lit ? accent : "rgba(30,41,59,0.75)",
                color: lit ? "#0F172A" : "#475569",
                border: lit ? "3px solid #FFFFFF" : "2px solid rgba(148,163,184,0.22)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 38,
                fontWeight: 900,
                transform: `scale(${lit ? interpolate(pop, [0, 1], [0.7, 1]) : 1})`,
              }}
            >
              0
            </div>
          );
        })}
      </div>

      {/* Animated Over Progression Bar */}
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 22, fontWeight: 800, color: "#CBD5E1" }}>
          <span>{scene.compareLeftVal || "0.1 OV"}</span>
          <span style={{ color: accent }}>{scene.statBadge || `${targetCount} MAIDENS`}</span>
          <span>{scene.compareRightVal || "50.0 OV"}</span>
        </div>
        <div style={{ width: "100%", height: 18, borderRadius: 999, background: "rgba(30,41,59,0.9)", overflow: "hidden" }}>
          <div style={{ width: `${ovPct}%`, height: "100%", background: `linear-gradient(90deg, ${accent}, #22C55E)` }} />
        </div>
      </div>
    </div>
  );
};

const AnimatedScene: React.FC<{
  scene: SceneItem;
  accent: string;
  eyebrow: string;
  visualTemplate: "scrapbook_board" | "broadcast_dataviz" | "cinematic_doc" | "stadium_cutout_2d" | "obsidian_breakdown" | "notebook_paper" | "maroon_stripe";
  seriesBadge?: string;
  captionStyle: "pill_red" | "bold_yellow";
  chapterTabs: string[];
  motionSeed: number;
  seoKeywords: string[];
  pollCta: string;
  endingStyle?: string;
  isFirstScene: boolean;
  isLastScene: boolean;
  durationFrames: number;
  reelMode?: string;
  scriptArchetype?: string;
  templateBlueprint?: ZeroNoiseReelProps["templateBlueprint"];
}> = ({
  scene,
  accent,
  eyebrow,
  visualTemplate,
  seriesBadge,
  captionStyle,
  chapterTabs,
  motionSeed,
  seoKeywords,
  pollCta,
  endingStyle = "",
  isFirstScene,
  isLastScene,
  durationFrames,
  reelMode,
  scriptArchetype,
  templateBlueprint,
}) => {
  const isLiveNews = (reelMode || "live_explainer") === "live_explainer";
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Instant Frame-0 Hook on Scene 1 + Procedural Entrance Physics on Scenes 2+
  const rawEnter = spring({ frame, fps, config: { damping: 13, stiffness: 140 } });
  const enter = isFirstScene ? 1 : rawEnter;
  const isNotebook = visualTemplate === "notebook_paper";
  const isObsidian = visualTemplate === "obsidian_breakdown";
  const isMaroon = visualTemplate === "maroon_stripe";
  const isScrapbook = visualTemplate === "scrapbook_board" || isNotebook || (Boolean(templateBlueprint?.light_beats) && scene.sceneNumber % 2 === 1);
  const isDoc = visualTemplate === "cinematic_doc";
  const _activeBgHex = templateBlueprint?.pattern
    ? ((Boolean(templateBlueprint?.light_beats) && scene.sceneNumber % 2 === 1)
        ? (templateBlueprint.bg_primary || "#F8FAFC")
        : (templateBlueprint.bg_alt || templateBlueprint.bg_primary || "#070B14"))
    : (isNotebook ? "#FAF6EE" : isScrapbook ? "#EFE8DC" : "#070B14");
  const isLightBg = (() => {
    const h = String(_activeBgHex || "").replace("#", "");
    if (h.length !== 6) return isScrapbook;
    const r = parseInt(h.slice(0, 2), 16);
    const g = parseInt(h.slice(2, 4), 16);
    const b = parseInt(h.slice(4, 6), 16);
    return (0.299 * r + 0.587 * g + 0.114 * b) > 155;
  })();

  const entranceMode = Math.abs(motionSeed + scene.sceneNumber * 7) % 3;
  const transitionKind = Math.abs(motionSeed + scene.sceneNumber * 5) % 5; // 0: whip_slide, 1: zoom_flash, 2: cross_wipe, 3: iris_pop, 4: film_burn
  const filmBurnOpacity = !isFirstScene && transitionKind === 4 ? interpolate(frame, [0, 3, 9], [0.72, 0.45, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const transProg = isFirstScene ? 1 : interpolate(frame, [0, 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const exitFade = isLastScene ? 1 : interpolate(frame, [Math.max(0, durationFrames - 6), durationFrames], [1, 0.82], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const sceneShiftX = !isFirstScene && transitionKind === 0 ? interpolate(transProg, [0, 1], [scene.sceneNumber % 2 === 0 ? 140 : -140, 0]) : 0;
  const sceneScaleTrans = !isFirstScene && (transitionKind === 1 || transitionKind === 3) ? interpolate(transProg, [0, 1], [transitionKind === 1 ? 1.14 : 0.9, 1]) : 1;
  const flashOpacity = !isFirstScene && transitionKind === 1 ? interpolate(frame, [0, 2, 7], [0.55, 0.35, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const wipePct = !isFirstScene && transitionKind === 2 ? interpolate(transProg, [0, 1], [0, 100]) : 100;
  const enterTranslateY = isFirstScene ? 0 : entranceMode === 1 ? interpolate(rawEnter, [0, 1], [65, 0]) : 0;
  const enterRotate = isFirstScene ? 0 : entranceMode === 2 ? interpolate(rawEnter, [0, 1], [-4, 0]) : 0;
  const isQuizMode = scriptArchetype === "three_hint_quiz";
  const quizRevealFrame = Math.round(durationFrames * 0.26);

  const zoom = interpolate(frame, [0, durationFrames], [1.02, 1.14], { extrapolateRight: "clamp" });
  const panX = interpolate(frame, [0, durationFrames], [scene.sceneNumber % 2 === 0 ? -12 : 12, scene.sceneNumber % 2 === 0 ? 12 : -12], { extrapolateRight: "clamp" });
  const tilt = isScrapbook ? (scene.sceneNumber % 2 === 0 ? 3.2 : -3.2) : 0;
  const cardScale = isFirstScene ? 1 : interpolate(rawEnter, [0, 1], [0.88, 1]);
  const stampPop = spring({ frame: Math.max(0, frame - 6), fps, config: { damping: 9, stiffness: 180 } });

  const vType = scene.visualType || "photo_polaroid";
  const showVs =
    (vType === "vs_split" || vType === "stat_bar") &&
    Boolean(scene.compareLeft || scene.compareRight);

  const isCustomWidget = [
    "scoreboard",
    "timeline",
    "trophy_grid",
    "locked_reveal_card",
    "round_battle_card",
    "dot_matrix_counter",
    "bidding_bar_break",
    "stamp_polaroid",
    "checklist_card",
    "leaderboard_circle",
    "balance_scale",
    "combined_grid_2x2",
    "pixel_mystery_reveal",
    "podium_cutout_bars",
    "comment_bubble_poll",
    "silhouette_clue_constellation",
    "playing_xi_grid",
    "odometer_stat_tiles",
    "dimming_icon_row",
    "editorial_letterbox",
    "procedural_motion_canvas",
    "audio_waveform_quote",
    "photo_filmstrip_collage",
    "pattern_interrupt_stop",
    "bw_color_flip",
    "redacted_proof_card",
    "obsidian_split_score",
    "cumulative_line_race",
    "dual_arc_speedometer",
    "dot_vs_dot_grid",
    "over_block_grid",
    "donut_share_ring",
    "reddit_hook_card",
    "stacked_triptych_3panel",
    "milestone_ladder_strip",
    "stumps_ball_shatter",
    "full_bleed_cinematic",
    "split_top_bottom",
    "three_stack_collage",
    "legend_elimination_grid",
    "news_quote_card",
    "maiden_over_counter",
    "pop_art_cutout",
    "abc_poll_card",
  ].includes(vType);
  const isFullBleedStage = vType === "full_bleed_cinematic" || vType === "split_top_bottom" || vType === "three_stack_collage" || vType === "pop_art_cutout";
  const activeSub = pickActiveSubCut(scene, frame, durationFrames);
  const activePhotoUri = activeSub.photoUri || scene.bgDataUri;

  const titleFontSize = scene.onScreenText.length > 28 ? 54 : scene.onScreenText.length > 18 ? 62 : 70;
  const kwLine = scene.revealLocked ? "" : seoKeywords.filter(Boolean).slice(0, 4).join("  •  ").toUpperCase();

  return (
    <AbsoluteFill
      style={{
        backgroundColor: isNotebook
          ? "#FAF6EE"
          : isScrapbook
          ? "#EFE8DC"
          : isMaroon
          ? "#2A0812"
          : isObsidian
          ? "#0B0D12"
          : isDoc
          ? "#050608"
          : "#070B14",
        backgroundImage: isNotebook
          ? "linear-gradient(to bottom, rgba(56,189,248,0.20) 2px, transparent 2px), linear-gradient(to right, transparent 108px, rgba(239,68,68,0.28) 108px, rgba(239,68,68,0.28) 111px, transparent 111px)"
          : isScrapbook
          ? "linear-gradient(to right, rgba(120,108,88,0.14) 2px, transparent 2px), linear-gradient(to bottom, rgba(120,108,88,0.14) 2px, transparent 2px)"
          : isMaroon
          ? "repeating-linear-gradient(135deg, rgba(255,255,255,0.04) 0px, rgba(255,255,255,0.04) 18px, transparent 18px, transparent 42px)"
          : isObsidian
          ? "linear-gradient(to right, rgba(148,163,184,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(148,163,184,0.06) 1px, transparent 1px)"
          : undefined,
        backgroundSize: isNotebook
          ? "100% 56px, 100% 100%"
          : isScrapbook
          ? "86px 86px"
          : isObsidian
          ? "72px 72px"
          : undefined,
        fontFamily: "Montserrat, Impact, Arial Black, sans-serif",
        color: isScrapbook ? "#111111" : "#FFFFFF",
        filter: scene.bwSetback ? "grayscale(100%) contrast(1.22) brightness(0.92)" : undefined,
        transform: `translateX(${sceneShiftX}px) scale(${sceneScaleTrans})`,
        opacity: exitFade,
        clipPath: wipePct < 99.5 ? `polygon(0 0, ${wipePct}% 0, ${Math.min(100, wipePct + 12)}% 100%, 0 100%)` : undefined,
      }}
    >
      {/* Scene Transition Flash / Warm Film-Burn Overlay */}
      {flashOpacity > 0.01 ? (
        <AbsoluteFill style={{ backgroundColor: "#FFFFFF", opacity: flashOpacity, zIndex: 25, pointerEvents: "none" }} />
      ) : null}
      {filmBurnOpacity > 0.01 ? (
        <AbsoluteFill
          style={{
            background: "radial-gradient(circle at 30% 45%, rgba(251,146,60,0.95) 0%, rgba(234,88,12,0.7) 45%, rgba(250,204,21,0.2) 85%)",
            opacity: filmBurnOpacity,
            zIndex: 25,
            pointerEvents: "none",
          }}
        />
      ) : null}

      {/* Background Layer (Blends Real Cricket Photos with Motion Graphics!) */}
      <DynamicTemplateBackdrop blueprint={templateBlueprint} sceneNumber={scene.sceneNumber} frame={frame} accent={accent} />
      {!isScrapbook ? <AmbientDustLayer frame={frame} seed={motionSeed + scene.sceneNumber} color={accent} /> : null}
      {!isScrapbook ? (
        scene.bgDataUri && !showVs && !isCustomWidget ? (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={scene.bgDataUri}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `scale(${zoom}) translateX(${sceneShiftX * 0.2}px)`,
                filter: isDoc
                  ? "grayscale(35%) brightness(0.38) contrast(1.15)"
                  : "blur(6px) brightness(0.38) saturate(1.18)",
              }}
            />
          </AbsoluteFill>
        ) : (
          <>
            <Stadium3DBackdrop
              accent={accent}
              frame={frame}
              durationFrames={durationFrames}
              sceneNumber={scene.sceneNumber}
              motionSeed={motionSeed}
            />
            {scene.bgDataUri && vType !== "silhouette_clue_constellation" && vType !== "pixel_mystery_reveal" ? (
              <AbsoluteFill style={{ overflow: "hidden", opacity: 0.25, zIndex: 1 }}>
                <Img
                  src={scene.bgDataUri}
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    objectPosition: "top center",
                    transform: `scale(${zoom})`,
                    filter: "blur(8px) brightness(0.45) contrast(1.10)",
                  }}
                />
              </AbsoluteFill>
            ) : null}
          </>
        )
      ) : null}

      {/* v2.0 Full-Bleed Cinematic / Split / 3-Stack Edge-to-Edge Stage */}
      {vType === "full_bleed_cinematic" ? (
        <FullBleedCinematicStage scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
      ) : vType === "split_top_bottom" ? (
        <SplitTopBottomStage scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
      ) : vType === "three_stack_collage" ? (
        <ThreeStackCollageStage scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
      ) : vType === "pop_art_cutout" ? (
        <PopArtSunburstCutoutStage scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
      ) : null}

      {/* Top Brand & Eyebrow Bar (v2.0 Single-Row No-Overlap + Auto-Contrast) */}
      <div
        style={{
          position: "absolute",
          top: 84,
          left: 52,
          right: 52,
          display: "flex",
          flexWrap: "nowrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 14,
          zIndex: 8,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            maxWidth: 580,
            overflow: "hidden",
            whiteSpace: "nowrap",
            background: isLiveNews ? "#DC2626" : "#0F172A",
            color: isLiveNews ? "#FFFFFF" : "#FACC15",
            border: isLiveNews ? "2px solid #FCA5A5" : "2px solid #FACC15",
            fontWeight: 900,
            fontSize: 22,
            letterSpacing: 1.8,
            padding: "9px 20px",
            borderRadius: 10,
          }}
        >
          <span>{isLiveNews ? "● LIVE" : "★ ARCHIVE"}</span>
          {eyebrow && !/archive|live/i.test(eyebrow) ? (
            <>
              <span style={{ opacity: 0.45 }}>|</span>
              <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>
                {eyebrow.slice(0, 22)}
              </span>
            </>
          ) : null}
        </div>
        <div
          style={{
            fontSize: 21,
            fontWeight: 900,
            whiteSpace: "nowrap",
            flexShrink: 0,
            color: isLightBg ? "#1E293B" : "#F1F5F9",
            textShadow: isLightBg ? "none" : "0 2px 10px rgba(0,0,0,0.65)",
            letterSpacing: 1.8,
          }}
        >
          @ZERONOISECRICKET
        </div>
      </div>

      {/* Top Punchy Headline */}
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
        {isFirstScene && kwLine && !isQuizMode && !isFullBleedStage ? (
          <div
            style={{
              display: "inline-block",
              marginBottom: 14,
              padding: "7px 20px",
              borderRadius: 999,
              background: isLightBg ? "rgba(17,17,17,0.08)" : "rgba(12,19,34,0.86)",
              border: `1.5px solid ${isLightBg ? "#111" : accent}`,
              fontSize: 19,
              fontWeight: 800,
              letterSpacing: 1.6,
              color: isLightBg ? "#111" : accent,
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
            background: isScrapbook && !isFullBleedStage ? "#FACC15" : "transparent",
            color: isScrapbook && !isFullBleedStage ? "#111111" : "#FFFFFF",
            padding: isScrapbook && !isFullBleedStage ? "10px 26px" : "0px",
            borderRadius: isScrapbook && !isFullBleedStage ? 14 : 0,
            textShadow: isScrapbook && !isFullBleedStage ? "none" : "0 8px 28px rgba(0,0,0,0.95)",
            maxWidth: "100%",
          }}
        >
          {isQuizMode && (vType === "pixel_mystery_reveal" || vType === "silhouette_clue_constellation") && frame < quizRevealFrame
            ? "WHO IS THIS STAR?"
            : scene.onScreenText}
        </div>
      </div>

      {/* Center Hero Visual Stage */}
      {!isFullBleedStage ? (
      <div
        style={{
          position: "absolute",
          top: 420,
          left: 0,
          right: 0,
          height: 830,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 6,
          transform: `translateY(${enterTranslateY + Math.sin(frame / 16) * 6}px) rotate(${enterRotate}deg) scale(${cardScale})`,
        }}
      >
        {vType === "legend_elimination_grid" ? (
          <LegendEliminationGridCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
        ) : vType === "news_quote_card" ? (
          <NewsQuoteHighlightCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
        ) : vType === "maiden_over_counter" ? (
          <MaidenOverCounterCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
        ) : vType === "abc_poll_card" ? (
          <AbcVisualPollCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "audio_waveform_quote" ? (
          <AudioWaveformQuoteCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "photo_filmstrip_collage" ? (
          <PhotoFilmstripCollageCard scene={scene} accent={accent} frame={frame} durationFrames={durationFrames} />
        ) : vType === "pattern_interrupt_stop" ? (
          <PatternInterruptStopCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "bw_color_flip" ? (
          <BwColorFlipCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} />
        ) : vType === "redacted_proof_card" ? (
          <RedactedProofCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "obsidian_split_score" ? (
          <ObsidianSplitScoreCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "motion_graphic_studio" ? (
          <MotionGraphicsStudioCard scene={scene} accent={templateBlueprint?.accent || accent} frame={frame} fps={fps} durationFrames={durationFrames} isLight={isScrapbook} />
        ) : vType === "cumulative_line_race" ? (
          <CumulativeLineRaceCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} isLight={isScrapbook} />
        ) : vType === "dual_arc_speedometer" ? (
          <DualArcSpeedometerCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "dot_vs_dot_grid" ? (
          <DotVsDotGridCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "over_block_grid" ? (
          <OverBlockGridCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "donut_share_ring" ? (
          <DonutShareRingCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "reddit_hook_card" ? (
          <RedditHookCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "stacked_triptych_3panel" ? (
          <StackedTriptych3Panel scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "milestone_ladder_strip" ? (
          <MilestoneLadderStripCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "stumps_ball_shatter" ? (
          <StumpsBallShatterCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "procedural_motion_canvas" ? (
          <ProceduralMotionCanvasCard scene={scene} accent={templateBlueprint?.accent || accent} frame={frame} fps={fps} durationFrames={durationFrames} motionSeed={motionSeed} isLight={isScrapbook} />
        ) : vType === "silhouette_clue_constellation" ? (
          <SilhouetteClueConstellationCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} motionSeed={motionSeed} />
        ) : vType === "playing_xi_grid" ? (
          <PlayingXiGridCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "odometer_stat_tiles" ? (
          <OdometerStatTilesCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "dimming_icon_row" ? (
          <DimmingIconRowCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "editorial_letterbox" ? (
          <EditorialLetterboxCard scene={scene} accent={accent} frame={frame} durationFrames={durationFrames} />
        ) : vType === "locked_reveal_card" ? (
          <LockedRevealCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} motionSeed={motionSeed} />
        ) : vType === "round_battle_card" ? (
          <RoundBattleCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "dot_matrix_counter" ? (
          <DotMatrixCounter scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "bidding_bar_break" ? (
          <BiddingBarBreak scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "stamp_polaroid" ? (
          <StampPolaroidCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "checklist_card" ? (
          <ChecklistCard scene={scene} accent={accent} frame={frame} fps={fps} />
        ) : vType === "leaderboard_circle" ? (
          <LeaderboardCircleCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "balance_scale" ? (
          <BalanceScaleCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "combined_grid_2x2" ? (
          <CombinedGrid2x2Card scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "pixel_mystery_reveal" ? (
          <PixelMysteryRevealCard scene={scene} accent={accent} frame={frame} fps={fps} durationFrames={durationFrames} motionSeed={motionSeed} />
        ) : vType === "podium_cutout_bars" ? (
          <PodiumCutoutBarsCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "comment_bubble_poll" ? (
          <CommentBubblePollCard scene={scene} accent={accent} frame={frame} fps={fps} pollCta={pollCta} />
        ) : vType === "scoreboard" ? (
          <ScoreboardCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "timeline" ? (
          <TimelineMilestoneCard scene={scene} accent={accent} frame={frame} fps={fps} isLight={isScrapbook} />
        ) : vType === "trophy_grid" ? (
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
              {activePhotoUri ? (
                <Img
                  src={activePhotoUri}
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
          /* Dramatic Cutout Hero with crisp white sticker border */
          <Img
            src={scene.cutoutDataUri}
            style={{
              maxHeight: 780,
              maxWidth: 880,
              objectFit: "contain",
              filter: "drop-shadow(5px 0 0 #FFFFFF) drop-shadow(-5px 0 0 #FFFFFF) drop-shadow(0 5px 0 #FFFFFF) drop-shadow(0 -5px 0 #FFFFFF) drop-shadow(0 24px 44px rgba(0,0,0,0.92))",
            }}
          />
        ) : activePhotoUri ? (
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
              src={activePhotoUri}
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

        {/* Crisp Stat Badge Pop below hero when present (skip on widgets that already render statBadge prominently) */}
        {scene.statBadge && !showVs && !isCustomWidget ? (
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
      ) : null}

      {/* Bottom Poll CTA (Last Scene) + Mid-Video Follow Bait + Active-Word Hinglish Captions */}
      <div
        style={{
          position: "absolute",
          left: 48,
          right: 48,
          bottom: 190,
          textAlign: "center",
          zIndex: 9,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 18,
        }}
      >
        {isLastScene && pollCta && vType !== "comment_bubble_poll" && endingStyle !== "mic_drop_callback" && endingStyle !== "music_swell_outro" && pollCta.toUpperCase() !== scene.onScreenText.toUpperCase() && (scene.narration.includes("?") || /batao|comment|kaun|kiska|vote/i.test(scene.narration)) ? (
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

        {!isLastScene && scene.midFollowCta ? (
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 12,
              padding: "10px 28px",
              borderRadius: 999,
              background: "rgba(15, 23, 42, 0.92)",
              border: `3px solid ${accent}`,
              color: accent,
              fontSize: 26,
              fontWeight: 900,
              letterSpacing: 1.8,
              boxShadow: "0 12px 28px rgba(0,0,0,0.55)",
              transform: `scale(${1 + Math.sin(frame / 6) * 0.03})`,
            }}
          >
            <span>🔔 {scene.midFollowCta}</span>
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

      {/* Bottom chapter bar removed for clean Reels safe zone */}
    </AbsoluteFill>
  );
};

export const ZeroNoiseReel: React.FC<ZeroNoiseReelProps> = ({
  eyebrow,
  themeAccent,
  reelMode,
  visualTemplate = "scrapbook_board",
  seriesBadge = "",
  endingStyle = "",
  captionStyle = "pill_red",
  scriptArchetype = "standard_explainer",
  chapterTabs = [],
  motionSeed = 42,
  templateBlueprint,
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
    <AbsoluteFill style={{ backgroundColor: visualTemplate === "notebook_paper" ? "#FAF6EE" : visualTemplate === "scrapbook_board" ? "#EFE8DC" : visualTemplate === "maroon_stripe" ? "#2A0812" : visualTemplate === "obsidian_breakdown" ? "#0B0D12" : "#070B14" }}>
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
              seriesBadge={seriesBadge}
              captionStyle={captionStyle}
              chapterTabs={chapterTabs}
              motionSeed={motionSeed}
              templateBlueprint={templateBlueprint}
              reelMode={reelMode}
              scriptArchetype={scriptArchetype}
              seoKeywords={seoKeywords}
              pollCta={pollCta}
              endingStyle={endingStyle}
              isFirstScene={idx === 0}
              isLastScene={idx === scenes.length - 1}
              durationFrames={durFrames}
            />
          </Sequence>
        );
      })}
      {/* v2.0 Persistent Top Countdown Hook Strip (@cricketwithvk45 style) */}
      {(scriptArchetype === "upcoming_records_countdown" || scriptArchetype === "countdown_4_to_1") && (seriesBadge || eyebrow) ? (
        <div
          style={{
            position: "absolute",
            top: 22,
            left: 44,
            right: 44,
            zIndex: 18,
            background: "#FACC15",
            color: "#0F172A",
            border: "3px solid #0F172A",
            borderRadius: 12,
            padding: "8px 18px",
            textAlign: "center",
            fontSize: 22,
            fontWeight: 900,
            letterSpacing: 1.2,
            textTransform: "uppercase",
            boxShadow: "0 8px 20px rgba(0,0,0,0.45)",
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {(seriesBadge || eyebrow).toUpperCase()}
        </div>
      ) : null}
      {(scriptArchetype === "legend_elimination_grid" || scriptArchetype === "three_hint_quiz" || scriptArchetype === "modern_stars_rewind") ? (
        <div
          style={{
            position: "absolute",
            left: 90,
            right: 90,
            bottom: 36,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 14,
            zIndex: 14,
          }}
        >
          {[1, 2, 3, 4, 5].map((step) => {
            const activeStep = Math.min(5, Math.max(1, Math.ceil((progressPct / 100) * 5)));
            const reached = step <= activeStep;
            return (
              <div
                key={step}
                style={{
                  flex: 1,
                  height: 36,
                  borderRadius: 999,
                  background: reached ? themeAccent : "rgba(15,23,42,0.78)",
                  border: `2px solid ${reached ? "#FFFFFF" : "rgba(148,163,184,0.45)"}`,
                  color: reached ? "#111111" : "#CBD5E1",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 20,
                  fontWeight: 900,
                }}
              >
                {step}
              </div>
            );
          })}
        </div>
      ) : null}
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
