"""
profiler.py
===========
Py-SmartOpt | Step 4: Profiler

What this does:
    Runs both the original and optimized code multiple times,
    measures how long each takes, and reports the speed difference.

Why we need it:
    The whole point of optimization is speed. This module PROVES
    whether the optimized code is actually faster with real numbers.
"""

import timeit
import traceback
from dataclasses import dataclass
from typing import Optional


# ─────────────────────────────────────────────
# RESULT DATA CLASS
# ─────────────────────────────────────────────

@dataclass
class ProfileResult:
    """Holds timing results for both original and optimized code."""
    original_time:  float          # Average time per run (seconds)
    optimized_time: float          # Average time per run (seconds)
    speedup:        float          # How many times faster (e.g. 1.5 = 50% faster)
    improvement_pct: float         # Percentage improvement
    runs:           int            # How many times each was run
    is_faster:      bool           # Is optimized actually faster?
    message:        str            # Human-readable summary
    error:          Optional[str]  # Any error during profiling


# ─────────────────────────────────────────────
# PROFILER CLASS
# ─────────────────────────────────────────────

class Profiler:
    """
    Times original vs optimized code using timeit.
    Runs each version multiple times and averages the result
    to get a reliable measurement.

    Usage:
        p = Profiler(original_source, optimized_source)
        result = p.profile()
        print(result.speedup)     # e.g. 1.8 means 80% faster
        print(p.report())
    """

    def __init__(self, original_source: str, optimized_source: str, runs: int = 1000):
        self.original_source  = original_source
        self.optimized_source = optimized_source
        self.runs             = runs
        self.result: Optional[ProfileResult] = None

    # ── Core timer ───────────────────────────

    def _time_code(self, source: str) -> tuple:
        """
        Times how long a piece of code takes to run.
        Suppresses print() output during timing so the terminal
        does not get flooded with repeated output.
        Returns (average_time_per_run, error_string)
        """
        try:
            # Wrap source so print() is silenced during timing
            silent_source = (
                "import io, contextlib\n"
                "with contextlib.redirect_stdout(io.StringIO()):\n"
                + "\n".join("    " + line for line in source.splitlines())
            )
            total_time = timeit.timeit(
                stmt=silent_source,
                number=self.runs,
                globals={}
            )
            avg_time = total_time / self.runs
            return avg_time, None

        except Exception:
            return 0.0, traceback.format_exc()

    # ── Main profile method ──────────────────

    def profile(self) -> ProfileResult:
        """
        Time both versions and calculate speedup.
        Returns a ProfileResult with timing data.
        """

        orig_time,  orig_err  = self._time_code(self.original_source)
        optim_time, optim_err = self._time_code(self.optimized_source)

        # Handle errors
        if orig_err or optim_err:
            self.result = ProfileResult(
                original_time   = orig_time,
                optimized_time  = optim_time,
                speedup         = 1.0,
                improvement_pct = 0.0,
                runs            = self.runs,
                is_faster       = False,
                message         = "Could not profile due to an error.",
                error           = orig_err or optim_err
            )
            return self.result

        # Avoid division by zero
        if optim_time == 0:
            optim_time = 0.0000001

        # Calculate speedup
        # e.g. orig=0.002, optim=0.001 → speedup = 2.0 (2x faster)
        speedup         = orig_time / optim_time
        improvement_pct = ((orig_time - optim_time) / orig_time) * 100 if orig_time > 0 else 0.0
        is_faster       = optim_time < orig_time

        # Build message
        if is_faster:
            message = f"Optimized is {speedup:.2f}x faster ({improvement_pct:.1f}% improvement)"
        elif speedup < 0.95:
            message = f"Optimized is slightly SLOWER ({abs(improvement_pct):.1f}% slower) — may not be worth it"
        else:
            message = "No significant speed difference detected"

        self.result = ProfileResult(
            original_time   = orig_time,
            optimized_time  = optim_time,
            speedup         = speedup,
            improvement_pct = improvement_pct,
            runs            = self.runs,
            is_faster       = is_faster,
            message         = message,
            error           = None
        )

        return self.result

    def report(self) -> str:
        """Return a human-readable profiling report."""
        if not self.result:
            return "Profiler has not been run yet. Call profile() first."

        r = self.result

        # Convert to milliseconds for readability
        orig_ms  = r.original_time  * 1000
        optim_ms = r.optimized_time * 1000

        lines = [
            "=" * 55,
            "  Py-SmartOpt | Profiler Report",
            "=" * 55,
            "",
            f"  Runs per version   : {r.runs}",
            f"  Original avg time  : {orig_ms:.4f} ms",
            f"  Optimized avg time : {optim_ms:.4f} ms",
            f"  Speedup            : {r.speedup:.2f}x",
            f"  Improvement        : {r.improvement_pct:.1f}%",
            "",
            f"  Result  : {'FASTER' if r.is_faster else 'NO GAIN'}",
            f"  Message : {r.message}",
        ]

        if r.error:
            lines += ["", f"  ERROR: {r.error.strip()}"]

        lines.append("=" * 55)
        return "\n".join(lines)