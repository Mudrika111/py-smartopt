"""
test_all.py
===========
Py-SmartOpt | Master Test Suite

Runs ALL individual test modules together in one go.
Run from root: python tests/test_all.py
"""

import sys
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimizer.ast_optimizer import ASTOptimizer
from optimizer.cfg_analyzer  import CFGAnalyzer
from optimizer.validator     import Validator
from optimizer.profiler      import Profiler
from optimizer               import learner as learner_module
from optimizer.learner       import HeuristicLearner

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

def header(title):
    print(f"\n{BOLD}{'='*50}{RESET}")
    print(f"{BOLD}  {title}{RESET}")
    print(f"{BOLD}{'='*50}{RESET}")

def ast_test(name, source, expected):
    result = ASTOptimizer(source).optimize()
    run_test(name, expected in (result.optimized_source or ""))

def cfg(source):
    return CFGAnalyzer(source).analyze()

def val(orig, opt):
    return Validator(orig, opt).validate()

# ═══════════════════════════════════════════════════
# MODULE 1: AST OPTIMIZER
# ═══════════════════════════════════════════════════
header("MODULE 1: AST Optimizer")

section("[Constant Folding - Arithmetic]")
ast_test("Addition              2+3 = 5",       "x = 2 + 3",        "x = 5")
ast_test("Subtraction          10-4 = 6",        "x = 10 - 4",       "x = 6")
ast_test("Multiplication        6*7 = 42",       "x = 6 * 7",        "x = 42")
ast_test("Division             10/2 = 5.0",      "x = 10 / 2",       "x = 5.0")
ast_test("Floor division       10//3 = 3",       "x = 10 // 3",      "x = 3")
ast_test("Modulo                10%3 = 1",        "x = 10 % 3",       "x = 1")
ast_test("Power                2**8 = 256",       "x = 2 ** 8",       "x = 256")
ast_test("Chained          2+3*4 = 14",          "x = 2 + 3 * 4",    "x = 14")

section("[Constant Folding - Boolean]")
ast_test("True and False = False",   "x = True and False",  "x = False")
ast_test("False or True  = True",    "x = False or True",   "x = True")
ast_test("not True  = False",        "x = not True",        "x = False")
ast_test("not False = True",         "x = not False",       "x = True")

section("[Loop Unrolling]")
ast_test("range(3) first iter",      "for i in range(3):\n    print(i)", "i = 0")
ast_test("range(3) last iter",       "for i in range(3):\n    print(i)", "i = 2")
ast_test("Large range NOT unrolled", "for i in range(100):\n    print(i)", "range(100)")
ast_test("Variable range NOT unrolled", "for i in range(n):\n    print(i)", "range(n)")

section("[No-change Cases]")
ast_test("Variable addition kept",   "x = a + b",           "x = a + b")
ast_test("Function call kept",       "x = func(a, b)",      "x = func(a, b)")

# ═══════════════════════════════════════════════════
# MODULE 2: CFG ANALYZER
# ═══════════════════════════════════════════════════
header("MODULE 2: CFG Analyzer")

section("[Basic Structure]")
run_test("Has START node",           cfg("x=1").nodes[0].label == "START")
run_test("Has END node",             cfg("x=1").nodes[1].label == "END")
run_test("Has edges",                len(cfg("x=1\ny=2").edges) >= 1)
run_test("Empty source works",       len(cfg("").nodes) >= 2)

section("[Branches]")
run_test("If creates branch",        cfg("if x>0:\n    print(x)").summary()["branches"] >= 1)
run_test("If/else True edge",        any(e.label == "True" for e in cfg("if x>0:\n    y=1\nelse:\n    y=2").edges))
run_test("If/else False edge",       any(e.label == "False" for e in cfg("if x>0:\n    y=1\nelse:\n    y=2").edges))
run_test("Nested if = 2 branches",   cfg("if x>0:\n    if x>10:\n        print(x)").summary()["branches"] >= 2)

section("[Loops]")
run_test("For loop node",            cfg("for i in range(5):\n    print(i)").summary()["loops"] >= 1)
run_test("For loop-back edge",       any(e.label == "loop back" for e in cfg("for i in range(3):\n    print(i)").edges))
run_test("For exit edge",            any(e.label == "exit loop" for e in cfg("for i in range(3):\n    print(i)").edges))
run_test("While loop node",          cfg("x=0\nwhile x<10:\n    x+=1").summary()["loops"] >= 1)

section("[Functions and Safety]")
run_test("Function node created",    cfg("def f(x):\n    print(x)").summary()["functions"] >= 1)
run_test("Return node created",      cfg("def f(x):\n    return x").summary()["returns"] >= 1)
run_test("Simple code is safe",      cfg("x=1+2\ny=x*3").is_safe_to_optimize())
run_test("Syntax error = warning",   len(cfg("def broken(:").warnings) >= 1)

# ═══════════════════════════════════════════════════
# MODULE 3: VALIDATOR
# ═══════════════════════════════════════════════════
header("MODULE 3: Validator")

section("[Safe Cases]")
run_test("Identical code safe",      val("x=1\nprint(x)", "x=1\nprint(x)").is_safe)
run_test("Folded constant safe",     val("x=2+3\nprint(x)", "x=5\nprint(x)").is_safe)
run_test("No output code safe",      val("x=1+1", "x=2").is_safe)
run_test("String output matches",    val("print('hi')", "print('hi')").is_safe)
run_test("Output captured correctly",val("print(42)", "print(42)").original_output == "42")

section("[Unsafe Cases]")
run_test("Wrong result caught",      not val("x=2+3\nprint(x)", "x=6\nprint(x)").is_safe)
run_test("Missing print caught",     not val("print(1)\nprint(2)", "print(1)").is_safe)
run_test("Original error flagged",   not val("x=1/0", "x=1").is_safe)
run_test("Optimized error flagged",  not val("x=1", "x=1/0").is_safe)

# ═══════════════════════════════════════════════════
# MODULE 4: PROFILER
# ═══════════════════════════════════════════════════
header("MODULE 4: Profiler")

p = Profiler("x = 2 + 3", "x = 5", runs=100).profile()

section("[Basic Profiling]")
run_test("No error on valid code",   p.error is None)
run_test("Speedup is positive",      p.speedup > 0)
run_test("Original time positive",   p.original_time > 0)
run_test("Optimized time positive",  p.optimized_time > 0)
run_test("Runs count correct",       p.runs == 100)
run_test("Message not empty",        len(p.message) > 0)

section("[Faster Code]")
p2 = Profiler("x=1+1+1+1+1+1+1+1+1+1", "x=10", runs=500).profile()
run_test("Pre-calculated is faster", p2.is_faster == True)
run_test("Speedup > 1 when faster",  p2.speedup > 1.0)

section("[Error Handling]")
p3 = Profiler("x=1/0", "x=1", runs=10).profile()
run_test("Error caught in profiler", p3.error is not None)
run_test("is_faster False on error", p3.is_faster == False)

# ═══════════════════════════════════════════════════
# MODULE 5: HEURISTIC LEARNER
# ═══════════════════════════════════════════════════
header("MODULE 5: Heuristic Learner")

tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w")
tmp.write("{}")
tmp.close()
original_path = learner_module.HISTORY_FILE
learner_module.HISTORY_FILE = tmp.name

def fresh():
    import json
    with open(learner_module.HISTORY_FILE, "w") as f:
        json.dump({}, f)
    return HeuristicLearner()

section("[Defaults]")
l = fresh()
run_test("Unknown opt defaults apply",    l.should_apply("constant_folding"))
run_test("Empty history = no records",    len(l.history) == 0)

section("[Recording]")
l = fresh()
l.record("constant_folding", speedup=1.8, was_safe=True)
run_test("Record creates entry",          "constant_folding" in l.history)
run_test("Runs count increments",         l.history["constant_folding"]["runs"] == 1)
run_test("Safe run counted",              l.history["constant_folding"]["safe_runs"] == 1)

section("[Recommendations]")
l = fresh()
for _ in range(3):
    l.record("constant_folding", speedup=2.0, was_safe=True)
run_test("Fast + safe = recommended",     l.should_apply("constant_folding"))

l = fresh()
for _ in range(3):
    l.record("loop_unrolling", speedup=0.5, was_safe=True)
run_test("Slow = NOT recommended",        not l.should_apply("loop_unrolling"))

l = fresh()
for _ in range(3):
    l.record("bad_opt", speedup=3.0, was_safe=False)
run_test("Unsafe = NOT recommended",      not l.should_apply("bad_opt"))

section("[Save and Load]")
l = fresh()
l.record("constant_folding", speedup=1.9, was_safe=True)
l.save()
l2 = HeuristicLearner()
run_test("History persists after save",   "constant_folding" in l2.history)

# Restore
learner_module.HISTORY_FILE = original_path
os.unlink(tmp.name) if os.path.exists(tmp.name) else None

# ═══════════════════════════════════════════════════
# FINAL RESULTS
# ═══════════════════════════════════════════════════
total = passed + failed
print(f"\n{'='*50}")
print(f"  TOTAL: {GREEN}{passed} passed{RESET}, {RED}{failed} failed{RESET} / {total} tests")
print(f"{'='*50}\n")