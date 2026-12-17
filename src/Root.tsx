import React from 'react';
import { Composition } from 'remotion';
import { Main } from './Main';
import manifest from './generated/voice-manifest.json';
import storyboard from '../public/storyboard.json';
import type { MergedScene, StoryScene, VoiceScene } from './types';

const FPS = 30;
const HANDLE_SEC = 0.4;

function buildScenes(): MergedScene[] {
  const sb = (storyboard.scenes as StoryScene[]) || [];
  const vm = (manifest.scenes as VoiceScene[]) || [];
  const vMap = new Map(vm.map(v => [v.id, v]));
  return sb.map(s => {
    const v = vMap.get(s.id);
    const dur = v?.durationSec ?? s.duration ?? 3;
    return {
      ...s,
      audio: v?.audio ?? `audio/scene-${String(s.id).padStart(2,'0')}.mp3`,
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
    width={720}
    height={1280}
    defaultProps={{
      scenes: initialScenes,
      storyboard: storyboard as any,
    }}
    durationInFrames={Math.max(1, initialTotal)}
    calculateMetadata={({ props }) => {
      const scenes = (props.scenes as MergedScene[]).map(s => ({
        ...s,
        durationInFrames: Math.max(1, Math.ceil((s.durationSec + HANDLE_SEC) * FPS)),
      }));
      const total = scenes.reduce((a, s) => a + s.durationInFrames, 0);
      return { durationInFrames: Math.max(1, total), props: { ...props, scenes } };
    }}
  />
);
