# Football Player Analysis

**Who were the best young players of the UEFA Euro 2024 qualifiers, and what did they actually do on the pitch?**

This project ranks players aged 22 or younger with a weighted score, and turns raw match event data into plots for single players and the whole tournament.

## Result

| | Strikers | Rating | Wingers | Rating |
|---:|---|---:|---|---:|
| 1 | **Rasmus Højlund** | 0.59 | **Jérémy Doku** | 0.64 |
| 2 | Benjamin Šeško | 0.42 | Bukayo Saka | 0.44 |
| 3 | Evan Ferguson | 0.38 | Johan Bakayoko | 0.42 |

| Strikers | Wingers |
|---|---|
| ![Radar chart of the top three strikers](figures/radar_strikers.png) | ![Radar chart of the top three wingers](figures/radar_wingers.png) |

*The six most heavily weighted metrics per position. The outer ring is the best value among all young players compared.*

**The top three do not depend on the exact weights.** They stayed the same in all 5,000 runs in which every weight was randomly changed by up to 50%.

## How the ranking works

1. Take each player's average per match for 17 to 19 metrics, such as goals, expected goals (xG), expected assists (xA) and dribbles.
2. Scale every metric to 0–1 across the 55 young players with at least six matches.
3. Combine the metrics with weights chosen by hand for each position. Goals count most for strikers. Assists, expected assists per shot and deep completions count most for wingers.

The weights are in [`ranking.py`](soccer_analysis/ranking.py). It also has a set for goalkeepers, but no young goalkeeper is in the data.

## Player and tournament plots

![Dani Carvajal's progressive passes](figures/carvajal_progressive_passes.png)

*Dani Carvajal's progressive passes over eight qualifiers. 86% were accurate (purple), the rest are shown in red.*

| All 675 goals in the data | Luka Modrić's actions |
|---|---|
| ![Map of all goals](figures/all_goals.png) | ![Heatmap of Luka Modrić](figures/modric_heatmap.png) |

*Left: diamonds mark the ten goals scored farthest from the goal line. The triangle and the square mark goals from close to the touchlines.*

Each role gets the plots that matter for it:

| Role | Plots |
|---|---|
| Striker | heatmap, shots and goals |
| Winger | heatmap, shots with progressive runs |
| Midfielder | heatmap, shots with progressive passes, defensive duels |
| Centre-back | heatmap, aerial duels, defensive duels |
| Wing-back | heatmap, progressive passes, defensive duels |

For the whole tournament there are tables of close-range finishing, reflex saves, and fouls and cards.

## How to run

```bash
pip install -r requirements.txt
python -m soccer_analysis rank striker --players data/young_players.csv
python -m soccer_analysis player "J. Doku" --role winger
python -m soccer_analysis tournament
```

Results are saved in `output/`. The tests use small made-up matches and need no data:

```bash
python -m pytest
```

The data was provided by a professor for this project and is not included. The ranking reads `data/player_stats.csv`, with one row per player. The plots read one JSON file per match from `data/matches/`, each with an `events` list in the Wyscout event format.

## Limitations

- **Few matches.** Each player has only six to ten matches, so single percentages rest on small samples.
- **Small groups.** The ranking compares ten strikers and eight wingers.
- **Not adjusted for minutes played.** Values are averages per match, so substitutes are at a disadvantage.
- **Opponents are not considered.** A goal against a weak team counts as much as one against a strong team.

## Background

This started as an exploratory notebook by Pierrick de Boer, Noah and Tankred. While rewriting it as a package, I fixed several errors:

- Per-match values were added up over matches, including rates such as pass completion. This rewarded playing more games. With averages, Ferguson replaces Samorodov in the top three strikers.
- One defender's aerial duel plot showed the previous player's duels.
- Reflex saves were counted twice in the goalkeeper table.

The ranking was recomputed with the rewritten code. The pitch plots above come from the original notebook, because the match files were no longer available. The new plotting code has been tested on made-up matches only.
