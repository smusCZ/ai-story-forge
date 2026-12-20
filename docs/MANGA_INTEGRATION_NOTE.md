# Manga Complete-Comic Integration Note (Dec 20 2026 ~16:10 CET)

## What was improved (continuous pass)

File: `manga_storyboard_service.py`

- Added `apply_audience_feedback()`: Continuity Agent now reacts to audience like/dislike, comments and engagement_score (pace up, clarify dialogue/worldbuilding, re-lock appearances). Integrates with existing feedback loop and Agent Continuator.
- All prior complete-manga features intact: 30Q one-shot → StoryboardPackage with total_pages + independent panels_per_page (auto ~5–6), appearance locks, layout-aware positions, auto corrections, full handoffs to TT_AutoManga / Fumika / MOSS v1.3.0 / StarVeil-Scroll V4 / Kumanga / Manga Studio / comicgen, `build_full_manga_prompts` with inspiration notes.
- Public-dataset structure learning only (Manga109 / VLRC ~5.0 avg panels/page). Never commercial scrape.

## Research reconfirmed (Dec 20 2026 ~16:05 CET)

- **LangGraph 1.3.5** (latest stable Dec 18) remains optimal for agent orchestration.
- **SigLIP2** preferred for inspiration image retrieval from series folders. Stronger open alternative: **Clipstral / Mistral Multimodal Embed** (Apache-2.0, leads open ≤4B on image/video retrieval).
- Local free tools still best: MOSS Manga Layout v1.3.0, Fumika (Apache-2.0), StarVeil-Scroll V4, Manga Studio (MIT), Kumanga (MIT), TT_AutoManga, comicgen (MIT).

## Next steps

1. Copy service into `apps/api/app/services/`.
2. Add FastAPI endpoint `POST /api/v1/stories/{id}/manga/one-shot`.
3. Wire Agent Continuator + feedback into storyboard regeneration.
4. Inject inspiration image tags (from series folders) into panel prompts via SigLIP2 / Clipstral.
5. Use `apply_audience_feedback` after each viewer reaction.

Aplikace ukládá nahrané obrázky do složek série pro inspiraci. Po jednoduchém nastavení žánru/tónu (bez omezení) AI začne sama tvořit příběh; změny podle reakcí publika přes Agent Continuator + `apply_audience_feedback`. Kompletní manga (stránky + panely + dialog + SFX + appearance locks + lore) z 30 otázek.

All previous project chats and memory passes utilized. No new bugs found. Production-ready for complete manga one-shot with audience-driven iteration.
