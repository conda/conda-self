from __future__ import annotations

import json
import os
from subprocess import CompletedProcess
from typing import TYPE_CHECKING

import pytest
from conda.base.context import context
from conda.core.prefix_data import PrefixData
from conda.exceptions import CondaValueError
from conda.models.match_spec import MatchSpec
from conda.models.records import PackageRecord, PrefixRecord

from conda_self.testing import conda_cli_subprocess

if TYPE_CHECKING:
    from pathlib import Path

    from conda.testing.fixtures import CondaCLIFixture
    from pytest import MonkeyPatch
    from pytest_mock import MockerFixture


def test_help(conda_cli: CondaCLIFixture):
    out, err, exc = conda_cli("self", "update", "--help", raises=SystemExit)
    assert exc.value.code == 0


def test_update_plugin_invalid(conda_cli: CondaCLIFixture):
    conda_cli("self", "update", "--plugin", "conda-fake-solver", raises=CondaValueError)


@pytest.mark.parametrize(
    "arguments,conda_self_record,expected_names",
    (
        ((), True, {"conda", "conda-self", "plugin-conda-package"}),
        (("--all",), True, {"conda", "conda-self", "plugin-conda-package"}),
        ((), False, {"conda", "plugin-conda-package"}),
        (("--all",), False, {"conda", "plugin-conda-package"}),
        (("--conda-only",), True, {"conda"}),
        (("--plugin", "plugin-conda-package"), True, {"plugin-conda-package"}),
        (("--plugin", "plugin-python-project"), True, None),
        (("--plugin", "conda-self"), True, None),
        (("--plugin", "plugin-conda-package>=1.0"), True, None),
        (("--plugin", "conda-forge::plugin-conda-package"), True, None),
        (("--plugin", "plugin-conda-package[build=0]"), True, None),
        (("--plugin", "PLUGIN-CONDA-PACKAGE"), True, {"plugin-conda-package"}),
        (("--plugin", "CONDA-SELF"), True, None),
        (("--plugin", "plugin-*"), True, None),
        (("--plugin", "*"), True, None),
        (("--plugin", ""), True, None),
    ),
)
def test_update_uses_conda_package_names(
    arguments: tuple[str, ...],
    conda_self_record: bool,
    expected_names: set[str] | None,
    conda_cli: CondaCLIFixture,
    monkeypatch: MonkeyPatch,
    mocker: MockerFixture,
    tmp_path: Path,
) -> None:
    metadata_dir = tmp_path / "conda-meta"
    metadata_dir.mkdir()
    (metadata_dir / "history").touch()
    for name, distribution_name in (
        ("conda", None),
        ("conda-self", "conda_self"),
        ("plugin-conda-package", "plugin-python-project"),
        ("unrelated-package", None),
    ):
        files = ()
        if distribution_name:
            dist_info = tmp_path / "site-packages" / f"{distribution_name}.dist-info"
            dist_info.mkdir(parents=True)
            entry_points = dist_info / "entry_points.txt"
            entry_points.write_text("[conda]\nexample = example:plugin\n")
            (dist_info / "METADATA").write_text(
                f"Metadata-Version: 2.1\nName: {distribution_name}\nVersion: 1.0\n"
            )
            files = (str(entry_points.relative_to(tmp_path)),)
        if name == "conda-self" and not conda_self_record:
            continue
        record = PrefixRecord(
            name=name,
            version="1.0",
            build="0",
            build_number=0,
            subdir="noarch",
            files=files,
        )
        (metadata_dir / f"{name}-1.0-0.json").write_text(json.dumps(record.dump()))
    monkeypatch.setattr(
        type(context), "root_prefix", property(lambda self: str(tmp_path))
    )
    install = mocker.patch(
        "conda_self.install.install_specs_in_protected_env", return_value=0
    )

    if expected_names is None:
        conda_cli("self", "update", *arguments, raises=CondaValueError)
        install.assert_not_called()
    else:
        conda_cli("self", "update", *arguments)
        specs = install.call_args.kwargs["specs"]
        assert {MatchSpec(spec).name for spec in specs} == expected_names
        assert all(spec.endswith(">=1.0") for spec in specs)


@pytest.mark.parametrize(
    "extra_args",
    (
        ("--all", "--conda-only"),
        ("--plugin", "conda-libmamba-solver", "--conda-only"),
        ("--plugin", "conda-libmamba-solver", "--all"),
    ),
)
def test_update_modes_mutually_exclusive(
    extra_args: tuple[str, ...], conda_cli: CondaCLIFixture
) -> None:
    _out, err, exc = conda_cli("self", "update", *extra_args, raises=SystemExit)
    assert exc.value.code == 2
    assert "not allowed with argument" in err


@pytest.mark.parametrize(
    ("extra_args", "expected_flags", "unexpected_flags", "expected_json"),
    (
        pytest.param(
            ("--json",),
            ("--json", "--update-deps", "conda", "conda-libmamba-solver"),
            ("--update-specs", "--all"),
            {"success": True},
            id="json",
        ),
        pytest.param(
            ("--quiet", "--dry-run"),
            ("--quiet", "--dry-run", "--update-deps", "conda"),
            ("--update-specs", "--all"),
            None,
            id="quiet+dry-run",
        ),
        pytest.param(
            ("--conda-only", "--json"),
            ("--json", "--update-deps", "conda"),
            ("--update-specs", "--all", "conda-libmamba-solver"),
            {"success": True},
            id="conda-only+json",
        ),
        pytest.param(
            ("--conda-only", "--quiet", "--dry-run"),
            ("--quiet", "--dry-run", "--update-deps", "conda"),
            ("--update-specs", "--all"),
            None,
            id="conda-only+quiet+dry-run",
        ),
        pytest.param(
            ("--force-reinstall", "--yes", "--quiet"),
            ("--force-reinstall", "--yes", "--quiet", "--update-deps", "conda"),
            ("--update-specs", "--all"),
            None,
            id="reinstall",
        ),
        pytest.param(
            ("--conda-only", "--force-reinstall", "--quiet"),
            ("--force-reinstall", "--quiet", "--update-deps", "conda"),
            ("--update-specs", "--all"),
            None,
            id="conda-only+reinstall",
        ),
        pytest.param(
            ("--plugin", "conda-libmamba-solver", "--quiet"),
            ("--quiet", "--update-deps", "conda-libmamba-solver"),
            ("--update-specs", "--all", "conda"),
            None,
            id="plugin",
        ),
        pytest.param(
            ("--all", "--quiet"),
            ("--quiet", "--update-deps", "conda", "conda-libmamba-solver"),
            ("--update-specs", "--all"),
            None,
            id="all",
        ),
        pytest.param(
            ("--allow-channel-changes", "--quiet"),
            ("--quiet", "--update-deps", "conda"),
            ("--update-specs", "--all"),
            None,
            id="allow-channel-changes",
        ),
    ),
)
def test_update_output_options(
    extra_args: tuple[str, ...],
    expected_flags: tuple[str, ...],
    unexpected_flags: tuple[str, ...],
    expected_json: dict[str, bool] | None,
    conda_cli: CondaCLIFixture,
    monkeypatch: MonkeyPatch,
) -> None:
    commands: list[list[str]] = []
    environments: list[dict[str, str]] = []
    monkeypatch.setenv("CONDA_SELF_CHECK_CHANNEL_CHANGES", "0")
    monkeypatch.setenv("CONDA_SELF_ALLOW_CHANNEL_CHANGES", "1")

    def run(command: list[str], **kwargs) -> CompletedProcess[str]:
        commands.append(command)
        environments.append(kwargs["env"])
        if expected_json is not None:
            print(json.dumps(expected_json))
        return CompletedProcess(command, 0)

    monkeypatch.setattr("conda_self.install.run", run)

    out, _err, _exc = conda_cli("self", "update", *extra_args)

    assert environments[0]["CONDA_SELF_CHECK_CHANNEL_CHANGES"] == "1"
    assert environments[0]["CONDA_SELF_ALLOW_CHANNEL_CHANGES"] == (
        "1" if "--allow-channel-changes" in extra_args else "0"
    )
    assert os.environ["CONDA_SELF_CHECK_CHANNEL_CHANGES"] == "0"
    assert os.environ["CONDA_SELF_ALLOW_CHANNEL_CHANGES"] == "1"

    if expected_json is None:
        assert out == ""
    else:
        assert json.loads(out) == expected_json
    for flag in expected_flags:
        if not flag.startswith("--"):
            installed = PrefixData(context.root_prefix).get(flag)
            flag = f"{flag}>={installed.version}"
        assert flag in commands[0]
    for flag in unexpected_flags:
        if not flag.startswith("--"):
            installed = PrefixData(context.root_prefix).get(flag)
            flag = f"{flag}>={installed.version}"
        assert flag not in commands[0]


@pytest.mark.parametrize(
    ("update_dependencies", "update_all", "expected_flag", "unexpected_flags"),
    (
        pytest.param(
            True,
            False,
            "--update-deps",
            ("--update-specs", "--all"),
            id="update-deps",
        ),
        pytest.param(
            False,
            True,
            "--all",
            ("--update-specs", "--update-deps"),
            id="all",
        ),
        pytest.param(
            False,
            False,
            "--update-specs",
            ("--update-deps", "--all"),
            id="update-specs",
        ),
    ),
)
def test_install_specs_update_flags(
    update_dependencies: bool,
    update_all: bool,
    expected_flag: str,
    unexpected_flags: tuple[str, ...],
    monkeypatch: MonkeyPatch,
) -> None:
    from conda_self.install import install_specs_in_protected_env

    commands: list[list[str]] = []

    def run(command: list[str], **kwargs) -> CompletedProcess[str]:
        commands.append(command)
        return CompletedProcess(command, 0)

    monkeypatch.setattr("conda_self.install.run", run)

    code = install_specs_in_protected_env(
        ["conda"], update_dependencies=update_dependencies, update_all=update_all
    )
    assert code == 0
    assert expected_flag in commands[0]
    for flag in unexpected_flags:
        assert flag not in commands[0]


@pytest.mark.parametrize(
    "extra_args,expected",
    (
        pytest.param((), "conda-libmamba-solver (installed:", id="default"),
        pytest.param(("--conda-only",), "conda (installed:", id="conda-only"),
        pytest.param(
            ("--plugin", "conda-libmamba-solver"),
            "conda-libmamba-solver (installed:",
            id="plugin",
        ),
        pytest.param(("--all",), "conda-libmamba-solver (installed:", id="all"),
        pytest.param(
            ("--all", "--force-reinstall"),
            "conda-libmamba-solver (installed:",
            id="all+force-reinstall",
        ),
    ),
)
def test_update(
    extra_args: tuple[str, ...],
    expected: str,
    monkeypatch: MonkeyPatch,
    base_env: Path,
    conda_channel: str,
):
    monkeypatch.setenv("CONDA_CHANNELS", conda_channel)

    result = conda_cli_subprocess(
        base_env,
        "self",
        "update",
        *extra_args,
        "--dry-run",
        "--yes",
        capture_output=True,
        text=True,
    )
    assert "Updating" in result.stdout
    assert expected in result.stdout


@pytest.mark.parametrize(
    "extra_args,package_name",
    (
        pytest.param((), "conda", id="conda"),
        pytest.param((), "conda-libmamba-solver", id="default-plugin"),
        pytest.param((), "conda-self", id="default-self"),
        pytest.param(("--conda-only",), "conda", id="conda-only"),
        pytest.param(("--force-reinstall",), "conda", id="reinstall"),
        pytest.param(
            ("--plugin", "conda-libmamba-solver"),
            "conda-libmamba-solver",
            id="plugin",
        ),
        pytest.param(("--all",), "conda", id="all"),
        pytest.param(("--all",), "conda-self", id="all-self"),
    ),
)
def test_update_specs_prevent_downgrades(
    extra_args: tuple[str, ...],
    package_name: str,
    conda_cli: CondaCLIFixture,
    mocker: MockerFixture,
) -> None:
    records = {
        name: PackageRecord(name=name, version=version, build="0", build_number=0)
        for name, version in (
            ("conda", "26.9.3"),
            ("conda-libmamba-solver", "26.7.0"),
            ("conda-self", "0.3.0"),
        )
    }
    mocker.patch("conda.core.prefix_data.PrefixData.get", side_effect=records.get)
    mocker.patch(
        "conda.plugins.subcommands.plugins.package_validation.get_installed_plugin_package_names",
        return_value={"conda-libmamba-solver", "conda-self"},
    )
    install = mocker.patch(
        "conda_self.install.install_specs_in_protected_env", return_value=0
    )

    conda_cli("self", "update", *extra_args)

    specs = {
        spec.name: spec for spec in map(MatchSpec, install.call_args.kwargs["specs"])
    }
    spec = specs[package_name]
    installed = records[package_name]
    older, newer = {
        "conda": ("26.9.2", "26.9.4"),
        "conda-libmamba-solver": ("26.6.0", "26.7.1"),
        "conda-self": ("0.2.1", "0.3.1"),
    }[package_name]
    assert spec.match(installed)
    assert spec.match(PackageRecord.from_objects(installed, version=newer))
    assert not spec.match(PackageRecord.from_objects(installed, version=older))
