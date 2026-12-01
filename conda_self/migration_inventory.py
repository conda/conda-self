"""Read package metadata needed to plan a base-protection migration."""

from __future__ import annotations

import os
from configparser import ConfigParser
from configparser import Error as ConfigParserError
from importlib.metadata import Distribution
from pathlib import Path
from typing import TYPE_CHECKING

from conda.base.context import context
from conda.common.path import get_python_site_packages_short_path
from conda.exceptions import CondaValueError
from conda.plugins.prefix_data_loaders.pypi.pkg_format import (
    get_site_packages_anchor_files,
)
from packaging.utils import canonicalize_name
from packaging.version import Version

if TYPE_CHECKING:
    from collections.abc import Iterable

    from conda.models.records import PrefixRecord


def inspect_migration_inventory(
    prefix: Path, records: Iterable[PrefixRecord]
) -> frozenset[str]:
    """Find conda plugins and refuse Python files outside conda's ownership."""
    records = tuple(records)
    owned_paths = {prefix / filename for record in records for filename in record.files}
    sites: set[Path] = set()
    for record in records:
        if record.name == "python":
            sites.add(
                prefix
                / (
                    record.python_site_packages_path
                    or get_python_site_packages_short_path(record.version)
                )
            )
    try:
        for path in owned_paths:
            parts = path.relative_to(prefix).parts
            for index, part in enumerate(parts):
                if part == "site-packages":
                    sites.add(prefix.joinpath(*parts[: index + 1]))
                if part.endswith((".dist-info", ".egg-info")):
                    metadata = prefix.joinpath(*parts[: index + 1])
                    sites.add(metadata.parent)
                    if parts[-1] in {
                        "entry_points.txt",
                        "RECORD",
                        "METADATA",
                        "PKG-INFO",
                        "requires.txt",
                    }:
                        path.read_text(encoding="utf-8")
                    break
    except (OSError, UnicodeError):
        raise CondaValueError(
            "Recorded Python package metadata is missing or unreadable. "
            "Repair the package metadata before protecting base."
        ) from None

    for site in sorted(sites):
        try:
            anchors = get_site_packages_anchor_files(
                site, site.relative_to(prefix).as_posix()
            )
        except FileNotFoundError:
            continue
        except OSError:
            raise CondaValueError(
                "Cannot inspect Python package metadata before protecting base."
            ) from None
        for anchor in sorted(anchors):
            if anchor.endswith(".egg-link"):
                continue
            anchor_path = prefix / anchor
            metadata = (
                anchor_path if anchor.endswith(".egg-info") else anchor_path.parent
            )
            if not owned_paths.intersection(
                {
                    anchor_path,
                    metadata / "METADATA",
                    metadata / "PKG-INFO",
                    metadata / "entry_points.txt",
                }
            ):
                raise CondaValueError(
                    "Cannot migrate externally installed Python packages. "
                    "Remove them from base or reinstall them as conda packages "
                    "before protecting base."
                )
            try:
                distribution = Distribution.at(metadata)
                info = distribution.metadata
                name = info["Name"] if "Name" in info else ""
                version = info["Version"] if "Version" in info else ""
                if not name or not version:
                    raise ValueError("Missing distribution name or version")
                canonicalize_name(name, validate=True)
                Version(version)
                points = ConfigParser(interpolation=None)
                # ConfigParser supports overriding this method on an instance.
                points.optionxform = str  # ty: ignore[invalid-assignment]
                entry_points_file = metadata / "entry_points.txt"
                has_entry_points = entry_points_file.exists()
                if has_entry_points:
                    # Conda's plugin detector skips unreadable metadata. Reject it
                    # here before deciding which installed packages can be removed.
                    points.read_string(entry_points_file.read_text(encoding="utf-8"))
            except (
                OSError,
                UnicodeError,
                ValueError,
                ConfigParserError,
                TypeError,
            ):
                raise CondaValueError(
                    "Cannot read complete Python package metadata. "
                    "Repair the package metadata before protecting base."
                ) from None
            if has_entry_points and entry_points_file not in owned_paths:
                raise CondaValueError(
                    "Conda package entry-point metadata is not recorded. "
                    "Repair the package metadata before protecting base."
                )

    def raise_scan_error(error: OSError) -> None:
        raise error

    try:
        for site in sites:
            if not site.exists():
                continue
            for directory, subdirectories, filenames in os.walk(
                site, onerror=raise_scan_error
            ):
                for filename in (*subdirectories, *filenames):
                    path = Path(directory, filename)
                    if path in owned_paths:
                        continue
                    is_directory = filename in subdirectories
                    if path.suffix in {".pth", ".egg-link"} or (
                        is_directory and path.is_symlink()
                    ):
                        raise CondaValueError(
                            "Cannot migrate external Python import redirects. "
                            "Remove editable or path-based installations from base "
                            "before protecting base."
                        )
                    if (
                        not is_directory
                        and path.suffix
                        in {".py", ".pyi", ".pyc", ".so", ".pyd", ".egg"}
                        and "__pycache__" not in path.parts
                        and not any(
                            part.endswith((".dist-info", ".egg-info"))
                            for part in path.parts
                        )
                    ):
                        raise CondaValueError(
                            "Cannot migrate untracked Python files. "
                            "Remove them from base or reinstall them as conda packages "
                            "before protecting base."
                        )
    except OSError:
        raise CondaValueError(
            "Cannot inspect Python package files before protecting base."
        ) from None
    return frozenset(
        record.name
        for record in records
        if context.plugin_manager.is_conda_plugin_package(record, prefix=prefix)
    )
