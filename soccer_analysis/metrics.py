"""Event filters and summary tables."""

import pandas as pd

from .data import has_tag, is_true

# Central area right in front of the goal, in 0-100 pitch coordinates.
CLOSE_RANGE_X = 100 / 1.2
CLOSE_RANGE_Y = (35 / 0.8, 45 / 0.8)

CARD_POINTS = {"fouls": 1, "yellow_cards": 3, "red_cards": 7}


# Filters: each returns the matching events.

def shots(events):
    return events[events["shot.onTarget"].notna()]


def progressive_passes(events):
    return events[has_tag(events, "progressive_pass")]


def progressive_runs(events):
    return events[has_tag(events, "progressive_run")]


def aerial_duels(events):
    return events[has_tag(events, "aerial_duel")]


def defensive_duels(events):
    return events[
        (events["type.primary"] == "duel")
        & has_tag(events, "defensive_duel")
        & events["groundDuel.stoppedProgress"].notna()
    ]


def success_rate(events, column):
    """Share of events (in %) where the column is True."""
    return 100 * is_true(events[column]).mean() if len(events) else float("nan")


# Tournament tables: one row per player.

def close_range_finishing(events, position="CF", min_shots=5):
    """Goals per shot on target from close range, worst finishers first."""
    close = events[
        is_true(events["shot.onTarget"])
        & (events["player.position"] == position)
        & (events["location.x"] >= CLOSE_RANGE_X)
        & events["location.y"].between(*CLOSE_RANGE_Y)
    ]
    table = (
        close.assign(goal=is_true(close["shot.isGoal"]))
        .groupby(["player.id", "player.name"])["goal"]
        .agg(shots_on_target="size", goals="sum")
        .reset_index()
    )
    table = table[table["shots_on_target"] >= min_shots]
    table["conversion"] = table["goals"] / table["shots_on_target"]
    return table.sort_values("conversion", ignore_index=True)


def goalkeeper_saves(events):
    """Saves per goalkeeper and the share of them that were reflex saves.

    A reflex save carries both the "save" and the "save_with_reflex" tag, so
    the "save" tag alone already counts every save once.
    """
    saves = events[has_tag(events, "save")]
    table = (
        saves.assign(reflex=has_tag(saves, "save_with_reflex"))
        .groupby(["player.id", "player.name"])["reflex"]
        .agg(saves="size", reflex_saves="sum")
        .reset_index()
    )
    table["reflex_share"] = table["reflex_saves"] / table["saves"]
    return table.sort_values("reflex_share", ascending=False, ignore_index=True)


def aggression(events):
    """Fouls and cards per player, combined into a weighted score."""
    fouls = events[(events["type.primary"] == "infraction") & has_tag(events, "foul")]
    table = (
        pd.DataFrame({
            "player.id": fouls["player.id"],
            "player.name": fouls["player.name"],
            "fouls": 1,
            "yellow_cards": is_true(fouls["infraction.yellowCard"]).astype(int),
            "red_cards": is_true(fouls["infraction.redCard"]).astype(int),
        })
        .groupby(["player.id", "player.name"])
        .sum()
        .reset_index()
    )
    table["score"] = sum(table[name] * points for name, points in CARD_POINTS.items())
    return table.sort_values("score", ascending=False, ignore_index=True)
