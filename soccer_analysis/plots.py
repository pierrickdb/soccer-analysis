"""Pitch plots. Every function returns a matplotlib figure."""

from matplotlib.lines import Line2D
from mplsoccer import Pitch

from . import metrics
from .data import is_true, player_events

SUCCESS = "#2a78d6"
FAILURE = "#e34948"
NEUTRAL = "#6b6b6b"


def _draw_pitch(title):
    pitch = Pitch(pitch_type="wyscout", pitch_color="white", line_color="#b5b5b5")
    fig, ax = pitch.draw(figsize=(9, 6.4))
    ax.set_title(title, fontsize=13, pad=10)
    return pitch, fig, ax


def _legend(ax, handles):
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.02),
              ncol=len(handles), frameon=False)


def _plot_outcomes(ax, pitch, events, column, labels):
    """Successful events as filled circles, unsuccessful ones as crosses."""
    success = is_true(events[column])
    for mask, color, marker, size in (
        (~success, FAILURE, "x", 55), (success, SUCCESS, "o", 70)
    ):
        pitch.scatter(events.loc[mask, "location.x"], events.loc[mask, "location.y"],
                      ax=ax, color=color, marker=marker, s=size, zorder=3)
    return [
        Line2D([], [], color=SUCCESS, marker="o", ls="", label=labels[0]),
        Line2D([], [], color=FAILURE, marker="x", ls="", label=labels[1]),
    ]


def _plot_arrows(ax, pitch, events, end, color, **kwargs):
    if len(events):
        pitch.arrows(events["location.x"], events["location.y"],
                     events[f"{end}.x"], events[f"{end}.y"],
                     ax=ax, color=color, width=1.5, headwidth=5, headlength=5, **kwargs)


def heatmap(events, player):
    """Where the player was involved, as a density over all their events."""
    pitch, fig, ax = _draw_pitch(f"{player}: all actions")
    pitch.kdeplot(events["location.x"], events["location.y"], ax=ax, fill=True,
                  levels=30, alpha=0.8, cmap="Blues", thresh=0.05)
    return fig


def shot_map(events, player, movement=None):
    """Shots and goals, optionally with progressive "passes" or "runs"."""
    shots = metrics.shots(events)
    goals = int(is_true(shots["shot.isGoal"]).sum())
    title = f"{player}: {goals} goals from {len(shots)} shots"
    if movement:
        title += f", with progressive {movement}"
    pitch, fig, ax = _draw_pitch(title)

    handles = _plot_outcomes(ax, pitch, shots, "shot.isGoal", ("Goal", "No goal"))
    if movement == "passes":
        _plot_arrows(ax, pitch, metrics.progressive_passes(events),
                     "pass.endLocation", NEUTRAL, alpha=0.6)
    elif movement == "runs":
        _plot_arrows(ax, pitch, metrics.progressive_runs(events),
                     "carry.endLocation", NEUTRAL, alpha=0.6)
    if movement:
        handles.append(Line2D([], [], color=NEUTRAL, label=f"Progressive {movement}"))
    _legend(ax, handles)
    return fig


def progressive_pass_map(events, player):
    """Progressive passes, split into accurate and inaccurate ones."""
    passes = metrics.progressive_passes(events)
    rate = metrics.success_rate(passes, "pass.accurate")
    pitch, fig, ax = _draw_pitch(
        f"{player}: {len(passes)} progressive passes, {rate:.0f}% accurate")
    accurate = is_true(passes["pass.accurate"])
    _plot_arrows(ax, pitch, passes[accurate], "pass.endLocation", SUCCESS)
    _plot_arrows(ax, pitch, passes[~accurate], "pass.endLocation", FAILURE)
    _legend(ax, [Line2D([], [], color=SUCCESS, label="Accurate"),
                 Line2D([], [], color=FAILURE, label="Inaccurate")])
    return fig


def _duel_map(duels, player, kind, column):
    rate = metrics.success_rate(duels, column)
    pitch, fig, ax = _draw_pitch(f"{player}: {len(duels)} {kind} duels, {rate:.0f}% won")
    _legend(ax, _plot_outcomes(ax, pitch, duels, column, ("Won", "Lost")))
    return fig


def aerial_duel_map(events, player):
    """Aerial duels. Won means the player touched the ball first."""
    return _duel_map(metrics.aerial_duels(events), player, "aerial", "aerialDuel.firstTouch")


def defensive_duel_map(events, player):
    """Defensive ground duels. Won means the attacker's progress was stopped."""
    return _duel_map(metrics.defensive_duels(events), player, "defensive",
                     "groundDuel.stoppedProgress")


def goal_map(events, longest=10):
    """All goals of the tournament, with the longest-range ones highlighted."""
    goals = events[is_true(events["shot.isGoal"])].sort_values("location.x")
    pitch, fig, ax = _draw_pitch(f"All {len(goals)} goals of the tournament")
    far, rest = goals.iloc[:longest], goals.iloc[longest:]
    pitch.scatter(rest["location.x"], rest["location.y"], ax=ax, color=SUCCESS, s=25,
                  edgecolors="white", linewidths=0.5, zorder=3)
    pitch.scatter(far["location.x"], far["location.y"], ax=ax, color=FAILURE, marker="D",
                  s=60, edgecolors="white", zorder=4)
    _legend(ax, [
        Line2D([], [], color=SUCCESS, marker="o", ls="", label="Goal"),
        Line2D([], [], color=FAILURE, marker="D", ls="",
               label=f"{len(far)} farthest from the goal line"),
    ])
    return fig


# Which plots describe a player in each role.
ROLES = {
    "striker": {"heatmap": heatmap, "shots": shot_map},
    "winger": {
        "heatmap": heatmap,
        "shots_and_runs": lambda e, p: shot_map(e, p, movement="runs"),
    },
    "midfielder": {
        "heatmap": heatmap,
        "shots_and_passes": lambda e, p: shot_map(e, p, movement="passes"),
        "defensive_duels": defensive_duel_map,
    },
    "centre-back": {
        "heatmap": heatmap,
        "aerial_duels": aerial_duel_map,
        "defensive_duels": defensive_duel_map,
    },
    "wing-back": {
        "heatmap": heatmap,
        "progressive_passes": progressive_pass_map,
        "defensive_duels": defensive_duel_map,
    },
}


def player_report(events, player, role):
    """All plots for one player as a {plot name: figure} dictionary."""
    selected = player_events(events, player)
    return {name: plot(selected, player) for name, plot in ROLES[role].items()}
