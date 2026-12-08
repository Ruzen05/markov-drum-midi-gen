"""Tests for Markov drum generation, MIDI binary headers, CLI, and FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from markov_drum_midi_gen.cli import app as cli_app
from markov_drum_midi_gen.models import DrumStyle, GeneratePatternRequest
from markov_drum_midi_gen.services.markov import MarkovDrumGenerator
from markov_drum_midi_gen.services.midi import encode_pattern_midi
from markov_drum_midi_gen.web import create_app


def test_markov_determinism_and_smf_binary_structure() -> None:
    req = GeneratePatternRequest(style=DrumStyle.TRAP, bpm=140, bars=2, seed=123)
    p1 = MarkovDrumGenerator.for_request(req).generate(req)
    p2 = MarkovDrumGenerator.for_request(req).generate(req)
    assert p1.hits == p2.hits
    assert len(p1.hits) > 0

    midi_bytes = encode_pattern_midi(p1)
    assert midi_bytes.startswith(b"MThd")
    assert b"MTrk" in midi_bytes
    assert midi_bytes.endswith(b"\xff\x2f\x00")


def test_cli_generate_and_api_download(tmp_path: Path) -> None:
    out_mid = tmp_path / "beat.mid"
    runner = CliRunner()
    res = runner.invoke(
        cli_app,
        ["generate", "--style", "house", "--bpm", "124", "--bars", "2", "--out", str(out_mid)],
    )
    assert res.exit_code == 0, res.output
    assert out_mid.exists()
    assert out_mid.read_bytes().startswith(b"MThd")

    client = TestClient(create_app())
    assert client.get("/health").json() == {"status": "ok"}
    dl = client.get("/api/download.mid?style=breakbeat&bpm=135&bars=2&seed=9")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "audio/midi"
    assert dl.content.startswith(b"MThd")
