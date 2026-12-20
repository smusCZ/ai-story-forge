from uuid import UUID
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.manga_storyboard_service import (
    QuickAnswers,
    StoryboardPackage,
    generate_manga_one_shot,
    apply_audience_feedback,
    build_full_manga_prompts,
    build_tt_automanga_handoff,
    build_fumika_script,
    build_moss_manga_layout_json,
    build_starveil_scroll_prompts,
    build_comicgen_handoff,
)

router = APIRouter(prefix="/stories", tags=["Manga"])


class MangaOneShotRequest(BaseModel):
    """30 quick answers + optional page/panel settings."""
    answers: dict[str, str] = Field(default_factory=dict)
    total_pages: int | None = None
    panels_per_page: int | list[int] | dict | str | None = None
    vertical_scroll: bool = False
    style_tags: str = "anime manga style, clean lineart, expressive faces"


class AudienceFeedbackPayload(BaseModel):
    engagement_score: float = 0.5
    comments: str = ""
    likes: int = 0
    dislikes: int = 0


@router.post("/{story_id}/manga/one-shot", response_model=dict)
async def manga_one_shot(
    story_id: UUID,
    payload: MangaOneShotRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    30 otázek → kompletní manga storyboard (stránky, panely, dialogy, SFX, appearance locks).
    Bez omezení žánrem. AI čerpá z Character Anchors série a inspirace ze složek.
    """
    answers = QuickAnswers(answers=payload.answers)
    try:
        package = await generate_manga_one_shot(
            db=db,
            story_id=story_id,
            answers=answers,
            total_pages=payload.total_pages,
            panels_per_page=payload.panels_per_page,
            vertical_scroll=payload.vertical_scroll,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Manga generation failed: {e}")

    prompts = build_full_manga_prompts(package, style_tags=payload.style_tags)
    return {
        "story_id": str(story_id),
        "package": package.model_dump(),
        "prompts": prompts,
        "handoffs": {
            "tt_automanga": build_tt_automanga_handoff(package),
            "fumika": build_fumika_script(package),
            "moss_v1_3": build_moss_manga_layout_json(package),
            "starveil_scroll_v4": build_starveil_scroll_prompts(package),
            "comicgen": build_comicgen_handoff(package),
        },
        "continuity": {
            "score": package.overall_continuity_score,
            "flags": package.flags,
            "recommended_action": package.recommended_action,
        },
    }


@router.post("/{story_id}/manga/audience-feedback", response_model=dict)
async def manga_audience_feedback(
    story_id: UUID,
    package: dict[str, Any],
    feedback: AudienceFeedbackPayload,
):
    """
    Upraví storyboard podle reakcí publika (like/dislike, komentáře, engagement).
    Integrace s Agent Continuator.
    """
    try:
        pkg = StoryboardPackage.model_validate(package)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid package: {e}")
    updated = apply_audience_feedback(pkg, feedback.model_dump())
    return {
        "story_id": str(story_id),
        "package": updated.model_dump(),
        "recommended_action": updated.recommended_action,
        "flags": updated.flags,
    }
