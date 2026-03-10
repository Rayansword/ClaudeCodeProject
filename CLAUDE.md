# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository

This is a new project. As the codebase grows, update this file with:
- Build, lint, and test commands
- Architecture overview and key design decisions
- Important conventions specific to this project

## Git Workflow

**Claude Code must commit and push after every meaningful unit of work** — no exceptions. This ensures work is never lost and the GitHub remote always reflects current progress.

- Commit at natural checkpoints: after adding a feature, fixing a bug, updating config, or any non-trivial edit.
- Always push immediately after committing (`git push`).
- Use conventional commit prefixes:
  - `feat:` new features
  - `fix:` bug fixes
  - `refactor:` code restructuring
  - `docs:` documentation changes
  - `chore:` tooling/config changes
- Commit messages should be concise and describe *what changed and why*, not just *what files changed*.
