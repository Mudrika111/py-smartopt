"""
validator.py
============
Py-SmartOpt | Step 3: Validator

What this does:
    Runs the ORIGINAL code and the OPTIMIZED code separately,
    captures what each one prints, and compares them.

    If the outputs match  -> optimization is SAFE
    If the outputs differ -> optimization BROKE something

Why we need it:
    The optimizer changes the structure of your code. This module
    proves that the change did not affect what the code actually DOES.
"""

import io
import sys
import traceback
import contextlib
from dataclasses import dataclass
from typing import Optional


# ─────────────────────────────────────────────
# RESULT DATA CLASS
# ─────────────────────────────────────────────

@dataclass
class ValidationResult:
    """Holds the result of one validation run."""
    is_safe:          bool             # Did outputs match?
    original_output:  str              # What the original code printed
    optimized_output: str              # What the optimized code printed
    original_error:   Optional[str]    # Any error from original code
    optimized_error:  Optional[str]    # Any error from optimized code
    message:          str              # Human-readable summary


# ─────────────────────────────────────────────
# VALIDATOR CLASS
# ─────────────────────────────────────────────

class Validator:
    """
    Runs original and optimized source code in a sandbox,
    captures their output, and checks if they match.

    Usage:
        v = Validator(original_source, optimized_source)
        result = v.validate()
        print(result.is_safe)     # True or False
        print(v.report())
    """

    def __init__(self, original_source: str, optimized_source: str):
        self.original_source  = original_source
        self.optimized_source = optimized_source
        self.result: Optional[ValidationResult] = None

    # ── Core runner ──────────────────────────

    def _run_code(self, source: str) -> tuple:
        """
        Runs a string of Python code in isolation.
        Captures stdout (print output) and any errors.
        Returns (output_string, error_string)
        """
        # Redirect stdout so we can capture print() calls
        captured = io.StringIO()
        error = None

        try:
            with contextlib.redirect_stdout(captured):
                # Run in a clean namespace so variables don't leak
                exec(source, {})
        except Exception:
            error = traceback.format_exc()

        return captured.getvalue().strip(), error

    # ── Main validate method ─────────────────

    def validate(self) -> ValidationResult:
        """
        Run both versions and compare.
        Returns a ValidationResult with is_safe=True if outputs match.
        """

        # Run both versions
        orig_out,  orig_err  = self._run_code(self.original_source)
        optim_out, optim_err = self._run_code(self.optimized_source)

        # Case 1: Original code itself has an error
        if orig_err:
            self.result = ValidationResult(
                is_safe          = False,
                original_output  = orig_out,
                optimized_output = optim_out,
                original_error   = orig_err,
                optimized_error  = optim_err,
                message          = "Original code has an error. Fix it before optimizing."
            )

        # Case 2: Optimized code introduced a new error
        elif optim_err:
            self.result = ValidationResult(
                is_safe          = False,
                original_output  = orig_out,
                optimized_output = optim_out,
                original_error   = orig_err,
                optimized_error  = optim_err,
                message          = "Optimization introduced an error. NOT safe to use."
            )

        # Case 3: Outputs match — safe
        elif orig_out == optim_out:
            self.result = ValidationResult(
                is_safe          = True,
                original_output  = orig_out,
                optimized_output = optim_out,
                original_error   = None,
                optimized_error  = None,
                message          = "Outputs match. Optimization is safe."
            )

        # Case 4: Outputs differ — something broke
        else:
            self.result = ValidationResult(
                is_safe          = False,
                original_output  = orig_out,
                optimized_output = optim_out,
                original_error   = None,
                optimized_error  = None,
                message          = "Outputs differ. Optimization changed program behavior."
            )

        return self.result

    def report(self) -> str:
        """Return a human-readable validation report."""
        if not self.result:
            return "Validator has not been run yet. Call validate() first."

        r = self.result
        status = "SAFE" if r.is_safe else "UNSAFE"

        lines = [
            "=" * 55,
            "  Py-SmartOpt | Validator Report",
            "=" * 55,
            "",
            f"  Status  : {status}",
            f"  Message : {r.message}",
            "",
            "  ORIGINAL OUTPUT:",
            f"    {r.original_output or '(no output)'}",
            "",
            "  OPTIMIZED OUTPUT:",
            f"    {r.optimized_output or '(no output)'}",
        ]

        if r.original_error:
            lines += ["", "  ORIGINAL ERROR:", f"    {r.original_error.strip()}"]
        if r.optimized_error:
            lines += ["", "  OPTIMIZED ERROR:", f"    {r.optimized_error.strip()}"]

        lines.append("=" * 55)
        return "\n".join(lines)