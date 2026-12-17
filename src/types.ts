export type Caption = { startMs: number; endMs: number; text: string };
export type Character = {
  id: string; name: string; role: string;
  visual_prompt: string; emoji_fallback: string;
};
export type Panel = {
  id: string; type: string;
  character_id?: string; icon?: string; text?: string;
  value?: string; label?: string; image_prompt?: string;
  needs_ai_image?: boolean;
};
export type Bubble    = { target: string; text: string; style: string };
export type Conn      = { from: string; to: string; style: string };
export type Cue       = { trigger: string; action: string; target: string };
export type StoryScene = {
  id: number; duration: number; layout: string;
  vo: string; body: string; palette: [string,string];
  panels: Panel[]; bubbles: Bubble[]; connections: Conn[]; cues: Cue[];
};
export type VoiceScene = {
  id: number; audio: string; durationSec: number;
  captions: Caption[]; source: string;
};
export type MergedScene = StoryScene & {
  audio: string; durationSec: number;
  captions: Caption[]; durationInFrames: number;
};
export type Storyboard = {
  title: string; palette_base: [string,string];
  heading_font: string; body_font: string; bgm_mood: string;
  characters: Character[]; scenes: StoryScene[];
};
