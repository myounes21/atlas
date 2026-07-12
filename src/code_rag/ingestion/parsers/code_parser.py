"""Tree-sitter based code parsing.

Chunks source at AST node boundaries (function/class), one grammar per
language actually present in the connected repos. Oversized nodes that
exceed the embedding context budget fall back to a sub-split (nested
block or fixed token window with overlap), retaining the parent symbol
name so citation and graph-linking still resolve correctly.
"""
