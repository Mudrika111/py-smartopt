"""
learner.py
==========
Py-SmartOpt | Heuristic Learning Module

What this does:
    After every optimization run, it saves what happened to
    data/history.json. Over time it builds up a record of:
      - Which optimizations made things faster
      - Which ones were safe (outputs matched)
      - How much speedup was gained on average

    On the NEXT run, it uses this history to decide:
      - Should we bother with loop unrolling? (was it useful before?)
      - Should we apply constant folding? (has it been safe?)

    This is heuristic learning — no machine learning, no math,
    just: "remember what worked, skip what didn't."

How the history file looks (data/history.json):
    {
        "constant_folding": {
            "runs": 5,
            "safe_runs": 5,
            "total_speedup": 8.2,
            "avg_speedup": 1.64,
            "recommended": true
        },
        "loop_unrolling": {
            "runs": 5,
            "safe_runs": 3,
            "total_speedup": 2.1,
            "avg_speedup": 0.42,
            "recommended": false
        }
    }
"""

import os
import json
from dataclasses import dataclass
from typing import Dict


# ─────────────────────────────────────────────
# WHERE THE HISTORY FILE LIVES
# ─────────────────────────────────────────────

HISTORY_FILE = os.path.join("data", "history.json")


# ─────────────────────────────────────────────
# DATA CLASS
# ─────────────────────────────────────────────

@dataclass
class OptimizationRecord:
    """One record for a single optimization technique."""
    runs:          int    # Total times this optimization was applied
    safe_runs:     int    # Times the output was validated as safe
    total_speedup: float  # Sum of all speedups recorded
    avg_speedup:   float  # Average speedup across all runs
    recommended:   bool   # Should we apply this optimization?


# ─────────────────────────────────────────────
# LEARNER CLASS
# ─────────────────────────────────────────────

class HeuristicLearner:
    """
    Reads and writes optimization history to data/history.json.
    Uses past results to recommend which optimizations to apply.

    Usage:
        learner = HeuristicLearner()

        # After a run, record what happened
        learner.record("constant_folding", speedup=1.8, was_safe=True)
        learner.record("loop_unrolling",   speedup=0.9, was_safe=True)
        learner.save()

        # On the next run, ask what to apply
        if learner.should_apply("loop_unrolling"):
            ...
    """

    # Thresholds for deciding if something is "recommended"
    MIN_SPEEDUP_TO_RECOMMEND = 1.05   # Must be at least 5% faster
    MIN_SAFETY_RATE          = 0.80   # Must be safe at least 80% of the time
    MIN_RUNS_TO_DECIDE       = 3      # Need at least 3 runs before making a decision

    def __init__(self):
        self.history: Dict[str, dict] = {}
        self._load()

    # ── File I/O ─────────────────────────────

    def _load(self):
        """Load history from JSON file. Start fresh if file doesn't exist."""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
            except (json.JSONDecodeError, IOError):
                # Corrupted file — start fresh
                self.history = {}
        else:
            self.history = {}

    def save(self):
        """Save current history to JSON file."""
        os.makedirs("data", exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=4)

    # ── Recording results ────────────────────

    def record(self, optimization_name: str, speedup: float, was_safe: bool):
        """
        Record the result of one optimization run.

        Args:
            optimization_name : e.g. "constant_folding" or "loop_unrolling"
            speedup           : how much faster (1.0 = no change, 2.0 = 2x faster)
            was_safe          : did the validator confirm outputs matched?
        """

        # Get existing record or start a new one
        if optimization_name not in self.history:
            self.history[optimization_name] = {
                "runs":          0,
                "safe_runs":     0,
                "total_speedup": 0.0,
                "avg_speedup":   0.0,
                "recommended":   True   # Optimistic default
            }

        record = self.history[optimization_name]

        # Update counts
        record["runs"]          += 1
        record["safe_runs"]     += 1 if was_safe else 0
        record["total_speedup"] += speedup

        # Recalculate average
        record["avg_speedup"] = record["total_speedup"] / record["runs"]

        # Only make a recommendation after enough runs
        if record["runs"] >= self.MIN_RUNS_TO_DECIDE:
            safety_rate = record["safe_runs"] / record["runs"]
            is_fast     = record["avg_speedup"] >= self.MIN_SPEEDUP_TO_RECOMMEND
            is_safe     = safety_rate >= self.MIN_SAFETY_RATE
            record["recommended"] = is_fast and is_safe
        else:
            # Not enough data yet — default to applying it
            record["recommended"] = True

    # ── Decision making ──────────────────────

    def should_apply(self, optimization_name: str) -> bool:
        """
        Returns True if we should apply this optimization based on history.
        If we've never seen this optimization before, default to True.
        """
        if optimization_name not in self.history:
            return True  # No data yet — try it
        return self.history[optimization_name]["recommended"]

    def get_record(self, optimization_name: str) -> dict:
        """Return the full history record for one optimization."""
        return self.history.get(optimization_name, {})

    def reset(self):
        """Clear all history and start fresh."""
        self.history = {}
        if os.path.exists(HISTORY_FILE):
            os.remove(HISTORY_FILE)

    # ── Report ───────────────────────────────

    def report(self) -> str:
        """Return a human-readable summary of what has been learned."""
        if not self.history:
            return "No history yet. Run the optimizer a few times to build up data."

        lines = [
            "=" * 55,
            "  Py-SmartOpt | Heuristic Learner Report",
            "=" * 55,
            "",
        ]

        for name, record in self.history.items():
            runs         = record["runs"]
            safe_runs    = record["safe_runs"]
            avg_speedup  = record["avg_speedup"]
            recommended  = record["recommended"]
            safety_rate  = (safe_runs / runs * 100) if runs > 0 else 0

            status = "APPLY" if recommended else "SKIP"

            lines += [
                f"  {name}",
                f"    Runs       : {runs}",
                f"    Safety     : {safe_runs}/{runs} safe ({safety_rate:.0f}%)",
                f"    Avg speedup: {avg_speedup:.2f}x",
                f"    Decision   : {status}",
                "",
            ]

        lines.append("=" * 55)
        return "\n".join(lines)