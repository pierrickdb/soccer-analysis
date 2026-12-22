"""Command line: python -m soccer_analysis {player,tournament,rank} ..."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pandas as pd

from . import metrics, plots, ranking
from .data import load_events


def _save(fig, path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"Saved {path}")


def run_player(args):
    figures = plots.player_report(load_events(args.data), args.name, args.role)
    slug = args.name.replace(".", "").replace(" ", "_").lower()
    for name, fig in figures.items():
        _save(fig, args.out / f"{slug}_{name}.png")


def run_tournament(args):
    events = load_events(args.data)
    _save(plots.goal_map(events), args.out / "all_goals.png")
    for name, table in {
        "close_range_finishing": metrics.close_range_finishing(events),
        "goalkeeper_saves": metrics.goalkeeper_saves(events),
        "aggression": metrics.aggression(events),
    }.items():
        table.to_csv(args.out / f"{name}.csv", index=False)
        print(f"\n{name}\n{table.head(10).to_string(index=False)}")


def run_rank(args):
    stats = pd.read_csv(args.stats)
    if args.players:
        stats = stats[stats["player_name"].isin(pd.read_csv(args.players)["player_name"])]
    ranked = ranking.rank_players(stats, args.position)
    ranked.to_csv(args.out / f"ranking_{args.position}.csv", index=False)
    print(ranked[["player_name", "rating"]].head(10).round(3).to_string(index=False))
    stable = ranking.top_stability(ranked, args.position)
    print(f"Same top 3 in {stable:.0%} of runs with weights changed by up to 50%")
    _save(ranking.radar_chart(ranked, args.position), args.out / f"radar_{args.position}.png")


def main():
    parser = argparse.ArgumentParser(prog="soccer_analysis")
    commands = parser.add_subparsers(required=True)

    player = commands.add_parser("player", help="plots for one player")
    player.add_argument("name", help="name as written in the data, e.g. 'J. Doku'")
    player.add_argument("--role", choices=plots.ROLES, required=True)
    player.set_defaults(run=run_player)

    tournament = commands.add_parser("tournament", help="goal map and player tables")
    tournament.set_defaults(run=run_tournament)

    rank = commands.add_parser("rank", help="weighted ranking for one position")
    rank.add_argument("position", choices=ranking.WEIGHTS)
    rank.add_argument("--stats", default="data/player_stats.csv",
                      help="CSV with one row per player")
    rank.add_argument("--players", help="CSV with player_name, to rank only these")
    rank.set_defaults(run=run_rank)

    for command in (player, tournament):
        command.add_argument("--data", default="data/matches", help="folder with match files")
    for command in (player, tournament, rank):
        command.add_argument("--out", type=Path, default=Path("output"))

    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    args.run(args)


if __name__ == "__main__":
    main()
