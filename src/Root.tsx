import React from 'react';
import { Composition } from 'remotion';
import { Main } from './Main';
import manifest from './generated/voice-manifest.json';
import storyboard from '../public/storyboard.json';

const FPS = 30;
const HANDLE_SEC = 0.4;

type Caption = { startMs: number; endMs: number; text: string };
type StoryScene = {
  id: number; duration: number; title: string; body: string;
  image_prompt: string; palette: [string, string]; transition: string;
};
type VoiceScene = {
  id: number; audio: string; durationSec: number;
  captions: Caption[]; source: string;
};
type MergedScene = StoryScene & {
  audio: string; durationSec: number;
  captions: Caption[]; durationInFrames: number;
};

function buildScenes(): MergedScene[] {
  const sbScenes = (storyboard.scenes as StoryScene[]) || [];
  const vScenes  = (manifest.scenes as VoiceScene[]) || [];
  const vMap = new Map(vScenes.map((v) => [v.id, v]));
  return sbScenes.map((s) => {
    const v = vMap.get(s.id);
    const dur = v?.durationSec ?? s.duration ?? 3;
    return {
      ...s,
      audio: v?.audio ?? `audio/scene-${String(s.id).padStart(2, '0')}.mp3`,
      durationSec: dur,
      captions: v?.captions ?? [],
      durationInFrames: Math.max(1, Math.ceil((dur + HANDLE_SEC) * FPS)),
    };
  });
}

const initialScenes = buildScenes();
const initialTotal = initialScenes.reduce((a, s) => a + s.durationInFrames, 0);

export const Root: React.FC = () => (
  <Composition
    id="Main"
    component={Main}
    fps={FPS}
    width={1920}
    height={1080}
    defaultProps={{ scenes: initialScenes }}
    durationInFrames={Math.max(1, initialTotal)}
    calculateMetadata={({ props }) => {
      const scenes = (props.scenes as MergedScene[]).map((s) => ({
        ...s,
        durationInFrames: Math.max(1, Math.ceil((s.durationSec + HANDLE_SEC) * FPS)),
      }));
      const total = scenes.reduce((a, s) => a + s.durationInFrames, 0);
      return { durationInFrames: Math.max(1, total), props: { ...props, scenes } };
    }}
  />
);
