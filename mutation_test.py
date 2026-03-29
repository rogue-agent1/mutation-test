#!/usr/bin/env python3
"""mutation_test - Mutation testing framework for Python code."""
import sys, ast, json, copy, subprocess, tempfile, os

MUTATORS = {
    "negate_compare": {"Eq": "NotEq", "NotEq": "Eq", "Lt": "GtE", "GtE": "Lt", "Gt": "LtE", "LtE": "Gt"},
    "flip_binop": {"Add": "Sub", "Sub": "Add", "Mult": "FloorDiv", "FloorDiv": "Mult"},
    "flip_bool": {"And": "Or", "Or": "And"},
}

class MutantGenerator(ast.NodeTransformer):
    def __init__(self, mutation_type, index):
        self.mutation_type = mutation_type
        self.index = index
        self.current = 0
        self.applied = False
    
    def visit_Compare(self, node):
        if self.mutation_type == "negate_compare":
            new_ops = []
            for op in node.ops:
                name = type(op).__name__
                if self.current == self.index and name in MUTATORS["negate_compare"]:
                    new_ops.append(getattr(ast, MUTATORS["negate_compare"][name])())
                    self.applied = True
                else:
                    new_ops.append(op)
                self.current += 1
            node.ops = new_ops
        return self.generic_visit(node)
    
    def visit_BinOp(self, node):
        if self.mutation_type == "flip_binop":
            name = type(node.op).__name__
            if self.current == self.index and name in MUTATORS["flip_binop"]:
                node.op = getattr(ast, MUTATORS["flip_binop"][name])()
                self.applied = True
            self.current += 1
        return self.generic_visit(node)

def count_sites(tree, mutation_type):
    count = 0
    for node in ast.walk(tree):
        if mutation_type == "negate_compare" and isinstance(node, ast.Compare):
            count += len(node.ops)
        elif mutation_type == "flip_binop" and isinstance(node, ast.BinOp):
            count += 1
    return count

def generate_mutants(source):
    tree = ast.parse(source)
    mutants = []
    for mt in ["negate_compare", "flip_binop"]:
        sites = count_sites(tree, mt)
        for i in range(sites):
            new_tree = ast.parse(source)
            mg = MutantGenerator(mt, i)
            mg.visit(new_tree)
            ast.fix_missing_locations(new_tree)
            if mg.applied:
                mutants.append({"type": mt, "index": i, "code": ast.unparse(new_tree)})
    return mutants

def main():
    if len(sys.argv) < 2:
        print("Usage: mutation_test.py <source.py> [test_cmd]")
        src = "def add(a, b):\n    return a + b\ndef is_pos(x):\n    return x > 0"
        mutants = generate_mutants(src)
        print(f"Generated {len(mutants)} mutants from sample")
        for m in mutants:
            print(f"  [{m['type']}#{m['index']}] {m['code'][:80]}")
        return
    with open(sys.argv[1]) as f:
        source = f.read()
    mutants = generate_mutants(source)
    test_cmd = sys.argv[2] if len(sys.argv) > 2 else None
    killed = survived = errors = 0
    for m in mutants:
        if test_cmd:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as tf:
                tf.write(m["code"]); tf.flush()
                r = subprocess.run(test_cmd.replace("{file}", tf.name), shell=True, capture_output=True, timeout=30)
                os.unlink(tf.name)
                if r.returncode != 0: killed += 1
                else: survived += 1
        else:
            survived += 1
    total = len(mutants)
    score = killed / total * 100 if total else 100
    print(json.dumps({"total_mutants": total, "killed": killed, "survived": survived, "score": f"{score:.1f}%"}, indent=2))

if __name__ == "__main__":
    main()
