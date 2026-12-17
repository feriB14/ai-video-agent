import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';

export const easeOutExpo    = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOutQuart = Easing.bezier(0.76, 0, 0.24, 1);

export function appleEntrance(progress: number): React.CSSProperties {
  const p = Math.max(0, Math.min(1, progress));
  const opacity = interpolate(p, [0, 0.6, 1], [0, 1, 1]);
  const scale   = interpolate(p, [0, 1], [1.35, 1]);
  const blur    = interpolate(p, [0, 0.5, 1], [18, 4, 0]);
  return { opacity, transform: `scale(${scale})`, filter: `blur(${blur}px)` };
}

export function useFakeCamera(intensity = 1): React.CSSProperties {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const scale = 1 + 0.015 * intensity * Math.sin(t * 0.5);
  return { transform: `scale(${scale})` };
}

export const GradeLayer: React.FC = () => (
  <AbsoluteFill style={{
    pointerEvents: 'none',
    background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.35) 100%)',
  }} />
);
