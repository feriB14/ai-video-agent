import React from 'react';
import { Audio, staticFile } from 'remotion';

export const BgmLayer: React.FC = () => (
  <Audio src={staticFile('bgm/loop.mp3')} volume={0.14} loop />
);
