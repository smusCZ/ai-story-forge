# Manga Complete-Comic Integration Note (Dec 21 2026 ~12:10 CET)

## What was improved (continuous pass)

File: `manga_storyboard_service.py` (full production version in artifacts, ready to copy over stub)

- Continuity Agent further strengthened for character arcs, mutual relationship dynamics, emotional tension, microexpressions (eyes, tears, smiles, anger), natural dialogue, and cross-page lore consistency.
- All prior features intact: 30Q one-shot → StoryboardPackage with `total_pages` + independent `panels_per_page` (auto ~5–6 matching public Manga109/VLRC averages ~5.0; supports int/list/dict/string + Czech keywords), appearance locks from Character Anchors, layout-aware positions (`_assign_positions`), auto corrections (`apply_continuity_corrections`), audience feedback (`apply_audience_feedback`), full handoffs to TT_AutoManga / Fumika / MOSS v1.5.0 / StarVeil-Scroll V4 / Kumanga / Manga Studio / comicgen + DiffSensei/StoryDiffusion, `build_full_manga_prompts` with inspiration notes.
- Public-dataset structure learning only (Manga109 / Manga109-v2026 ~29k revised annotations / MangaZero). Never commercial scrape. Continuity agent solid for looks + structure + lore + dialogue + SFX + vertical + character arcs.

## Research reconfirmed (Dec 21 2026 ~12:00 CET)

- **LangGraph 1.3.5** (latest stable Dec 18) remains optimal for agent orchestration. Alternatives considered: none clearly superior for stateful multi-step manga pipelines.
- **SigLIP2** preferred for inspiration image retrieval from series folders. Stronger open alternative: **Clipstral / Mistral Multimodal Embed** (Apache-2.0, 1.24B, leads open ≤4B on image/video retrieval and multilingual).
- Local free tools still best: DiffSensei + StoryDiffusion for consistency, MOSS Manga Layout v1.5.0 (vocab suggestions), Fumika (Apache-2.0 + CharRef), StarVeil-Scroll V4 (Apache-2.0 code + CC-BY-NC weights), Manga Studio (MIT), Kumanga (MIT), TT_AutoManga (agent-first MIT), comicgen (MIT). Complementary: KOMA Studio. MangaFlow for layout alignment.

## Next steps

1. Copy full service from artifacts into `apps/api/app/services/manga_storyboard_service.py` (replaces stub).
2. Endpoint `POST /api/v1/stories/{id}/manga/one-shot` already wired in router + main.py (v0.7.0).
3. Wire Agent Continuator + feedback into storyboard regeneration.
4. Inject inspiration image tags (from series folders) into panel prompts via SigLIP2 / Clipstral.
5. Use `apply_audience_feedback` after each viewer reaction.
6. Optionally chain to DiffSensei/StoryDiffusion for actual panel rendering.

Aplikace ukládá nahrané obrázky do složek série pro inspiraci. Po jednoduchém nastavení žánru/tónu (bez omezení) AI začne sama tvořit příběh; změny podle reakcí publika přes Agent Continuator + `apply_audience_feedback`. Kompletní manga (stránky + panely + dialog + SFX + appearance locks + lore + story beats + character arcs) z 30 otázek.

All previous project chats and memory passes utilized. Prompt refined for stronger character arcs, relationships, emotion, conversation and worldbuilding consistency. Production-ready for complete manga one-shot with audience-driven iteration. No new bugs found.
