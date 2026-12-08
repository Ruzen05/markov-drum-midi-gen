"""Typer CLI for markov-drum-midi-gen."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from markov_drum_midi_gen.models import DrumStyle, GeneratePatternRequest
from markov_drum_midi_gen.services.markov import MarkovDrumGenerator
from markov_drum_midi_gen.services.midi import encode_pattern_midi
from markov_drum_midi_gen.web import create_app

app = typer.Typer(help="Generate Markov-chain drum grooves and export General MIDI files.")
console = Console()


@app.command("styles")
def styles() -> None:
    """List built-in drum style training corpora."""
    for s in DrumStyle:
        console.print(f" - {s.value}")


@app.command("generate")
def generate(
    style: Annotated[DrumStyle, typer.Option(help="Groove training style.")] = DrumStyle.BOOM_BAP,
    bpm: Annotated[int, typer.Option(help="Tempo in beats per minute.")] = 92,
    bars: Annotated[int, typer.Option(help="Number of 4/4 bars to synthesize.")] = 4,
    swing: Annotated[float, typer.Option(help="16th-note swing ratio (0.0-0.45).")] = 0.15,
    seed: Annotated[int | None, typer.Option(help="Deterministic RNG seed.")] = None,
    out: Annotated[Path, typer.Option(help="Output .mid file path.")] = Path("groove.mid"),
) -> None:
    """Generate a drum groove and save it as a `.mid` file."""
    req = GeneratePatternRequest(style=style, bpm=bpm, bars=bars, swing=swing, seed=seed)
    pattern = MarkovDrumGenerator.for_request(req).generate(req)
    out.write_bytes(encode_pattern_midi(pattern))

    table = Table(title=f"{style.value} @ {bpm} BPM ({bars} bars)")
    table.add_column("Drum")
    table.add_column("Step Grid (16th notes)")
    for inst, lane in pattern.ascii_grid.items():
        table.add_row(inst, lane)
    console.print(table)
    console.print(f"[green]Wrote {len(pattern.hits)} MIDI drum hits[/green] to {out}")


@app.command("serve")
def serve(
    host: Annotated[str, typer.Option(help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Bind port.")] = 8000,
) -> None:
    """Run the FastAPI MIDI generator server."""
    uvicorn.run(create_app(), host=host, port=port)
