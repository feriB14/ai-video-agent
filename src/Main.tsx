import React from 'react';
import {
  AbsoluteFill, Audio, Img, Sequence, interpolate,
  staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import { appleEntrance, easeOutExpo, GradeLayer, useFakeCamera } from './motion/primitives';

type Caption = { startMs: number; endMs: number; text: string };
type Scene = {
  id: number; title: string; body: string;
  palette: [string, string];
  audio: string; captions: Caption[]; durationInFrames: number;
};

const Captions: React.FC<{ captions: Caption[] }> = ({ captions }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const active = captions.find((c) => ms >= c.startMs && ms < c.endMs);
  if (!active) return null;
  return (
    <div style={{
      position: 'absolute', bottom: 90, left: 120, right: 120,
      textAlign: 'center', color: 'white', fontSize: 44, fontWeight: 700,
      lineHeight: 1.25, textShadow: '0 3px 12px rgba(0,0,0,0.85)',
      padding: '12px 24px', background: 'rgba(0,0,0,0.35)', borderRadius: 14,
    }}>{active.text}</div>
  );
};

const SceneView: React.FC<{ s: Scene }> = ({ s }) => {
  const frame = useCurrentFrame();
  const camera = useFakeCamera(1);

  const titleP = interpolate(frame, [0, 18], [0, 1], {
    extrapolateRight: 'clamp', easing: easeOutExpo,
  });
  const bodyP = interpolate(frame, [10, 30], [0, 1], {
    extrapolateRight: 'clamp', easing: easeOutExpo,
  });
  const titleStyle = appleEntrance(titleP);
  const bodyStyle  = appleEntrance(bodyP);

  const fadeOut = interpolate(
    frame, [s.durationInFrames - 12, s.durationInFrames], [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const imgSrc = staticFile(`images/scene-${String(s.id).padStart(2, '0')}.png`);

  return (
    <AbsoluteFill style={{ opacity: fadeOut }}>
      <AbsoluteFill style={{
        background: `linear-gradient(135deg, ${s.palette[0]}, ${s.palette[1]})`,
      }} />
      <AbsoluteFill style={camera}>
        <Img src={imgSrc}
          style={{ position: 'absolute', width: '100%', height: '100%',
                   objectFit: 'cover', opacity: 0.35 }}
          onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = 'none'; }} />
      </AbsoluteFill>
      <AbsoluteFill style={{
        display: 'flex', flexDirection: 'column',
        justifyContent: 'center', padding: 120, color: 'white',
      }}>
        <h1 style={{
          fontSize: 96, fontWeight: 900, lineHeight: 1.05, margin: 0,
          textShadow: '0 4px 20px rgba(0,0,0,0.5)', ...titleStyle,
        }}>{s.title}</h1>
        <p style={{
          fontSize: 40, marginTop: 28, maxWidth: 1400,
          textShadow: '0 2px 12px rgba(0,0,0,0.45)', ...bodyStyle,
        }}>{s.body}</p>
      </AbsoluteFill>
      <Audio src={staticFile(s.audio)} />
      <Captions captions={s.captions} />
      <GradeLayer />
    </AbsoluteFill>
  );
};

export const Main: React.FC<{ scenes: Scene[] }> = ({ scenes }) => {
  let offset = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: 'black' }}>
      {scenes.map((s) => {
        const from = offset; offset += s.durationInFrames;
        return (
          <Sequence key={s.id} from={from} durationInFrames={s.durationInFrames}>
            <SceneView s={s} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
