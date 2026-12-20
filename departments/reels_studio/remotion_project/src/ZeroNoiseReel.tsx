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
  totalFrames: number;
  fps: number;
  scenes: SceneItem[];
}

const AnimatedScene: React.FC<{
  scene: SceneItem;
  accent: string;
  eyebrow: string;
  durationFrames: number;
}> = ({ scene, accent, eyebrow, durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const zoom =
    scene.animationStyle === "zoom_punch"
      ? interpolate(frame, [0, 12, durationFrames], [1.22, 1.04, 1.14], { extrapolateRight: "clamp" })
      : interpolate(frame, [0, durationFrames], [1.02, 1.15], { extrapolateRight: "clamp" });

  const panX =
    scene.animationStyle === "ken_burns_pan"
      ? interpolate(frame, [0, durationFrames], [-28, 28], { extrapolateRight: "clamp" })
      : 0;

  const words = scene.narration.split(/\s+/).filter(Boolean);
  const activeWordIdx = Math.min(
    words.length - 1,
    Math.floor((frame / Math.max(1, durationFrames)) * words.length)
  );
  const chunkStart = Math.max(0, activeWordIdx - (activeWordIdx % 4));
  const visibleWords = words.slice(chunkStart, chunkStart + 4);

  const slideY = interpolate(enter, [0, 1], [60, 0]);
  const statScale = spring({ frame: Math.max(0, frame - 6), fps, config: { damping: 10, stiffness: 150 } });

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
              filter: scene.cutoutDataUri ? "blur(8px) brightness(0.35)" : "brightness(0.55) contrast(1.08)",
            }}
          />
        </AbsoluteFill>
      ) : null}

      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 42%, ${accent}33 0%, transparent 55%), linear-gradient(180deg, rgba(7,11,20,0.72) 0%, rgba(7,11,20,0.18) 38%, rgba(7,11,20,0.95) 84%, #070B14 100%)`,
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
            fontSize: 26,
            letterSpacing: 2,
            padding: "12px 26px",
            borderRadius: 12,
          }}
        >
          {eyebrow}
        </div>
        <div style={{ fontSize: 24, fontWeight: 800, color: "#CBD5E1", letterSpacing: 2 }}>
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
            bottom: 420,
            height: 980,
            display: "flex",
            justifyContent: "center",
            alignItems: "flex-end",
            transform: `translateY(${interpolate(enter, [0, 1], [90, 0])}px)`,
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
            top: 230,
            left: 60,
            background: "rgba(12,19,34,0.88)",
            borderLeft: `8px solid ${accent}`,
            borderRadius: 18,
            padding: "18px 30px",
            transform: `scale(${statScale})`,
            boxShadow: "0 18px 40px rgba(0,0,0,0.65)",
          }}
        >
          <div style={{ fontSize: 64, fontWeight: 900, color: accent, lineHeight: 1 }}>
            {scene.statBadge}
          </div>
        </div>
      ) : null}

      {/* Main Kinetic Title + Word-Highlighted Captions */}
      <div
        style={{
          position: "absolute",
          left: 56,
          right: 56,
          bottom: 220,
          textAlign: "center",
          transform: `translateY(${slideY}px)`,
          opacity: enter,
        }}
      >
        <div
          style={{
            fontSize: 66,
            fontWeight: 900,
            lineHeight: 1.08,
            textTransform: "uppercase",
            textShadow: "0 8px 28px rgba(0,0,0,0.92)",
            marginBottom: 28,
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
            background: "rgba(9,13,22,0.82)",
            border: "1px solid rgba(255,255,255,0.16)",
            borderRadius: 18,
            padding: "18px 28px",
          }}
        >
          {visibleWords.map((w, i) => {
            const isCurrent = chunkStart + i === activeWordIdx;
            return (
              <span
                key={`${chunkStart}-${i}`}
                style={{
                  fontSize: 40,
                  fontWeight: 900,
                  color: isCurrent ? accent : "#F8FAFC",
                  transform: isCurrent ? "scale(1.1)" : "scale(1)",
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

export const ZeroNoiseReel: React.FC<ZeroNoiseReelProps> = ({ eyebrow, themeAccent, scenes, fps }) => {
  const globalFrame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progressPct = Math.min(100, (globalFrame / Math.max(1, durationInFrames)) * 100);

  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#070B14" }}>
      {scenes.map((scene) => {
        const durFrames = Math.max(45, Math.round(scene.durationSec * (fps || 30)));
        const from = cursor;
        cursor += durFrames;
        return (
          <Sequence key={scene.sceneNumber} from={from} durationInFrames={durFrames}>
            <AnimatedScene scene={scene} accent={themeAccent} eyebrow={eyebrow} durationFrames={durFrames} />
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
