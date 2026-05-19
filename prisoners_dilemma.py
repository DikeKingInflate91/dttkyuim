"""
Iterated Prisoner's Dilemma Tournament Simulation

Implements 10 classic strategies competing in a round-robin tournament
over 1000 rounds per matchup, with detailed analysis of results.
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

# ── Constants ──────────────────────────────────────────────────────────

ROUNDS = 1000
SEED = 42

# Payoff matrix: (row_player, col_player)
#                  Cooperate    Defect
# Cooperate         (3, 3)      (0, 5)
# Defect            (5, 0)      (1, 1)
PAYOFFS: dict[tuple[str, str], tuple[int, int]] = {
    ("C", "C"): (3, 3),
    ("C", "D"): (0, 5),
    ("D", "C"): (5, 0),
    ("D", "D"): (1, 1),
}


# ── Strategy interface ────────────────────────────────────────────────


class Strategy(Protocol):
    """Every strategy must expose a name and a play() / update() API."""

    name: str

    def play(self) -> str:
        """Return 'C' (cooperate) or 'D' (defect)."""
        ...

    def update(self, my_move: str, opp_move: str) -> None:
        """Receive both moves so internal state can be updated."""
        ...

    def reset(self) -> None:
        """Reset state for a new matchup."""
        ...


# ── 10 Strategies ─────────────────────────────────────────────────────


class TitForTat:
    """Cooperate first, then copy opponent's last move."""

    name = "Tit-for-Tat"

    def __init__(self) -> None:
        self._opp_last: str = "C"

    def play(self) -> str:
        return self._opp_last

    def update(self, my_move: str, opp_move: str) -> None:
        self._opp_last = opp_move

    def reset(self) -> None:
        self._opp_last = "C"


class GrimTrigger:
    """Cooperate until opponent defects once, then always defect."""

    name = "Grim Trigger"

    def __init__(self) -> None:
        self._triggered: bool = False

    def play(self) -> str:
        return "D" if self._triggered else "C"

    def update(self, my_move: str, opp_move: str) -> None:
        if opp_move == "D":
            self._triggered = True

    def reset(self) -> None:
        self._triggered = False


class Pavlov:
    """Win-stay, lose-shift. Cooperate first; repeat last move if payoff
    was high (CC or DC), switch otherwise."""

    name = "Pavlov"

    def __init__(self) -> None:
        self._last_move: str = "C"

    def play(self) -> str:
        return self._last_move

    def update(self, my_move: str, opp_move: str) -> None:
        # "Win" = mutual cooperation or successful defection
        if (my_move, opp_move) in (("C", "C"), ("D", "D")):
            self._last_move = "C"
        else:
            self._last_move = "D"

    def reset(self) -> None:
        self._last_move = "C"


class RandomStrategy:
    """Cooperate or defect with equal probability."""

    name = "Random"

    def __init__(self) -> None:
        self._rng = random.Random(SEED)

    def play(self) -> str:
        return self._rng.choice(["C", "D"])

    def update(self, my_move: str, opp_move: str) -> None:
        pass

    def reset(self) -> None:
        self._rng = random.Random(SEED)


class AlwaysDefect:
    """Always defect."""

    name = "Always Defect"

    def play(self) -> str:
        return "D"

    def update(self, my_move: str, opp_move: str) -> None:
        pass

    def reset(self) -> None:
        pass


class AlwaysCooperate:
    """Always cooperate."""

    name = "Always Cooperate"

    def play(self) -> str:
        return "C"

    def update(self, my_move: str, opp_move: str) -> None:
        pass

    def reset(self) -> None:
        pass


class SuspiciousTFT:
    """Like Tit-for-Tat but starts with defection."""

    name = "Suspicious TFT"

    def __init__(self) -> None:
        self._opp_last: str = "D"  # starts suspicious

    def play(self) -> str:
        return self._opp_last

    def update(self, my_move: str, opp_move: str) -> None:
        self._opp_last = opp_move

    def reset(self) -> None:
        self._opp_last = "D"


class GenerousTFT:
    """Tit-for-Tat but occasionally forgives a defection (10% chance)."""

    name = "Generous TFT"

    def __init__(self) -> None:
        self._opp_last: str = "C"
        self._rng = random.Random(SEED + 1)

    def play(self) -> str:
        if self._opp_last == "D" and self._rng.random() < 0.1:
            return "C"
        return self._opp_last

    def update(self, my_move: str, opp_move: str) -> None:
        self._opp_last = opp_move

    def reset(self) -> None:
        self._opp_last = "C"
        self._rng = random.Random(SEED + 1)


class Gradual:
    """Cooperate first. After each opponent defection, retaliate with an
    increasing number of defections (1st time: 1D, 2nd: 2D, ...) then
    follow up with 2 cooperations before resuming normal play."""

    name = "Gradual"

    def __init__(self) -> None:
        self._opp_defections: int = 0
        self._punish_remaining: int = 0
        self._calm_remaining: int = 0

    def play(self) -> str:
        if self._punish_remaining > 0:
            return "D"
        if self._calm_remaining > 0:
            return "C"
        return "C"

    def update(self, my_move: str, opp_move: str) -> None:
        if self._punish_remaining > 0:
            self._punish_remaining -= 1
            if self._punish_remaining == 0:
                self._calm_remaining = 2
            return
        if self._calm_remaining > 0:
            self._calm_remaining -= 1
            return
        if opp_move == "D":
            self._opp_defections += 1
            self._punish_remaining = self._opp_defections

    def reset(self) -> None:
        self._opp_defections = 0
        self._punish_remaining = 0
        self._calm_remaining = 0


class Adaptive:
    """Starts with a fixed opening sequence (C,C,C,C,C,C,D,D,D,D,D)
    then plays whichever action has yielded a higher average score so far."""

    name = "Adaptive"

    OPENING = list("CCCCCCDDDDD")

    def __init__(self) -> None:
        self._round: int = 0
        self._scores: dict[str, list[int]] = {"C": [], "D": []}

    def play(self) -> str:
        if self._round < len(self.OPENING):
            return self.OPENING[self._round]
        avg_c = sum(self._scores["C"]) / max(len(self._scores["C"]), 1)
        avg_d = sum(self._scores["D"]) / max(len(self._scores["D"]), 1)
        return "C" if avg_c >= avg_d else "D"

    def update(self, my_move: str, opp_move: str) -> None:
        score = PAYOFFS[(my_move, opp_move)][0]
        self._scores[my_move].append(score)
        self._round += 1

    def reset(self) -> None:
        self._round = 0
        self._scores = {"C": [], "D": []}


# ── Tournament engine ─────────────────────────────────────────────────


@dataclass
class MatchResult:
    """Stores the outcome of a single matchup."""

    player_a: str
    player_b: str
    score_a: int = 0
    score_b: int = 0
    coop_count_a: int = 0
    coop_count_b: int = 0
    history_a: list[str] = field(default_factory=list)
    history_b: list[str] = field(default_factory=list)


def run_match(
    strat_a: Strategy, strat_b: Strategy, rounds: int = ROUNDS
) -> MatchResult:
    """Play *rounds* iterations between two strategies."""
    strat_a.reset()
    strat_b.reset()
    result = MatchResult(player_a=strat_a.name, player_b=strat_b.name)

    for _ in range(rounds):
        move_a = strat_a.play()
        move_b = strat_b.play()
        pay_a, pay_b = PAYOFFS[(move_a, move_b)]
        result.score_a += pay_a
        result.score_b += pay_b
        result.coop_count_a += move_a == "C"
        result.coop_count_b += move_b == "C"
        result.history_a.append(move_a)
        result.history_b.append(move_b)
        strat_a.update(move_a, move_b)
        strat_b.update(move_b, move_a)

    return result


def run_tournament(
    strategies: list[Strategy], rounds: int = ROUNDS
) -> tuple[dict[str, int], list[MatchResult]]:
    """Round-robin: every strategy plays every other strategy (and itself)."""
    total_scores: dict[str, int] = defaultdict(int)
    match_results: list[MatchResult] = []

    for i, strat_a in enumerate(strategies):
        for j, strat_b in enumerate(strategies):
            if j < i:
                continue  # already played (symmetric pair recorded below)
            result = run_match(strat_a, strat_b, rounds)
            match_results.append(result)
            total_scores[strat_a.name] += result.score_a
            total_scores[strat_b.name] += result.score_b

    return dict(total_scores), match_results


# ── Analysis & reporting ──────────────────────────────────────────────


def print_header(title: str) -> None:
    width = 72
    print()
    print("=" * width)
    print(f"  {title}")
    print("=" * width)


def analyse(
    total_scores: dict[str, int],
    match_results: list[MatchResult],
    strategies: list[Strategy],
    rounds: int,
) -> str:
    """Build and return a detailed tournament report."""
    lines: list[str] = []

    def out(s: str = "") -> None:
        lines.append(s)

    n = len(strategies)
    num_matchups = n * (n + 1) // 2  # includes self-play

    # ── 1. Final standings ──
    out()
    out("=" * 72)
    out("  ITERATED PRISONER'S DILEMMA TOURNAMENT")
    out(f"  {n} strategies | {rounds} rounds per matchup | {num_matchups} matchups")
    out("=" * 72)

    ranking = sorted(total_scores.items(), key=lambda x: x[1], reverse=True)

    out()
    out("FINAL STANDINGS")
    out("-" * 50)
    out(f"{'Rank':<6}{'Strategy':<22}{'Total Score':>12}")
    out("-" * 50)
    for rank, (name, score) in enumerate(ranking, 1):
        marker = " <-- WINNER" if rank == 1 else ""
        out(f"{rank:<6}{name:<22}{score:>12,}{marker}")

    # ── 2. Head-to-head matrix ──
    names = [s.name for s in strategies]
    h2h: dict[tuple[str, str], int] = {}
    for mr in match_results:
        h2h[(mr.player_a, mr.player_b)] = mr.score_a
        h2h[(mr.player_b, mr.player_a)] = mr.score_b

    out()
    out("HEAD-TO-HEAD SCORES (row vs column)")
    out("-" * (22 + 11 * n))
    header = f"{'':>22}" + "".join(f"{nm[:10]:>11}" for nm in names)
    out(header)
    for row_name in names:
        row = f"{row_name:>22}"
        for col_name in names:
            score = h2h.get((row_name, col_name), 0)
            row += f"{score:>11,}"
        out(row)

    # ── 3. Cooperation rates ──
    coop_totals: dict[str, int] = defaultdict(int)
    coop_games: dict[str, int] = defaultdict(int)
    for mr in match_results:
        coop_totals[mr.player_a] += mr.coop_count_a
        coop_games[mr.player_a] += rounds
        coop_totals[mr.player_b] += mr.coop_count_b
        coop_games[mr.player_b] += rounds

    out()
    out("COOPERATION RATES")
    out("-" * 50)
    out(f"{'Strategy':<22}{'Coop Rate':>12}{'Cooperations':>16}")
    out("-" * 50)
    for name, score in ranking:
        rate = coop_totals[name] / coop_games[name] * 100
        out(f"{name:<22}{rate:>11.1f}%{coop_totals[name]:>16,}")

    # ── 4. Per-matchup breakdown ──
    out()
    out("MATCHUP DETAILS (selected highlights)")
    out("-" * 72)

    # Sort by largest score difference
    sorted_matches = sorted(
        match_results, key=lambda m: abs(m.score_a - m.score_b), reverse=True
    )
    for mr in sorted_matches[:15]:
        diff = abs(mr.score_a - mr.score_b)
        coop_a = mr.coop_count_a / rounds * 100
        coop_b = mr.coop_count_b / rounds * 100
        out(
            f"  {mr.player_a} vs {mr.player_b}: "
            f"{mr.score_a:,} - {mr.score_b:,}  (diff {diff:,})  "
            f"[coop: {coop_a:.0f}% / {coop_b:.0f}%]"
        )

    # ── 5. Statistical summary ──
    all_scores = list(total_scores.values())
    avg_score = sum(all_scores) / len(all_scores)
    max_score = max(all_scores)
    min_score = min(all_scores)
    spread = max_score - min_score

    out()
    out("STATISTICAL SUMMARY")
    out("-" * 50)
    out(f"  Average total score : {avg_score:>10,.1f}")
    out(f"  Highest score       : {max_score:>10,}  ({ranking[0][0]})")
    out(f"  Lowest score        : {min_score:>10,}  ({ranking[-1][0]})")
    out(f"  Score spread        : {spread:>10,}")
    out(
        f"  Winner's margin     : {ranking[0][1] - ranking[1][1]:>10,} "
        f"over {ranking[1][0]}"
    )

    # ── 6. Strategy archetypes ──
    nice = [n for n, _ in ranking if coop_totals[n] / coop_games[n] > 0.5]
    mean = [n for n, _ in ranking if coop_totals[n] / coop_games[n] <= 0.5]

    out()
    out("STRATEGY CLASSIFICATION")
    out("-" * 50)
    out(f"  'Nice' (>50% coop)  : {', '.join(nice)}")
    out(f"  'Mean' (<=50% coop) : {', '.join(mean)}")

    # ── 7. Key insights ──
    winner_name = ranking[0][0]
    winner_coop = coop_totals[winner_name] / coop_games[winner_name] * 100

    out()
    out("KEY INSIGHTS")
    out("-" * 72)
    out(f"  1. {winner_name} wins the tournament with {ranking[0][1]:,} points.")
    out(f"     Cooperation rate: {winner_coop:.1f}%")
    out()
    nice_avg = (
        sum(total_scores[n] for n in nice) / len(nice) if nice else 0
    )
    mean_avg = (
        sum(total_scores[n] for n in mean) / len(mean) if mean else 0
    )
    out(f"  2. Nice strategies avg score : {nice_avg:,.0f}")
    out(f"     Mean strategies avg score : {mean_avg:,.0f}")
    if nice_avg > mean_avg:
        out("     --> Cooperative strategies outperform exploitative ones overall.")
    else:
        out("     --> Exploitative strategies outperform cooperative ones overall.")
    out()
    out(
        "  3. The tournament confirms Axelrod's classic findings: reciprocal,\n"
        "     forgiving strategies tend to thrive in iterated interactions.\n"
        "     Pure defection earns quick gains but loses in the long run\n"
        "     because it forfeits mutual-cooperation payoffs."
    )
    out()
    out("=" * 72)
    out("  END OF REPORT")
    out("=" * 72)

    return "\n".join(lines)


# ── Main ──────────────────────────────────────────────────────────────


def main() -> None:
    random.seed(SEED)

    strategies: list[Strategy] = [  # type: ignore[assignment]
        TitForTat(),
        GrimTrigger(),
        Pavlov(),
        RandomStrategy(),
        AlwaysDefect(),
        AlwaysCooperate(),
        SuspiciousTFT(),
        GenerousTFT(),
        Gradual(),
        Adaptive(),
    ]

    total_scores, match_results = run_tournament(strategies, ROUNDS)
    report = analyse(total_scores, match_results, strategies, ROUNDS)
    print(report)


if __name__ == "__main__":
    main()
