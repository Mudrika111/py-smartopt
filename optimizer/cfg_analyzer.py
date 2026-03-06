"""
cfg_analyzer.py
===============
Py-SmartOpt | Step 2: Control Flow Graph Analyzer

What this does:
  Reads Python source code and builds a graph of every possible
  execution path through it. Each 'node' is a block of code, and
  each 'edge' is a possible jump from one block to another.

Why we need it:
  Before the optimizer changes code, it must understand ALL possible
  paths. If a path is missed, an optimization could silently break
  the program.

Key concepts:
  - Node  : A block of code that runs straight through (no branches)
  - Edge  : A connection between two nodes (a possible jump)
  - CFG   : The full graph of all nodes + edges
"""

import ast
from dataclasses import dataclass, field
from typing import List, Optional


# ─────────────────────────────────────────────
# DATA STRUCTURES
# ─────────────────────────────────────────────

@dataclass
class CFGNode:
    """
    Represents one basic block — a sequence of statements
    that always run together with no branching inside.

    Example: the body of an if-block is one node.
             the else-block is another node.
    """
    id: int                          # Unique ID for this node
    label: str                       # Human-readable name e.g. "if_body"
    statements: List[str] = field(default_factory=list)  # Lines of code in this block
    successors: List[int] = field(default_factory=list)  # IDs of nodes this leads to
    node_type: str = "block"         # block | branch | loop | return | function


@dataclass
class CFGEdge:
    """
    Represents a possible jump from one node to another.

    Example: after an if-condition, there are two edges:
             one to the if-body, one to the else-body.
    """
    from_id: int      # Node we are jumping FROM
    to_id: int        # Node we are jumping TO
    label: str = ""   # e.g. "True", "False", "loop", "after loop"


# ─────────────────────────────────────────────
# MAIN CFG BUILDER
# ─────────────────────────────────────────────

class CFGAnalyzer:
    """
    Walks a Python AST and builds a Control Flow Graph.

    Usage:
        analyzer = CFGAnalyzer(source_code)
        cfg = analyzer.analyze()
        print(cfg.report())
    """

    def __init__(self, source: str):
        self.source = source.strip()
        self.nodes: List[CFGNode] = []
        self.edges: List[CFGEdge] = []
        self._next_id = 0
        self.warnings: List[str] = []

    # ── Internal helpers ─────────────────────

    def _new_node(self, label: str, node_type: str = "block") -> CFGNode:
        """Create a new CFG node with a unique ID."""
        node = CFGNode(id=self._next_id, label=label, node_type=node_type)
        self.nodes.append(node)
        self._next_id += 1
        return node

    def _add_edge(self, from_id: int, to_id: int, label: str = ""):
        """Add a directed edge between two nodes."""
        # Avoid duplicate edges
        for e in self.edges:
            if e.from_id == from_id and e.to_id == to_id:
                return
        self.edges.append(CFGEdge(from_id=from_id, to_id=to_id, label=label))
        # Also track in the node's successors list
        node = self._get_node(from_id)
        if node and to_id not in node.successors:
            node.successors.append(to_id)

    def _get_node(self, node_id: int) -> Optional[CFGNode]:
        """Find a node by its ID."""
        for n in self.nodes:
            if n.id == node_id:
                return n
        return None

    def _stmt_to_str(self, stmt) -> str:
        """Convert an AST statement to a readable string."""
        try:
            return ast.unparse(stmt)
        except Exception:
            return type(stmt).__name__

    # ── Core analysis ────────────────────────

    def analyze(self) -> "CFGAnalyzer":
        """Parse the source and build the full CFG."""

        try:
            tree = ast.parse(self.source)
        except SyntaxError as e:
            self.warnings.append(f"Syntax error in source: {e}")
            return self

        # Create START and END nodes
        start_node = self._new_node("START", node_type="block")
        end_node   = self._new_node("END",   node_type="block")

        # Process all top-level statements
        last_ids = self._process_stmts(tree.body, start_node.id, end_node.id)

        # Connect any dangling ends to END
        for lid in last_ids:
            if lid != end_node.id:
                self._add_edge(lid, end_node.id, "end")

        return self

    def _process_stmts(self, stmts, entry_id: int, end_id: int) -> List[int]:
        """
        Process a list of statements and wire them into the graph.
        Returns a list of node IDs that are 'dangling' (need connecting forward).
        """
        if not stmts:
            return [entry_id]

        current_ids = [entry_id]  # IDs of nodes we're currently appending to

        for stmt in stmts:
            new_current = []

            # ── if / elif / else ────────────────
            if isinstance(stmt, ast.If):
                condition = self._stmt_to_str(stmt.test)
                branch_node = self._new_node(f"if [{condition}]", node_type="branch")

                # Connect all current nodes to the branch
                for cid in current_ids:
                    self._add_edge(cid, branch_node.id, "->")

                # TRUE branch (if body)
                if_body_node = self._new_node("if_body", node_type="block")
                self._add_edge(branch_node.id, if_body_node.id, "True")
                if_ends = self._process_stmts(stmt.body, if_body_node.id, end_id)

                # FALSE branch (else body or skip)
                if stmt.orelse:
                    else_body_node = self._new_node("else_body", node_type="block")
                    self._add_edge(branch_node.id, else_body_node.id, "False")
                    else_ends = self._process_stmts(stmt.orelse, else_body_node.id, end_id)
                    new_current = if_ends + else_ends
                else:
                    # No else: False branch skips to after the if
                    new_current = if_ends + [branch_node.id]

            # ── for loop ────────────────────────
            elif isinstance(stmt, ast.For):
                target = self._stmt_to_str(stmt.target)
                iter_  = self._stmt_to_str(stmt.iter)
                loop_node = self._new_node(f"for [{target} in {iter_}]", node_type="loop")

                for cid in current_ids:
                    self._add_edge(cid, loop_node.id, "->")

                # Loop body
                body_node = self._new_node("loop_body", node_type="block")
                self._add_edge(loop_node.id, body_node.id, "enter loop")
                body_ends = self._process_stmts(stmt.body, body_node.id, end_id)

                # Loop back edge (body → loop header)
                for be in body_ends:
                    self._add_edge(be, loop_node.id, "loop back")

                # After loop (loop exits)
                after_node = self._new_node("after_loop", node_type="block")
                self._add_edge(loop_node.id, after_node.id, "exit loop")
                new_current = [after_node.id]

            # ── while loop ──────────────────────
            elif isinstance(stmt, ast.While):
                condition = self._stmt_to_str(stmt.test)
                loop_node = self._new_node(f"while [{condition}]", node_type="loop")

                for cid in current_ids:
                    self._add_edge(cid, loop_node.id, "->")

                body_node = self._new_node("while_body", node_type="block")
                self._add_edge(loop_node.id, body_node.id, "True")
                body_ends = self._process_stmts(stmt.body, body_node.id, end_id)

                for be in body_ends:
                    self._add_edge(be, loop_node.id, "loop back")

                after_node = self._new_node("after_while", node_type="block")
                self._add_edge(loop_node.id, after_node.id, "False")
                new_current = [after_node.id]

            # ── function definition ──────────────
            elif isinstance(stmt, ast.FunctionDef):
                func_node = self._new_node(f"def {stmt.name}()", node_type="function")

                for cid in current_ids:
                    self._add_edge(cid, func_node.id, "->")

                body_node = self._new_node(f"{stmt.name}_body", node_type="block")
                self._add_edge(func_node.id, body_node.id, "enter")
                func_ends = self._process_stmts(stmt.body, body_node.id, end_id)

                ret_node = self._new_node(f"{stmt.name}_return", node_type="return")
                for fe in func_ends:
                    self._add_edge(fe, ret_node.id, "return")

                new_current = [func_node.id]  # After defining the function, continue

            # ── return statement ─────────────────
            elif isinstance(stmt, ast.Return):
                ret_str = self._stmt_to_str(stmt)
                ret_node = self._new_node(f"return", node_type="return")
                ret_node.statements.append(ret_str)

                for cid in current_ids:
                    self._add_edge(cid, ret_node.id, "->")
                    self._add_edge(ret_node.id, end_id, "exit")

                new_current = []  # Nothing after a return in this path

            # ── try / except ─────────────────────
            elif isinstance(stmt, ast.Try):
                try_node = self._new_node("try_block", node_type="block")

                for cid in current_ids:
                    self._add_edge(cid, try_node.id, "->")

                try_ends = self._process_stmts(stmt.body, try_node.id, end_id)

                except_ends = []
                for handler in stmt.handlers:
                    exc_name = handler.type.id if handler.type else "Exception"
                    exc_node = self._new_node(f"except {exc_name}", node_type="branch")
                    self._add_edge(try_node.id, exc_node.id, "exception")
                    h_ends = self._process_stmts(handler.body, exc_node.id, end_id)
                    except_ends.extend(h_ends)

                new_current = try_ends + except_ends

            # ── regular statement ────────────────
            else:
                stmt_str = self._stmt_to_str(stmt)
                # Add to the current node's statement list
                for cid in current_ids:
                    node = self._get_node(cid)
                    if node:
                        node.statements.append(stmt_str)
                new_current = current_ids  # Stay on same nodes

            if new_current:
                current_ids = new_current

        return current_ids

    # ── Summary helpers ──────────────────────

    def has_dead_code(self) -> bool:
        """Return True if any node has no path to END."""
        if len(self.nodes) < 2:
            return False
        end_id = self.nodes[1].id  # END is always node 1
        reachable = self._reachable_from(self.nodes[0].id)
        return any(n.id not in reachable for n in self.nodes)

    def _reachable_from(self, start_id: int) -> set:
        """Return the set of all node IDs reachable from start_id."""
        visited = set()
        stack = [start_id]
        while stack:
            curr = stack.pop()
            if curr in visited:
                continue
            visited.add(curr)
            node = self._get_node(curr)
            if node:
                stack.extend(node.successors)
        return visited

    def is_safe_to_optimize(self) -> bool:
        """
        Returns True if the CFG looks safe for optimization.
        Checks: no dead code, no unresolved warnings.
        """
        return not self.has_dead_code() and len(self.warnings) == 0

    def summary(self) -> dict:
        """Return a dict summary of the CFG."""
        type_counts = {}
        for n in self.nodes:
            type_counts[n.node_type] = type_counts.get(n.node_type, 0) + 1

        return {
            "total_nodes":  len(self.nodes),
            "total_edges":  len(self.edges),
            "branches":     type_counts.get("branch",   0),
            "loops":        type_counts.get("loop",     0),
            "functions":    type_counts.get("function", 0),
            "returns":      type_counts.get("return",   0),
            "has_dead_code": self.has_dead_code(),
            "safe_to_optimize": self.is_safe_to_optimize(),
            "warnings":     self.warnings,
        }

    def report(self) -> str:
        """Return a human-readable CFG report."""
        s = self.summary()
        lines = [
            "=" * 55,
            "  Py-SmartOpt | CFG Analyzer Report",
            "=" * 55,
            "",
            f"  Total nodes     : {s['total_nodes']}",
            f"  Total edges     : {s['total_edges']}",
            f"  Branches (if)   : {s['branches']}",
            f"  Loops           : {s['loops']}",
            f"  Functions       : {s['functions']}",
            f"  Return points   : {s['returns']}",
            "",
            f"  Dead code found : {'YES - be careful' if s['has_dead_code'] else 'No'}",
            f"  Safe to optimize: {'YES' if s['safe_to_optimize'] else 'NO - check warnings'}",
            "",
        ]

        if self.warnings:
            lines.append("  WARNINGS:")
            for w in self.warnings:
                lines.append(f"    ! {w}")
            lines.append("")

        lines.append("  NODES:")
        for node in self.nodes:
            stmts = ", ".join(node.statements[:2])
            stmts = ("  [" + stmts + "]") if stmts else ""
            succs = " -> " + str(node.successors) if node.successors else ""
            lines.append(f"    [{node.id}] {node.label}{stmts}{succs}")

        lines.append("")
        lines.append("  EDGES:")
        for edge in self.edges:
            lines.append(f"    [{edge.from_id}] --{edge.label}--> [{edge.to_id}]")

        lines.append("=" * 55)
        return "\n".join(lines)