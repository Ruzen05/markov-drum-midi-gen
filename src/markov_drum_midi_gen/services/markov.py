"""Second-order / positional Markov-chain drum step generator."""

from __future__ import annotations

import random
from collections import defaultdict

from markov_drum_midi_gen.models import (
    DrumHit,
    DrumStyle,
    GeneratedPattern,
    GeneratePatternRequest,
)

GM_DRUM_MAP: dict[str, int] = {
    "K": 36,  # Acoustic Bass Drum (Kick)
    "S": 38,  # Acoustic Snare
    "C": 39,  # Hand Clap
    "H": 42,  # Closed Hi-Hat
    "O": 46,  # Open Hi-Hat
    "X": 49,  # Crash Cymbal
}

INSTRUMENT_LABELS: dict[str, str] = {
    "K": "Kick",
    "S": "Snare",
    "C": "Clap",
    "H": "ClosedHat",
    "O": "OpenHat",
    "X": "Crash",
}

# Each token is sorted active instrument codes for one 16th-note step, or "." for rest.
STYLE_CORPORA: dict[DrumStyle, list[list[str]]] = {
    DrumStyle.BOOM_BAP: [
        [
            "HK",
            ".",
            "H",
            "K",
            "HS",
            ".",
            "H",
            "K",
            "HK",
            "K",
            "H",
            ".",
            "HS",
            ".",
            "O",
            "S",
        ],
        [
            "HK",
            ".",
            "H",
            ".",
            "HS",
            "S",
            "H",
            "K",
            "HK",
            ".",
            "HK",
            ".",
            "HS",
            ".",
            "H",
            "O",
        ],
    ],
    DrumStyle.TRAP: [
        [
            "HK",
            "H",
            "H",
            "H",
            "H",
            "H",
            "HK",
            "H",
            "CS",
            "H",
            "H",
            "H",
            "H",
            "K",
            "HO",
            "H",
        ],
        [
            "HKX",
            "H",
            "H",
            "K",
            "H",
            "H",
            "H",
            ".",
            "CS",
            "H",
            "HK",
            "H",
            "H",
            "H",
            "CS",
            "O",
        ],
    ],
    DrumStyle.HOUSE: [
        [
            "K",
            ".",
            "O",
            ".",
            "CK",
            ".",
            "O",
            ".",
            "K",
            ".",
            "O",
            ".",
            "CK",
            ".",
            "OH",
            ".",
        ],
        [
            "KX",
            "H",
            "O",
            "H",
            "CK",
            "H",
            "O",
            "H",
            "K",
            "H",
            "O",
            "H",
            "CK",
            "H",
            "O",
            "C",
        ],
    ],
    DrumStyle.BREAKBEAT: [
        [
            "HK",
            ".",
            "HK",
            ".",
            "HS",
            ".",
            "O",
            "S",
            ".",
            "S",
            "HK",
            ".",
            "HS",
            ".",
            "H",
            "S",
        ],
        [
            "HKX",
            ".",
            "H",
            "K",
            "HS",
            ".",
            "HK",
            "S",
            "H",
            "S",
            "HK",
            ".",
            "HS",
            "S",
            "O",
            ".",
        ],
    ],
}


class MarkovDrumGenerator:
    """Learns step transitions keyed by `(beat_phase, prev_token)` and samples bars."""

    def __init__(self, sequences: list[list[str]]) -> None:
        if not sequences:
            raise ValueError("Training corpus must include at least one pattern")
        self.transitions: dict[tuple[int, str], list[str]] = defaultdict(list)
        self.fallback_by_phase: dict[int, list[str]] = defaultdict(list)
        for seq in sequences:
            n = len(seq)
            for idx, token in enumerate(seq):
                phase = idx % 4
                prev_tok = seq[(idx - 1) % n]
                self.transitions[(phase, prev_tok)].append(token)
                self.fallback_by_phase[phase].append(token)

    @classmethod
    def for_request(cls, request: GeneratePatternRequest) -> MarkovDrumGenerator:
        sequences = (
            request.custom_sequences if request.custom_sequences else STYLE_CORPORA[request.style]
        )
        return cls(sequences)

    def generate(self, request: GeneratePatternRequest) -> GeneratedPattern:
        rng = random.Random(request.seed)
        total_steps = request.bars * 16
        ppqn = 480
        step_ticks = ppqn // 4  # 120 ticks per 16th note
        tokens: list[str] = []

        prev = "."
        for step in range(total_steps):
            phase = step % 4
            candidates = self.transitions.get((phase, prev)) or self.fallback_by_phase[phase]
            chosen = rng.choice(candidates)
            tokens.append(chosen)
            prev = chosen

        hits: list[DrumHit] = []
        grid_lanes: dict[str, list[str]] = {code: [] for code in GM_DRUM_MAP}

        for step, tok in enumerate(tokens):
            active = set(tok) - {"."}
            # Swing delays odd 16th notes up to 45% of step duration
            swing_offset = int(step_ticks * request.swing) if step % 2 == 1 else 0
            for code in GM_DRUM_MAP:
                if code in active:
                    base_vel = 112 if code in ("K", "S", "C", "X") else 86
                    jitter = (
                        rng.randint(-request.humanize, request.humanize) if request.humanize else 0
                    )
                    vel = max(25, min(127, base_vel + jitter))
                    hits.append(
                        DrumHit(
                            step=step,
                            instrument=INSTRUMENT_LABELS[code],
                            midi_note=GM_DRUM_MAP[code],
                            velocity=vel,
                            tick_offset=swing_offset,
                        )
                    )
                    grid_lanes[code].append("x")
                else:
                    grid_lanes[code].append("-")

        ascii_grid = {
            INSTRUMENT_LABELS[code]: "".join(lane)
            for code, lane in grid_lanes.items()
            if "x" in lane
        }
        return GeneratedPattern(
            style=request.style,
            bpm=request.bpm,
            bars=request.bars,
            total_steps=total_steps,
            hits=hits,
            ascii_grid=ascii_grid,
        )
