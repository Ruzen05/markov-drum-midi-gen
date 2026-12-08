# Markov Drum MIDI Generator

[![CI](https://github.com/Ruzen05/markov-drum-midi-gen/actions/workflows/ci.yml/badge.svg)](https://github.com/Ruzen05/markov-drum-midi-gen/actions/workflows/ci.yml)

A procedural rhythm synthesizer using positional Markov chains over multi-instrument drum tokens, supporting genre presets (`boom_bap`, `trap`, `house`, `breakbeat`), swing & velocity humanization, Rich step-grid display, and zero-dependency Standard MIDI File (`.mid`) output.

## Architecture

```mermaid
flowchart LR
    Corpus[Genre Rhythm Corpus / Custom Grid] --> Chain[Phase-Keyed Markov Chain]
    Chain --> Groove[Step Token Sampler + Swing/Humanizer]
    Groove --> Grid[ASCII Step Grid View]
    Groove --> SMF[SMF Format-0 Ch.10 MIDI Encoder]
```

## Quickstart

```bash
uv sync --dev
uv run drum-gen generate --style trap --bpm 140 --bars 4 --seed 7 --out trap.mid
```

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

## License

MIT
