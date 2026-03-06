"""
test_ast_optimizer.py
=====================
Test cases for the AST Optimizer module.
Run this file directly: python tests/test_ast_optimizer.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer.ast_optimizer import ASTOptimizer

# ── ANSI colors for terminal output ──────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

passed = 0
failed = 0

def run_test(name: str, source: str, expected_fragment: str):
    """Run a single test and print result."""
    global passed, failed

    result = ASTOptimizer(source).optimize()
    optimized = result.optimized_source or ""

    if expected_fragment in optimized:
        print(f"  {GREEN}✓ PASS{RESET}  {name}")
        passed += 1
    else:
        print(f"  {RED}✗ FAIL{RESET}  {name}")
        print(f"         Expected to find : {YELLOW}{expected_fragment}{RESET}")
        print(f"         Got              : {YELLOW}{optimized}{RESET}")
        failed += 1


# ─────────────────────────────────────────────
print(f"\n{BOLD}Running AST Optimizer Tests...{RESET}\n")

# --- Constant Folding Tests ---
print("  [Constant Folding]")

run_test(
    "Integer addition",
    "x = 2 + 3",
    "x = 5"
)

run_test(
    "Integer subtraction",
    "x = 10 - 4",
    "x = 6"
)

run_test(
    "Integer multiplication",
    "x = 6 * 7",
    "x = 42"
)

run_test(
    "Integer division",
    "x = 10 / 2",
    "x = 5.0"
)

run_test(
    "Power operation",
    "x = 2 ** 8",
    "x = 256"
)

run_test(
    "Chained arithmetic",
    "x = 2 + 3 * 4",
    "x = 14"
)

run_test(
    "Boolean AND folding",
    "x = True and False",
    "x = False"
)

run_test(
    "Boolean OR folding",
    "x = False or True",
    "x = True"
)

run_test(
    "Unary negation",
    "x = -5",
    "x = -5"
)

run_test(
    "Not True → False",
    "x = not True",
    "x = False"
)

# --- Loop Unrolling Tests ---
print("\n  [Loop Unrolling]")

run_test(
    "range(3) unrolled",
    """
for i in range(3):
    print(i)
""",
    "i = 0"
)

run_test(
    "range(2) unrolled — last iteration present",
    """
for i in range(2):
    x = i * 2
""",
    "i = 1"
)

run_test(
    "Large loop NOT unrolled (range(100))",
    """
for i in range(100):
    print(i)
""",
    "range(100)"   # Should still be a loop
)

# --- No-change Tests ---
print("\n  [No-change / Safe Cases]")

run_test(
    "Variable addition (not folded)",
    "x = a + b",
    "x = a + b"
)

run_test(
    "Function call preserved",
    "result = some_func(x, y)",
    "result = some_func(x, y)"
)

# ─────────────────────────────────────────────
total = passed + failed
print(f"\n{'─'*40}")
print(f"  Results: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} total")
print(f"{'─'*40}\n")

# Also show a full optimizer report for a sample program
print(f"{BOLD}Sample Optimizer Report:{RESET}\n")
sample = """
# Sample Python code
x = 2 + 3
y = 10 * 4 - 2
is_valid = True and False

for i in range(4):
    result = i * 2
    print(result)
"""
report = ASTOptimizer(sample).optimize().report()
print(report)