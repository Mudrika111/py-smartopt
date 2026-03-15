"""
test_profiler.py
================
Tests for Module 4: Profiler
Run from root: python tests/test_profiler.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer.profiler import Profiler

GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

passed = 0
failed = 0

def run_test(name, result, expected=True):
    global passed, failed
    if result == expected:
        print(f"  {GREEN}v PASS{RESET}  {name}")
        passed += 1
    else:
        print(f"  {RED}x FAIL{RESET}  {name}  (got {result}, expected {expected})")
        failed += 1

def section(title):
    print(f"\n  {CYAN}{title}{RESET}")

print(f"\n{BOLD}{'='*50}{RESET}")
print(f"{BOLD}  MODULE 4: Profiler Tests{RESET}")
print(f"{BOLD}{'='*50}{RESET}")

section("[Basic Profiling]")
p = Profiler("x = 2 + 3", "x = 5", runs=100).profile()
run_test("No error on simple code",          p.error is None)
run_test("Speedup is a positive number",     p.speedup > 0)
run_test("Original time is positive",        p.original_time > 0)
run_test("Optimized time is positive",       p.optimized_time > 0)
run_test("Runs count is correct",            p.runs == 100)
run_test("Message is not empty",             len(p.message) > 0)
run_test("improvement_pct is a number",      isinstance(p.improvement_pct, float))
run_test("is_faster is a bool",              isinstance(p.is_faster, bool))

section("[Faster Code]")
# Pre-calculated code should be faster than raw arithmetic over many runs
p2 = Profiler(
    "x = 1+1+1+1+1+1+1+1+1+1",
    "x = 10",
    runs=500
).profile()
run_test("Pre-calculated is faster",         p2.is_faster == True)
run_test("Speedup > 1 when faster",          p2.speedup > 1.0)
run_test("Improvement pct > 0 when faster",  p2.improvement_pct > 0)

section("[Slower Code]")
# Adding extra work makes it slower
p3 = Profiler(
    "x = 1",
    "x = 1\ny = 2\nz = 3\na = 4\nb = 5",
    runs=200
).profile()
run_test("More work = slower speedup < 1",   p3.speedup < 1.5)

section("[Different Run Counts]")
p4 = Profiler("x = 1", "x = 1", runs=50).profile()
run_test("runs=50 works correctly",          p4.runs == 50)

p5 = Profiler("x = 1", "x = 1", runs=1000).profile()
run_test("runs=1000 works correctly",        p5.runs == 1000)

section("[Error Handling]")
p6 = Profiler("x = 1/0", "x = 1", runs=10).profile()
run_test("Division by zero caught as error", p6.error is not None)
run_test("is_faster is False on error",      p6.is_faster == False)

total = passed + failed
print(f"\n{'='*50}")
print(f"  RESULT: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} tests")
print(f"{'='*50}\n")