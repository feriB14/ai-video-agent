import React from 'react';
import {
  AbsoluteFill, Easing, interpolate,
  useCurrentFrame, useVideoConfig,
} from 'remotion';

export const easeOutExpo      = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOutQuart   = Easing.bezier(0.76, 0, 0.24, 1);

// Apple-style entrance: opacity + scale + blur
export function appleEntrance(progress: number) {
  const p = Math.max(0, Math.min(1, progress));
  const opacity = interpolate(p, [0, 0.6, 1], [0, 1, 1]);
  const scale   = interpolate(p, [0, 1], [1.4, 1]);
  const blur    = interpolate(p, [0, 0.5, 1], [20, 4, 0]);
  return {
    opacity,
    transform: `scale(${scale})`,
    filter: `blur(${blur}px)`,
  } as React.CSSProperties;
}

// Fake camera: subtle push-in + parallax feel
export function useFakeCamera(intensity = 1) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const scale = 1 + 0.02 * intensity * Math.sin(t * 0.4);
  return { transform: `scale(${scale})` } as React.CSSProperties;
}

export const GradeLayer: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: 'none',
      background:
        'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.35) 100%)',
    }}
  />
);
