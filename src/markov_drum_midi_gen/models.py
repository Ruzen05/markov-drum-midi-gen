"""Domain models for Markov drum synthesis and MIDI serialization."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class DrumStyle(StrEnum):
    """Built-in Markov training corpora."""

    BOOM_BAP = "boom_bap"
    TRAP = "trap"
    HOUSE = "house"
    BREAKBEAT = "breakbeat"


class DrumHit(BaseModel):
    """Single percussion event scheduled on a 16th-note step grid."""

    step: int = Field(ge=0)
    instrument: str
    midi_note: int = Field(ge=0, le=127)
    velocity: int = Field(ge=1, le=127)
    tick_offset: int = Field(default=0)


class GeneratePatternRequest(BaseModel):
    """Parameters to sample a multi-bar drum pattern."""

    style: DrumStyle = DrumStyle.BOOM_BAP
    bpm: int = Field(default=92, ge=40, le=240)
    bars: int = Field(default=4, ge=1, le=32)
    swing: float = Field(default=0.15, ge=0.0, le=0.45)
    humanize: int = Field(default=12, ge=0, le=40)
    seed: int | None = None
    custom_sequences: list[list[str]] | None = None


class GeneratedPattern(BaseModel):
    """Generated rhythm pattern and step grid metadata."""

    style: DrumStyle
    bpm: int
    bars: int
    total_steps: int
    hits: list[DrumHit]
    ascii_grid: dict[str, str]
