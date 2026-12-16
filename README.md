# agent-customer-team

> Version `0.4.0`, not released. Vietnamese version: [README.vi.md](README.vi.md).

## Get started in the OpcOS ecosystem

Run these commands from the plugin root. The resolver uses [workspace.station.json](workspace.station.json)
to find a directory. The support CLI still prints JSON to stdout and writes no files.

- **Integrated in OpcOS** — With `OPCOS_ROOT` or `OPCOS_WORKSPACES` configured, run
  `python scripts/station_resolve.py slot support` to look up the existing directory in `05_CUSTOMER`.
- **Standalone (without OpcOS)** — Follow [INSTALL.md](INSTALL.md). Run
  `python scripts/station_resolve.py slot support --station "<absolute station path>" --ensure`
  to create the directory if missing. Set `WS_AGENT_CUSTOMER_TEAM` to that path to omit `--station`.

Only save synthetic results on request. For a client-specific case, add `--client demo-client` using the
requested client ID. The resolver creates missing slot directories only with `--ensure`.

| Work | Slots |
|---|---|
| Customer lifecycle | `portfolio`, `onboarding`, `support`, `retention`, `churn` |
| Training and insights | `training`, `feedback`, `analytics` |
| Meeting notes and station state | `meetings`, `state` |

[User guide](INSTALL.md) · [Ecosystem role](ECOSYSTEM.md) · [Explore OpcOS](https://opc-os.one/)

## What it is

A local, deterministic prototype for synthetic support cases. It validates three JSON inputs (context, payload,
knowledge), selects approved fixture knowledge, and returns an exact grounded draft or a pending internal handoff. The
repository is also an OpcOS plugin: the skill `customer-support-offline` wraps the command-line tool for Claude
Code, Codex and Antigravity. Details of the tool: [offline guide](docs/offline-guide.md).

## Limits

- Synthetic data only; no real customer data.
- No network, LLM, CRM or sending of any message; a draft is never sent and a handoff is never accepted.
- Not production-ready: no production privacy or tenant authorization guarantee.
- License: MIT (see `LICENSE`).

Python 3.11 or newer is required; the runtime uses only the standard library.

## Install

Give the prompt at the end of [INSTALL.md](INSTALL.md) to your agent; it follows that file and asks before it touches
anything. Per-harness steps: [hosts/](hosts/README.md). Install from a local checkout of the
repository (the recommended path, also the one an installing agent uses).

## Test

From the repository root:

```bash
python -m pytest
```

No environment variable is needed; `pyproject.toml` puts `src` on the path. `pytest-cov` is optional, for coverage; when you use it, point `COVERAGE_FILE` at a path outside the tree so no `.coverage` file lands in the repository.

GitHub Actions runs the suite on Ubuntu, macOS and Windows with Python 3.11, 3.12 and 3.13 (`.github/workflows/ci.yml`).
A separate behavior eval, started by hand or by a pull-request label, grades the skill with Bash in a sandbox; it
calls the model, costs money and needs the repository secret `ANTHROPIC_API_KEY`
(`.github/workflows/eval-behavior.yml`, see `evals-behavior/README.md`).

## Layout

| Path | What |
|---|---|
| `src/agent_customer_team/` | the offline tool (standard library only) |
| `skills/customer-support-offline/` | the skill that wraps the tool |
| `evals/` | trigger cases for the skill; activation suite for `claude plugin eval` |
| `evals-behavior/`, `evals-scrub/` | behavior suite (Bash granted, Linux; macOS untested) and its credential-scrub canary |
| `tests/` | unit tests, runtime lock, packaging and documentation gates |
| `.claude-plugin/`, `.codex-plugin/`, `plugin.json` | plugin manifests |
| `AGENTS.md`, `GEMINI.md` | repository rules (no `CLAUDE.md` by design; for Claude Code the one recommended way is a `.claude/CLAUDE.md` containing `@../AGENTS.md`, with conditions and warnings in `INSTALL.md`) |
| `hosts/`, `INSTALL.md` | install guides |
