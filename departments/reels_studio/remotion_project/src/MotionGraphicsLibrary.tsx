import React from "react";
import { Img, interpolate, spring } from "remotion";

export interface MotionGraphicDataPoint {
  label: string;
  display: string;
  value: number;
  pct: number;
}

export interface MotionGraphicSpec {
  presetId: string;
  presetName: string;
  category: string;
  rendererFamily: string;
  layoutVariant: string;
  entranceMotion: string;
  accentFx: string;
  primaryMetric: string;
  primaryLabel: string;
  secondaryMetric?: string;
  secondaryLabel?: string;
  dataPoints?: MotionGraphicDataPoint[];
  formTokens?: string[];
  catalogSize?: number;
}

export interface MotionGraphicSceneProps {
  scene: {
    sceneNumber: number;
    onScreenText: string;
    narration: string;
    statBadge?: string;
    playerNameTag?: string;
    badgeTag?: string;
    compareLeft?: string;
    compareRight?: string;
    compareLeftVal?: string;
    compareRightVal?: string;
    visualItems?: string[];
    stampText?: string;
    bgDataUri?: string;
    cutoutDataUri?: string;
    leftPhotoDataUri?: string;
    rightPhotoDataUri?: string;
    motionGraphic?: MotionGraphicSpec;
  };
  accent: string;
  frame: number;
  fps: number;
  durationFrames: number;
  isLight?: boolean;
}

const ACCENT_FX_COLORS: Record<string, string> = {
  gold_shimmer: "#F5B800",
  neon_pulse: "#00E5FF",
  floodlight_pulse: "#FFE066",
  crimson_flash: "#FF3B5C",
  amber_glow: "#FF9F1C",
  emerald_glow: "#10B981",
  electric_cyan: "#38BDF8",
  glass_sheen: "#E2E8F0",
};

function computeEntranceStyle(
  entranceMotion: string,
  frame: number,
  fps: number
): React.CSSProperties {
  const sp = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 120, mass: 0.9 },
  });
  const opacity = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });

  switch (entranceMotion) {
    case "broadcast_slide":
      return {
        opacity,
        transform: `translateX(${interpolate(sp, [0, 1], [-90, 0])}px)`,
      };
    case "kinetic_wipe":
      return {
        opacity,
        clipPath: `inset(0 ${interpolate(sp, [0, 1], [100, 0])}% 0 0)`,
      };
    case "flip_3d":
      return {
        opacity,
        transform: `perspective(900px) rotateY(${interpolate(sp, [0, 1], [48, 0])}deg) scale(${interpolate(sp, [0, 1], [0.9, 1])})`,
      };
    case "glitch_snap": {
      const jitter = frame < 8 ? Math.sin(frame * 19) * 8 : 0;
      return {
        opacity,
        transform: `translateX(${jitter}px) scale(${interpolate(sp, [0, 1], [1.08, 1])})`,
      };
    }
    case "diagonal_slash":
      return {
        opacity,
        transform: `translate(${interpolate(sp, [0, 1], [60, 0])}px, ${interpolate(sp, [0, 1], [-40, 0])}px) skewX(${interpolate(sp, [0, 1], [-8, 0])}deg)`,
      };
    case "glass_float":
      return {
        opacity,
        transform: `translateY(${interpolate(sp, [0, 1], [44, 0]) + Math.sin(frame * 0.08) * 4}px)`,
      };
    case "odometer_roll":
      return {
        opacity,
        transform: `translateY(${interpolate(sp, [0, 1], [55, 0])}px) scale(${interpolate(sp, [0, 1], [0.94, 1])})`,
      };
    case "radial_sweep":
    case "floodlight_pulse":
    case "spring_pop":
    default:
      return {
        opacity,
        transform: `scale(${interpolate(sp, [0, 1], [0.84, 1])})`,
      };
  }
}

export const MotionGraphicsStudioCard: React.FC<MotionGraphicSceneProps> = ({
  scene,
  accent,
  frame,
  fps,
  isLight = false,
}) => {
  const mg: MotionGraphicSpec = scene.motionGraphic || {
    presetId: "MG_001",
    presetName: "Hero KPI Odometer",
    category: "stats",
    rendererFamily: "hero_kpi_engine",
    layoutVariant: "odometer_counter",
    entranceMotion: "spring_pop",
    accentFx: "gold_shimmer",
    primaryMetric: scene.statBadge || scene.onScreenText.slice(0, 16),
    primaryLabel: scene.badgeTag || "KEY STAT",
    dataPoints: [],
    formTokens: [],
  };

  const fxColor = ACCENT_FX_COLORS[mg.accentFx] || accent || "#F5B800";
  const surfaceBg = isLight ? "rgba(255, 252, 245, 0.94)" : "rgba(12, 18, 34, 0.92)";
  const innerBg = isLight ? "rgba(241, 234, 218, 0.85)" : "rgba(22, 32, 58, 0.85)";
  const textPrimary = isLight ? "#141926" : "#F8FAFC";
  const textMuted = isLight ? "#334155" : "#94A3B8";
  const borderCol = isLight ? "rgba(20, 25, 38, 0.14)" : `${fxColor}55`;

  const entranceStyle = computeEntranceStyle(mg.entranceMotion, frame, fps);
  const progress = spring({
    frame: Math.max(0, frame - 6),
    fps,
    config: { damping: 16, stiffness: 85 },
  });

  const pulse = 0.85 + 0.15 * Math.sin(frame * 0.12);
  const points: MotionGraphicDataPoint[] =
    mg.dataPoints && mg.dataPoints.length > 0
      ? mg.dataPoints
      : [
          { label: mg.primaryLabel || "PRIMARY", display: mg.primaryMetric || "TOP", value: 88, pct: 88 },
          ...(mg.secondaryMetric
            ? [{ label: mg.secondaryLabel || "SECONDARY", display: mg.secondaryMetric, value: 64, pct: 64 }]
            : []),
        ];

  const photoUri = scene.cutoutDataUri || scene.bgDataUri || "";

  const renderFamilyBody = () => {
    switch (mg.rendererFamily) {
      case "radial_gauge_engine": {
        const pct = Math.min(98, Math.max(22, points[0]?.pct || 78));
        const r = 108;
        const circ = 2 * Math.PI * r;
        const dashOffset = circ * (1 - (pct / 100) * progress);
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 18 }}>
            <svg width={270} height={270} viewBox="0 0 270 270">
              <circle cx={135} cy={135} r={r} fill="none" stroke={innerBg} strokeWidth={20} />
              <circle
                cx={135}
                cy={135}
                r={r}
                fill="none"
                stroke={fxColor}
                strokeWidth={20}
                strokeLinecap="round"
                strokeDasharray={circ}
                strokeDashoffset={dashOffset}
                transform="rotate(-90 135 135)"
              />
              <text
                x={135}
                y={132}
                textAnchor="middle"
                fill={textPrimary}
                fontSize={
                  (mg.primaryMetric || "").length > 13
                    ? 16
                    : (mg.primaryMetric || "").length > 10
                    ? 20
                    : (mg.primaryMetric || "").length > 7
                    ? 26
                    : (mg.primaryMetric || "").length > 5
                    ? 34
                    : 44
                }
                fontWeight={900}
                fontFamily="system-ui, sans-serif"
              >
                {(mg.primaryMetric || "").slice(0, 18)}
              </text>
              <text
                x={135}
                y={168}
                textAnchor="middle"
                fill={fxColor}
                fontSize={18}
                fontWeight={800}
                letterSpacing={2}
                fontFamily="system-ui, sans-serif"
              >
                {(mg.primaryLabel || mg.category).toUpperCase().slice(0, 18)}
              </text>
            </svg>
            {mg.secondaryMetric ? (
              <div
                style={{
                  padding: "10px 22px",
                  borderRadius: 999,
                  background: innerBg,
                  border: `1.5px solid ${borderCol}`,
                  color: textPrimary,
                  fontSize: 22,
                  fontWeight: 700,
                }}
              >
                {mg.secondaryLabel}: <span style={{ color: fxColor }}>{mg.secondaryMetric}</span>
              </div>
            ) : null}
          </div>
        );
      }

      case "bar_chart_engine": {
        const bars = points.slice(0, 4);
        // When there is only 1 metric (e.g. "264 RUNS"), render a punchy 0 -> N animated count-up odometer
        // instead of a lonely 1-bar chart!
        if (bars.length <= 1) {
          const rawDisp = mg.primaryMetric || bars[0]?.display || "0";
          const mNum = rawDisp.match(/\d+(?:,\d+)*(?:\.\d+)?/);
          const targetNum = mNum ? parseFloat(mNum[0].replace(/,/g, "")) : 0;
          const curNum = targetNum > 0 ? Math.round(targetNum * progress) : 0;
          const animatedDisp =
            mNum && targetNum > 0
              ? rawDisp.replace(mNum[0], curNum.toLocaleString("en-IN"))
              : rawDisp;
          return (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14, width: "100%", padding: "18px 0" }}>
              {photoUri ? (
                <div style={{ width: "100%", height: 220, borderRadius: 18, overflow: "hidden", border: `2px solid ${fxColor}66`, marginBottom: 4 }}>
                  <Img src={photoUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 18%" }} />
                </div>
              ) : null}
              <div
                style={{
                  fontSize: 84,
                  fontWeight: 900,
                  color: fxColor,
                  lineHeight: 1,
                  fontVariantNumeric: "tabular-nums",
                  textShadow: isLight ? "none" : `0 0 32px ${fxColor}55`,
                }}
              >
                {animatedDisp}
              </div>
              <div style={{ width: "78%", height: 14, borderRadius: 999, background: innerBg, overflow: "hidden" }}>
                <div style={{ width: `${Math.max(8, progress * 100)}%`, height: "100%", borderRadius: 999, background: `linear-gradient(90deg, ${fxColor}, #FFFFFF)` }} />
              </div>
              <div style={{ fontSize: 22, fontWeight: 800, color: textPrimary, letterSpacing: 1.8 }}>
                {(scene.badgeTag || mg.primaryLabel || "RECORD").toUpperCase()}
              </div>
            </div>
          );
        }
        const isHorizontal =
          mg.layoutVariant.includes("horizontal") ||
          mg.layoutVariant.includes("percentile") ||
          mg.layoutVariant.includes("scouting") ||
          mg.layoutVariant.includes("legacy");
        if (isHorizontal) {
          return (
            <div style={{ display: "flex", flexDirection: "column", gap: 18, width: "100%" }}>
              {bars.map((b, idx) => {
                const barProg = spring({
                  frame: Math.max(0, frame - 6 - idx * 5),
                  fps,
                  config: { damping: 15, stiffness: 95 },
                });
                return (
                  <div key={idx} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 21, fontWeight: 800, color: textPrimary }}>
                      {(() => {
                        const rawL = String(b.label || "").trim();
                        const rawR = String(b.display || "").trim();
                        if (rawL.toUpperCase() === rawR.toUpperCase()) {
                          const colonIdx = rawL.indexOf(":");
                          if (colonIdx > 0 && colonIdx < rawL.length - 1) {
                            return (
                              <>
                                <span>{rawL.slice(0, colonIdx).trim().slice(0, 24)}</span>
                                <span style={{ color: fxColor }}>{rawL.slice(colonIdx + 1).trim()}</span>
                              </>
                            );
                          }
                          return (
                            <>
                              <span>{rawL.slice(0, 32)}</span>
                              <span style={{ color: fxColor }}></span>
                            </>
                          );
                        }
                        return (
                          <>
                            <span>{rawL.slice(0, 24)}</span>
                            <span style={{ color: fxColor }}>{rawR}</span>
                          </>
                        );
                      })()}
                    </div>
                    <div style={{ width: "100%", height: 22, borderRadius: 999, background: innerBg, overflow: "hidden" }}>
                      <div
                        style={{
                          width: `${Math.max(12, b.pct * barProg)}%`,
                          height: "100%",
                          borderRadius: 999,
                          background: `linear-gradient(90deg, ${fxColor}, #FFFFFF)`,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          );
        }
        return (
          <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-around", height: 260, width: "100%", paddingTop: 20 }}>
            {bars.map((b, idx) => {
              const barProg = spring({
                frame: Math.max(0, frame - 6 - idx * 5),
                fps,
                config: { damping: 14, stiffness: 100 },
              });
              const h = Math.max(36, Math.round((b.pct / 100) * 185 * barProg));
              return (
                <div key={idx} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10, flex: 1 }}>
                  <div style={{ fontSize: 22, fontWeight: 900, color: fxColor }}>{b.display}</div>
                  <div
                    style={{
                      width: 78,
                      height: h,
                      borderRadius: "14px 14px 4px 4px",
                      background: `linear-gradient(180deg, ${fxColor} 0%, ${fxColor}55 100%)`,
                      border: `2px solid ${fxColor}`,
                    }}
                  />
                  <div style={{ fontSize: 16, fontWeight: 700, color: textMuted, textAlign: "center" }}>
                    {b.label.slice(0, 14)}
                  </div>
                </div>
              );
            })}
          </div>
        );
      }

      case "line_wave_engine": {
        const rawSeries = points.length >= 3 ? points.map((p) => p.pct) : [28, 42, 36, 65, 82, 94];
        const isWormOrCumulative = /worm|cumulative|climb|progression|surge|momentum/i.test(`${mg.layoutVariant} ${mg.presetName}`);
        const series = isWormOrCumulative ? [...rawSeries].sort((a, b) => a - b) : rawSeries;
        const W = 540;
        const H = 210;
        const stepX = W / Math.max(1, series.length - 1);
        const coords = series.map((val, idx) => ({
          x: Math.round(idx * stepX),
          y: Math.round(H - 24 - (val / 100) * (H - 52)),
        }));
        const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
        const areaD = `${pathD} L ${W} ${H} L 0 ${H} Z`;
        const totalLen = 820;
        const strokeOffset = totalLen * (1 - progress);
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14, width: "100%" }}>
            <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ overflow: "visible" }}>
              <defs>
                <linearGradient id="mgWaveFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={fxColor} stopOpacity="0.45" />
                  <stop offset="100%" stopColor={fxColor} stopOpacity="0.02" />
                </linearGradient>
              </defs>
              <path d={areaD} fill="url(#mgWaveFill)" opacity={progress} />
              <path
                d={pathD}
                fill="none"
                stroke={fxColor}
                strokeWidth={6}
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeDasharray={totalLen}
                strokeDashoffset={strokeOffset}
              />
              {coords.map((c, i) => (
                <circle
                  key={i}
                  cx={c.x}
                  cy={c.y}
                  r={7 * progress}
                  fill="#FFFFFF"
                  stroke={fxColor}
                  strokeWidth={4}
                />
              ))}
            </svg>
            <div style={{ display: "flex", justifyContent: "space-between", width: "100%", padding: "0 8px" }}>
              <div style={{ fontSize: 22, fontWeight: 800, color: textPrimary }}>{mg.primaryMetric}</div>
              <div style={{ fontSize: 18, fontWeight: 700, color: fxColor }}>{mg.presetName.toUpperCase()}</div>
            </div>
          </div>
        );
      }

      case "form_strip_engine": {
        const tokens = mg.formTokens && mg.formTokens.length > 0 ? mg.formTokens.slice(0, 6) : [];
        if (tokens.length === 0) {
          return (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12, width: "100%", padding: "18px 0" }}>
              <div style={{ fontSize: 58, fontWeight: 900, color: fxColor, textAlign: "center", lineHeight: 1.05 }}>
                {mg.primaryMetric}
              </div>
              {mg.primaryLabel ? (
                <div style={{ fontSize: 20, fontWeight: 800, color: textMuted, letterSpacing: 1.8, textTransform: "uppercase" }}>
                  {mg.primaryLabel}
                </div>
              ) : null}
            </div>
          );
        }
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 22, width: "100%" }}>
            <div style={{ fontSize: 20, fontWeight: 800, letterSpacing: 2, color: textMuted }}>
              RECENT FORM SEQUENCE
            </div>
            <div style={{ display: "flex", gap: 14, flexWrap: "wrap", justifyContent: "center" }}>
              {tokens.map((tok, i) => {
                const tokSp = spring({
                  frame: Math.max(0, frame - 5 - i * 4),
                  fps,
                  config: { damping: 12, stiffness: 130 },
                });
                const isLoss = tok === "L" || tok === "0";
                const pillColor = isLoss ? "#EF4444" : fxColor;
                return (
                  <div
                    key={i}
                    style={{
                      minWidth: 74,
                      height: 74,
                      padding: "0 14px",
                      borderRadius: 18,
                      background: `${pillColor}22`,
                      border: `2.5px solid ${pillColor}`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 28,
                      fontWeight: 900,
                      color: textPrimary,
                      transform: `scale(${tokSp})`,
                    }}
                  >
                    {tok}
                  </div>
                );
              })}
            </div>
            <div style={{ fontSize: 26, fontWeight: 900, color: fxColor }}>{mg.primaryMetric}</div>
          </div>
        );
      }

      case "match_board_engine": {
        return (
          <div style={{ display: "flex", flexDirection: "column", gap: 16, width: "100%" }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "16px 22px",
                borderRadius: 18,
                background: innerBg,
                border: `2px solid ${fxColor}`,
              }}
            >
              <div>
                <div style={{ fontSize: 15, fontWeight: 800, color: fxColor, letterSpacing: 2 }}>
                  {(mg.primaryLabel && mg.primaryLabel.toUpperCase() !== "METRIC" ? mg.primaryLabel : "MATCH DATA").toUpperCase()}
                </div>
                <div style={{ fontSize: 40, fontWeight: 900, color: textPrimary, marginTop: 4 }}>
                  {mg.primaryMetric}
                </div>
              </div>
              {mg.secondaryMetric ? (
                <div style={{ textAlign: "right" }}>
                  <div style={{ fontSize: 14, fontWeight: 700, color: textMuted }}>{mg.secondaryLabel}</div>
                  <div style={{ fontSize: 28, fontWeight: 900, color: fxColor }}>{mg.secondaryMetric}</div>
                </div>
              ) : null}
            </div>
            {/\bover/i.test(`${scene.onScreenText} ${scene.narration}`) ? (
              <div style={{ display: "flex", gap: 10, justifyContent: "space-between" }}>
                {[1, 2, 3, 4, 5, 6].map((ball, i) => {
                  const bSp = spring({ frame: Math.max(0, frame - 8 - i * 3), fps, config: { damping: 14 } });
                  return (
                    <div
                      key={ball}
                      style={{
                        flex: 1,
                        height: 52,
                        borderRadius: 12,
                        background: i >= 4 ? `${fxColor}33` : innerBg,
                        border: `1.5px solid ${i >= 4 ? fxColor : borderCol}`,
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: 18,
                        fontWeight: 900,
                        color: textPrimary,
                        transform: `scale(${bSp})`,
                      }}
                    >
                      OV {ball}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div style={{ fontSize: 20, fontWeight: 700, color: textMuted, textAlign: "center" }}>
                {scene.onScreenText}
              </div>
            )}
          </div>
        );
      }

      case "radar_grid_engine": {
        const cx = 135;
        const cy = 135;
        const maxR = 96;
        const axes = [0.85, 0.92, 0.78, 0.88, 0.8, 0.94];
        const polyPts = axes
          .map((v, i) => {
            const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
            const r = maxR * v * progress;
            return `${cx + Math.cos(ang) * r},${cy + Math.sin(ang) * r}`;
          })
          .join(" ");
        return (
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-around", width: "100%" }}>
            <svg width={270} height={270} viewBox="0 0 270 270">
              {[0.33, 0.66, 1].map((ring, idx) => (
                <circle key={idx} cx={cx} cy={cy} r={maxR * ring} fill="none" stroke={borderCol} strokeWidth={1.5} />
              ))}
              <polygon points={polyPts} fill={`${fxColor}44`} stroke={fxColor} strokeWidth={3.5} />
            </svg>
            <div style={{ display: "flex", flexDirection: "column", gap: 10, maxWidth: 260 }}>
              <div style={{ fontSize: 16, fontWeight: 800, color: fxColor, letterSpacing: 2 }}>
                {mg.presetName.toUpperCase()}
              </div>
              <div style={{ fontSize: 38, fontWeight: 900, color: textPrimary }}>{mg.primaryMetric}</div>
              <div style={{ fontSize: 18, fontWeight: 600, color: textMuted }}>{mg.primaryLabel && mg.primaryLabel.toUpperCase() !== "METRIC" ? mg.primaryLabel : (scene.badgeTag || "")}</div>
            </div>
          </div>
        );
      }

      case "h2h_split_engine": {
        const leftLbl = scene.compareLeft || mg.primaryLabel || "SIDE A";
        const rightLbl = scene.compareRight || mg.secondaryLabel || "SIDE B";
        const leftVal = scene.compareLeftVal || mg.primaryMetric || "—";
        const rightVal = scene.compareRightVal || mg.secondaryMetric || "—";
        return (
          <div style={{ display: "flex", alignItems: "center", gap: 16, width: "100%" }}>
            <div style={{ flex: 1, padding: 20, borderRadius: 18, background: innerBg, border: `2px solid ${fxColor}`, textAlign: "center" }}>
              <div style={{ fontSize: 17, fontWeight: 800, color: textMuted }}>{leftLbl.slice(0, 18)}</div>
              <div style={{ fontSize: 38, fontWeight: 900, color: fxColor, marginTop: 8 }}>{leftVal}</div>
            </div>
            <div
              style={{
                width: 54,
                height: 54,
                borderRadius: 999,
                background: fxColor,
                color: "#0A0E17",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 20,
                fontWeight: 900,
              }}
            >
              VS
            </div>
            <div style={{ flex: 1, padding: 20, borderRadius: 18, background: innerBg, border: `2px solid ${borderCol}`, textAlign: "center" }}>
              <div style={{ fontSize: 17, fontWeight: 800, color: textMuted }}>{rightLbl.slice(0, 18)}</div>
              <div style={{ fontSize: 38, fontWeight: 900, color: textPrimary, marginTop: 8 }}>{rightVal}</div>
            </div>
          </div>
        );
      }

      case "player_dossier_engine": {
        return (
          <div style={{ display: "flex", alignItems: "center", gap: 22, width: "100%" }}>
            {photoUri ? (
              <div
                style={{
                  width: 190,
                  height: 220,
                  borderRadius: 20,
                  overflow: "hidden",
                  border: `3px solid ${fxColor}`,
                  flexShrink: 0,
                }}
              >
                <Img src={photoUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "top" }} />
              </div>
            ) : null}
            <div style={{ display: "flex", flexDirection: "column", gap: 10, flex: 1 }}>
              <div style={{ fontSize: 16, fontWeight: 800, color: fxColor, letterSpacing: 2 }}>
                {(scene.playerNameTag || mg.presetName).toUpperCase()}
              </div>
              <div style={{ fontSize: 44, fontWeight: 900, color: textPrimary, lineHeight: 1.05 }}>
                {mg.primaryMetric}
              </div>
              <div style={{ fontSize: 20, fontWeight: 700, color: textMuted }}>
                {mg.primaryLabel && mg.primaryLabel.toUpperCase() !== "METRIC" ? mg.primaryLabel : (scene.badgeTag || "")}
              </div>
            </div>
          </div>
        );
      }

      case "timeline_arc_engine": {
        const rawSteps =
          scene.visualItems && scene.visualItems.length >= 2
            ? scene.visualItems.slice(0, 4)
            : [mg.primaryLabel || "START", mg.primaryMetric || "PEAK", mg.secondaryMetric || "LEGACY"];
        const seenStepKeys = new Set<string>();
        const steps = rawSteps.filter((s) => {
          const norm = String(s || "").trim().toUpperCase();
          if (!norm || seenStepKeys.has(norm)) return false;
          seenStepKeys.add(norm);
          return true;
        });
        return (
          <div style={{ display: "flex", flexDirection: "column", gap: 14, width: "100%" }}>
            {steps.map((st, idx) => {
              const sSp = spring({ frame: Math.max(0, frame - 6 - idx * 5), fps, config: { damping: 14 } });
              return (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 14,
                    padding: "12px 18px",
                    borderRadius: 14,
                    background: innerBg,
                    borderLeft: `5px solid ${fxColor}`,
                    opacity: sSp,
                    transform: `translateX(${interpolate(sSp, [0, 1], [-24, 0])}px)`,
                  }}
                >
                  <div style={{ width: 28, height: 28, borderRadius: 999, background: fxColor, color: "#0B1020", fontWeight: 900, fontSize: 16, display: "flex", alignItems: "center", justifyContent: "center" }}>
                    {idx + 1}
                  </div>
                  <div style={{ fontSize: 22, fontWeight: 800, color: textPrimary }}>{st}</div>
                </div>
              );
            })}
          </div>
        );
      }

      case "news_fact_cutout_engine": {
        const clipPoints =
          scene.visualItems && scene.visualItems.length > 0
            ? scene.visualItems.slice(0, 3)
            : points.slice(0, 3).map((p) =>
                p.label && !p.display.toUpperCase().includes(p.label.toUpperCase())
                  ? `${p.display} ${p.label}`
                  : p.display
              );
        return (
          <div
            style={{
              width: "100%",
              background: "#FAF6EE",
              color: "#111827",
              borderRadius: 12,
              padding: "22px 24px",
              boxShadow: "0 22px 46px rgba(0,0,0,0.52)",
              transform: `rotate(${interpolate(progress, [0, 1], [-4, -1.2])}deg)`,
              borderTop: `6px solid ${fxColor}`,
              position: "relative",
              display: "flex",
              flexDirection: "column",
              gap: 12,
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "2px solid #E5DFD3", paddingBottom: 8 }}>
              <span style={{ fontSize: 14, fontWeight: 900, letterSpacing: 2.2, color: "#B91C1C" }}>
                {(scene.stampText || "VERIFIED FACT CLIPPING").toUpperCase().slice(0, 26)}
              </span>
              <span style={{ fontSize: 13, fontWeight: 800, color: "#64748B" }}>
                ZERO NOISE DESK
              </span>
            </div>
            <div style={{ fontSize: 32, fontWeight: 900, lineHeight: 1.15, color: "#0F172A" }}>
              <span style={{ background: `${fxColor}66`, padding: "2px 8px", borderRadius: 4 }}>
                {mg.primaryMetric}
              </span>{" "}
              {scene.onScreenText}
            </div>
            {clipPoints.length > 0 ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 4 }}>
                {clipPoints.map((pt, idx) => (
                  <div
                    key={idx}
                    style={{
                      fontSize: 19,
                      fontWeight: 800,
                      color: "#1E293B",
                      display: "flex",
                      alignItems: "center",
                      gap: 10,
                    }}
                  >
                    <span style={{ color: "#B91C1C", fontWeight: 900 }}>▸</span>
                    <span>{pt}</span>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        );
      }

      case "verdict_stamp_engine": {
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 16, textAlign: "center", width: "100%" }}>
            <div
              style={{
                padding: "8px 22px",
                borderRadius: 10,
                border: `3px solid ${fxColor}`,
                color: fxColor,
                fontSize: 22,
                fontWeight: 900,
                letterSpacing: 3,
                transform: `rotate(-3deg) scale(${0.92 + 0.08 * pulse})`,
              }}
            >
              {(scene.stampText || mg.presetName).toUpperCase().slice(0, 24)}
            </div>
            <div style={{ fontSize: 44, fontWeight: 900, color: textPrimary, lineHeight: 1.1 }}>
              {mg.primaryMetric}
            </div>
            <div style={{ fontSize: 20, fontWeight: 700, color: textMuted }}>{scene.onScreenText}</div>
          </div>
        );
      }

      case "checklist_rank_engine": {
        const items =
          scene.visualItems && scene.visualItems.length > 0
            ? scene.visualItems.slice(0, 4)
            : points.map((p) => `${p.label}: ${p.display}`);
        return (
          <div style={{ display: "flex", flexDirection: "column", gap: 12, width: "100%" }}>
            {items.map((item, idx) => {
              const cSp = spring({ frame: Math.max(0, frame - 6 - idx * 5), fps, config: { damping: 14 } });
              return (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 14,
                    padding: "13px 18px",
                    borderRadius: 14,
                    background: innerBg,
                    border: `1.5px solid ${idx === 0 ? fxColor : borderCol}`,
                    transform: `scale(${cSp})`,
                  }}
                >
                  <div style={{ fontSize: 22, fontWeight: 900, color: fxColor }}>#{idx + 1}</div>
                  <div style={{ fontSize: 22, fontWeight: 800, color: textPrimary }}>{item}</div>
                </div>
              );
            })}
          </div>
        );
      }

      case "milestone_grid_engine": {
        const rawNum = parseInt(String(mg.primaryMetric || "").replace(/[^0-9]/g, ""), 10);
        const totalCells = Number.isFinite(rawNum) && rawNum > 1 ? Math.min(48, Math.max(7, rawNum)) : 24;
        const filledCount = Math.max(1, Math.round(totalCells * progress));
        const cols = totalCells <= 10 ? totalCells : totalCells <= 24 ? 8 : 12;
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 18, width: "100%" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
              <span style={{ fontSize: 68, fontWeight: 900, color: fxColor, lineHeight: 1, fontFamily: "Georgia, serif" }}>
                {mg.primaryMetric}
              </span>
              <span style={{ fontSize: 22, fontWeight: 700, color: textPrimary, fontStyle: "italic", fontFamily: "Georgia, serif" }}>
                {(mg.primaryLabel || "MILESTONE").slice(0, 22)}
              </span>
            </div>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: `repeat(${cols}, 1fr)`,
                gap: 8,
                width: "100%",
                padding: "16px 18px",
                borderRadius: 18,
                background: innerBg,
                border: `1.5px solid ${borderCol}`,
              }}
            >
              {Array.from({ length: totalCells }).map((_, idx) => {
                const active = idx < filledCount;
                return (
                  <div
                    key={idx}
                    style={{
                      height: totalCells <= 12 ? 38 : 24,
                      borderRadius: 5,
                      background: active ? fxColor : "rgba(148,163,184,0.16)",
                      boxShadow: active ? `0 0 10px ${fxColor}55` : "none",
                      transition: "all 0.15s ease",
                    }}
                  />
                );
              })}
            </div>
          </div>
        );
      }

      case "legend_strikethrough_engine": {
        const items = (scene.visualItems && scene.visualItems.length >= 2)
          ? scene.visualItems.slice(0, 3)
          : (points.length >= 2 ? points.slice(0, 3).map((p) => p.display) : [mg.primaryMetric, mg.secondaryMetric || "THE REST"].filter(Boolean));
        return (
          <div style={{ display: "flex", flexDirection: "column", gap: 16, width: "100%", padding: "8px 10px" }}>
            {items.map((lbl, idx) => {
              const strikeProg = Math.min(1, Math.max(0, (progress * 1.4) - idx * 0.22));
              return (
                <div key={idx} style={{ position: "relative", display: "inline-flex", alignItems: "center", padding: "6px 0" }}>
                  <span
                    style={{
                      fontSize: 44,
                      fontWeight: 900,
                      color: textPrimary,
                      fontFamily: "Georgia, serif",
                      opacity: strikeProg > 0.7 ? 0.52 : 1,
                    }}
                  >
                    {String(lbl).slice(0, 26)}
                  </span>
                  <svg
                    width="100%"
                    height="14"
                    viewBox="0 0 420 14"
                    preserveAspectRatio="none"
                    style={{ position: "absolute", left: 0, top: "50%", transform: "translateY(-50%)", pointerEvents: "none" }}
                  >
                    <path
                      d="M 4 8 Q 210 2 416 9"
                      fill="none"
                      stroke={fxColor}
                      strokeWidth="6"
                      strokeLinecap="round"
                      strokeDasharray={420}
                      strokeDashoffset={420 * (1 - strikeProg)}
                    />
                  </svg>
                </div>
              );
            })}
            <div style={{ marginTop: 6, fontSize: 24, fontWeight: 800, color: fxColor, fontStyle: "italic", fontFamily: "Georgia, serif" }}>
              {(mg.primaryLabel && mg.primaryLabel.toUpperCase() !== "METRIC") ? mg.primaryLabel : scene.onScreenText}
            </div>
          </div>
        );
      }

      case "filmstrip_sheet_engine": {
        const ringDash = 520;
        const ringOffset = ringDash * (1 - Math.min(1, progress * 1.25));
        return (
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 14,
              width: "100%",
              padding: "14px 16px",
              borderRadius: 16,
              background: "#0B0D12",
              border: `2px dashed ${fxColor}88`,
            }}
          >
            {photoUri ? (
              <div style={{ position: "relative", width: "100%", height: 265, borderRadius: 12, overflow: "hidden", border: `2px solid ${fxColor}55` }}>
                <Img src={photoUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 18%" }} />
                <svg width="100%" height="100%" viewBox="0 0 400 220" style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
                  <ellipse
                    cx="200"
                    cy="110"
                    rx="145"
                    ry="86"
                    fill="none"
                    stroke={fxColor}
                    strokeWidth="5"
                    strokeDasharray={ringDash}
                    strokeDashoffset={ringOffset}
                  />
                </svg>
              </div>
            ) : null}
            <div style={{ fontSize: 40, fontWeight: 900, color: "#FFFFFF", fontFamily: "Georgia, serif", textAlign: "center", lineHeight: 1.08 }}>
              {mg.primaryMetric}
            </div>
            <div style={{ fontSize: 20, fontWeight: 700, color: fxColor, letterSpacing: 1.5, textTransform: "uppercase" }}>
              {(scene.playerNameTag || mg.primaryLabel || "ICONIC ERA").slice(0, 28)}
            </div>
          </div>
        );
      }

      case "hero_kpi_engine":
      default: {
        return (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14, textAlign: "center", width: "100%" }}>
            {photoUri ? (
              <div
                style={{
                  width: "100%",
                  height: 255,
                  borderRadius: 18,
                  overflow: "hidden",
                  border: `2px solid ${fxColor}66`,
                  marginBottom: 4,
                }}
              >
                <Img src={photoUri} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "center 18%" }} />
              </div>
            ) : null}
            <div
              style={{
                fontSize: 72,
                fontWeight: 900,
                color: fxColor,
                lineHeight: 1,
                textShadow: `0 0 28px ${fxColor}55`,
                transform: `scale(${0.92 + 0.08 * progress})`,
              }}
            >
              {mg.primaryMetric}
            </div>
            <div style={{ fontSize: 24, fontWeight: 800, color: textPrimary, letterSpacing: 1.5 }}>
              {(mg.primaryLabel && mg.primaryLabel.toUpperCase() !== "METRIC" ? mg.primaryLabel : scene.badgeTag || mg.category).toUpperCase()}
            </div>
            {points.length > 1 ? (
              <div style={{ display: "flex", gap: 14, marginTop: 8, flexWrap: "wrap", justifyContent: "center" }}>
                {points.slice(1, 4).map((p, i) => (
                  <div
                    key={i}
                    style={{
                      padding: "10px 18px",
                      borderRadius: 14,
                      background: innerBg,
                      border: `1.5px solid ${borderCol}`,
                      fontSize: 20,
                      fontWeight: 800,
                      color: textPrimary,
                    }}
                  >
                    <span style={{ color: isLight ? "#0F172A" : fxColor }}>{p.display}</span>
                    {p.label && p.label.toUpperCase() !== "METRIC" && !p.display.toUpperCase().includes(p.label.toUpperCase()) ? (
                      <> <span style={{ color: textMuted, fontSize: 16 }}>{p.label}</span></>
                    ) : null}
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        );
      }
    }
  };

  return (
    <div
      style={{
        width: 680,
        padding: "28px 30px",
        borderRadius: 28,
        background: surfaceBg,
        border: `2px solid ${borderCol}`,
        boxShadow: `0 24px 60px rgba(0,0,0,0.45), 0 0 24px ${fxColor}22`,
        display: "flex",
        flexDirection: "column",
        gap: 20,
        ...entranceStyle,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div
          style={{
            padding: "6px 14px",
            borderRadius: 999,
            background: `${fxColor}22`,
            border: `1.5px solid ${fxColor}`,
            fontSize: 14,
            fontWeight: 900,
            letterSpacing: 1.8,
            color: fxColor,
          }}
        >
          {mg.category.replace("_", " ").toUpperCase()} • {mg.presetName.toUpperCase()}
        </div>
        {scene.playerNameTag ? (
          <div style={{ fontSize: 13, fontWeight: 800, color: textMuted, letterSpacing: 1.2 }}>
            {scene.playerNameTag.toUpperCase().slice(0, 22)}
          </div>
        ) : null}
      </div>

      {renderFamilyBody()}
    </div>
  );
};
