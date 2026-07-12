# code-rag

RAG over multiple GitHub codebases. Indexes connected repos (code + docs),
answers natural-language questions with cited, file:line-accurate results.

See `docs/design_doc.md` for full design and `docs/architecture_principles.md`
for non-negotiable constraints.

## Quickstart
```
docker-compose up -d
code-rag ask "how does auth middleware work?" --repo atticus
```
