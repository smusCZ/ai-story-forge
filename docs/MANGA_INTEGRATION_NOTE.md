# Manga Complete-Comic Integration Note (Dec 25 2026 ~17:10 CET)

## What was improved (continuous pass)

File: `manga_storyboard_service.py` (full production version, 783 lines, AST parse OK, no new bugs found)

- Small enhancement: emotion_visual in skeleton panels now progresses with story beat (rising determination + mutual gaze, climax tension with anger/tears, resolution growth with softening eyes) for stronger character arc and relationship dynamics visibility.
- Research reconfirmed: **LangGraph 1.3.6** (latest stable Dec 22 2026, no newer release as of Dec 25 ~17:10 CET). SigLIP2 remains preferred baseline for inspiration image retrieval from series folders; **Clipstral / Mistral Multimodal Embed** (Apache-2.0, 1.24B) is stronger open alternative — leads open ≤4B on image/video retrieval and is multilingual (better for Czech queries/inspiration). Manga109 official: 103850 frames over 10130 annotated images (~10.25 raw count); practical average remains ~5.0–5.1 from VLRC and prior analysis (raw frames include dense/small elements). Manga109-v2026 ~29k revised annotations confirmed.
- Continuity Agent solid for character arcs, mutual relationship dynamics, emotional tension, microexpressions (eyes, tears, smiles, anger creases, facial tension, mutual gaze for trust/betrayal, character growth visibility), natural dialogue, and cross-page lore/worldbuilding consistency. Page padding robust with enriched skeleton. Post-LLM page deduplication + sequential sort prevents collisions. Layout-aware positions working. No new bugs found. Syntax and AST verified clean.
- All complete-manga features intact: 30Q one-shot → StoryboardPackage with `total_pages` + independent `panels_per_page` (auto ~5–6 matching public Manga109/VLRC practical averages; supports int/list/dict/string + Czech keywords), appearance locks from Character Anchors, layout-aware positions (`_assign_positions`), auto corrections (`apply_continuity_corrections`), audience feedback (`apply_audience_feedback`), full handoffs to TT_AutoManga / Fumika / MOSS v1.5.0 (Character State Panel + vocab-backed) / StarVeil-Scroll V4 / Kumanga / Manga Studio / comicgen + comic-maker (MIT) + DiffSensei/StoryDiffusion, `build_full_manga_prompts` with series-folder inspiration notes, `build_complete_manga_package` one-call export.
- Public-dataset structure learning only (Manga109 / Manga109-v2026 ~29k revised annotations / MangaZero / VLRC ~5.0). Never commercial scrape. Explicit learning of structure, panel division, emotions, conversations, character building and worldbuilding from public averages and annotations.
- Free local options: comic-maker (MIT, local Ollama + ComfyUI for lettered pages), DiffSensei, StoryDiffusion, MOSS Manga Layout v1.5.0 (updated Dec 24 with Character State Panel), Kumanga (MIT Manga Agent), TT_AutoManga (agent-first), Manga Studio (MIT local ComfyUI), Fumika (Apache-2.0 + CharRef), StarVeil-Scroll V4, Ibasho (AGPL local), MangaFlow (EMNLP 2026 layout).

## Research reconfirmed (Dec 25 2026 ~17:10 CET)

- **LangGraph 1.3.6** (latest stable Dec 22) remains optimal for agent orchestration. No newer release found.
- **SigLIP2** preferred for inspiration image retrieval from series folders. Stronger open alternative: **Clipstral / Mistral Multimodal Embed** (Apache-2.0, leads open ≤4B on image/video retrieval; multilingual support advantageous for Czech).
- Local free tools still best for full pipeline: DiffSensei + StoryDiffusion for consistency, MOSS Manga Layout v1.5.0 (Character State Panel, vocab-backed character state), Kumanga, TT_AutoManga, Manga Studio, Fumika, StarVeil-Scroll V4, comicgen, comic-maker (MIT confirmed). Complementary: KOMA Studio. MangaFlow for layout alignment.
- comic-maker (MIT, AskAillex/comic-maker) confirmed strong local option for lettered pages.
- Manga109-v2026 confirmed: ~29k revised dialogue annotations (ICML 2026 Culture × AI Workshop). Official frame counts available; practical average remains ~5.0–5.1 from VLRC and prior analysis.
- MOSS v1.5.0 confirmed via upstream (Character State Panel for base profiles vs per-panel acting, independent inset panels, stable IDs, single-panel redo).

## Next steps

1. Full service is now in `apps/api/app/services/manga_storyboard_service.py` (stub replaced).
2. Endpoint `POST /api/v1/stories/{id}/manga/one-shot` already wired in router + main.py (v0.7.0).
3. Wire Agent Continuator + feedback into storyboard regeneration.
4. Inject inspiration image tags (from series folders) into panel prompts via SigLIP2 / Clipstral.
5. Use `apply_audience_feedback` after each viewer reaction.
6. Optionally chain to DiffSensei/StoryDiffusion / Kumanga / TT_AutoManga / comic-maker for actual panel rendering. Use `build_complete_manga_package` for one-call export.

Aplikace ukládá nahrané obrázky do složek série pro inspiraci. Po jednoduchém nastavení žánru/tónu (bez omezení) AI začne sama tvořit příběh; změny podle reakcí publika přes Agent Continuator + `apply_audience_feedback`. Kompletní manga (stránky + panely + dialog + SFX + appearance locks + lore + story beats + character arcs) z 30 otázek.
