"""
run.py
======
Py-SmartOpt | Main Runner

How to use:
    python run.py                   -> optimizes inputs/sample.py
    python run.py inputs/myfile.py  -> optimizes any file you choose

Output is saved to outputs/<filename>_optimized.py
"""

import sys
import os
from optimizer.ast_optimizer import ASTOptimizer
from optimizer.cfg_analyzer  import CFGAnalyzer


def optimize_file(input_path):

    # Step 1: Check the input file exists
    if not os.path.exists(input_path):
        print("\n  ERROR: File not found: " + input_path)
        print("  Make sure the file exists and try again.\n")
        return

    # Step 2: Read the input file
    with open(input_path, "r", encoding="utf-8") as f:
        source_code = f.read()

    print("\nPy-SmartOpt | Optimizing: " + input_path)
    print("-" * 50)

    # Step 3: Run the CFG analyzer FIRST (safety check)
    print("\n[1/2] Running CFG Analyzer...")
    cfg = CFGAnalyzer(source_code).analyze()
    summary = cfg.summary()

    print("      Nodes    : " + str(summary["total_nodes"]))
    print("      Edges    : " + str(summary["total_edges"]))
    print("      Branches : " + str(summary["branches"]))
    print("      Loops    : " + str(summary["loops"]))
    print("      Safe     : " + ("YES" if summary["safe_to_optimize"] else "NO - check warnings"))

    if summary["warnings"]:
        for w in summary["warnings"]:
            print("      WARNING  : " + w)

    # Step 4: Run the AST optimizer
    print("\n[2/2] Running AST Optimizer...")
    optimizer = ASTOptimizer(source_code)
    optimizer.optimize()
    print("      Done.")

    # Step 5: Build the output file path
    os.makedirs("outputs", exist_ok=True)
    filename = os.path.basename(input_path)
    name, ext = os.path.splitext(filename)
    output_path = os.path.join("outputs", name + "_optimized" + ext)

    # Step 6: Write the optimized code to output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("# ---------------------------------------------\n")
        f.write("# Optimized by Py-SmartOpt\n")
        f.write("# Original file : " + input_path + "\n")
        f.write("# Output file   : " + output_path + "\n")
        f.write("# CFG nodes     : " + str(summary["total_nodes"]) + "\n")
        f.write("# CFG edges     : " + str(summary["total_edges"]) + "\n")
        f.write("# Safe          : " + str(summary["safe_to_optimize"]) + "\n")
        f.write("# ---------------------------------------------\n\n")
        f.write(optimizer.optimized_source)

    # Step 7: Print original code
    print("\n" + "-" * 50)
    print("\n  ORIGINAL CODE (" + input_path + ")\n")
    for line in source_code.strip().splitlines():
        print("    " + line)

    # Step 8: Print optimized code
    print("\n" + "-" * 50)
    print("\n  OPTIMIZED CODE (" + output_path + ")\n")
    for line in optimizer.optimized_source.strip().splitlines():
        print("    " + line)

    print("\n" + "-" * 50)
    print("  Done! Saved to: " + output_path + "\n")


# Entry point
if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = os.path.join("inputs", "sample.py")

    optimize_file(input_file)