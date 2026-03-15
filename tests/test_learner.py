"""
test_learner.py
===============
Tests for Module 5: Heuristic Learner
Run from root: python tests/test_learner.py
"""

import sys
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer import learner as learner_module
from optimizer.learner import HeuristicLearner

GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

passed = 0
failed = 0

# Use a temp file so we never touch real history
tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w")
tmp.write("{}")
tmp.close()
original_path = learner_module.HISTORY_FILE
learner_module.HISTORY_FILE = tmp.name

def run_test(name, result, expected=True):
    global passed, failed
    if result == expected:
        print(f"  {GREEN}v PASS{RESET}  {name}")
        passed += 1
    else:
        print(f"  {RED}x FAIL{RESET}  {name}  (got {result}, expected {expected})")
        failed += 1

def fresh():
    """Return a fresh learner with clean history."""
    import json
    with open(learner_module.HISTORY_FILE, "w") as f:
        json.dump({}, f)
    return HeuristicLearner()

def section(title):
    print(f"\n  {CYAN}{title}{RESET}")

print(f"\n{BOLD}{'='*50}{RESET}")
print(f"{BOLD}  MODULE 5: Heuristic Learner Tests{RESET}")
print(f"{BOLD}{'='*50}{RESET}")

section("[Default Behaviour]")
l = fresh()
run_test("Unknown opt defaults to apply",      l.should_apply("constant_folding"))
run_test("Unknown opt 2 defaults to apply",    l.should_apply("loop_unrolling"))
run_test("Empty history has no records",       len(l.history) == 0)

section("[Recording Results]")
l = fresh()
l.record("constant_folding", speedup=1.8, was_safe=True)
run_test("Record creates an entry",            "constant_folding" in l.history)
run_test("Runs count increments",              l.history["constant_folding"]["runs"] == 1)
run_test("Safe runs count increments",         l.history["constant_folding"]["safe_runs"] == 1)
run_test("Unsafe run not counted as safe",     (l.record("constant_folding", speedup=1.5, was_safe=False) or True)
         and l.history["constant_folding"]["safe_runs"] == 1)
run_test("Runs count is now 2",                l.history["constant_folding"]["runs"] == 2)

section("[Recommendations - Fast and Safe]")
l = fresh()
for _ in range(3):
    l.record("constant_folding", speedup=2.0, was_safe=True)
run_test("Fast + safe = recommended",          l.should_apply("constant_folding"))
run_test("avg_speedup calculated correctly",   abs(l.history["constant_folding"]["avg_speedup"] - 2.0) < 0.01)

section("[Recommendations - Slow]")
l = fresh()
for _ in range(3):
    l.record("loop_unrolling", speedup=0.5, was_safe=True)
run_test("Slow opt = NOT recommended",         not l.should_apply("loop_unrolling"))

section("[Recommendations - Unsafe]")
l = fresh()
for _ in range(3):
    l.record("bad_opt", speedup=3.0, was_safe=False)
run_test("Unsafe opt = NOT recommended",       not l.should_apply("bad_opt"))

section("[Not Enough Data]")
l = fresh()
l.record("new_opt", speedup=0.1, was_safe=False)  # Only 1 run — not enough to decide
run_test("1 run = still apply (not enough data)", l.should_apply("new_opt"))

section("[Save and Load]")
l = fresh()
l.record("constant_folding", speedup=1.9, was_safe=True)
l.save()
l2 = HeuristicLearner()
run_test("History saved to file",              "constant_folding" in l2.history)
run_test("Speedup value persists after load",  abs(l2.history["constant_folding"]["avg_speedup"] - 1.9) < 0.01)

section("[Reset]")
l = fresh()
l.record("constant_folding", speedup=2.0, was_safe=True)
l.save()
l.reset()
run_test("Reset clears all history",           len(l.history) == 0)
run_test("Reset removes file",                 not os.path.exists(learner_module.HISTORY_FILE))

# Restore real history file path
learner_module.HISTORY_FILE = original_path
os.unlink(tmp.name) if os.path.exists(tmp.name) else None

total = passed + failed
print(f"\n{'='*50}")
print(f"  RESULT: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} tests")
print(f"{'='*50}\n")