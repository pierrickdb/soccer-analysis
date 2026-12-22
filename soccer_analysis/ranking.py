"""Rank players of one position with a weighted score.

Input is a table with one row per player: player_id, player_name,
majority_position, games_played and the metrics used in WEIGHTS, averaged
per match.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

WEIGHTS = {
    "striker": {
        "goals": 3, "shots": 2, "xg_per_shot": 1.5, "pass_completion_pct": 1.5,
        "assists": 1.2, "progressive_runs_total": 1, "aerial_duels_won": 1,
        "games_played": 1, "xg": 0.8, "xa": 0.8, "xa_per_shot": 0.8, "shot_assists": 0.8,
        "counterpressing_recovery_total": 0.7, "recoveries_final_third_total": 0.7,
        "progressive_passes_total": 0.7, "second_assists": 0.6, "passes_total": 0.6,
        "crosses": 0.6, "offensive_duels": 0.6,
    },
    "wing": {
        "assists": 4, "xa_per_shot": 4, "deep_completions": 4, "goals": 3,
        "xg_per_shot": 3, "xa": 3, "shots": 3, "progressive_passes_pass": 3,
        "progressive_runs_total": 3, "dribbles": 3, "offensive_duels": 3, "xg": 2,
        "pass_completion_pct": 2, "games_played": 2, "second_assists": 1,
        "aerial_duels_won": 1, "passes_complete": 0.7,
    },
    "goalkeeper": {
        "conceded_goals": 4, "shot_against_save_pct": 3, "shot_against_xg_save": 3,
        "pass_completion_pct": 3, "shot_against_save": 3, "long_pass_pct": 2,
        "aerial_duels_won": 1, "recoveries_duel": 1,
    },
}

# Fewer is better.
INVERTED = ["conceded_goals"]


def scale_metrics(stats, metrics):
    """Scale every metric to 0-1 across all players, with 1 always the best."""
    values = stats[metrics].astype(float)
    spread = (values.max() - values.min()).replace(0, 1)
    scaled = (values - values.min()) / spread
    for name in scaled.columns.intersection(INVERTED):
        scaled[name] = 1 - scaled[name]
    return scaled


def rank_players(stats, position):
    """Return the players of a position by rating, with their scaled metrics."""
    weights = pd.Series(WEIGHTS[position], dtype=float)
    scaled = scale_metrics(stats, list(weights.index))

    in_position = stats["majority_position"] == position
    if not in_position.any():
        raise ValueError(f"No players with position '{position}' in the table")
    scaled = scaled[in_position]
    rating = (scaled * weights).sum(axis=1) / weights.sum()

    ranked = scaled.copy()
    ranked.insert(0, "player_name", stats["player_name"])
    ranked.insert(1, "rating", rating)
    return ranked.sort_values("rating", ascending=False, ignore_index=True)


def top_stability(ranked, position, players=3, change=0.5, runs=5000, seed=0):
    """How often the top players stay the same when the weights change.

    Every weight is multiplied by a random factor between 1 - change and
    1 + change. Returns the share of runs with the same set of top players.
    """
    weights = pd.Series(WEIGHTS[position], dtype=float)
    factors = np.random.default_rng(seed).uniform(1 - change, 1 + change, (runs, len(weights)))
    ratings = ranked[list(weights.index)].to_numpy() @ (factors * weights.to_numpy()).T
    top = np.argsort(-ratings, axis=0)[:players]
    # Rows of `ranked` are sorted by rating, so the original top players are 0, 1, 2, ...
    return (np.sort(top, axis=0) == np.arange(len(top))[:, None]).all(axis=0).mean()


def radar_chart(ranked, position, players=3, metrics=6):
    """Compare the best players on the most heavily weighted metrics."""
    weights = WEIGHTS[position]
    names = sorted(weights, key=weights.get, reverse=True)[:metrics]
    angles = np.linspace(0, 2 * np.pi, len(names), endpoint=False)

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"projection": "polar"})
    ax.set_theta_zero_location("N")
    ax.set_ylim(0, 1)
    ax.set_yticks([0.25, 0.5, 0.75])
    ax.set_yticklabels([])
    ax.set_xticks(angles, [name.replace("_", " ") for name in names])
    ax.tick_params(pad=14)
    ax.grid(color="#dddddd")
    ax.spines["polar"].set_color("#dddddd")

    for (_, row), color in zip(ranked.head(players).iterrows(),
                               ("#2a78d6", "#eb6834", "#1baf7a")):
        values = row[names].astype(float).to_numpy()
        ax.plot(np.append(angles, angles[0]), np.append(values, values[0]),
                color=color, lw=2, label=f"{row['player_name']} ({row['rating']:.2f})")
        ax.fill(angles, values, color=color, alpha=0.12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=players, frameon=False)
    return fig
