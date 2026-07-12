#!/usr/bin/env bash
# One-time local setup: install deps, bring up docker-compose, run initial
# GitHub App install flow.
set -e
pip install -e ".[dev]"
docker-compose up -d
echo "Now: grant the GitHub App access to your repos, then start the listener."
