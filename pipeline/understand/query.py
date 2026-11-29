"""Run a read-only Cypher query against a built store.

Usage: python -m understand.query <name> <commit> "<cypher>"
"""
import json
import pathlib
import sys

from .store import query

if __name__ == "__main__":
    name, commit, cypher = sys.argv[1:4]
    for row in query(pathlib.Path("/data") / name / commit / "model.rl", cypher):
        print(json.dumps(row, default=str))
