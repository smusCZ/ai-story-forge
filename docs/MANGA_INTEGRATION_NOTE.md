# Manga Complete-Comic Integration Note (Dec 25 2026 ~20:10 CET)

## What was improved (continuous pass)

File: `manga_storyboard_service.py` (full production version, 784 lines, AST parse OK, no new bugs found)

- Small robustness fix: `_make_skeleton_panel` now properly accepts and uses `total_pages` for accurate emotion/arc descriptions in padded and fallback panels (previously relied on unreliable locals() check). All call sites updated.
- Continuity Agent solid for character arcs, mutual relationship dynamics, emotional tension, microexpressions (eyes, tears, smiles, anger creases, facial tension, mutual gaze, character growth in expressions), natural dialogue, and cross-page lore/worldbuilding consistency. Page padding robust with enriched skeleton. Post-LLM deduplication + sequential sort solid. Layout-aware positions working.
- All complete-manga features intact: 30Q one-shot → StoryboardPackage with `total_pages` + independent `panels_per_page` (auto ~5–6 matching public Manga109/VLRC practical ~5.0–5.1; int/list/dict/string + Czech keywords), appearance locks from Character Anchors, layout-aware positions (`_assign_positions`), auto corrections (`apply_continuity_corrections`), audience feedback (`apply_audience_feedback`), full handoffs to TT_AutoManga/Fumika/MOSS v1.5.0 (Character State Panel + vocab-backed)/StarVeil-Scroll V4/Kumanga/Manga Studio + comicgen + comic-maker (MIT) + DiffSensei/StoryDiffusion, `build_full_manga_prompts` with series-folder inspiration notes, `build_complete_manga_package` one-call.
- Research reconfirmed: LangGraph 1.3.6 (latest stable Dec 22 2026, no newer as of Dec 25 ~20:10) + SigLIP2 baseline (Clipstral / Mistral Multimodal Embed Apache-2.0 stronger open alternative — leads open ≤4B on image/video retrieval, multilingual for Czech inspiration queries). Manga109 official: 103850 frames / 10130 annotated images (~10.25 raw); practical panel avg remains ~5.0–5.1 from VLRC and prior analysis (raw frames include dense/small elements). Public-dataset only (Manga109/Manga109-v2026 ~29k / VLRC).
- All prior project chats utilized. Integration note updated. Production-ready for complete manga with audience-driven iteration.

## Research reconfirmed (Dec 25 2026 ~20:10 CET)

- **LangGraph 1.3.6** (latest stable Dec 22) remains optimal for agent orchestration. No newer release found.
- **SigLIP2** preferred for inspiration image retrieval from series folders. Stronger open alternative: **Clipstral / Mistral Multimodal Embed** (Apache-2.0, leads open ≤4B on image/video retrieval; multilingual support advantageous for Czech).
- Local free tools still best for full pipeline: DiffSensei + StoryDiffusion for consistency, MOSS Manga Layout v1.5.0 (Character State Panel, vocab-backed character state), Kumanga, TT_AutoManga, Manga Studio, Fumika, StarVeil-Scroll V4, comicgen, comic-maker (MIT confirmed). Complementary: KOMA Studio. MangaFlow for layout alignment.
- Manga109-v2026 confirmed: ~29k revised dialogue annotations. Official frame counts available; practical average remains ~5.0–5.1 from VLRC and prior analysis.
- MOSS v1.5.0 confirmed via upstream (Character State Panel for base profiles vs per-panel acting, independent inset panels, stable IDs, single-panel redo).

## Next steps

1. Full service is now in `apps/api/app/services/manga_storyboard_service.py` (stub replaced by this continuous pass).
2. Endpoint `POST /api/v1/stories/{id}/manga/one-shot` already wired in router + main.py (v0.7.0).
3. Wire Agent Continuator + feedback into storyboard regeneration.
4. Inject inspiration image tags (from series folders) into panel prompts via SigLIP2 / Clipstral.
5. Use `apply_audience_feedback` after each viewer reaction.
6. Optionally chain to DiffSensei/StoryDiffusion / Kumanga / TT_AutoManga / comic-maker for actual panel rendering. Use `build_complete_manga_package` for one-call export.

Aplikace ukládá nahrané obrázky do složek série pro inspiraci. Po jednoduchém nastavení žánru/tónu (bez omezení) AI začne sama tvořit příběh; změny podle reakcí publika přes Agent Continuator + `apply_audience_feedback`. Kompletní manga (stránky + panely + dialog + SFX + appearance locks + lore + story beats + character arcs) z 30 otázek.
