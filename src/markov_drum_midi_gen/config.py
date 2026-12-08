"""Configuration settings for markov-drum-midi-gen."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Default generation settings."""

    default_bpm: int
    default_bars: int


def load_settings() -> Settings:
    """Load default BPM and bar count from environment variables."""
    load_dotenv()
    return Settings(
        default_bpm=int(os.getenv("DRUMGEN_DEFAULT_BPM", "120")),
        default_bars=int(os.getenv("DRUMGEN_DEFAULT_BARS", "4")),
    )
