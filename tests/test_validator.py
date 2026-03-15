"""
test_validator.py
=================
Tests for Module 3: Validator
Run from root: python tests/test_validator.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer.validator import Validator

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

def val(orig, opt):
    return Validator(orig, opt).validate()

def section(title):
    print(f"\n  {CYAN}{title}{RESET}")

print(f"\n{BOLD}{'='*50}{RESET}")
print(f"{BOLD}  MODULE 3: Validator Tests{RESET}")
print(f"{BOLD}{'='*50}{RESET}")

section("[Safe - Outputs Match]")
run_test("Identical code is safe",
    val("x = 1\nprint(x)", "x = 1\nprint(x)").is_safe)
run_test("Constant folded is safe",
    val("x = 2 + 3\nprint(x)", "x = 5\nprint(x)").is_safe)
run_test("No-output code is safe",
    val("x = 1 + 1", "x = 2").is_safe)
run_test("Multiple prints match",
    val("print(1)\nprint(2)", "print(1)\nprint(2)").is_safe)
run_test("String output matches",
    val("print('hello')", "print('hello')").is_safe)
run_test("Bool output matches",
    val("x = True and False\nprint(x)", "x = False\nprint(x)").is_safe)

section("[Unsafe - Outputs Differ]")
run_test("Wrong constant is caught",
    not val("x = 2+3\nprint(x)", "x = 6\nprint(x)").is_safe)
run_test("Missing print is caught",
    not val("print(1)\nprint(2)", "print(1)").is_safe)
run_test("Extra print is caught",
    not val("print(1)", "print(1)\nprint(2)").is_safe)
run_test("Wrong string is caught",
    not val("print('hi')", "print('bye')").is_safe)

section("[Error Handling]")
run_test("Original error is flagged",
    not val("x = 1/0", "x = 1").is_safe)
run_test("Optimized error is flagged",
    not val("x = 1", "x = 1/0").is_safe)
run_test("Original error recorded",
    val("x = 1/0", "x = 1").original_error is not None)
run_test("Safe run has no errors",
    val("x = 1", "x = 1").original_error is None and
    val("x = 1", "x = 1").optimized_error is None)

section("[Result Fields]")
r = val("print(42)", "print(42)")
run_test("is_safe is True for matching code",     r.is_safe == True)
run_test("original_output captured correctly",    r.original_output == "42")
run_test("optimized_output captured correctly",   r.optimized_output == "42")

total = passed + failed
print(f"\n{'='*50}")
print(f"  RESULT: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} tests")
print(f"{'='*50}\n")