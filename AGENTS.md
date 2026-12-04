## Commands

- Python 3.12 or later and uv on `PATH` (`pyproject.toml:6`): the scripts run the generators with `uv run --locked --no-dev`. Install the pinned Python tools: `uv sync --locked`. Site: `npm ci --ignore-scripts --no-audit --no-fund` in `site/`.
- Lint and types: `uv run ruff check`, `uv run ruff format --check` (apply: `uv run ruff format`), `uv run basedpyright`.
- Tests: `uv run pytest`. Generated presets against `tests/golden/`: `tests/check.sh` (fetches the pinned stock profiles itself); after an intended output change, `tests/check.sh --update` and review `git diff tests/golden`.
- Repository checks: `uv run shellcheck scripts/*.sh tests/*.sh`, `uv run actionlint`, `uv run zizmor --format=github .github` (zizmor runs its online audits only when `GH_TOKEN`, `GITHUB_TOKEN` or `ZIZMOR_GITHUB_TOKEN` is set, [modes](https://docs.zizmor.sh/usage/#operating-modes); CI sets `GH_TOKEN`), `uv run typos`, `uv run reuse lint`.
- Regenerate the docs tables after a data change: `uv run python src/docs.py` (`tests/test_docs.py` fails while they are stale).
- Generate presets into `out/` without installing: `uv run python src/fetch.py` first (without it `scripts/build.sh --no-install` falls back to the installed Bambu Studio in `/opt/bambustudio-bin`, `src/resolve.py:128-136`), then `scripts/build.sh --no-install`. Release files into `dist/`: commit first, `scripts/release.sh vX.Y.Z` builds from `git archive HEAD`, not the working tree. Docs site: `npm run build` in `site/`.
- Agents never run the install form of `scripts/build.sh` (without `--no-install` it writes into the Bambu Studio preset folder): that stays with the owner. A release publishes when the owner merges the release pull request (`.github/workflows/release.yml`); agents never merge it and never create a release or a `v*` tag. Agents never add the `cl:ready-for-agent` label themselves.
- Changed-files check, run before every push (the CI jobs `python`, `repository` and `generate`; add `npm run build` in `site/` when `site/` or `docs/` changed):
  `uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run pytest && uv run shellcheck scripts/*.sh tests/*.sh && uv run actionlint && uv run zizmor --format=github .github && uv run typos && uv run reuse lint && uv run python -c 'import json, sys; [json.load(open(f)) for f in sys.argv[1:]]' config/*.json && tests/check.sh && scripts/release.sh v0.0.0`
- When a check fails, fix the cause. Skip, delete or loosen a check only when the user asks.

<!-- cedarloom start -->
- Before changing this repository, working on its issues or pull requests, or researching two or more items: load `cl-workflow:workflow` when the cl-workflow plugin is installed, except `/cl-workflow:lite`, whose gate loads it.
- The risk class of a change sets the workflow depth, the review loop and the model; the workflow skill holds the mapping. Repo rules in `AGENTS.md` names what is critical or elevated here beyond the generic classes.
- Open questions go, with your recommendations, where the task brief sends them, else into one issue per task in the issue tracker the project names, else the report. Only while the user allows terminal questions, ask with the question tool (Claude Code: `AskUserQuestion`) instead: one decision per question, related ones in one call.
- Before every push, after your last edit: run the changed-files check that Commands names. Never use `--no-verify`.
- main stays releasable. A red main is fixed before anything else merges.
- Name in one line of the report what you left out as speculative.
- A new dependency needs recent releases and a size that fits, and the pull request names it and why; a few own lines beat one.
- Code your change writes keeps the repository's layers (imports point down, never up), clear module boundaries and interfaces, one source of truth, and names and structure a reader follows without the history. Code that gets a test takes the time, randomness and I/O it uses as parameters.
- Dead code or a structural problem found outside the task becomes, only where the task brief allows issues, an issue whose text holds "maintenance pass", in the tracker the project names unless an open issue there already names it; otherwise a line in the report.
- Tests follow the Tests section of `AGENTS.md`.
- UI code follows the styleguide and tokens that Pointers links: use a token wherever one covers the role.
- Every change considers the targets under Every change considers. Before changing an area with a footgun doc, read that doc.
<!-- cedarloom end -->

## Every change considers

- The Bambu Studio release and stock profile tree pinned in `upstream.lock.toml`, and every nozzle, print style and filament in `config/h3c.json` and `config/filaments.json`.
- Generating, checking and releasing on Linux and macOS; installing (`scripts/build.sh` without `--no-install`) on Linux only.
- The release files: the preset zips, `manifest.json` (`schemas/manifest.schema.json`), `NOTICE.md` and `SHA256SUMS`, identical across two runs on one commit.
- The docs site built from `docs/` (`site/`), including the tables `src/docs.py` generates. A merge that changes `docs/`, `site/` or `.github/workflows/pages.yml`, and a manual run of that workflow, deploy the public site; that deploy is accepted as part of a normal reviewed merge.
- [Side effects outside the repository](docs/agents/side-effects.md): the Bambu Studio preset folder, the fetch cache, the golden files, publishing a release.

## Pointers

- `docs/agents/`: the coordinator policy (`orchestration.json`), extra worker rules (`worker-rules.md`) and footgun docs. The site build excludes this folder (`site/docusaurus.config.js`).
- Issue tracker: GitHub Issues of filamend/filamend. The `cl:*` labels steer agent work; `gh label list` shows what each means.
- Code and data layout: the Layout table in `README.md`. User docs: `docs/install.md`, `docs/profiles.md`, `docs/catalog.md`, `docs/experiments.md`.
- Every new file needs a license entry in `REUSE.toml` (`uv run reuse lint`).
- Commit subjects and pull request titles follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/), as the history does.
