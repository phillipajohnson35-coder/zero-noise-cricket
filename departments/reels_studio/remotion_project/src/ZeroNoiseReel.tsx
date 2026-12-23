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
  statBadge: string;
  durationSec: number;
  bgDataUri: string;
  cutoutDataUri: string;
}

export interface ZeroNoiseReelProps {
  eyebrow: string;
  themeAccent: string;
  seoKeywords?: string[];
  pollCta?: string;
  totalFrames: number;
  fps: number;
  scenes: SceneItem[];
}

/**
 * Self-created 2D/3D Broadcast Cricket Motion Stage (Hawk-Eye / Stadium 3D Grid + Animated Ball Arc + Radar).
 * Automatically activates for any scene where no verified real cricket photo was found,
 * so no frame is ever blank or dark.
 */
const Cricket3DMotionStage: React.FC<{
  accent: string;
  frame: number;
  durationFrames: number;
  sceneNumber: number;
}> = ({ accent, frame, durationFrames, sceneNumber }) => {
  const progress = frame / Math.max(1, durationFrames);
  const gridShift = (frame * 3.2) % 120;
  const beamAngleA = interpolate(frame, [0, durationFrames], [-22, 18]);
  const beamAngleB = interpolate(frame, [0, durationFrames], [24, -16]);
  const ringScale = 0.85 + Math.sin(frame * 0.08) * 0.12;
  const ringRotate = frame * 0.8;

  // Animated 3D-lit cricket ball arcing along a parabolic Hawk-Eye trajectory
  const ballT = (progress * 1.15 + (sceneNumber % 3) * 0.12) % 1;
  const ballX = interpolate(ballT, [0, 1], [120, 960]);
  const ballY = 920 - Math.sin(ballT * Math.PI) * 440;
  const ballScale = interpolate(Math.sin(ballT * Math.PI), [0, 1], [0.75, 1.35]);

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 26%, ${accent}2E 0%, #0B1426 48%, #050811 100%)`,
        overflow: "hidden",
      }}
    >
      {/* Sweeping Stadium Floodlight Beams */}
      <div
        style={{
          position: "absolute",
          top: -120,
          left: 160,
          width: 260,
          height: 1150,
          background: `linear-gradient(180deg, ${accent}44 0%, transparent 85%)`,
          transformOrigin: "top center",
          transform: `rotate(${beamAngleA}deg)`,
          filter: "blur(24px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          top: -120,
          right: 160,
          width: 260,
          height: 1150,
          background: "linear-gradient(180deg, rgba(56,189,248,0.32) 0%, transparent 85%)",
          transformOrigin: "top center",
          transform: `rotate(${beamAngleB}deg)`,
          filter: "blur(24px)",
        }}
      />

      {/* 3D Perspective Stadium Pitch Floor */}
      <div
        style={{
          position: "absolute",
          left: -240,
          right: -240,
          bottom: -140,
          height: 980,
          perspective: "820px",
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            width: "100%",
            height: "100%",
            transform: "rotateX(64deg)",
            transformOrigin: "center bottom",
            backgroundImage: `
              linear-gradient(to right, ${accent}26 2px, transparent 2px),
              linear-gradient(to bottom, ${accent}26 2px, transparent 2px)
            `,
            backgroundSize: "120px 120px",
            backgroundPosition: `0px ${gridShift}px`,
            maskImage: "linear-gradient(180deg, transparent 0%, rgba(0,0,0,0.9) 35%, #000 100%)",
          }}
        >
          {/* Glowing 3D Center Cricket Pitch Strip */}
          <div
            style={{
              position: "absolute",
              left: "50%",
              top: 0,
              bottom: 0,
              width: 220,
              transform: "translateX(-50%)",
              background: `linear-gradient(180deg, transparent 0%, ${accent}30 40%, ${accent}55 100%)`,
              borderLeft: `3px solid ${accent}88`,
              borderRight: `3px solid ${accent}88`,
            }}
          />
        </div>
      </div>

      {/* 2D/3D Broadcast Tactical Radar + Animated Hawk-Eye Trajectory + Glowing Stumps */}
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <defs>
          <radialGradient id="ballGlow" cx="35%" cy="35%" r="65%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="35%" stopColor={accent} />
            <stop offset="100%" stopColor="#991B1B" />
          </radialGradient>
          <linearGradient id="arcGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={accent} stopOpacity="0.1" />
            <stop offset="65%" stopColor={accent} stopOpacity="0.95" />
            <stop offset="100%" stopColor="#FFFFFF" stopOpacity="1" />
          </linearGradient>
        </defs>

        {/* Rotating Tactical Wagon-Wheel / Radar Rings */}
        <g transform={`translate(540, 760) scale(${ringScale}) rotate(${ringRotate})`} opacity="0.42">
          <circle cx="0" cy="0" r="290" fill="none" stroke={accent} strokeWidth="3" strokeDasharray="18 14" />
          <circle cx="0" cy="0" r="205" fill="none" stroke="#94A3B8" strokeWidth="2" strokeDasharray="8 10" />
          <circle cx="0" cy="0" r="120" fill="none" stroke={accent} strokeWidth="2.5" />
          <line x1="-310" y1="0" x2="310" y2="0" stroke={accent} strokeWidth="1.5" opacity="0.5" />
          <line x1="0" y1="-310" x2="0" y2="310" stroke={accent} strokeWidth="1.5" opacity="0.5" />
        </g>

        {/* Stylized Glowing Cricket Stumps (Center Hero Emblem) */}
        <g transform="translate(540, 815)" opacity="0.92">
          <rect x="-58" y="-165" width="18" height="240" rx="9" fill="#F8FAFC" />
          <rect x="-9" y="-165" width="18" height="240" rx="9" fill="#F8FAFC" />
          <rect x="40" y="-165" width="18" height="240" rx="9" fill="#F8FAFC" />
          <rect x="-60" y="-179" width="54" height="12" rx="6" fill={accent} />
          <rect x="6" y="-179" width="54" height="12" rx="6" fill={accent} />
          <ellipse cx="0" cy="84" rx="110" ry="18" fill={accent} opacity="0.32" />
        </g>

        {/* Hawk-Eye Animated Ball Trajectory Arc */}
        <path
          d="M 120 920 Q 540 340 960 920"
          fill="none"
          stroke="url(#arcGrad)"
          strokeWidth="8"
          strokeDasharray="16 12"
          opacity="0.72"
        />
        <g transform={`translate(${ballX}, ${ballY}) scale(${ballScale})`}>
          <circle cx="0" cy="0" r="32" fill={accent} opacity="0.28" />
          <circle cx="0" cy="0" r="19" fill="url(#ballGlow)" stroke="#FFFFFF" strokeWidth="2.5" />
        </g>
      </svg>
    </AbsoluteFill>
  );
};

const AnimatedScene: React.FC<{
  scene: SceneItem;
  accent: string;
  eyebrow: string;
  seoKeywords: string[];
  pollCta: string;
  isFirstScene: boolean;
  isLastScene: boolean;
  durationFrames: number;
}> = ({ scene, accent, eyebrow, seoKeywords, pollCta, isFirstScene, isLastScene, durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Instant Frame-0 Hook on Scene 1: ZERO black fade-in or hidden text in the first second!
  const rawEnter = spring({ frame, fps, config: { damping: 14, stiffness: 140 } });
  const enter = isFirstScene ? 1 : rawEnter;

  const zoom =
    scene.animationStyle === "zoom_punch"
      ? interpolate(frame, [0, 12, durationFrames], [1.14, 1.03, 1.12], { extrapolateRight: "clamp" })
      : interpolate(frame, [0, durationFrames], [1.02, 1.14], { extrapolateRight: "clamp" });

  const panX =
    scene.animationStyle === "ken_burns_pan"
      ? interpolate(frame, [0, durationFrames], [-24, 24], { extrapolateRight: "clamp" })
      : 0;

  const words = scene.narration.split(/\s+/).filter(Boolean);
  const activeWordIdx = Math.min(
    words.length - 1,
    Math.floor((frame / Math.max(1, durationFrames)) * words.length)
  );
  const chunkStart = Math.max(0, activeWordIdx - (activeWordIdx % 4));
  const visibleWords = words.slice(chunkStart, chunkStart + 4);

  const slideY = isFirstScene ? 0 : interpolate(rawEnter, [0, 1], [48, 0]);
  const statScale = isFirstScene
    ? interpolate(frame, [0, 8], [0.96, 1], { extrapolateRight: "clamp" })
    : spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 10, stiffness: 150 } });

  const titleFontSize = scene.onScreenText.length > 30 ? 50 : scene.onScreenText.length > 22 ? 56 : 64;
  const kwLine = seoKeywords.filter(Boolean).slice(0, 4).join("  •  ").toUpperCase();

  return (
    <AbsoluteFill style={{ backgroundColor: "#070B14", fontFamily: "Montserrat, Arial Black, sans-serif", color: "#fff" }}>
      {scene.bgDataUri ? (
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <Img
            src={scene.bgDataUri}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${zoom}) translateX(${panX}px)`,
              filter: scene.cutoutDataUri ? "grayscale(65%) blur(6px) brightness(0.38)" : "brightness(0.58) contrast(1.08)",
            }}
          />
        </AbsoluteFill>
      ) : (
        <Cricket3DMotionStage
          accent={accent}
          frame={frame}
          durationFrames={durationFrames}
          sceneNumber={scene.sceneNumber}
        />
      )}

      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 42%, ${accent}38 0%, transparent 56%), linear-gradient(180deg, rgba(7,11,20,0.68) 0%, rgba(7,11,20,0.16) 36%, rgba(7,11,20,0.95) 84%, #070B14 100%)`,
        }}
      />

      {/* Top Eyebrow Bar */}
      <div
        style={{
          position: "absolute",
          top: 90,
          left: 60,
          right: 60,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          opacity: enter,
        }}
      >
        <div
          style={{
            background: accent,
            color: "#090D16",
            fontWeight: 900,
            fontSize: 25,
            letterSpacing: 2,
            padding: "11px 24px",
            borderRadius: 12,
          }}
        >
          {eyebrow}
        </div>
        <div style={{ fontSize: 23, fontWeight: 800, color: "#CBD5E1", letterSpacing: 2 }}>
          @ZERONOISECRICKET
        </div>
      </div>

      {/* Optional Cutout Hero */}
      {scene.cutoutDataUri ? (
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            bottom: 430,
            height: 980,
            display: "flex",
            justifyContent: "center",
            alignItems: "flex-end",
            transform: `translateY(${isFirstScene ? 0 : interpolate(rawEnter, [0, 1], [70, 0])}px)`,
            opacity: enter,
          }}
        >
          <Img
            src={scene.cutoutDataUri}
            style={{
              maxHeight: "100%",
              maxWidth: "88%",
              objectFit: "contain",
              filter: "drop-shadow(0 24px 44px rgba(0,0,0,0.9))",
            }}
          />
        </div>
      ) : null}

      {/* Stat Badge Pop */}
      {scene.statBadge ? (
        <div
          style={{
            position: "absolute",
            top: 225,
            left: 60,
            background: "rgba(12,19,34,0.9)",
            borderLeft: `8px solid ${accent}`,
            borderRadius: 18,
            padding: "16px 28px",
            transform: `scale(${statScale})`,
            boxShadow: "0 18px 40px rgba(0,0,0,0.65)",
          }}
        >
          <div style={{ fontSize: 58, fontWeight: 900, color: accent, lineHeight: 1 }}>
            {scene.statBadge}
          </div>
        </div>
      ) : null}

      {/* Main Kinetic Title + On-Screen SEO Keywords + Poll CTA + Word-Highlighted Captions */}
      <div
        style={{
          position: "absolute",
          left: 64,
          right: 64,
          bottom: 210,
          textAlign: "center",
          transform: `translateY(${slideY}px)`,
          opacity: enter,
        }}
      >
        {isLastScene && pollCta ? (
          <div
            style={{
              display: "inline-block",
              marginBottom: 18,
              padding: "12px 28px",
              borderRadius: 999,
              background: accent,
              color: "#090D16",
              fontSize: 28,
              fontWeight: 900,
              letterSpacing: 2,
              boxShadow: "0 12px 30px rgba(0,0,0,0.75)",
            }}
          >
            {pollCta}
          </div>
        ) : null}

        {isFirstScene && kwLine ? (
          <div
            style={{
              display: "inline-block",
              marginBottom: 16,
              padding: "8px 20px",
              borderRadius: 999,
              background: "rgba(12,19,34,0.84)",
              border: `1.5px solid ${accent}`,
              fontSize: 21,
              fontWeight: 800,
              letterSpacing: 2,
              color: accent,
              maxWidth: "100%",
              overflowWrap: "break-word",
            }}
          >
            {kwLine}
          </div>
        ) : null}

        <div
          style={{
            fontSize: titleFontSize,
            fontWeight: 900,
            lineHeight: 1.08,
            textTransform: "uppercase",
            textShadow: "0 8px 28px rgba(0,0,0,0.92)",
            marginBottom: 24,
            wordBreak: "break-word",
            overflowWrap: "break-word",
          }}
        >
          {scene.onScreenText}
        </div>

        <div
          style={{
            display: "inline-flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 14,
            background: "rgba(9,13,22,0.84)",
            border: "1px solid rgba(255,255,255,0.16)",
            borderRadius: 18,
            padding: "16px 26px",
            maxWidth: "100%",
          }}
        >
          {visibleWords.map((w, i) => {
            const isCurrent = chunkStart + i === activeWordIdx;
            return (
              <span
                key={`${chunkStart}-${i}`}
                style={{
                  fontSize: 38,
                  fontWeight: 900,
                  color: isCurrent ? accent : "#F8FAFC",
                  transform: isCurrent ? "scale(1.08)" : "scale(1)",
                }}
              >
                {w}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ZeroNoiseReel: React.FC<ZeroNoiseReelProps> = ({
  eyebrow,
  themeAccent,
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
    <AbsoluteFill style={{ backgroundColor: "#070B14" }}>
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
          background: themeAccent,
        }}
      />
    </AbsoluteFill>
  );
};
