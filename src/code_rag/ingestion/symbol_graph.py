"""Symbol graph edges: imports/calls/inheritance (code chunks only).

Backed by kuzu (embedded) -- the practical default, since it avoids adding
a separate service to the Docker Compose stack. Neo4j remains an option
only if Cypher tooling / graph visualization becomes specifically useful.
"""
