"""Pure-Python Standard MIDI File (SMF Format 0) serializer for GM drum tracks."""

from __future__ import annotations

import struct

from markov_drum_midi_gen.models import GeneratedPattern


def _encode_vlq(value: int) -> bytes:
    """Encode a non-negative integer as a MIDI Variable-Length Quantity."""
    buf = [value & 0x7F]
    value >>= 7
    while value:
        buf.append((value & 0x7F) | 0x80)
        value >>= 7
    buf.reverse()
    return bytes(buf)


def encode_pattern_midi(pattern: GeneratedPattern, ppqn: int = 480) -> bytes:
    """Serialize a `GeneratedPattern` to a valid General MIDI `.mid` byte payload."""
    step_ticks = ppqn // 4
    us_per_quarter = int(60_000_000 / max(40, pattern.bpm))

    # Build absolute-tick events on MIDI channel 10 (0-indexed status channel 9)
    raw_events: list[tuple[int, int, bytes]] = [
        (0, 0, b"\xff\x51\x03" + us_per_quarter.to_bytes(3, "big"))
    ]

    note_dur = max(30, step_ticks // 2)
    for hit in pattern.hits:
        start_tick = hit.step * step_ticks + hit.tick_offset
        end_tick = start_tick + note_dur
        note_on = bytes([0x99, hit.midi_note & 0x7F, hit.velocity & 0x7F])
        note_off = bytes([0x89, hit.midi_note & 0x7F, 0x00])
        raw_events.append((start_tick, 2, note_on))
        raw_events.append((end_tick, 1, note_off))

    end_tick = pattern.total_steps * step_ticks
    raw_events.append((end_tick, 3, b"\xff\x2f\x00"))  # End of Track meta event
    raw_events.sort(key=lambda ev: (ev[0], ev[1]))

    track_body = bytearray()
    last_tick = 0
    for tick, _order, payload in raw_events:
        delta = max(0, tick - last_tick)
        track_body.extend(_encode_vlq(delta))
        track_body.extend(payload)
        last_tick = tick

    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, ppqn)
    track = b"MTrk" + struct.pack(">I", len(track_body)) + bytes(track_body)
    return header + track
