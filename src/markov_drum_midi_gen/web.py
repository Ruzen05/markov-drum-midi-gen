"""FastAPI service for Markov drum generation and `.mid` download."""

from __future__ import annotations

from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse

from markov_drum_midi_gen.models import (
    DrumStyle,
    GeneratedPattern,
    GeneratePatternRequest,
)
from markov_drum_midi_gen.services.markov import MarkovDrumGenerator
from markov_drum_midi_gen.services.midi import encode_pattern_midi


def create_app() -> FastAPI:
    """Create the FastAPI drum pattern API and web preview."""
    app = FastAPI(title="Markov Drum MIDI Generator", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/styles")
    def api_styles() -> list[str]:
        return [s.value for s in DrumStyle]

    @app.post("/api/generate", response_model=GeneratedPattern)
    def api_generate(request: GeneratePatternRequest) -> GeneratedPattern:
        gen = MarkovDrumGenerator.for_request(request)
        return gen.generate(request)

    @app.get("/api/download.mid")
    def api_download_midi(
        style: DrumStyle = DrumStyle.BOOM_BAP,
        bpm: int = 92,
        bars: int = 4,
        swing: float = 0.15,
        seed: int | None = None,
    ) -> Response:
        req = GeneratePatternRequest(style=style, bpm=bpm, bars=bars, swing=swing, seed=seed)
        pattern = MarkovDrumGenerator.for_request(req).generate(req)
        midi_bytes = encode_pattern_midi(pattern)
        return Response(
            content=midi_bytes,
            media_type="audio/midi",
            headers={"Content-Disposition": f'attachment; filename="{style.value}_{bpm}bpm.mid"'},
        )

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        req = GeneratePatternRequest(style=DrumStyle.BOOM_BAP, bpm=92, bars=2, seed=42)
        pattern = MarkovDrumGenerator.for_request(req).generate(req)
        rows = "".join(
            f"<tr><th>{inst}</th><td><code>{lane}</code></td></tr>"
            for inst, lane in pattern.ascii_grid.items()
        )
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Markov Drum MIDI Generator</title></head><body>"
            "<h1>Markov Drum Pattern Generator</h1>"
            f"<p>Sample Preview: {pattern.style.value} @ {pattern.bpm} BPM</p>"
            f"<table border='1' cellpadding='6'>{rows}</table>"
            "<p><a href='/api/download.mid?style=boom_bap&bpm=92&bars=4&seed=42'>"
            "Download Sample MIDI</a></p></body></html>"
        )

    return app
