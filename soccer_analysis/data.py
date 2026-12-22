"""Load match event files and select the events of one player.

Every match is one JSON file with an "events" list. Coordinates run from 0 to
100 in both directions, and the team in possession always attacks towards x = 100.
"""

import json
from pathlib import Path

import pandas as pd


def load_events(data_dir):
    """Read all match files in a folder into one table, one row per event."""
    paths = sorted(Path(data_dir).glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"No .json match files found in {data_dir}")

    matches = []
    for path in paths:
        with open(path, encoding="utf-8") as file:
            match = pd.json_normalize(json.load(file)["events"])
        match["match"] = path.stem
        matches.append(match)
    return pd.concat(matches, ignore_index=True)


def player_events(events, player):
    """All events of one player, using the name as written in the data."""
    selected = events[events["player.name"] == player]
    if selected.empty:
        raise ValueError(f"No events found for player '{player}'")
    return selected


def has_tag(events, tag):
    """True for events whose secondary types include the given tag."""
    return events["type.secondary"].apply(
        lambda tags: isinstance(tags, list) and tag in tags
    )


def is_true(column):
    """Turn a True/False/missing column into plain booleans."""
    return column.eq(True)
