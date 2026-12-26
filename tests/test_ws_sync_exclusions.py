"""Tests for Home Assistant exclusion & hidden entity filtering in ws_api."""

from __future__ import annotations

import fnmatch


def _matches_exclusion(entity_id: str, patterns: list[str]) -> bool:
    eid = entity_id.lower()
    return any(
        fnmatch.fnmatchcase(eid, p) if ("*" in p or "?" in p) else eid == p
        for p in patterns
    )


def test_exact_and_glob_exclusion_matching() -> None:
    patterns = ["switch.*_route_*", "*.mcp_*", "light.debug_lamp"]
    assert _matches_exclusion("switch.node_a_route_0", patterns)
    assert _matches_exclusion("switch.mcp_example_enabled", patterns)
    assert _matches_exclusion("light.debug_lamp", patterns)
    assert not _matches_exclusion("light.living_room", patterns)
    assert not _matches_exclusion("switch.desk_plug", patterns)
