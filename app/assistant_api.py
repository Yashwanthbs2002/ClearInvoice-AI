"""The AI part of the API: answer a question, and sort a comment."""

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ValidationError

from app.answers import answer_question, make_llm
from app.comment_sorter import KEYWORDS, sort_comment, train
from app.guide_search import GuideSearch

router = APIRouter()

# These are slow to build, so each one is made once and then reused.
get_search = lru_cache(GuideSearch)
get_sorter = lru_cache(train)
build_llm = lru_cache(make_llm)


def get_llm():
    try:
        return build_llm()
    except ValidationError:
        raise HTTPException(status_code=503, detail="The Gemini key is not set")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    reason: str | None = None


class Comment(BaseModel):
    comment: str = Field(min_length=2, max_length=500)


@router.post("/ask")
def ask(
    body: Question,
    search: Annotated[GuideSearch, Depends(get_search)],
    llm: Annotated[object, Depends(get_llm)],
):
    if body.reason is not None and body.reason not in KEYWORDS:
        raise HTTPException(status_code=422, detail="Unknown reason")
    return answer_question(body.question, search, llm, body.reason)


@router.post("/sort-comment")
def sort(
    body: Comment,
    search: Annotated[GuideSearch, Depends(get_search)],
    model: Annotated[object, Depends(get_sorter)],
):
    reason, confidence = sort_comment(model, body.comment)
    steps = {
        chunk["section"]: chunk["text"] for chunk in search.chunks
        if chunk["reason"] == reason and chunk["section"] != "What it means"
    }
    return {"reason": reason, "confidence": round(confidence, 2), "steps": steps}
