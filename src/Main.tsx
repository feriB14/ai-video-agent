import React from 'react';
import {
  AbsoluteFill, Audio, Sequence, interpolate,
  staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import { ComicFrame, PanelFrame, BubbleTag, ArrowSvg } from './motion/Comic';
import { BgmLayer } from './motion/BgmLayer';
import { GradeLayer, easeOutExpo, useFakeCamera } from './motion/primitives';
import { fontHeading, fontBody } from './fonts';
import type { MergedScene, Storyboard, Panel, Cue } from './types';

const W = 720, H = 1280;

function findCueFrame(captions: {startMs:number; text:string}[], trigger: string, fps: number): number | null {
  if (!trigger) return null;
  const t = trigger.toLowerCase().trim();
  if (!t) return null;
  for (const c of captions) {
    if (c.text.toLowerCase().includes(t)) return Math.round((c.startMs/1000) * fps);
  }
  return null;
}

function panelEnterFrame(cues: Cue[], panelId: string, captions: any[], fps: number, fallback: number): number {
  for (const cue of cues) {
    if (cue.target === panelId) {
      const f = findCueFrame(captions, cue.trigger, fps);
      if (f !== null) return f;
    }
  }
  return fallback;
}

const Captions: React.FC<{ captions: {startMs:number; endMs:number; text:string}[]; bodyFont: string }> = ({ captions, bodyFont }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const ms = (frame / fps) * 1000;
  const active = captions.find(c => ms >= c.startMs && ms < c.endMs);
  if (!active) return null;
  return (
    <div style={{
      position: 'absolute', bottom: 40, left: 40, right: 40,
      textAlign: 'center', color: 'white', fontFamily: bodyFont,
      fontSize: 30, fontWeight: 800, lineHeight: 1.3,
      textShadow: '0 3px 10px rgba(0,0,0,0.9)',
      padding: '10px 16px', background: 'rgba(0,0,0,0.6)', borderRadius: 12,
    }}>{active.text}</div>
  );
};

const LayoutSplash: React.FC<{scene: MergedScene; characters: any[]; bodyFont: string; headFont: string}> = ({scene, characters, bodyFont, headFont}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const titleP = interpolate(frame, [0, 14], [0, 1], {extrapolateRight: 'clamp', easing: easeOutExpo});
  const p0 = scene.panels[0];
  const enterFrame = panelEnterFrame(scene.cues, p0.id, scene.captions, fps, 6);
  return (
    <>
      <div style={{
        position: 'absolute', top: 60, left: 40, right: 40,
        textAlign: 'center', color: 'white', fontFamily: headFont,
        fontSize: 88, fontWeight: 900, lineHeight: 1.05,
        opacity: titleP, transform: `translateY(${(1-titleP)*-30}px)`,
        textShadow: '0 4px 18px rgba(0,0,0,0.6)',
      }}>{scene.panels[0]?.text || ''}</div>
      <div style={{ position: 'absolute', top: 300, left: 60, right: 60, bottom: 260 }}>
        <PanelFrame panel={p0} enterAtFrame={enterFrame} sceneId={scene.id}
                    characters={characters} style={{ position:'absolute', inset:0 }} />
      </div>
      {scene.bubbles?.map((b, i) => (
        <BubbleTag key={i} text={b.text} showAtFrame={panelEnterFrame(scene.cues, b.target, scene.captions, fps, 20 + i*10)} style={b.style} />
      ))}
    </>
  );
};

const LayoutSplit: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const panels = scene.panels.slice(0, 2);
  const frames = panels.map((p, i) => panelEnterFrame(scene.cues, p.id, scene.captions, fps, i * 12));
  return (
    <>
      {panels.map((p, i) => {
        const top = 140 + i * 520;
        return (
          <div key={p.id} style={{ position:'absolute', top, left: 60, right: 60, height: 460 }}>
            <PanelFrame panel={p} enterAtFrame={frames[i]} sceneId={scene.id}
                        characters={characters} style={{ position:'absolute', inset:0 }} />
          </div>
        );
      })}
      {scene.bubbles?.map((b, i) => (
        <BubbleTag key={i} text={b.text} showAtFrame={panelEnterFrame(scene.cues, b.target, scene.captions, fps, 24 + i*10)} style={b.style} />
      ))}
    </>
  );
};

const LayoutFlow3: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const { fps } = useVideoConfig();
  const panels = scene.panels.slice(0, 3);
  return (
    <>
      {panels.map((p, i) => {
        const top = 120 + i * 360;
        const enter = panelEnterFrame(scene.cues, p.id, scene.captions, fps, i * 15);
        return (
          <div key={p.id} style={{ position:'absolute', top, left: 80, right: 80, height: 300 }}>
            <PanelFrame panel={{...p, text: `${i+1}. ${p.text || ''}`}} enterAtFrame={enter}
                        sceneId={scene.id} characters={characters} style={{ position:'absolute', inset:0 }} />
          </div>
        );
      })}
      {panels.length > 1 && (
        <ArrowSvg from={{x:360,y:420}} to={{x:360,y:480}} showAtFrame={panelEnterFrame(scene.cues, panels[1].id, scene.captions, fps, 15)} />
      )}
      {panels.length > 2 && (
        <ArrowSvg from={{x:360,y:780}} to={{x:360,y:840}} showAtFrame={panelEnterFrame(scene.cues, panels[2].id, scene.captions, fps, 30)} />
      )}
    </>
  );
};

const LayoutComicGrid: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const { fps } = useVideoConfig();
  const panels = scene.panels.slice(0, 4);
  const positions = [
    { top: 120, left: 60, width: 290, height: 380 },
    { top: 120, left: 370, width: 290, height: 380 },
    { top: 520, left: 60, width: 290, height: 380 },
    { top: 520, left: 370, width: 290, height: 380 },
  ];
  return (
    <>
      {panels.map((p, i) => (
        <div key={p.id} style={{ position:'absolute', ...positions[i] }}>
          <PanelFrame panel={p} enterAtFrame={panelEnterFrame(scene.cues, p.id, scene.captions, fps, i * 10)}
                      sceneId={scene.id} characters={characters} style={{ position:'absolute', inset:0 }} />
        </div>
      ))}
      {scene.bubbles?.map((b, i) => (
        <BubbleTag key={i} text={b.text} showAtFrame={panelEnterFrame(scene.cues, b.target, scene.captions, fps, 30 + i*8)} style={b.style} />
      ))}
    </>
  );
};

const LayoutStatBurst: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const { fps } = useVideoConfig();
  const p0 = scene.panels[0];
  return (
    <>
      <div style={{ position:'absolute', top: 200, left: 60, right: 60, bottom: 340 }}>
        <PanelFrame panel={p0} enterAtFrame={panelEnterFrame(scene.cues, p0.id, scene.captions, fps, 4)}
                    sceneId={scene.id} characters={characters} style={{ position:'absolute', inset:0 }} />
      </div>
    </>
  );
};

const LayoutCompare: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const { fps } = useVideoConfig();
  const panels = scene.panels.slice(0, 2);
  return (
    <>
      {panels.map((p, i) => {
        const top = 140 + i * 520;
        return (
          <div key={p.id} style={{ position:'absolute', top, left: 60, right: 60, height: 460 }}>
            <PanelFrame panel={{...p, text: `${i === 0 ? '❌ ' : '✅ '}${p.text || ''}`}}
                        enterAtFrame={panelEnterFrame(scene.cues, p.id, scene.captions, fps, i * 12)}
                        sceneId={scene.id} characters={characters} style={{ position:'absolute', inset:0 }} />
          </div>
        );
      })}
    </>
  );
};

const LayoutQuote: React.FC<{scene: MergedScene; headFont: string; bodyFont: string}> = ({scene, headFont, bodyFont}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = interpolate(frame, [0, 14], [0, 1], {extrapolateRight:'clamp', easing: easeOutExpo});
  const text = scene.panels[0]?.text || scene.body;
  return (
    <div style={{
      position: 'absolute', inset: 0, display: 'flex',
      alignItems: 'center', justifyContent: 'center', padding: 80,
      opacity: p, transform: `scale(${0.9 + 0.1*p})`,
    }}>
      <div style={{
        fontFamily: headFont, fontSize: 96, fontWeight: 900, color: 'white',
        textAlign: 'center', lineHeight: 1.15,
        textShadow: '0 6px 24px rgba(0,0,0,0.7)',
      }}>"{text}"</div>
    </div>
  );
};

const LayoutTimeline: React.FC<{scene: MergedScene; characters: any[]}> = ({scene, characters}) => {
  const { fps } = useVideoConfig();
  const panels = scene.panels.slice(0, 4);
  return (
    <>
      {panels.map((p, i) => {
        const top = 140 + i * 260;
        return (
          <div key={p.id} style={{ position:'absolute', top, left: 140, right: 60, height: 220 }}>
            <div style={{
              position: 'absolute', left: -100, top: 60, width: 60, height: 60,
              borderRadius: '50%', background: '#f59e0b', border: '6px solid #0a0a0a',
            }} />
            <div style={{
              position: 'absolute', left: -75, top: 118, width: 10, height: 260,
              background: '#0a0a0a',
            }} />
            <PanelFrame panel={p} enterAtFrame={panelEnterFrame(scene.cues, p.id, scene.captions, fps, i * 12)}
                        sceneId={scene.id} characters={characters} style={{ position:'absolute', inset:0 }} />
          </div>
        );
      })}
    </>
  );
};

const SceneView: React.FC<{scene: MergedScene; storyboard: Storyboard}> = ({scene, storyboard}) => {
  const frame = useCurrentFrame();
  const camera = useFakeCamera(0.8);
  const headFont = fontHeading(storyboard.heading_font);
  const bodyFont = fontBody(storyboard.body_font);
  const fadeOut = interpolate(frame, [scene.durationInFrames - 10, scene.durationInFrames], [1, 0], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});

  let layoutEl: React.ReactNode = null;
  const L = scene.layout;
  if (L === 'split-2')      layoutEl = <LayoutSplit    scene={scene} characters={storyboard.characters} />;
  else if (L === 'flow-3')  layoutEl = <LayoutFlow3    scene={scene} characters={storyboard.characters} />;
  else if (L === 'comic-grid') layoutEl = <LayoutComicGrid scene={scene} characters={storyboard.characters} />;
  else if (L === 'stat-burst') layoutEl = <LayoutStatBurst scene={scene} characters={storyboard.characters} />;
  else if (L === 'compare') layoutEl = <LayoutCompare  scene={scene} characters={storyboard.characters} />;
  else if (L === 'quote')   layoutEl = <LayoutQuote    scene={scene} headFont={headFont} bodyFont={bodyFont} />;
  else if (L === 'timeline') layoutEl = <LayoutTimeline scene={scene} characters={storyboard.characters} />;
  else layoutEl = <LayoutSplash scene={scene} characters={storyboard.characters} bodyFont={bodyFont} headFont={headFont} />;

  return (
    <AbsoluteFill style={{ opacity: fadeOut }}>
      <ComicFrame bg={scene.palette}>
        <AbsoluteFill style={camera}>{layoutEl}</AbsoluteFill>
      </ComicFrame>
      <Audio src={staticFile(scene.audio)} />
      <Captions captions={scene.captions} bodyFont={bodyFont} />
      <GradeLayer />
    </AbsoluteFill>
  );
};

export const Main: React.FC<{ scenes: MergedScene[]; storyboard: Storyboard }> = ({ scenes, storyboard }) => {
  let offset = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: 'black' }}>
      <BgmLayer />
      {scenes.map(s => {
        const from = offset; offset += s.durationInFrames;
        return (
          <Sequence key={s.id} from={from} durationInFrames={s.durationInFrames}>
            <SceneView scene={s} storyboard={storyboard} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
