<h1><picture><source media="(prefers-color-scheme: dark)" srcset="brand/lockup-dark.svg"><img src="brand/lockup-light.svg" alt="Filamend" height="92"></picture></h1>

[![Sponsor](https://img.shields.io/badge/Sponsor-eikelandin-db61a2?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/eikelandin)
[![CI](https://github.com/filamend/filamend/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/filamend/filamend/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/filamend/filamend/badge)](https://scorecard.dev/viewer/?uri=github.com/filamend/filamend)
[![License: AGPL-3.0 code, CC0-1.0 data tables and presets](https://img.shields.io/badge/license-AGPL--3.0%20code%20%2B%20CC0--1.0%20data-blue)](REUSE.toml)
[![Release](https://img.shields.io/github/v/release/filamend/filamend?sort=semver)](https://github.com/filamend/filamend/releases/latest)

Filamend generates Bambu Studio user presets for the Bambu Lab H3C from a few tables: third-party filaments on the H3C Generic parents for each nozzle, and print styles (Strong, MM-Support) on the stock print presets, so a change is made once in data and reaches every nozzle. Download the ready-made zip or generate your own.

v0.1.0 and earlier targeted the Snapmaker U1, Bambu Lab P2S and Qidi X-Max 4; those printers are no longer maintained, and their release stays available as history. OrcaSlicer returns as a target once a stable release ships H3C profiles.

## Download

The zip is attached to each [release](https://github.com/filamend/filamend/releases/latest): [docs/install.md](docs/install.md). What the presets set, how they differ from Bambu's stock presets and when to use MM-Support: [docs/profiles.md](docs/profiles.md). Every preset: [docs/catalog.md](docs/catalog.md).

## Layout

| Path | What it is |
| --- | --- |
| `config/h3c.json` | The printer: nozzles, the stock print preset per nozzle, the stock Generic filament preset per material and nozzle, print styles and variants |
| `config/filaments.json` | One entry per filament: material, maker notes, the maker's values |
| `upstream.lock.toml` | The Bambu Studio release the presets are built for and its stock profile tree |
| `src/generate.py` | Builds the presets into `out/bambu/` |
| `src/resolve.py` | Resolves stock preset inheritance; shows the value of any stock setting |
| `src/fetch.py`, `src/targets.py` | Fetch and read the pinned stock profiles |
| `src/lint.py`, `src/install.py`, `src/release.py`, `src/docs.py` | lint (no G-code, post-processing or printer address in a preset), install guard, release files, generated docs |
| `scripts/build.sh` | Generate into `out/` and install into Bambu Studio |
| `scripts/release.sh` | Build the release files into `dist/` |
| `release-please-config.json`, `.release-please-manifest.json`, `.github/workflows/release.yml` | Releases: [Release](#release) |
| `tests/` | pytest tests, `check.sh` (the generated output against the golden files in `tests/golden/`) |
| `brand/` | The logo: the mark (the spliced f), the wordmark and the lockup (mark and wordmark side by side) in light, dark and one color, favicons, avatar and social preview |
| `scripts/logo/` | Builds `brand/`: `uv run scripts/logo/generate.py` (needs `rsvg-convert` from librsvg) |

## Build your own

Close Bambu Studio, then `scripts/build.sh` (or `--no-install` to only generate into `out/`). It installs into the preset folder Bambu Studio loads (`preset_folder` in its `.conf`: the logged-in account's folder, else `user/default`) and stops with a diff if a preset it installed was changed in the slicer since (`--force` overwrites). Change values here, not in the GUI.

## Setup

Linux with Python 3.12 or later, [uv](https://docs.astral.sh/uv/), `bash` and `git` (on macOS, generating, checking and releasing work; installing does not, since the preset folders differ). The scripts run the generators with `uv run`, which installs their pinned dependencies from `uv.lock`. The generator validates `config/` and `upstream.lock.toml` when it reads them and stops with the file and field of a wrong value. It reads Bambu Studio's stock profiles: `FILAMEND_BAMBU` if set, else the installed app in `/opt/bambustudio-bin`. The presets are built for this release (`upstream.lock.toml`):

| Slicer | Version | Stock profiles |
|---|---|---|
| Bambu Studio | 02.09.01.70 | [`bambulab/BambuStudio` v02.09.01.70](https://github.com/bambulab/BambuStudio/tree/v02.09.01.70/resources/profiles) |

## Check

The gates CI runs (one required check, `check`) need [uv](https://docs.astral.sh/uv/), which installs the pinned tools from `uv.lock`:

```
uv sync --locked
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run pytest
uv run shellcheck scripts/*.sh tests/*.sh && uv run actionlint && uv run zizmor --format=github .github && uv run typos && uv run reuse lint
```

zizmor runs its online audits only when `GH_TOKEN`, `GITHUB_TOKEN` or `ZIZMOR_GITHUB_TOKEN` is set ([operating modes](https://docs.zizmor.sh/usage/#operating-modes)); CI sets `GH_TOKEN`.

`uv run python src/fetch.py` fetches the stock profiles pinned in `upstream.lock.toml` (only their JSON files, checked against the locked commit, tree and index version) into `~/.cache/filamend/upstream`. Before the rename to Filamend, the variables were `SLICER_PROFILES_BAMBU` and `SLICER_PROFILES_CACHE` and the cache was `~/.cache/slicer-profiles/upstream`: rename any you set, and delete the old cache folder. `tests/check.sh` fetches them, regenerates every preset and compares it with the readable golden files in `tests/golden/`; CI runs it, so no slicer has to be installed. After an intended change, run `tests/check.sh --update` and review `git diff tests/golden`.

## Release

Releases come from CI; the maintainer only merges the release pull request.

1. [release-please](https://github.com/googleapis/release-please) keeps one release pull request open from the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) on `main`: it sets the version in `pyproject.toml`, `uv.lock` and `.release-please-manifest.json` and adds the changelog to `CHANGELOG.md`. Only commits of the types the changelog shows (`feat`, `fix`, `perf`, `revert`, `docs`) and breaking changes make a release; the hidden types (`refactor`, `test`, `build`, `ci`, `chore`, `style`) alone make none (`release-please-config.json`). Before 1.0.0, a `feat` or breaking commit raises the minor version, any other the patch version. The pull request runs the same required checks as any other.
2. Merging it creates the tag `v<x.y.z>` and the GitHub release with that changelog.
3. The release then runs the `assets` job of `.github/workflows/release.yml`: it checks that the tag names a commit on `main` and that `pyproject.toml` carries the tag's version, builds the release files with `scripts/release.sh v<x.y.z>` and attaches them to the release. Rerunning the job replaces them with identical files.

`scripts/release.sh vX.Y.Z` builds the same files locally into `dist/` from `git archive HEAD` (commit first). release-please runs as the org's release GitHub App (repository variable `RELEASE_APP_CLIENT_ID`, secret `RELEASE_APP_PRIVATE_KEY` of the environment `release`), since a pull request opened with `GITHUB_TOKEN` starts no checks ([GitHub docs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow)).

## License

| What | License |
|---|---|
| Code, docs, the docs site and the manifest schema (`src/`, `scripts/`, `tests/` except `tests/golden/`, `docs/`, `site/`, `schemas/`, workflows) | GNU Affero General Public License, version 3 or (at your option) any later version (AGPL-3.0-or-later), see [LICENSE](LICENSE). The GitHub Octicons icon paths in `site/src/components/RepoWidget.tsx` are MIT, see [LICENSES/MIT.txt](LICENSES/MIT.txt) |
| Data (`config/`), the generated presets in the release zip and their copy in `tests/golden/`, `manifest.json` and `SHA256SUMS` | [CC0 1.0](LICENSES/CC0-1.0.txt) |
| The Filamend name and logo (`brand/`) and the logo generator (`scripts/logo/generate.py`) | All rights reserved, see [LICENSES/LicenseRef-Brand.txt](LICENSES/LicenseRef-Brand.txt). Its font, Nunito in `scripts/logo/`, is [OFL-1.1](LICENSES/OFL-1.1.txt) |

`REUSE.toml` states the license of every file. Third-party material keeps its license: the presets name the slicers' stock presets as their parents and do not copy them, and values taken from makers' data sheets, the slicers' stock profiles and filament databases are cited, not relicensed. v0.2.0 and earlier releases stay MIT for their code, docs and schema.
