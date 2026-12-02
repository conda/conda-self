from __future__ import annotations

import os
from pathlib import Path

import pytest
from conda.common.path import get_python_site_packages_short_path
from conda.exceptions import CondaValueError
from conda.models.records import PrefixRecord

from conda_self.migration_inventory import inspect_migration_inventory

SITE_PACKAGES = get_python_site_packages_short_path("3.13")


def record(name: str, *files: str, version: str = "1.0") -> PrefixRecord:
    return PrefixRecord(
        name=name,
        version=version,
        build="0",
        build_number=0,
        subdir="noarch",
        files=files,
    )


def distribution(
    prefix: Path,
    name: str,
    *,
    parent: str = SITE_PACKAGES,
    directory: str | None = None,
    entry_points: str = "",
) -> tuple[str, ...]:
    relative = Path(parent, directory or f"{name}-1.0.dist-info")
    metadata = prefix / relative
    metadata.mkdir(parents=True)
    metadata_name = "METADATA" if relative.name.endswith(".dist-info") else "PKG-INFO"
    (metadata / metadata_name).write_text(
        f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n"
    )
    files = [str(relative / metadata_name)]
    if entry_points:
        (metadata / "entry_points.txt").write_text(entry_points)
        files.append(str(relative / "entry_points.txt"))
    if relative.name.endswith(".dist-info"):
        files.append(str(relative / "RECORD"))
        (metadata / "RECORD").write_text(
            "".join(
                f"{Path(filename).relative_to(parent).as_posix()},,\n"
                for filename in files
            )
        )
    return tuple(files)


@pytest.mark.parametrize("entry_points_only", [False, True])
def test_discovers_conda_owned_plugins(tmp_path: Path, entry_points_only: bool):
    plugin_files = distribution(
        tmp_path,
        "plugin-dist",
        entry_points="[conda]\nplugin = never_import_this:plugin\n",
    )
    if entry_points_only:
        plugin_files = tuple(
            filename
            for filename in plugin_files
            if filename.endswith("entry_points.txt")
        )
    helper_files = distribution(tmp_path, "helper-dist")

    assert inspect_migration_inventory(
        tmp_path,
        [
            record("python", version="3.13"),
            record("plugin-package", *plugin_files),
            record("helper-package", *helper_files),
        ],
    ) == frozenset({"plugin-package"})


def test_preserves_ownership_of_multiple_distributions_in_one_package(tmp_path: Path):
    helper_files = distribution(tmp_path, "bundled-helper")
    plugin_files = distribution(
        tmp_path,
        "bundled-plugin",
        entry_points="[conda]\nplugin = never_import_this:plugin\n",
    )

    assert inspect_migration_inventory(
        tmp_path, [record("plugin-package", *helper_files, *plugin_files)]
    ) == frozenset({"plugin-package"})


@pytest.mark.parametrize(
    "directory",
    ["external-1.0.dist-info", "external-1.0.egg-info", "external.egg/EGG-INFO"],
)
@pytest.mark.parametrize("plugin", [False, True])
def test_rejects_external_distributions(tmp_path: Path, directory: str, plugin: bool):
    distribution(
        tmp_path,
        "external",
        directory=directory,
        entry_points="[conda]\nplugin = never_import_this:plugin\n" if plugin else "",
    )

    with pytest.raises(CondaValueError, match="externally installed Python"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])


def test_rejects_external_single_file_egg_metadata(tmp_path: Path):
    metadata = tmp_path / SITE_PACKAGES / "external-1.0.egg-info"
    metadata.parent.mkdir(parents=True)
    metadata.write_text("Name: external\nVersion: 1.0\n")

    with pytest.raises(CondaValueError, match="externally installed Python"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])


@pytest.mark.parametrize("site", ["Lib/site-packages", "custom/python-libraries"])
def test_uses_recorded_site_packages_paths(tmp_path: Path, site: str):
    python = record("python", version="3.13")
    python.python_site_packages_path = site
    distribution(tmp_path, "external", parent=site)

    with pytest.raises(CondaValueError, match="externally installed Python"):
        inspect_migration_inventory(tmp_path, [python])


@pytest.mark.parametrize("site", ["custom/site-packages", "custom/python-libraries"])
def test_discovers_site_packages_from_owned_files(tmp_path: Path, site: str):
    files = distribution(tmp_path, "owned", parent=site)
    distribution(tmp_path, "external", parent=site)

    with pytest.raises(CondaValueError, match="externally installed Python"):
        inspect_migration_inventory(tmp_path, [record("owned", *files)])


@pytest.mark.parametrize(
    "entry_points, is_plugin",
    [
        ("[conda]\n", False),
        ("[DEFAULT]\nplugin = never_import_this:plugin\n[conda]\n", False),
        (
            (
                "[DEFAULT]\nplugin = never_import_this:plugin\n"
                "[conda]\nplugin = never_import_this:plugin\n"
            ),
            True,
        ),
        ("[console_scripts]\nfoo = x:main\nFoo = x:other\n", False),
    ],
)
def test_uses_native_entry_point_discovery(
    tmp_path: Path, entry_points: str, is_plugin: bool
):
    files = distribution(tmp_path, "owned", entry_points=entry_points)

    assert inspect_migration_inventory(tmp_path, [record("owned", *files)]) == (
        frozenset({"owned"}) if is_plugin else frozenset()
    )


@pytest.mark.parametrize(
    "contents",
    [
        "Version: 1.0\n",
        "Name: broken\n",
        "Name: ordinary>=1\nVersion: 1.0\n",
        "Name: ordinary[extra]\nVersion: 1.0\n",
        "Name: ordinary @ https://example.test/pkg\nVersion: 1.0\n",
        "Name: ordinary\nVersion: invalid version\n",
    ],
)
def test_rejects_incomplete_or_invalid_owned_metadata(tmp_path: Path, contents: str):
    files = distribution(tmp_path, "broken")
    (tmp_path / files[0]).write_text(contents)

    with pytest.raises(CondaValueError, match="metadata"):
        inspect_migration_inventory(tmp_path, [record("broken", *files)])


def test_rejects_malformed_owned_entry_points(tmp_path: Path):
    files = distribution(tmp_path, "broken", entry_points="not an entry points file\n")

    with pytest.raises(CondaValueError, match="metadata"):
        inspect_migration_inventory(tmp_path, [record("broken", *files)])


def test_rejects_unrecorded_entry_points_in_owned_metadata(tmp_path: Path):
    files = distribution(
        tmp_path, "owned", entry_points="[conda]\nplugin = never_import_this:plugin\n"
    )

    with pytest.raises(CondaValueError, match="entry-point metadata"):
        inspect_migration_inventory(tmp_path, [record("owned", files[0])])


@pytest.mark.parametrize(
    "anchor", ["METADATA", "entry_points.txt", "RECORD", "requires.txt"]
)
@pytest.mark.parametrize("missing", [False, True])
def test_rejects_missing_or_unreadable_owned_metadata(
    tmp_path: Path, monkeypatch, anchor: str, missing: bool
):
    files = distribution(tmp_path, "owned")
    relative = Path(files[0]).parent / anchor
    target = tmp_path / relative
    target.write_text("")
    if missing:
        target.unlink()
    else:
        read_text = Path.read_text

        def unreadable(path, *args, **kwargs):
            if path == target:
                raise PermissionError("Cannot read metadata")
            return read_text(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", unreadable)

    with pytest.raises(CondaValueError, match="metadata") as error:
        inspect_migration_inventory(tmp_path, [record("owned", *files, str(relative))])
    assert str(tmp_path) not in str(error.value)


@pytest.mark.parametrize("suffix", [".py", ".pyi", ".pyc", ".so", ".pyd", ".egg"])
def test_rejects_untracked_python_files(tmp_path: Path, suffix: str):
    path = tmp_path / SITE_PACKAGES / f"external{suffix}"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"external code")

    with pytest.raises(CondaValueError, match="untracked Python"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])


@pytest.mark.parametrize("suffix", [".pth", ".egg-link"])
def test_rejects_external_import_redirects(tmp_path: Path, suffix: str):
    path = tmp_path / SITE_PACKAGES / f"external{suffix}"
    path.parent.mkdir(parents=True)
    path.write_text("../external-source\n")

    with pytest.raises(CondaValueError, match="import redirects"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])


def test_rejects_external_symlinked_package_directory(tmp_path: Path):
    source = tmp_path / "external-source"
    source.mkdir()
    (source / "__init__.py").write_text("value = 1\n")
    redirect = tmp_path / SITE_PACKAGES / "external"
    redirect.parent.mkdir(parents=True)
    try:
        redirect.symlink_to(source, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable")

    with pytest.raises(CondaValueError, match="import redirects"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])


@pytest.mark.parametrize("suffix", [".py", ".pth"])
def test_accepts_conda_owned_python_files(tmp_path: Path, suffix: str):
    filename = f"{SITE_PACKAGES}/owned{suffix}"
    path = tmp_path / filename
    path.parent.mkdir(parents=True)
    path.write_text("owned_module\n")

    assert (
        inspect_migration_inventory(tmp_path, [record("owned", filename)])
        == frozenset()
    )


def test_rejects_unreadable_python_subtree(tmp_path: Path, monkeypatch):
    directory = tmp_path / SITE_PACKAGES / "external_code"
    directory.mkdir(parents=True)
    (directory / "__init__.py").write_text("value = 1\n")
    scandir = os.scandir

    def unreadable(path):
        if Path(path) == directory:
            raise PermissionError("Cannot inspect package directory")
        return scandir(path)

    monkeypatch.setattr(os, "scandir", unreadable)
    with pytest.raises(CondaValueError, match="Cannot inspect Python package files"):
        inspect_migration_inventory(tmp_path, [record("python", version="3.13")])
