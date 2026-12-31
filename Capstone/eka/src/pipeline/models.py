"""models.py — what the /ask endpoint takes in and gives back (ADR 0002).

The six fields of Answer are locked. A later version may add a field; it never
renames or removes one, so a program written against "v1" keeps working.
"""
from pydantic import BaseModel, Field


class Question(BaseModel):
    question: str = Field(..., min_length=1)


class Answer(BaseModel):
    content: str            # the answer text
    cost_usd: float         # what the model calls for this answer cost
    retries: int            # how many calls had to be tried again
    confidence: float       # 0.0 to 1.0
    sources: list[str]      # "doc_id#section" references, e.g. "hr-leave-policy#3"
    schema_version: str = "v1"
