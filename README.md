# repo-maintainer

An autonomous maintenance and curation system for a small set of GitHub
repositories. It clones each configured repository, checks its health, applies
safe maintenance recipes, runs each project's own tests, and opens pull requests
for review. It also includes curators that refresh catalogues, generate static
showcase sites, and evaluate the result for placeholder or duplicate content.

## Contents

- `repo_maintainer.py` — core engine: clone workspace, recipes, verification,
  branch/PR/push handling, and configuration loading.
- `daily_runner.py` — sequential runner used by the daily schedule and launchd;
  writes per-run logs and reports.
- `skill_manager.py` — discovers, installs, and manages reusable skills.
- `curators/` — per-repository curators (`gitscour`, `toolscour`, `ai_daily`,
  `ai_arsenal`, `website_design`), the LLM client, an auto-installer, and the
  self-evaluation/self-correction modules.
- `scripts/notify_telegram.py` — sends the last log lines to Telegram.
- `config/repos.json` and `config/repos.schema.json` — target repositories and
  their JSON Schema.
- `launchd/` — macOS LaunchAgent template and install notes for the daily run.
- `tests/` — unit tests for the evaluation and self-correction logic.
- `.github/workflows/curate.yml` — manual or scheduled curation workflow.
- `.github/workflows/ci.yml` — unit tests and compile check on push and PRs.

## Requirements

- Python 3.12 (the code uses only the standard library at runtime; tests need
  `pytest`).
- GitHub CLI (`gh`) authenticated with a token for actions that use the API.
- Node.js 22 when a curated repository needs npm-based checks.

## Local usage

```bash
python3 repo_maintainer.py --help
python3 repo_maintainer.py --check-only
python3 daily_runner.py --list
python3 daily_runner.py --interval 15 --dry-run --no-llm
PYTHONPATH=. python3 -m pytest -q
```

Set tokens and API keys through environment variables or GitHub Actions
secrets. Do not commit them. The workflow expects `GH_PAT`, `GEMINI_API_KEY`,
`OPENROUTER_API_KEY*`, `TYPESAFE_API_KEY`, and optionally
`TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`.

## Security notes

- The curation workflow only runs on manual dispatch or the schedule; it does
  not run on untrusted pull requests.
- `GH_PAT` is used by the workflow for GitHub API and git operations. The
  workflow uses `gh auth setup-git` instead of writing the token into a global
  git URL.
- Curated repositories' own harvest or verification scripts are executed with
  the curator process environment, which includes `GITHUB_TOKEN` for the
  harvest scripts. Only configure repositories you trust, and prefer a
  fine-grained token with the minimum required scopes.
- LLM log redaction masks common key shapes (`AIza…`, `ghp_…`, `github_pat_…`,
  `sk-…`), and Telegram summaries are escaped and include only the last 10 log lines.
- The evaluator flags 0-byte files, broken JSON, cookie-cutter HTML templates,
  and files with three or more placeholder markers as possible false
  positives.
- Local runtime keys are read from the environment first, then from the
  operator's key file (`~/.hermes/idea-dump/keys.env`). Never copy that file
  into the repository.

## Known limitations

- The evaluator's LLM calls (Gemini/OpenRouter/TypeSafe) were not exercised in
  local tests; deterministic heuristics are used when no keys are present.
- GitHub API, Telegram delivery, and launchd installation were not tested in
  this environment.
- The `curate.yml` workflow runs against the configured repositories only; add
  new targets to `config/repos.json`.
