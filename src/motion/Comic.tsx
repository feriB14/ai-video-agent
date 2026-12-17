import React from 'react';
import { Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring } from 'remotion';
import type { Panel, Character, Bubble, Conn } from '../types';
import { appleEntrance, easeOutExpo } from './primitives';

const INK = '#0a0a0a';
const PAPER = '#fafafa';

export const ComicFrame: React.FC<{children: React.ReactNode; bg?: [string,string]}> = ({ children, bg }) => {
  const palette = bg || ['#0f172a','#1e293b'];
  return (
    <div style={{
      position: 'absolute', inset: 0,
      background: `linear-gradient(135deg, ${palette[0]}, ${palette[1]})`,
    }}>
      {/* halftone dots overlay */}
      <div style={{
        position: 'absolute', inset: 0, opacity: 0.15,
        backgroundImage: 'radial-gradient(circle, rgba(255,255,255,0.9) 1.5px, transparent 2px)',
        backgroundSize: '14px 14px',
      }} />
      {children}
    </div>
  );
};

export const PanelFrame: React.FC<{
  panel: Panel;
  enterAtFrame: number;
  sceneId: number;
  characters: Character[];
  style?: React.CSSProperties;
}> = ({ panel, enterAtFrame, sceneId, characters, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rel = frame - enterAtFrame;
  const enterP = rel <= 0 ? 0 : Math.min(1, rel / 14);
  const enterStyle = appleEntrance(enterP);

  let content: React.ReactNode = null;
  if (panel.type === 'character' && panel.character_id) {
    const c = characters.find(x => x.id === panel.character_id);
    const imgPath = `images/char-${panel.character_id}.png`;
    content = (
      <div style={{ position: 'relative', width: '100%', height: '100%' }}>
        <Img src={staticFile(imgPath)}
          style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          onError={(e)=>{(e.currentTarget as HTMLImageElement).style.display='none';}} />
        <div style={{
          position: 'absolute', inset: 0, display: 'flex',
          alignItems: 'center', justifyContent: 'center',
          fontSize: 220,
        }}>{c?.emoji_fallback || '🧑'}</div>
        {c && (
          <div style={{
            position: 'absolute', bottom: 8, left: 8, right: 8,
            background: 'rgba(0,0,0,0.75)', color: 'white',
            fontSize: 26, fontWeight: 900, padding: '6px 12px',
            borderRadius: 8, textAlign: 'center',
          }}>{c.name}</div>
        )}
      </div>
    );
  } else if (panel.type === 'stat') {
    const target = parseFloat(panel.value || '0') || 0;
    const counterP = Math.min(1, Math.max(0, (rel - 6) / 30));
    const value = Math.round(target * counterP);
    content = (
      <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', height:'100%', color:'white', padding: 24 }}>
        <div style={{ fontSize: 160, fontWeight: 900, lineHeight: 1 }}>{value}{panel.value?.replace(/[0-9.]/g,'')}</div>
        <div style={{ fontSize: 32, fontWeight: 700, marginTop: 12, opacity: 0.9, textAlign:'center' }}>{panel.label || panel.text || ''}</div>
      </div>
    );
  } else if (panel.type === 'icon') {
    content = (
      <div style={{ display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', height:'100%', color:'white', padding: 20 }}>
        <div style={{ fontSize: 180, lineHeight: 1 }}>{panel.icon || '💡'}</div>
        {panel.text && <div style={{ fontSize: 32, fontWeight: 800, marginTop: 8, textAlign:'center' }}>{panel.text}</div>}
      </div>
    );
  } else if (panel.type === 'image-card' || panel.type === 'scene-bg') {
    const imgPath = `images/scene-${String(sceneId).padStart(2,'0')}-panel-${panel.id}.png`;
    content = (
      <div style={{ position:'relative', width:'100%', height:'100%' }}>
        <Img src={staticFile(imgPath)}
          style={{ width:'100%', height:'100%', objectFit:'cover' }}
          onError={(e)=>{(e.currentTarget as HTMLImageElement).style.display='none';}} />
        {panel.text && (
          <div style={{
            position: 'absolute', bottom: 0, left: 0, right: 0,
            background: 'rgba(0,0,0,0.6)', color:'white',
            padding: 16, fontSize: 30, fontWeight: 800, textAlign:'center',
          }}>{panel.text}</div>
        )}
      </div>
    );
  } else {
    content = (
      <div style={{ display:'flex', alignItems:'center', justifyContent:'center', height:'100%', color:'white', padding: 24, textAlign:'center' }}>
        <div style={{ fontSize: 44, fontWeight: 900, lineHeight: 1.1 }}>{panel.text || ''}</div>
      </div>
    );
  }

  return (
    <div style={{
      position: 'relative',
      border: `6px solid ${INK}`,
      borderRadius: 20,
      overflow: 'hidden',
      background: 'rgba(255,255,255,0.06)',
      boxShadow: `8px 8px 0 ${INK}`,
      ...style,
      ...enterStyle,
    }}>
      {content}
    </div>
  );
};

export const BubbleTag: React.FC<{ text: string; showAtFrame: number; style?: string }> = ({ text, showAtFrame, style }) => {
  const frame = useCurrentFrame();
  const rel = frame - showAtFrame;
  if (rel <= 0) return null;
  const p = Math.min(1, rel / 10);
  const s = appleEntrance(p);
  const bg = style === 'shout' ? '#fef08a' : style === 'thought' ? '#e0e7ff' : PAPER;
  return (
    <div style={{
      position: 'absolute', top: 20, left: 20, right: 20,
      background: bg, color: INK, padding: '16px 20px',
      borderRadius: 24, border: `4px solid ${INK}`,
      fontSize: 30, fontWeight: 900, textAlign: 'center',
      boxShadow: `4px 4px 0 ${INK}`,
      ...s,
    }}>{text}</div>
  );
};

export const ArrowSvg: React.FC<{ from: {x:number,y:number}; to:{x:number,y:number}; showAtFrame: number }> = ({ from, to, showAtFrame }) => {
  const frame = useCurrentFrame();
  const rel = frame - showAtFrame;
  if (rel <= 0) return null;
  const p = Math.min(1, rel / 20);
  const dx = to.x - from.x, dy = to.y - from.y;
  const len = Math.hypot(dx, dy);
  const midX = (from.x + to.x) / 2, midY = (from.y + to.y) / 2 - 60;
  const path = `M ${from.x} ${from.y} Q ${midX} ${midY} ${to.x} ${to.y}`;
  return (
    <svg style={{ position: 'absolute', inset: 0, pointerEvents:'none' }} width="100%" height="100%">
      <path d={path} fill="none" stroke="#f59e0b" strokeWidth={8}
            strokeDasharray={len*1.5} strokeDashoffset={len*1.5*(1-p)} strokeLinecap="round" />
    </svg>
  );
};
