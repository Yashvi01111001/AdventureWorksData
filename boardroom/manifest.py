"""Validate ``Data/git.json`` — the copy manifest for the dataset.

The manifest lists every CSV a downstream pipeline should copy, where to
put it, and what to call it. A typo or a missing entry fails *silently*:
the pipeline succeeds, the data simply never arrives. This validator turns
that class of bug into a loud, immediate failure.
"""

from __future__ import annotations

import json
from pathlib import Path


def validate_manifest(data_dir: str | Path) -> list[str]:
    """Return a list of problems; empty means the manifest is sound."""
    data_dir = Path(data_dir)
    manifest_path = data_dir / "git.json"
    if not manifest_path.exists():
        return [f"{manifest_path} not found"]

    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems: list[str] = []
    listed_sources: set[str] = set()
    destinations: set[tuple[str, str]] = set()

    for entry in entries:
        source = entry.get("p_rel_url", "")
        folder = entry.get("p_sink_folder", "")
        filename = entry.get("p_sink_file", "")
        source_name = source.rsplit("/", 1)[-1]
        listed_sources.add(source_name)

        if not (data_dir / source_name).exists():
            problems.append(f"manifest source does not exist: {source_name}")
        if not filename.endswith(".csv"):
            problems.append(
                f"destination filename must end in .csv: {filename!r} "
                f"(source {source_name})"
            )
        if (folder, filename) in destinations:
            problems.append(f"duplicate destination: {folder}/{filename}")
        destinations.add((folder, filename))

    for csv_path in sorted(data_dir.glob("*.csv")):
        if csv_path.name not in listed_sources:
            problems.append(
                f"CSV missing from manifest (pipeline would never copy it): "
                f"{csv_path.name}"
            )
    return problems
