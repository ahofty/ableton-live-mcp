"""Session clip search through the real bridge dispatch, with simulated Live objects."""

from types import SimpleNamespace

import pytest

from ableton_live_mcp.connection import AbletonCommandError
from ableton_live_mcp.tools import clips as clip_tools


def track(name, slots, scenes=4):
    def slot(i):
        if i not in slots:
            return SimpleNamespace(has_clip=False)
        clip_name, midi = slots[i]
        clip = SimpleNamespace(name=clip_name, is_midi_clip=midi, length=8.0)
        return SimpleNamespace(has_clip=True, clip=clip)

    return SimpleNamespace(name=name, clip_slots=[slot(i) for i in range(scenes)])


@pytest.fixture
def find(bridge, bridge_connection, monkeypatch):
    bridge._song.scenes = [SimpleNamespace(name=n) for n in ("Intro", "", ">> Drop", "Outro")]
    bridge._song.tracks = [
        track("Bass", {0: ("Acid loop", True), 2: ("ACID fill", True), 3: ("Sub", True)}),
        track("Vox", {1: ("placid", False)}),
    ]
    monkeypatch.setattr(clip_tools, "get_ableton_connection", lambda: bridge_connection)
    return clip_tools.find_clips


def test_finds_clips_in_every_track_with_usable_indices(find):
    found = find("acid")
    assert [(c["track_index"], c["clip_index"], c["name"]) for c in found["clips"]] == [
        (0, 0, "Acid loop"),
        (0, 2, "ACID fill"),
        (1, 1, "placid"),
    ]
    assert found["clips"][1] == {
        "track_index": 0,
        "track_name": "Bass",
        "clip_index": 2,
        "scene_number": 3,
        "scene_name": ">> Drop",
        "name": "ACID fill",
        "is_midi_clip": True,
        "length": 8.0,
    }
    assert found["match_count"] == 3 and not found["truncated"] and not found["partial"]


def test_limit_keeps_the_real_match_count(find):
    found = find("acid", limit=1)
    assert len(found["clips"]) == 1
    assert found["match_count"] == 3 and found["truncated"]
    assert find("nothing like this")["clips"] == []


def test_query_is_literal_text(find, bridge):
    bridge._song.tracks[1] = track("Vox", {1: ("a.c (dub)", False)})
    assert [c["name"] for c in find(".c (")["clips"]] == ["a.c (dub)"]


def test_scan_spans_ticks_without_losing_or_repeating_clips(find, bridge):
    bridge._SCAN_TICK_SECONDS = 0  # one slot per tick
    assert [c["name"] for c in find("acid")["clips"]] == ["Acid loop", "ACID fill", "placid"]


def test_scan_stops_when_tracks_change_or_time_runs_out(find, bridge):
    bridge._SCAN_TICK_SECONDS = 0
    original = bridge._schedule_main
    calls = []

    def schedule(callback, on_disconnect=None):
        calls.append(callback)
        if len(calls) == 4:
            bridge._song.tracks = bridge._song.tracks[1:]
        return original(callback, on_disconnect=on_disconnect)

    bridge._schedule_main = schedule
    changed = find("acid")
    assert changed["partial"] and changed["limit_reason"] == "session_changed"

    bridge._schedule_main = original
    bridge._SCAN_TOTAL_SECONDS = 0
    late = find("acid")
    assert late["partial"] and late["limit_reason"] == "scan_budget"


@pytest.mark.parametrize("params", [{"query": "  "}, {"query": "a", "limit": 0}, {"query": 3}, {}])
def test_bad_searches_are_rejected(bridge_connection, params):
    with pytest.raises(AbletonCommandError):
        bridge_connection.send_command("find_clips", params)
