"""
ast_optimizer.py
================
Py-SmartOpt | Step 1: AST Optimizer
Performs Constant Folding and Loop Unrolling on Python source code.

How it works:
  1. Parse source code into an AST (Abstract Syntax Tree)
  2. Walk the tree and apply transformations
  3. Return the optimized source code as a string
"""

import ast
import textwrap


# ─────────────────────────────────────────────
# TRANSFORMER 1: Constant Folding
# ─────────────────────────────────────────────

class ConstantFolder(ast.NodeTransformer):
    """
    Folds constant arithmetic and boolean expressions at compile time.

    Examples:
        x = 2 + 3        →  x = 5
        y = 10 * 4 - 2   →  y = 38
        z = True and False → z = False
    """

    # Supported binary operations and their Python equivalents
    BINOP_MAP = {
        ast.Add:  lambda a, b: a + b,
        ast.Sub:  lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div:  lambda a, b: a / b,
        ast.Mod:  lambda a, b: a % b,
        ast.Pow:  lambda a, b: a ** b,
        ast.FloorDiv: lambda a, b: a // b,
    }

    # Supported boolean operations
    BOOLOP_MAP = {
        ast.And: lambda vals: all(vals),
        ast.Or:  lambda vals: any(vals),
    }

    def visit_BinOp(self, node):
        """Visit a binary operation node and fold it if both sides are constants."""

        # First, recursively optimize children
        self.generic_visit(node)

        left  = node.left
        right = node.right

        # Only fold if both operands are literal constants (numbers/strings)
        if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
            op_type = type(node.op)

            if op_type in self.BINOP_MAP:
                try:
                    result = self.BINOP_MAP[op_type](left.value, right.value)
                    # Replace the entire BinOp node with a single Constant node
                    return ast.copy_location(ast.Constant(value=result), node)
                except Exception:
                    pass  # Skip if operation fails (e.g., division by zero)

        return node

    def visit_BoolOp(self, node):
        """Visit boolean operations like (True and False) → False."""
        self.generic_visit(node)

        # Check if all values are constants
        if all(isinstance(v, ast.Constant) for v in node.values):
            op_type = type(node.op)
            if op_type in self.BOOLOP_MAP:
                try:
                    values = [v.value for v in node.values]
                    result = self.BOOLOP_MAP[op_type](values)
                    return ast.copy_location(ast.Constant(value=result), node)
                except Exception:
                    pass

        return node

    def visit_UnaryOp(self, node):
        """Fold unary operations like -5 or not True."""
        self.generic_visit(node)

        if isinstance(node.operand, ast.Constant):
            if isinstance(node.op, ast.USub):   # Negative number: -5
                return ast.copy_location(ast.Constant(value=-node.operand.value), node)
            if isinstance(node.op, ast.UAdd):   # Positive number: +5
                return ast.copy_location(ast.Constant(value=+node.operand.value), node)
            if isinstance(node.op, ast.Not):    # Boolean not: not True → False
                return ast.copy_location(ast.Constant(value=not node.operand.value), node)

        return node


# ─────────────────────────────────────────────
# TRANSFORMER 2: Loop Unrolling
# ─────────────────────────────────────────────

class LoopUnroller(ast.NodeTransformer):
    """
    Unrolls small for-loops over constant ranges.

    Example (MAX_UNROLL = 4):
        for i in range(3):     →    i = 0
            print(i)                print(i)
                                    i = 1
                                    print(i)
                                    i = 2
                                    print(i)

    Only unrolls loops where:
      - The iterable is a range() call with constant arguments
      - The loop count is <= MAX_UNROLL (to avoid code bloat)
    """

    MAX_UNROLL = 8  # Maximum iterations to unroll

    def visit_For(self, node):
        """Try to unroll a for loop if it's small and uses range()."""
        self.generic_visit(node)  # Recurse into nested loops first

        # Check: is the iterator a call to range()?
        if not isinstance(node.iter, ast.Call):
            return node
        if not isinstance(node.iter.func, ast.Name):
            return node
        if node.iter.func.id != "range":
            return node

        # Try to extract constant range arguments
        range_args = self._extract_range_args(node.iter.args)
        if range_args is None:
            return node  # Can't determine range statically

        start, stop, step = range_args
        iterations = list(range(start, stop, step))

        # Only unroll if the loop is small enough
        if len(iterations) > self.MAX_UNROLL:
            return node  # Too large — leave it as-is

        # Build the unrolled statements
        unrolled = []
        for value in iterations:
            # Create: loop_var = <value>
            assign = ast.Assign(
                targets=[node.target],
                value=ast.Constant(value=value),
                lineno=node.lineno,
                col_offset=node.col_offset,
            )
            ast.fix_missing_locations(assign)
            unrolled.append(assign)

            # Deep-copy the loop body for each iteration
            import copy
            for stmt in node.body:
                unrolled.append(copy.deepcopy(stmt))

        return unrolled  # Replace loop with flat list of statements

    def _extract_range_args(self, args):
        """
        Parse range() arguments and return (start, stop, step).
        Returns None if any argument is not a constant.
        """
        try:
            if len(args) == 1:
                stop = self._get_const(args[0])
                return (0, stop, 1) if stop is not None else None
            elif len(args) == 2:
                start = self._get_const(args[0])
                stop  = self._get_const(args[1])
                return (start, stop, 1) if None not in (start, stop) else None
            elif len(args) == 3:
                start = self._get_const(args[0])
                stop  = self._get_const(args[1])
                step  = self._get_const(args[2])
                return (start, stop, step) if None not in (start, stop, step) else None
        except Exception:
            return None
        return None

    def _get_const(self, node):
        """Return the value of a Constant node, or None if it's not constant."""
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        return None


# ─────────────────────────────────────────────
# MAIN OPTIMIZER CLASS
# ─────────────────────────────────────────────

class ASTOptimizer:
    """
    Main optimizer that applies all transformations in sequence.

    The fold and unroll flags let the heuristic learner control
    which optimizations are actually applied based on past results.

    Usage:
        optimizer = ASTOptimizer(source_code, fold=True, unroll=True)
        result = optimizer.optimize()
        print(result.optimized_source)
        print(result.report())
    """

    def __init__(self, source: str, fold: bool = True, unroll: bool = True):
        self.original_source = textwrap.dedent(source).strip()
        self.optimized_source = None
        self.original_ast = None
        self.optimized_ast = None
        self.fold   = fold    # Whether to apply constant folding
        self.unroll = unroll  # Whether to apply loop unrolling
        self.changes = []     # Log of what was changed

    def optimize(self) -> "ASTOptimizer":
        """Run optimization passes based on which flags are enabled."""

        # Step 1: Parse source into AST
        self.original_ast = ast.parse(self.original_source)

        # Step 2: Count nodes before optimization
        nodes_before = self._count_nodes(self.original_ast)

        # Step 3: Apply only the transformations that are enabled
        tree = ast.parse(self.original_source)

        if self.fold:
            tree = ConstantFolder().visit(tree)
            self.changes.append("constant_folding  : APPLIED")
        else:
            self.changes.append("constant_folding  : SKIPPED (learner said not worth it)")

        if self.unroll:
            tree = LoopUnroller().visit(tree)
            self.changes.append("loop_unrolling    : APPLIED")
        else:
            self.changes.append("loop_unrolling    : SKIPPED (learner said not worth it)")

        ast.fix_missing_locations(tree)

        self.optimized_ast = tree

        # Step 4: Convert AST back to source code
        try:
            self.optimized_source = ast.unparse(tree)
        except Exception as e:
            self.optimized_source = self.original_source
            self.changes.append(f"Warning: Could not unparse AST: {e}")

        # Step 5: Log what changed
        nodes_after = self._count_nodes(tree)
        if nodes_before != nodes_after:
            self.changes.append(
                f"AST nodes reduced: {nodes_before} → {nodes_after} "
                f"({nodes_before - nodes_after} removed)"
            )
        else:
            self.changes.append("No structural changes detected.")

        return self

    def _count_nodes(self, tree) -> int:
        """Count total AST nodes in a tree."""
        return sum(1 for _ in ast.walk(tree))

    def report(self) -> str:
        """Return a human-readable report of the optimization."""
        lines = [
            "=" * 55,
            "  Py-SmartOpt | AST Optimizer Report",
            "=" * 55,
            "",
            "── ORIGINAL SOURCE ──────────────────────────────",
            self.original_source,
            "",
            "── OPTIMIZED SOURCE ─────────────────────────────",
            self.optimized_source or "(not yet optimized)",
            "",
            "── CHANGES ──────────────────────────────────────",
        ]
        for change in self.changes:
            lines.append(f"  • {change}")
        lines.append("=" * 55)
        return "\n".join(lines)