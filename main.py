"""
main.py
=======
Py-SmartOpt | Final Runner — Step 5

This is the COMPLETE pipeline. It runs all 5 modules in order:

    1. CFG Analyzer  -> maps code paths, checks safety
    2. AST Optimizer -> applies constant folding + loop unrolling  .
    3. Validator     -> confirms output is identical before/after
    4. Profiler      -> measures actual speed improvement
    5. Learner       -> records results, updates recommendations

How to use:
    python main.py                    -> runs on inputs/sample.py
    python main.py inputs/myfile.py   -> runs on any file you choose

Output:
    - Optimized file saved to outputs/
    - Full report printed to terminal
    - History updated in data/history.json
"""

import sys
import os

from optimizer.ast_optimizer import ASTOptimizer
from optimizer.cfg_analyzer  import CFGAnalyzer
from optimizer.validator     import Validator
from optimizer.profiler      import Profiler
from optimizer.learner       import HeuristicLearner


# ── Simple divider lines (Windows safe, no special chars) ─
DIV  = "-" * 55
DIV2 = "=" * 55


def run_pipeline(input_path: str):

    # ── Step 0: Read input file ───────────────────────────
    if not os.path.exists(input_path):
        print("\n  ERROR: File not found: " + input_path)
        return

    with open(input_path, "r", encoding="utf-8") as f:
        source_code = f.read()

    print("\n" + DIV2)
    print("  Py-SmartOpt | Full Pipeline")
    print(DIV2)
    print("  File: " + input_path)
    print(DIV2 + "\n")

    # ── Step 1: Load learner (check past history) ─────────
    print("[Step 1/5] Checking optimization history...")
    learner = HeuristicLearner()

    apply_folding  = learner.should_apply("constant_folding")
    apply_unrolling = learner.should_apply("loop_unrolling")

    print("  constant_folding  -> " + ("APPLY  (recommended by history)" if apply_folding  else "SKIP   (history says not worth it)"))
    print("  loop_unrolling    -> " + ("APPLY  (recommended by history)" if apply_unrolling else "SKIP   (history says not worth it)"))

    # ── Step 2: CFG Analyzer ──────────────────────────────
    print("\n[Step 2/5] Running CFG Analyzer...")
    cfg = CFGAnalyzer(source_code).analyze()
    summary = cfg.summary()

    print("  Nodes    : " + str(summary["total_nodes"]))
    print("  Edges    : " + str(summary["total_edges"]))
    print("  Branches : " + str(summary["branches"]))
    print("  Loops    : " + str(summary["loops"]))
    print("  Safe     : " + ("YES" if summary["safe_to_optimize"] else "NO"))

    if not summary["safe_to_optimize"]:
        print("\n  WARNING: CFG flagged this code as unsafe to optimize.")
        print("  Proceeding with caution...\n")

    # ── Step 3: AST Optimizer ─────────────────────────────
    print("\n[Step 3/5] Running AST Optimizer...")
    print("  Learner decisions applied:")
    print("    constant_folding -> " + ("APPLY" if apply_folding else "SKIP"))
    print("    loop_unrolling   -> " + ("APPLY" if apply_unrolling else "SKIP"))
    optimizer = ASTOptimizer(source_code, fold=apply_folding, unroll=apply_unrolling)
    optimizer.optimize()
    optimized_source = optimizer.optimized_source
    print("  Transformations:")
    for change in optimizer.changes:
        print("    " + change)

    # ── Step 4: Validator ─────────────────────────────────
    print("\n[Step 4/5] Running Validator...")
    validator = Validator(source_code, optimized_source)
    val_result = validator.validate()

    print("  Status  : " + ("SAFE" if val_result.is_safe else "UNSAFE"))
    print("  Message : " + val_result.message)

    # ── Step 5: Profiler ──────────────────────────────────
    print("\n[Step 5/5] Running Profiler...")
    profiler = Profiler(source_code, optimized_source, runs=500)
    prof_result = profiler.profile()

    orig_ms  = prof_result.original_time  * 1000
    optim_ms = prof_result.optimized_time * 1000

    print("  Original  : " + f"{orig_ms:.4f} ms")
    print("  Optimized : " + f"{optim_ms:.4f} ms")
    print("  Speedup   : " + f"{prof_result.speedup:.2f}x")
    print("  Result    : " + prof_result.message)

    # ── Record results into learner ───────────────────────
    learner.record("constant_folding", speedup=prof_result.speedup, was_safe=val_result.is_safe)
    learner.record("loop_unrolling",   speedup=prof_result.speedup, was_safe=val_result.is_safe)
    learner.save()
    print("\n  History updated in data/history.json")

    # ── Save optimized file ───────────────────────────────
    os.makedirs("outputs", exist_ok=True)
    filename   = os.path.basename(input_path)
    name, ext  = os.path.splitext(filename)
    output_path = os.path.join("outputs", name + "_optimized" + ext)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("# ---------------------------------------------\n")
        f.write("# Optimized by Py-SmartOpt\n")
        f.write("# Original  : " + input_path + "\n")
        f.write("# Safe      : " + str(val_result.is_safe) + "\n")
        f.write("# Speedup   : " + f"{prof_result.speedup:.2f}x\n")
        f.write("# CFG nodes : " + str(summary["total_nodes"]) + "\n")
        f.write("# ---------------------------------------------\n\n")
        f.write(optimized_source)

    # ── Print final report ────────────────────────────────
    print("\n" + DIV2)
    print("  FINAL REPORT")
    print(DIV2)
    print("  Input file     : " + input_path)
    print("  Output file    : " + output_path)
    print(DIV)
    print("  CFG nodes      : " + str(summary["total_nodes"]))
    print("  CFG edges      : " + str(summary["total_edges"]))
    print("  Branches found : " + str(summary["branches"]))
    print("  Loops found    : " + str(summary["loops"]))
    print(DIV)
    print("  Validation     : " + ("SAFE" if val_result.is_safe else "UNSAFE"))
    print("  Original time  : " + f"{orig_ms:.4f} ms per run")
    print("  Optimized time : " + f"{optim_ms:.4f} ms per run")
    print("  Speedup        : " + f"{prof_result.speedup:.2f}x")
    print("  Improvement    : " + f"{prof_result.improvement_pct:.1f}%")
    print(DIV)
    print("  Learner says   : constant_folding -> " + ("APPLY" if learner.should_apply("constant_folding") else "SKIP"))
    print("                   loop_unrolling   -> " + ("APPLY" if learner.should_apply("loop_unrolling")   else "SKIP"))
    print(DIV2)
    print("  Done. Optimized file saved to: " + output_path)
    print(DIV2 + "\n")

    # ── Print the before/after code ───────────────────────
    print("  ORIGINAL CODE:\n")
    for line in source_code.strip().splitlines():
        print("    " + line)

    print("\n" + DIV)
    print("  OPTIMIZED CODE:\n")
    for line in optimized_source.strip().splitlines():
        print("    " + line)

    print("\n" + DIV2 + "\n")


# ── Entry point ───────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = os.path.join("inputs", "sample.py")

    run_pipeline(input_file)
