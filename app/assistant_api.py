"""The AI part of the API: chat with the agent, answer from the guides, and sort a comment."""

from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ValidationError

from app.agent import ask_agent, make_agent
from app.answers import answer_question, make_llm
from app.comment_sorter import KEYWORDS, sort_comment, train
from app.daily_limit import get_limit
from app.guide_search import GuideSearch
from app.tools import get_search

router = APIRouter()

# These are slow to build, so each one is made once and then reused.
get_sorter = lru_cache(train)
build_llm = lru_cache(make_llm)
build_agent = lru_cache(make_agent)


def need_key(build):
    try:
        return build()
    except ValidationError:
        raise HTTPException(status_code=503, detail="The Gemini key is not set")


def get_llm():
    return need_key(build_llm)


def get_agent():
    return need_key(build_agent)


def count_question():
    if not get_limit().take():
        raise HTTPException(status_code=429, detail="Today's questions are used up")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    reason: str | None = None


class Message(BaseModel):
    role: Literal["human", "ai"]
    text: str = Field(max_length=2000)


class Chat(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    history: list[Message] = Field(default=[], max_length=6)


class Comment(BaseModel):
    comment: str = Field(min_length=2, max_length=500)


@router.post("/chat")
def chat(body: Chat, agent: Annotated[object, Depends(get_agent)]):
    count_question()
    return ask_agent(body.question, agent, [(message.role, message.text) for message in body.history])


@router.post("/ask")
def ask(
    body: Question,
    search: Annotated[GuideSearch, Depends(get_search)],
    llm: Annotated[object, Depends(get_llm)],
):
    if body.reason is not None and body.reason not in KEYWORDS:
        raise HTTPException(status_code=422, detail="Unknown reason")
    count_question()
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
