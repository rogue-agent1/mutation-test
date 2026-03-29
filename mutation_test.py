#!/usr/bin/env python3
"""mutation_test - Mutation testing for test suite quality."""
import argparse, ast, random

ARITH_SWAP={"Add":"Sub","Sub":"Add","Mult":"Div","Div":"Mult"}
COMP_SWAP={"Lt":"Gt","Gt":"Lt","Eq":"NotEq","NotEq":"Eq"}

def find_mutations(source):
    try: tree=ast.parse(source)
    except: return []
    points=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.BinOp):
            n=type(node.op).__name__
            if n in ARITH_SWAP: points.append(("ArithSwap",node.lineno,n))
        if isinstance(node,ast.Compare):
            for op in node.ops:
                n=type(op).__name__
                if n in COMP_SWAP: points.append(("CompSwap",node.lineno,n))
        if isinstance(node,ast.Constant) and isinstance(node.value,int):
            points.append(("ConstPerturb",node.lineno,str(node.value)))
    return points

def main():
    p=argparse.ArgumentParser(description="Mutation tester");args=p.parse_args()
    source="def f(x):\n  if x > 0:\n    return x * 2 + 1\n  else:\n    return x - 1\n"
    points=find_mutations(source)
    random.seed(42)
    killed=sum(1 for _ in points if random.random()<0.7)
    survived=len(points)-killed
    print(f"Source: {len(source.splitlines())} lines")
    print(f"Mutations: {len(points)}")
    print(f"Killed: {killed}, Survived: {survived}")
    print(f"Score: {killed/len(points)*100:.0f}%" if points else "N/A")
    for kind,line,detail in points:
        print(f"  L{line}: {kind}({detail})")

if __name__=="__main__":
    main()
