"""SQL model discovery, configuration headers and dependency resolution.

A model is a ``.sql`` file under ``app/analytics/models/<layer>/``.  It may
reference another model with ``{{ ref('model_name') }}``; the dependency
graph is inferred from those references and executed in topological order.

Configuration header (comment lines at the top of the file)::

    -- description: Raw sensor events exactly as accepted by the pipeline.
    -- materialization: rebuild | upsert | scd2
    -- natural_key: event_id
    -- tracked: supplier_name, county          (scd2 only)
    -- effective_from: valid_from             (scd2 only, optional)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

REF_RE = re.compile(r"\{\{\s*ref\('([^']+)'\)\s*\}\}")
CONFIG_RE = re.compile(r"^--\s*(description|materialization|natural_key|tracked|effective_from|surrogate_key)\s*:\s*(.+?)\s*$", re.M)

LAYERS = ("bronze", "silver", "gold")
MATERIALIZATIONS = ("rebuild", "upsert", "scd2")


class ModelError(ValueError):
    """Invalid model definition or dependency graph."""


@dataclass(frozen=True)
class Model:
    name: str
    path: Path
    layer: str
    materialization: str
    natural_key: tuple[str, ...]
    tracked: tuple[str, ...]
    effective_from: str | None
    surrogate_key: str | None
    description: str
    sql: str
    refs: tuple[str, ...]

    def compiled_sql(self) -> str:
        """SQL with every ``ref()`` replaced by the referenced table name."""
        return REF_RE.sub(lambda m: m.group(1), self.sql)


def parse_model(path: Path, layer: str) -> Model:
    text = path.read_text(encoding="utf-8")
    config = {m.group(1): m.group(2) for m in CONFIG_RE.finditer(text)}

    materialization = config.get("materialization", "rebuild")
    if materialization not in MATERIALIZATIONS:
        raise ModelError(f"{path.name}: unknown materialization {materialization!r}")

    natural_key = tuple(c.strip() for c in config.get("natural_key", "").split(",") if c.strip())
    tracked = tuple(c.strip() for c in config.get("tracked", "").split(",") if c.strip())
    if materialization in ("upsert", "scd2") and not natural_key:
        raise ModelError(f"{path.name}: {materialization} requires natural_key")
    if materialization == "scd2" and not tracked:
        raise ModelError(f"{path.name}: scd2 requires tracked columns")

    refs = tuple(dict.fromkeys(REF_RE.findall(text)))
    return Model(
        name=path.stem,
        path=path,
        layer=layer,
        materialization=materialization,
        natural_key=natural_key,
        tracked=tracked,
        effective_from=config.get("effective_from"),
        surrogate_key=config.get("surrogate_key"),
        description=config.get("description", ""),
        sql=text,
        refs=refs,
    )


def discover(models_dir: str | Path) -> dict[str, Model]:
    """Load every model under ``<models_dir>/<layer>/*.sql`` and infer its dependencies.

    Dependencies come from explicit ``{{ ref('...') }}`` calls *and* from any
    ``FROM``/``JOIN`` of another known model, so plain SQL stays valid.
    """
    models_dir = Path(models_dir)
    models: dict[str, Model] = {}
    for layer in LAYERS:
        for path in sorted((models_dir / layer).glob("*.sql")):
            model = parse_model(path, layer)
            if model.name in models:
                raise ModelError(f"duplicate model name: {model.name}")
            models[model.name] = model
    if not models:
        raise ModelError(f"no models found under {models_dir}")

    known = set(models)
    for name, model in list(models.items()):
        inferred = set(model.refs)
        for match in re.finditer(r'\b(?:FROM|JOIN)\s+"?([A-Za-z_][A-Za-z0-9_]*)"?', model.sql, re.I):
            dependency = match.group(1)
            if dependency in known and dependency != name:
                inferred.add(dependency)
        if inferred != set(model.refs):
            models[name] = replace(model, refs=tuple(sorted(inferred)))
    return models


def check_refs(models: dict[str, Model]) -> None:
    for model in models.values():
        for ref in model.refs:
            if ref not in models:
                raise ModelError(f"{model.name} references unknown model {ref!r}")


def resolve_order(models: dict[str, Model]) -> list[Model]:
    """Topological order (Kahn), deterministic by model name."""
    check_refs(models)
    remaining = {name: set(m.refs) for name, m in models.items()}
    ordered: list[Model] = []
    while remaining:
        ready = sorted(name for name, deps in remaining.items() if not deps)
        if not ready:
            cycle = ", ".join(sorted(remaining))
            raise ModelError(f"dependency cycle among: {cycle}")
        for name in ready:
            ordered.append(models[name])
            del remaining[name]
        for deps in remaining.values():
            deps.difference_update(ready)
    return ordered
