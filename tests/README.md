# Testing

- `unit/`, `integration/` — deterministic, pass/fail, run every commit,
  against the fixture repo below. Never against real/live repos.
- `fixtures/fixture_repo/` — small purpose-built repo with known symbols,
  known imports, known expected chunk boundaries. This is the ground truth
  unit/integration tests assert against.
