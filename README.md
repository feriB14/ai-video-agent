# AI Video Agent

Pipeline: Judul → Storyboard (Gemini) → TTS (edge-tts) → Gambar (HF/AI Horde)
→ Render (Remotion di GitHub Actions) → MP4 artifact.

## Trigger
    gh workflow run render.yml -f topic="AI 2025" -f duration=30
    gh run watch
    gh run download

## Secrets
- GEMINI_API_KEY (wajib)
- GROQ_API_KEY (opsional, fallback LLM)
- HF_TOKEN (opsional, image gen)
- AI_HORDE_KEY (opsional, fallback image)
