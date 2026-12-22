"""Checks on small hand-made matches, so no real match data is needed."""

import json

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from soccer_analysis import metrics, plots, ranking
from soccer_analysis.data import load_events, player_events


def event(player, primary, secondary=(), x=50, y=50, position="CF", **details):
    return {
        "type": {"primary": primary, "secondary": list(secondary)},
        "location": {"x": x, "y": y},
        "player": {"id": sum(map(ord, player)), "name": player, "position": position},
        "shot": None, "pass": None, "carry": None,
        "groundDuel": None, "aerialDuel": None, "infraction": None,
        **details,
    }


def shot(player, goal, on_target=True, x=95, y=50):
    return event(player, "shot", x=x, y=y, shot={"isGoal": goal, "onTarget": on_target})


@pytest.fixture
def events(tmp_path):
    rng = np.random.default_rng(0)
    first = [event("A. Star", "touch", x=x, y=y) for x, y in rng.uniform(20, 90, (30, 2))]
    first += [shot("A. Star", True)] + [shot("A. Star", False) for _ in range(4)]
    first += [shot("A. Star", True, x=60), shot("A. Star", False, on_target=False)]
    first += [
        event("A. Star", "pass", ["progressive_pass"],
              **{"pass": {"accurate": ok, "endLocation": {"x": 80, "y": 40}}})
        for ok in (True, True, True, False)
    ]
    first += [event("A. Star", "acceleration", ["progressive_run"],
                    carry={"endLocation": {"x": 85, "y": 30}})]
    second = [
        event("A. Star", "duel", ["defensive_duel"], groundDuel={"stoppedProgress": won})
        for won in (True, False)
    ]
    second += [
        event("A. Star", "duel", ["aerial_duel"], aerialDuel={"firstTouch": won, "height": 185})
        for won in (True, True, False, False)
    ]
    second += [event("B. Keeper", "shot_against", tags, position="GK")
               for tags in (["save"], ["save"], ["save"], ["save", "save_with_reflex"])]
    second += [
        event("C. Tough", "infraction", ["foul"],
              infraction={"yellowCard": yellow, "redCard": red})
        for yellow, red in ((False, False), (True, False), (False, True))
    ]
    for name, content in (("1", first), ("2", second)):
        (tmp_path / f"{name}.json").write_text(json.dumps({"events": content}))
    return load_events(tmp_path)


def test_loads_every_match(events):
    assert set(events["match"]) == {"1", "2"}


def test_missing_data_and_players_are_reported(events, tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(FileNotFoundError):
        load_events(tmp_path / "empty")
    with pytest.raises(ValueError, match="Nobody"):
        player_events(events, "Nobody")


def test_filters_and_rates(events):
    star = player_events(events, "A. Star")
    assert len(metrics.shots(star)) == 7
    assert len(metrics.progressive_runs(star)) == 1
    assert metrics.success_rate(metrics.progressive_passes(star), "pass.accurate") == 75
    assert metrics.success_rate(metrics.defensive_duels(star), "groundDuel.stoppedProgress") == 50
    assert metrics.success_rate(metrics.aerial_duels(star), "aerialDuel.firstTouch") == 50


def test_finishing_only_counts_close_shots_on_target(events):
    row = metrics.close_range_finishing(events).iloc[0]
    assert (row["shots_on_target"], row["goals"], row["conversion"]) == (5, 1, 0.2)


def test_reflex_saves_are_not_counted_twice(events):
    row = metrics.goalkeeper_saves(events).iloc[0]
    assert (row["saves"], row["reflex_saves"], row["reflex_share"]) == (4, 1, 0.25)


def test_aggression_score(events):
    row = metrics.aggression(events).iloc[0]
    assert (row["fouls"], row["yellow_cards"], row["red_cards"]) == (3, 1, 1)
    assert row["score"] == 3 * 1 + 3 + 7


@pytest.mark.parametrize("role", plots.ROLES)
def test_report_draws_every_plot(events, role):
    figures = plots.player_report(events, "A. Star", role)
    assert set(figures) == set(plots.ROLES[role])
    plt.close("all")


def test_goal_map(events):
    assert "2 goals" in plots.goal_map(events).axes[0].get_title()


def stats_table(position, rows):
    table = pd.DataFrame(0.0, index=range(len(rows)), columns=list(ranking.WEIGHTS[position]))
    table["player_name"] = [name for name, _ in rows]
    table["majority_position"] = position
    table["games_played"] = 1
    for i, (_, values) in enumerate(rows):
        for column, value in values.items():
            table.loc[i, column] = value
    return table


def test_ranking_uses_the_weights():
    stats = stats_table("striker", [("Low", {}), ("Goals", {"goals": 5}), ("Crosses", {"crosses": 5})])
    ranked = ranking.rank_players(stats, "striker")
    assert list(ranked["player_name"]) == ["Goals", "Crosses", "Low"]
    assert ranked["rating"][0] == pytest.approx(3 / sum(ranking.WEIGHTS["striker"].values()))
    ranking.radar_chart(ranked, "striker")


def test_metrics_are_scaled_across_all_positions():
    stats = pd.concat([
        stats_table("striker", [("Striker", {"goals": 1})]),
        stats_table("wing", [("Winger", {"goals": 2})]),
    ], ignore_index=True).fillna(0)
    assert list(ranking.scale_metrics(stats, ["goals"])["goals"]) == [0, 1]


def test_conceded_goals_count_against_a_goalkeeper():
    stats = stats_table("goalkeeper", [("Leaky", {"conceded_goals": 9}), ("Solid", {})])
    assert ranking.rank_players(stats, "goalkeeper")["player_name"][0] == "Solid"


def test_stability_separates_clear_from_close_rankings():
    names = ["A", "B", "C", "D"]
    clear = stats_table("striker", [(n, {"goals": g}) for n, g in zip(names, (9, 8, 7, 0))])
    close = stats_table("striker", [
        ("A", {"goals": 9, "shots": 9}), ("B", {"goals": 8, "shots": 8}),
        ("C", {"xg": 5}), ("D", {"xa": 5}),
    ])
    assert ranking.top_stability(ranking.rank_players(clear, "striker"), "striker") == 1
    assert 0.3 < ranking.top_stability(ranking.rank_players(close, "striker"), "striker") < 0.7
