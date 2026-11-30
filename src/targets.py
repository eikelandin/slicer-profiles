"""The target slicers from upstream.lock.toml: the one source of every version the build writes."""

import tomllib
from functools import cache
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from pydantic import ConfigDict, Field, TypeAdapter, ValidationError, with_config

LOCK = Path(__file__).resolve().parent.parent / "upstream.lock.toml"
# A plain alias: pydantic 2.14 drops strict mode for a `type` alias used twice in one model.
Text = Annotated[str, Field(min_length=1)]


@with_config(ConfigDict(strict=True, extra="forbid"))
class Target(TypedDict):
    """One target slicer release and the stock profile tree it ships."""

    app: Text
    version: Text
    preset_version: Text
    repository: Text
    tag: Text
    commit: Text
    tree: Text
    vendors: Annotated[dict[Text, Text], Field(min_length=1)]


@with_config(ConfigDict(strict=True, extra="forbid"))
class Targets(TypedDict):
    """Every target slicer; OrcaSlicer returns once a stable release ships H3C profiles."""

    bambu: Target


@with_config(ConfigDict(strict=True, extra="forbid"))
class Lock(TypedDict):
    """upstream.lock.toml."""

    schema_version: Literal[1]
    targets: Targets


NAMES = tuple(Targets.__annotations__)


@cache
def load(path: Path = LOCK) -> dict[str, Target]:
    """Read and validate the lock: every target present, every field a non-empty string."""
    try:
        lock = TypeAdapter(Lock).validate_python(tomllib.loads(path.read_text(encoding="utf-8")))
    except ValidationError as e:
        msg = f"{path.name}: {e}"
        raise ValueError(msg) from e
    return {"bambu": lock["targets"]["bambu"]}


def preset_version(name: str) -> str:
    """Return the "version" written into the generated presets of one target."""
    return load()[name]["preset_version"]


def readme_table(targets: dict[str, Target]) -> str:
    """Return the README table of tested slicer versions."""
    rows = ["| Slicer | Version | Stock profiles |", "|---|---|---|"]
    for t in targets.values():
        url = f"https://github.com/{t['repository']}/tree/{t['tag']}/resources/profiles"
        rows.append(f"| {t['app']} | {t['version']} | [`{t['repository']}` {t['tag']}]({url}) |")
    return "\n".join(rows) + "\n"
