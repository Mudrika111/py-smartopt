"""
test_cfg_analyzer.py
====================
Test cases for the CFG Analyzer module.
Run from root folder: python tests/test_cfg_analyzer.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer.cfg_analyzer import CFGAnalyzer

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

passed = 0
failed = 0


def run_test(name: str, source: str, check_fn):
    """Run a single test. check_fn receives the analyzer and returns True/False."""
    global passed, failed
    analyzer = CFGAnalyzer(source).analyze()
    try:
        result = check_fn(analyzer)
    except Exception as e:
        result = False
        print(f"  {RED}✗ FAIL{RESET}  {name}  (exception: {e})")
        failed += 1
        return

    if result:
        print(f"  {GREEN}✓ PASS{RESET}  {name}")
        passed += 1
    else:
        s = analyzer.summary()
        print(f"  {RED}✗ FAIL{RESET}  {name}")
        print(f"         Summary: {YELLOW}{s}{RESET}")
        failed += 1


# ─────────────────────────────────────────────
print(f"\n{BOLD}Running CFG Analyzer Tests...{RESET}\n")

# --- Basic structure ---
print("  [Basic Structure]")

run_test(
    "Simple code has START and END nodes",
    "x = 1",
    lambda a: len(a.nodes) >= 2 and a.nodes[0].label == "START" and a.nodes[1].label == "END"
)

run_test(
    "Simple code has at least 1 edge",
    "x = 1\ny = 2",
    lambda a: len(a.edges) >= 1
)

run_test(
    "Empty source still produces START and END",
    "",
    lambda a: len(a.nodes) >= 2
)

# --- If / else ---
print("\n  [If / Else Branches]")

run_test(
    "If statement creates a branch node",
    """
x = 5
if x > 0:
    print('positive')
""",
    lambda a: a.summary()["branches"] >= 1
)

run_test(
    "If/else creates 2+ branch edges",
    """
x = 5
if x > 0:
    y = 1
else:
    y = 2
""",
    lambda a: a.summary()["branches"] >= 1 and a.summary()["total_edges"] >= 3
)

run_test(
    "Nested if increases branch count",
    """
x = 5
if x > 0:
    if x > 10:
        print('big')
""",
    lambda a: a.summary()["branches"] >= 2
)

# --- Loops ---
print("\n  [Loops]")

run_test(
    "For loop creates a loop node",
    """
for i in range(5):
    print(i)
""",
    lambda a: a.summary()["loops"] >= 1
)

run_test(
    "While loop creates a loop node",
    """
x = 0
while x < 10:
    x += 1
""",
    lambda a: a.summary()["loops"] >= 1
)

run_test(
    "For loop has loop-back edge",
    """
for i in range(3):
    print(i)
""",
    lambda a: any(e.label == "loop back" for e in a.edges)
)

run_test(
    "For loop has exit edge",
    """
for i in range(3):
    print(i)
""",
    lambda a: any(e.label == "exit loop" for e in a.edges)
)

# --- Functions ---
print("\n  [Functions]")

run_test(
    "Function definition creates a function node",
    """
def greet(name):
    print(name)
""",
    lambda a: a.summary()["functions"] >= 1
)

run_test(
    "Return statement creates a return node",
    """
def add(a, b):
    return a + b
""",
    lambda a: a.summary()["returns"] >= 1
)

# --- Safety check ---
print("\n  [Safety Checks]")

run_test(
    "Simple linear code is safe to optimize",
    """
x = 1 + 2
y = x * 3
""",
    lambda a: a.is_safe_to_optimize() == True
)

run_test(
    "Syntax error adds a warning",
    "def broken(:",
    lambda a: len(a.warnings) >= 1
)


# ─────────────────────────────────────────────
total = passed + failed
print(f"\n{'─'*40}")
print(f"  Results: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} total")
print(f"{'─'*40}\n")

# --- Full report on a sample program ---
print(f"{BOLD}Sample CFG Report:{RESET}\n")

sample = """
x = 10

if x > 5:
    y = x * 2
else:
    y = 0

for i in range(3):
    print(i)

def greet(name):
    return "Hello " + name
"""

report = CFGAnalyzer(sample).analyze().report()
print(report)