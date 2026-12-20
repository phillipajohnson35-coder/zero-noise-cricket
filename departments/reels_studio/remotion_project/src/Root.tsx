import React from "react";
import { Composition } from "remotion";
import { ZeroNoiseReel, ZeroNoiseReelProps } from "./ZeroNoiseReel";

const defaultProps: ZeroNoiseReelProps = {
  eyebrow: "ZERO NOISE REEL",
  themeAccent: "#F5B800",
  totalFrames: 300,
  fps: 30,
  scenes: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ZeroNoiseReel"
      component={ZeroNoiseReel}
      durationInFrames={300}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(90, props.totalFrames || 300),
        fps: props.fps || 30,
      })}
    />
  );
};
