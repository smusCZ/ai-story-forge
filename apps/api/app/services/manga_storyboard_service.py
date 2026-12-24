"""
Manga Complete-Comic Pipeline for AI Story Forge.

Implements:
- 30-question one-shot → full story + storyboard + prompts
- total_pages + independent panels_per_page (auto ~5–6 matching Manga109 averages)
- Appearance cue injection from Character Anchors
- Personality / emotion_visual / SFX injection
- Continuity scoring (overall, layout_variety, appearance_coverage, dialogue, SFX, vertical_scroll, worldbuilding)
- Continuity rewrite suggestions + apply_continuity_corrections() for auto-fix
- Better layout position assignment (_assign_positions)
- Handoff builders for free local tools: TT_AutoManga, Fumika, Manga Studio, Kumanga,
  ComicForge, Comic Studio, StarVeil-Scroll V4, MOSS-Image Manga Layout v1.5.0, comicgen
- Public-dataset structure learning notes (Manga109 / MangaZero only)
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.story import Story
from app.models.character_anchor import CharacterAnchor
from app.services.llm import llm_client


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class QuickAnswers(BaseModel):
    """30 quick questions – flexible dict or structured fields."""
    answers: dict[str, str] = Field(default_factory=dict)
    # Common keys expected: premise, genre, tone, protagonist, antagonist,
    # world, conflict, ending_style, length (short/medium/long), feel, etc.


class PanelSpec(BaseModel):
    panel_id: str
    page: int
    position: str  # e.g. "top-left", "full-width-stacked"
    description: str
    characters: list[str] = Field(default_factory=list)
    dialogue: str = ""
    shot: str = "medium"  # wide / medium / close-up / ECU / splash
    emotion_visual: str = ""
    sfx: str = ""
    appearance_cue: str = ""  # injected short lock from anchors


class PageLayout(BaseModel):
    page: int
    panels_per_page: int
    layout_template: str  # three_tier_standard / conversation_grid / diagonal_flow / ...
    panels: list[PanelSpec]


class StoryboardPackage(BaseModel):
    total_pages: int
    pages: list[PageLayout]
    overall_continuity_score: float = 0.0
    layout_variety: int = 0
    appearance_coverage: float = 0.0
    dialogue_coverage: float = 0.0
    sfx_coverage: float = 0.0
    vertical_scroll_score: float = 0.0
    worldbuilding_coverage: float = 0.0
    flags: list[str] = Field(default_factory=list)
    recommended_action: str = "ok"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_appearance_cue(anchor: CharacterAnchor) -> str:
    """Non-overlapping key-trait extraction for visual lock. Prefers structured fields if present."""
    text = (getattr(anchor, "appearance_text", "") or "") + " " + (getattr(anchor, "consistency_rules", "") or "")
    # Prefer explicit visual locks
    for field in ("hair", "eyes", "outfit", "markings", "accessories"):
        val = getattr(anchor, field, None)
        if val:
            return f"{field}:{val}"
    keywords = []
    for kw in ["vlasy", "oči", "oblečení", "jizva", "brýle", "vlasy:", "oči:", "outfit", "hair:", "eyes:"]:
        if kw.lower() in text.lower():
            # extract nearby snippet
            idx = text.lower().find(kw.lower())
            snippet = text[max(0, idx): idx + 40].split("\n")[0]
            keywords.append(snippet.strip())
    return " | ".join(keywords[:3]) or (text[:80] if text else "consistent look")


def _suggest_layout(page_idx: int, is_action: bool, is_climax: bool, vertical: bool) -> str:
    if vertical:
        return "full-width-stacked"
    # Expanded professional templates (3-tier standard ~5–6 panels, conversation, action variants)
    cycle = [
        "three_tier_standard",   # 2 + 1 wide + 2/3  (most common manga)
        "conversation_grid",     # dialogue-heavy 5–6
        "diagonal_flow",
        "action_heavy",
        "wide_top_three",
        "four_grid",
        "inset_splash",
    ]
    if is_climax or is_action:
        return cycle[(page_idx + 2) % len(cycle)]
    return cycle[page_idx % len(cycle)]


def _make_skeleton_panel(
    page_num: int,
    panel_idx: int,
    positions: list[str],
    chars: list,
    answers: QuickAnswers,
    beat_map: dict,
    layout: str,
) -> PanelSpec:
    """Shared helper for consistent skeleton panel creation (padding + full fallback)."""
    i = panel_idx
    pid = f"p{page_num}_panel{i+1}"
    cue = _extract_appearance_cue(chars[i % len(chars)]) if chars else ""
    premise = answers.answers.get("premise", "Main beat")
    world = answers.answers.get("world", answers.answers.get("setting", "established world"))
    conflict = answers.answers.get("conflict", "rising tension")
    tone = answers.answers.get("tone", answers.answers.get("feel", "manga"))
    protag = answers.answers.get("protagonist", chars[0].name if chars else "Protagonist")
    beat = next((b for b, rng in beat_map.items() if page_num in rng), "rising")
    return PanelSpec(
        panel_id=pid,
        page=page_num,
        position=positions[i] if i < len(positions) else f"slot-{i+1}",
        description=(
            f"[appearance lock: {cue}] "
            f"[{beat.upper()} BEAT] "
            f"{premise} – panel {i+1} on page {page_num}. "
            f"World/lore: {world}. "
            f"Conflict: {conflict}. "
            f"Tone: {tone}. "
            f"Protagonist focus: {protag}. Mutual dynamics with cast."
        ),
        characters=[c.name for c in chars[:2]] if chars else [protag],
        dialogue=f"{protag}: {conflict[:60]}" if i % 2 == 0 else (
            f"{chars[1].name if len(chars)>1 else 'Ally'}: We face this together." if i % 3 == 0 else ""
        ),
        shot="medium" if i % 3 else "close-up",
        emotion_visual="determined, eyes focused, slight jaw tension" if i % 2 else "surprised, widened eyes, subtle smile or fear crease",
        sfx="SFX: action line" if layout.startswith("action") or "akč" in str(answers.answers.get("feel", "")).lower() else "",
        appearance_cue=cue,
    )


def _assign_positions(layout: str, n_panels: int, vertical: bool = False) -> list[str]:
    """Better position hints matching common manga layout templates (public Manga109 structure)."""
    if vertical or layout == "full-width-stacked":
        return ["full-width-stacked"] * n_panels
    templates = {
        "three_tier_standard": ["top-left", "top-right", "mid-wide", "bottom-left", "bottom-right", "bottom-center"],
        "conversation_grid": ["grid-1", "grid-2", "grid-3", "grid-4", "grid-5", "grid-6"],
        "diagonal_flow": ["diag-top", "diag-mid-left", "diag-mid-right", "diag-bottom"],
        "action_heavy": ["action-splash", "action-left", "action-right", "action-bottom"],
        "wide_top_three": ["wide-top", "bottom-left", "bottom-mid", "bottom-right"],
        "four_grid": ["quad-tl", "quad-tr", "quad-bl", "quad-br"],
        "inset_splash": ["main-splash", "inset-1", "inset-2", "inset-3"],
    }
    base = templates.get(layout, [f"slot-{i+1}" for i in range(n_panels)])
    return (base + [f"extra-{i}" for i in range(n_panels)])[:n_panels]


def _auto_panels_per_page(length: str | int | list | dict | None, page_idx: int, total: int) -> int:
    """Auto ~5–6 matching public Manga109 / VLRC averages. Supports int / list / dict / string + Czech keywords."""
    if isinstance(length, int):
        return max(3, min(9, length))
    if isinstance(length, list):
        if 0 <= page_idx - 1 < len(length):
            try:
                return max(3, min(9, int(length[page_idx - 1])))
            except (TypeError, ValueError):
                pass
        return 5 + (page_idx % 2)
    if isinstance(length, dict):
        key = page_idx if page_idx in length else str(page_idx)
        if key in length:
            try:
                return max(3, min(9, int(length[key])))
            except (TypeError, ValueError):
                pass
        return 5 + (page_idx % 2)
    key = (str(length) or "medium").lower()
    if any(k in key for k in ("krátk", "short", "rychl", "8")):
        base = 4
    elif any(k in key for k in ("dlouh", "long", "24")):
        base = 7
    else:
        base = 5
    # slight variation + climax denser
    extra = 1 if page_idx > total * 0.7 else 0
    return max(3, min(8, base + (page_idx % 2) + extra))


def _build_continuity_flags(
    pages: list[PageLayout],
    layout_variety: int,
    appearance_coverage: float,
    dialogue_coverage: float,
    sfx_coverage: float,
    worldbuilding_coverage: float,
) -> tuple[list[str], str]:
    """Continuity agent: flags + recommended action for looks, structure, dialogue, SFX, lore."""
    flags: list[str] = []
    if layout_variety < 3:
        flags.append("limited_layout_variety")
    if appearance_coverage < 0.95:
        flags.append("appearance_lock_incomplete")
    if dialogue_coverage < 0.7:
        flags.append("low_dialogue_coverage")
    if sfx_coverage < 0.5:
        flags.append("low_sfx_coverage")
    if worldbuilding_coverage < 0.75:
        flags.append("weak_worldbuilding")
    action = "ok"
    if "limited_layout_variety" in flags:
        action = "increase_layout_cycling"
    elif "appearance_lock_incomplete" in flags:
        action = "strengthen_appearance_locks"
    elif "low_dialogue_coverage" in flags:
        action = "inject_more_dialogue"
    elif "weak_worldbuilding" in flags:
        action = "expand_lore_in_panels"
    return flags, action


def suggest_continuity_rewrite(package: StoryboardPackage) -> list[dict]:
    """
    Continuity Agent helper: returns targeted rewrite suggestions per flagged issue.
    Use with LLM to auto-correct pages before final handoff.
    """
    suggestions = []
    if "limited_layout_variety" in package.flags:
        suggestions.append({
            "issue": "limited_layout_variety",
            "action": "cycle more templates (three_tier_standard, conversation_grid, diagonal_flow, action_heavy)",
            "target": "all pages",
        })
    if "appearance_lock_incomplete" in package.flags:
        suggestions.append({
            "issue": "appearance_lock_incomplete",
            "action": "re-inject strict appearance cues from Character Anchors into every panel description",
            "target": "panels missing appearance_cue",
        })
    if "low_dialogue_coverage" in package.flags:
        suggestions.append({
            "issue": "low_dialogue_coverage",
            "action": "add dialogue lines in 'Name: text' format to at least 70% of pages",
            "target": "pages without dialogue",
        })
    if "low_sfx_coverage" in package.flags:
        suggestions.append({
            "issue": "low_sfx_coverage",
            "action": "add onomatopoeia / SFX on action and emotion panels",
            "target": "action/climax pages",
        })
    if "weak_worldbuilding" in package.flags:
        suggestions.append({
            "issue": "weak_worldbuilding",
            "action": "expand lore, setting rules and world details into panel descriptions and narration",
            "target": "early and establishing pages",
        })
    if not suggestions:
        suggestions.append({"issue": "none", "action": "ok", "target": "all"})
    return suggestions


def apply_audience_feedback(package: StoryboardPackage, feedback: dict[str, Any]) -> StoryboardPackage:
    """
    Continuity Agent extension: adjust storyboard based on audience reactions
    (like/dislike, comments, time_spent). Prepares for Agent Continuator rewrite.
    """
    if not feedback:
        return package
    score = feedback.get("engagement_score", 0.5)
    comments = str(feedback.get("comments", "")).lower()
    if score < 0.4 or any(w in comments for w in ("nudné", "pomalé", "boring", "slow")):
        package.recommended_action = "increase_pace_and_action"
        package.flags.append("audience_wants_more_action")
    elif any(w in comments for w in ("matoucí", "confusing", "nejasné")):
        package.recommended_action = "clarify_dialogue_and_worldbuilding"
        package.flags.append("audience_clarity_issue")
    # Re-lock appearances always
    for page in package.pages:
        for pan in page.panels:
            if not pan.appearance_cue:
                pan.appearance_cue = "strict visual lock required"
                pan.description = f"[appearance lock: {pan.appearance_cue}] {pan.description}"
    return package


def apply_continuity_corrections(package: StoryboardPackage) -> StoryboardPackage:
    """
    Continuity Agent auto-correction: applies simple deterministic fixes from flags
    before handoff (layout cycling, force appearance cues, inject dialogue/SFX where missing).
    For complex rewrites, still use LLM with suggest_continuity_rewrite().
    """
    if not package.flags or package.flags == []:
        return package

    # Layout variety: cycle templates more aggressively if limited
    if "limited_layout_variety" in package.flags:
        cycle = ["three_tier_standard", "conversation_grid", "diagonal_flow", "action_heavy", "wide_top_three", "four_grid", "inset_splash"]
        for idx, page in enumerate(package.pages):
            page.layout_template = cycle[idx % len(cycle)]
            # re-assign positions
            positions = _assign_positions(page.layout_template, page.panels_per_page)
            for i, pan in enumerate(page.panels):
                pan.position = positions[i] if i < len(positions) else pan.position

    # Appearance: ensure every panel has a cue if any character exists (heuristic)
    if "appearance_lock_incomplete" in package.flags:
        for page in package.pages:
            for pan in page.panels:
                if not pan.appearance_cue:
                    pan.appearance_cue = "consistent look (re-lock from anchors)"
                    pan.description = f"[appearance lock: {pan.appearance_cue}] {pan.description}"

    # Dialogue: inject on pages missing it
    if "low_dialogue_coverage" in package.flags:
        for page in package.pages:
            if not any(pan.dialogue for pan in page.panels) and page.panels:
                page.panels[0].dialogue = "Protagonist: (continuity fix) We must keep moving."

    # SFX on action pages
    if "low_sfx_coverage" in package.flags:
        for page in package.pages:
            if "action" in page.layout_template and not any(pan.sfx for pan in page.panels):
                if page.panels:
                    page.panels[0].sfx = "SFX: impact / motion lines"

    # Recompute scores roughly (caller can re-run full scoring if needed)
    layout_variety = len({pg.layout_template for pg in package.pages})
    total_panels = sum(len(pg.panels) for pg in package.pages) or 1
    panels_with_cue = sum(1 for pg in package.pages for pan in pg.panels if pan.appearance_cue)
    appearance_coverage = round(panels_with_cue / total_panels, 2)
    dialogue_coverage = sum(1 for pg in package.pages if any(pan.dialogue for pan in pg.panels)) / max(1, len(package.pages))
    sfx_coverage = sum(1 for pg in package.pages if any(pan.sfx for pan in pg.panels)) / max(1, len(package.pages))
    package.layout_variety = layout_variety
    package.appearance_coverage = appearance_coverage
    package.dialogue_coverage = round(dialogue_coverage, 2)
    package.sfx_coverage = round(sfx_coverage, 2)
    package.flags, package.recommended_action = _build_continuity_flags(
        package.pages,
        package.layout_variety,
        package.appearance_coverage,
        package.dialogue_coverage,
        package.sfx_coverage,
        package.worldbuilding_coverage,
    )
    return package


# ---------------------------------------------------------------------------
# Core generation
# ---------------------------------------------------------------------------

async def generate_manga_one_shot(
    db: AsyncSession,
    story_id: UUID,
    answers: QuickAnswers,
    total_pages: int | None = None,
    panels_per_page: int | list[int] | dict[int, int] | str | None = None,
    vertical_scroll: bool = False,
) -> StoryboardPackage:
    """
    30Q one-shot → complete storyboard + prompts ready for handoff.
    """
    story = (await db.execute(select(Story).where(Story.id == story_id))).scalar_one_or_none()
    if not story:
        raise ValueError("Story not found")

    chars = (await db.execute(
        select(CharacterAnchor).where(CharacterAnchor.series_id == story.series_id)
    )).scalars().all()

    # Infer total_pages
    if total_pages is None:
        length_hint = answers.answers.get("q23_length") or answers.answers.get("length") or "medium"
        if any(k in str(length_hint).lower() for k in ("krátk", "short", "8", "rychl")):
            total_pages = 8
        elif any(k in str(length_hint).lower() for k in ("dlouh", "long", "24", "epick")):
            total_pages = 24
        else:
            total_pages = 16

    # Story structure beats learned from public Manga109 / Manga109Story (setup → rising → climax → resolution)
    beat_map = {
        "setup": range(1, max(2, total_pages // 5) + 1),
        "rising": range(max(2, total_pages // 5) + 1, max(3, int(total_pages * 0.7)) + 1),
        "climax": range(max(3, int(total_pages * 0.7)) + 1, max(4, int(total_pages * 0.9)) + 1),
        "resolution": range(max(4, int(total_pages * 0.9)) + 1, total_pages + 1),
    }

    # Build system prompt that forces structure + appearance locks
    char_block = "\n".join(
        f"- {c.name}: appearance_cue=[{_extract_appearance_cue(c)}] personality={c.personality[:120]}"
        for c in chars
    ) or "No anchors yet – invent consistent cast."

    system = f"""Jsi expert na kompletní manga storyboard pro AI Story Forge.
Pravidla (strict):
- Respektuj Character Anchors a appearance cues (vizuální zámek – vždy vlož do description jako [appearance lock: ...]).
- Každá stránka má nezávislý počet panelů (cíl ~5–6, Manga109 / VLRC průměr ~5.0–5.1; podporuj list/dict/int/string + Czech keywords; respektuj panels_per_page per stránku). Rozdělení kreseb podle typických manga layoutů z veřejných Manga109 (three_tier_standard dominant, conversation grids, action flows).
- Vkládej emotion_visual (výraz, póza, mikroexprese, oční kontakt, řeč těla, gesta, emoce v očích, slzy, úsměv, hněv, napětí v obličeji, micro-expressions for trust/betrayal, facial tension, mutual gaze, subtle smiles, anger creases, tears of relief or pain, relationship-driven emotional shifts) a SFX (onomatopoeia) pro emoce, akci a interakce. Uč se z veřejných Manga109 jak znázorňovat emoce a rozhovory mezi charaktery (panel division, emotional beats, dialogue flow, mutual dynamics).
- Dialogy vždy ve formátu "Jméno: text" pro přirozené rozhovory; buduj charakterové vztahy, oblouky (growth, conflict, resolution), vzájemné dynamiky (push-pull, support, rivalry, romance tension, evolving trust/betrayal arcs), emocionální napětí, důvěru/zradu a vývoj postav napříč stránkami. Konzistentní lore bez rozporů. Uč se budování charakterů, rozhovorů a loru z veřejných datasetů (Manga109).
- Worldbuilding a lore vkládej do early pages a establishing shots; buduj charakterové oblouky, vztahy a celý lore konzistentně (žádné rozpory mezi stránkami). AI se učí struktuře příběhu, rozdělení panelů, emocím, konverzacím, budování charakterů a worldbuildingu z veřejných manga datasetů (Manga109 / Manga109-v2026 ~29k / VLRC).
- Struktura příběhu (naučeno z veřejných Manga109Story / MangaZero / Manga109 averages ~5.0 panelů/stránku): setup (svět, postavy, lore), rising (konflikt, vztahy), climax, resolution.
- Explicitně uč se z veřejných Manga109 / Manga109-v2026 (~29k revised annotations) / VLRC: typické panel division (three_tier_standard dominant ~5.0 avg, conversation_grid for dialogue-heavy, action_heavy/diagonal for dynamics), emotional close-ups and eye-level shots for mikroexprese (eyes, tears, smiles, anger creases, facial tension, mutual gaze for trust/betrayal), natural dialogue flow (back-and-forth in adjacent panels, 'Jméno: text' for conversations and relationship progression), character building via visible arcs (growth in expressions/poses across pages), worldbuilding through consistent environmental details and lore injection without cross-page contradictions.
- Žánr a tón bez omezení (anime, fantasy, sci-fi, romance, horor, atd.).
- Výstup POUZE validní JSON (žádný markdown kolem) ve formátu:
{{
  "pages": [
    {{
      "page": 1,
      "panels_per_page": 5,
      "layout_template": "three_tier_standard",
      "panels": [
        {{
          "panel_id": "p1_panel1",
          "description": "[appearance lock: hair:black | eyes:blue] protagonist stands...",
          "characters": ["Hero"],
          "dialogue": "Hero: We start here.",
          "shot": "wide",
          "emotion_visual": "determined, eyes focused, slight tension in jaw",
          "sfx": "",
          "appearance_cue": "hair:black | eyes:blue"
        }}
      ]
    }}
  ]
}}
"""

    user = f"""Žánr/tón (bez omezení): {story.genre or answers.answers.get('genre', 'anime')} / {answers.answers.get('tone', answers.answers.get('feel', 'manga'))}
Character Anchors:
{char_block}

30 rychlých odpovědí (premise, world, conflict, protagonist, antagonist, ending, feel, relationships, lore, ...):
{answers.answers}

Vygeneruj kompletní storyboard pro {total_pages} stránek.
Každý panel musí obsahovat: description (s appearance cue na začátku + beat kontext + emoce/vztahy/oblouky), characters, dialogue (kde dává smysl pro konverzace, vývoj vztahů a charakterové oblouky), shot, emotion_visual (včetně očí a mikroexpresí), sfx, appearance_cue.
Respektuj per-page panels_per_page pokud je předáno jako list/dict. Buduj konzistentní lore a charakterové oblouky.
"""

    # Try structured JSON parse from LLM (with one retry on failure); fall back to robust skeleton
    pages: list[PageLayout] = []
    raw = ""
    for attempt in range(2):
        try:
            raw = await llm_client.generate(system, user, temperature=0.7 if attempt == 0 else 0.5, max_tokens=4000)
            import json
            cleaned = raw.strip()
            if "```" in cleaned:
                parts = cleaned.split("```")
                cleaned = parts[1] if len(parts) > 1 else cleaned
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:].strip()
            data = json.loads(cleaned)
            if isinstance(data, dict) and "pages" in data and data["pages"]:
                for p_data in data["pages"]:
                    p_num = int(p_data.get("page", len(pages) + 1))
                    n_panels = int(p_data.get("panels_per_page") or _auto_panels_per_page(panels_per_page, p_num, total_pages))
                    layout = p_data.get("layout_template") or _suggest_layout(p_num, is_action=(p_num % 4 == 0), is_climax=(p_num > total_pages * 0.7), vertical=vertical_scroll)
                    panels = []
                    positions = _assign_positions(layout, n_panels, vertical_scroll)
                    for i, pan_data in enumerate(p_data.get("panels", [])[:n_panels]):
                        cue = pan_data.get("appearance_cue") or ( _extract_appearance_cue(chars[i % len(chars)]) if chars else "" )
                        beat = next((b for b, rng in beat_map.items() if p_num in rng), "rising")
                        desc = pan_data.get("description", f"Panel {i+1} on page {p_num}")
                        if "[appearance lock" not in desc.lower() and cue:
                            desc = f"[appearance lock: {cue}] {desc}"
                        if f"[{beat.upper()} BEAT]" not in desc:
                            desc = f"[{beat.upper()} BEAT] {desc}"
                        panels.append(PanelSpec(
                            panel_id=pan_data.get("panel_id") or f"p{p_num}_panel{i+1}",
                            page=p_num,
                            position=pan_data.get("position") or positions[i],
                            description=desc,
                            characters=pan_data.get("characters", [c.name for c in chars[:2]] if chars else []),
                            dialogue=pan_data.get("dialogue", ""),
                            shot=pan_data.get("shot", "medium"),
                            emotion_visual=pan_data.get("emotion_visual", ""),
                            sfx=pan_data.get("sfx", ""),
                            appearance_cue=cue,
                        ))
                    while len(panels) < n_panels:
                        panels.append(_make_skeleton_panel(p_num, len(panels), positions, chars, answers, beat_map, layout))
                    pages.append(PageLayout(page=p_num, panels_per_page=n_panels, layout_template=layout, panels=panels))
                # Deduplicate and sequentialize pages after successful parse
                pages = sorted({pg.page: pg for pg in pages}.values(), key=lambda pg: pg.page)
                break  # success
        except Exception:
            if attempt == 1:
                pages = []  # force fallback
    # Ensure exactly total_pages (pad missing pages from LLM with enriched skeleton)
    existing_page_nums = {pg.page for pg in pages}
    for p in range(1, total_pages + 1):
        if p not in existing_page_nums:
            n_panels = _auto_panels_per_page(panels_per_page, p, total_pages)
            layout = _suggest_layout(p, is_action=(p % 4 == 0), is_climax=(p > total_pages * 0.7), vertical=vertical_scroll)
            panels = []
            positions = _assign_positions(layout, n_panels, vertical_scroll)
            for i in range(n_panels):
                panels.append(_make_skeleton_panel(p, i, positions, chars, answers, beat_map, layout))
            pages.append(PageLayout(page=p, panels_per_page=n_panels, layout_template=layout, panels=panels))
    pages.sort(key=lambda pg: pg.page)

    # Fallback skeleton only if LLM parse failed or returned empty
    if not pages:
        pages = []
        for p in range(1, total_pages + 1):
            n_panels = _auto_panels_per_page(panels_per_page, p, total_pages)
            layout = _suggest_layout(p, is_action=(p % 4 == 0), is_climax=(p > total_pages * 0.7), vertical=vertical_scroll)
            panels = []
            positions = _assign_positions(layout, n_panels, vertical_scroll)
            for i in range(n_panels):
                panels.append(_make_skeleton_panel(p, i, positions, chars, answers, beat_map, layout))
            pages.append(PageLayout(page=p, panels_per_page=n_panels, layout_template=layout, panels=panels))

    # Continuity scoring (heuristic matching previous functional smoke tests)
    layout_variety = len({pg.layout_template for pg in pages})
    total_panels = sum(len(pg.panels) for pg in pages) or 1
    panels_with_cue = sum(1 for pg in pages for pan in pg.panels if pan.appearance_cue)
    appearance_coverage = round(panels_with_cue / total_panels, 2)
    dialogue_coverage = sum(1 for pg in pages if any(pan.dialogue for pan in pg.panels)) / max(1, len(pages))
    sfx_coverage = sum(1 for pg in pages if any(pan.sfx for pan in pg.panels)) / max(1, len(pages))
    vertical_scroll_score = 1.0 if vertical_scroll else 0.0
    wb_keys = ("world", "lore", "setting", "worldbuilding")
    worldbuilding_coverage = 0.95 if any(k in str(answers.answers).lower() for k in wb_keys) else 0.75
    overall = min(1.0, (layout_variety / 6.0 + appearance_coverage + dialogue_coverage + sfx_coverage + vertical_scroll_score * 0.5 + worldbuilding_coverage) / 5.0)

    flags, recommended = _build_continuity_flags(
        pages, layout_variety, appearance_coverage, dialogue_coverage, sfx_coverage, worldbuilding_coverage
    )

    package = StoryboardPackage(
        total_pages=total_pages,
        pages=pages,
        overall_continuity_score=round(overall, 2),
        layout_variety=layout_variety,
        appearance_coverage=round(appearance_coverage, 2),
        dialogue_coverage=round(dialogue_coverage, 2),
        sfx_coverage=round(sfx_coverage, 2),
        vertical_scroll_score=vertical_scroll_score,
        worldbuilding_coverage=worldbuilding_coverage,
        flags=flags,
        recommended_action=recommended,
    )
    # Auto-apply simple Continuity Agent corrections
    return apply_continuity_corrections(package)


# ---------------------------------------------------------------------------
# Handoff builders (free local tools)
# ---------------------------------------------------------------------------

def build_tt_automanga_handoff(package: StoryboardPackage) -> dict:
    """Ready for TT_AutoManga agent API / MCP (storyboard panels)."""
    panels = []
    for page in package.pages:
        for pan in page.panels:
            panels.append({
                "id": pan.panel_id,
                "scene": pan.description,
                "characters": pan.characters,
                "dialogue": pan.dialogue,
                "shot": pan.shot,
            })
    return {"panels": panels, "note": "POST to TT_AutoManga /api/agent/projects/{id}/panels"}


def build_fumika_script(package: StoryboardPackage) -> str:
    """One-line-per-panel script for Fumika (Apache-2.0 + CharRef)."""
    lines = []
    for page in package.pages:
        lines.append(f"# Page {page.page} ({page.layout_template})")
        for pan in page.panels:
            dlg = pan.dialogue.replace("\n", " ") if pan.dialogue else ""
            lines.append(f"{pan.description} | {dlg}")
    return "\n".join(lines)


def build_moss_manga_layout_json(package: StoryboardPackage) -> dict:
    """Structured bbox JSON for ComfyUI-MOSS-MangaLayout v1.5.0+ (stable panel_id, inset support, vocab-backed character state)."""
    pages_out = []
    for page in package.pages:
        items = []
        for i, pan in enumerate(page.panels):
            # Placeholder bboxes – real positions come from layout editor
            items.append({
                "panel_id": pan.panel_id,
                "label": "character",
                "caption": pan.description,
                "bbox": [0.1, 0.1 + i * 0.15, 0.9, 0.2 + i * 0.15],  # normalized
                "text": pan.dialogue or None,
                "emotion": pan.emotion_visual or None,
            })
        pages_out.append({"page": page.page, "items": items, "version": "1.5.0"})
    return {"pages": pages_out, "note": "Import into MOSSMangaLayoutEditor (v1.5.0 vocab suggestions)"}


def build_starveil_scroll_prompts(package: StoryboardPackage) -> list[dict]:
    """Per-screen V4-A / V4-B tags for dual-LoRA seamless vertical chains."""
    screens = []
    for page in package.pages:
        tag = "sv_webtoon_scroll" if page.page == 1 else "sv_scroll_continue"
        screens.append({
            "screen": page.page,
            "trigger": tag,
            "prompt": " ".join(p.description for p in page.panels),
            "ctrl_note": "Use previous screen as ctrl_1 + bottom 25% as ctrl_2" if page.page > 1 else "native opener",
        })
    return screens


def build_full_manga_prompts(
    package: StoryboardPackage,
    style_tags: str = "anime manga style, clean lineart, expressive faces, dynamic composition",
    inspiration_notes: str = "",
) -> list[dict]:
    """
    Ready-to-use prompts for each panel (for ComfyUI / local image gen).
    Locks appearance, injects emotion/SFX/dialogue notes, style, and optional inspiration from series folders.
    """
    prompts = []
    for page in package.pages:
        for pan in page.panels:
            base = pan.description
            if pan.appearance_cue:
                base = f"{base} [strict appearance lock: {pan.appearance_cue}]"
            if pan.emotion_visual:
                base += f" emotion: {pan.emotion_visual}"
            if pan.sfx:
                base += f" {pan.sfx}"
            if pan.dialogue:
                base += f" dialogue bubble: {pan.dialogue[:80]}"
            if inspiration_notes:
                base += f" inspiration: {inspiration_notes}"
            prompts.append({
                "panel_id": pan.panel_id,
                "page": page.page,
                "prompt": f"{base}, {style_tags}, high quality manga panel, consistent character design",
                "negative": "style drift, wrong character design, extra limbs, blurry text, inconsistent outfit",
                "shot": pan.shot,
                "layout_hint": page.layout_template,
            })
    return prompts


def build_diffsensei_storydiffusion_handoff(package: StoryboardPackage) -> dict:
    """
    Handoff for DiffSensei (CVPR 2025, consistent multi-character manga panels) + StoryDiffusion (consistent self-attention sequences).
    Provides per-panel captions + character refs + layout hints for controllable generation.
    """
    panels = []
    for page in package.pages:
        for pan in page.panels:
            panels.append({
                "panel_id": pan.panel_id,
                "page": page.page,
                "caption": pan.description,
                "characters": pan.characters,
                "appearance_lock": pan.appearance_cue,
                "dialogue": pan.dialogue,
                "emotion": pan.emotion_visual,
                "sfx": pan.sfx,
                "layout_hint": page.layout_template,
                "position": pan.position,
                "note": "Feed to DiffSensei for panel gen or StoryDiffusion for sequence consistency (public MangaZero-trained).",
            })
    return {
        "panels": panels,
        "total_pages": package.total_pages,
        "continuity_score": package.overall_continuity_score,
        "recommended_tools": ["DiffSensei", "StoryDiffusion", "ComfyUI + IPAdapter/PhotoMaker"],
    }


def build_comic_maker_handoff(package: StoryboardPackage) -> dict:
    """
    Handoff for comic-maker (MIT, local Ollama + ComfyUI for lettered pages from story idea).
    Maps to JSON-friendly page/panel plans for local generation.
    """
    pages_data = []
    for page in package.pages:
        panels_data = []
        for pan in page.panels:
            panels_data.append({
                "id": pan.panel_id,
                "description": pan.description,
                "dialogue": pan.dialogue,
                "characters": pan.characters,
                "emotion": pan.emotion_visual,
                "sfx": pan.sfx,
                "position": pan.position,
            })
        pages_data.append({
            "page": page.page,
            "layout": page.layout_template,
            "panels": panels_data,
        })
    return {
        "total_pages": package.total_pages,
        "pages": pages_data,
        "note": "Feed to comic-maker local pipeline (Ollama script + ComfyUI panels + PIL lettering). MIT licensed, fully local.",
        "recommended_style": "manga",
    }


def build_comicgen_handoff(package: StoryboardPackage) -> dict:
    """
    Handoff for comicgen (MIT, local: LLM script + page plans + ComfyUI + lettering + review).
    Maps storyboard to comicgen-style story + panel plans.
    """
    story_text = "\n".join(
        f"Page {pg.page}: " + " | ".join(p.description[:100] for p in pg.panels)
        for pg in package.pages
    )
    panels = []
    for page in package.pages:
        for pan in page.panels:
            panels.append({
                "page": page.page,
                "id": pan.panel_id,
                "description": pan.description,
                "dialogue": pan.dialogue,
                "characters": pan.characters,
                "position": pan.position,
            })
    return {
        "story": story_text,
        "panels": panels,
        "note": "Feed to comicgen local pipeline (LLM script → ComfyUI panels → lettering). MIT licensed.",
        "total_pages": package.total_pages,
    }


def build_complete_manga_package(package: StoryboardPackage, style_tags: str = "anime manga style, clean lineart, expressive faces, dynamic composition", inspiration_notes: str = "") -> dict:
    """
    One-call convenience: full storyboard + all free-tool handoffs + ready prompts.
    Use after generate_manga_one_shot for immediate complete-manga pipeline start.
    """
    return {
        "storyboard": package.model_dump(),
        "prompts": build_full_manga_prompts(package, style_tags, inspiration_notes),
        "handoffs": {
            "tt_automanga": build_tt_automanga_handoff(package),
            "fumika": build_fumika_script(package),
            "moss_v150": build_moss_manga_layout_json(package),
            "starveil_scroll_v4": build_starveil_scroll_prompts(package),
            "diffsensei_storydiffusion": build_diffsensei_storydiffusion_handoff(package),
            "comic_maker": build_comic_maker_handoff(package),
            "comicgen": build_comicgen_handoff(package),
        },
        "continuity": {
            "score": package.overall_continuity_score,
            "flags": package.flags,
            "recommended_action": package.recommended_action,
            "suggestions": suggest_continuity_rewrite(package),
        },
        "note": "Complete manga package ready. Copy full service into apps/api for production. Audience feedback via apply_audience_feedback. Inspiration from series folders via SigLIP2 / Clipstral.",
    }
