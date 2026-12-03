from __future__ import annotations

import json
from pathlib import Path

import pytest
from conda.core.prefix_data import PrefixData
from conda.history import History
from conda.models.match_spec import MatchSpec
from conda.models.records import PrefixRecord

from conda_self.migration import user_requested_specs


@pytest.fixture
def installer_history(tmp_path):
    metadata = tmp_path / "conda-meta"
    metadata.mkdir()
    records = []
    for name, version in (
        ("conda", "26.10.0"),
        ("installer-shortcut", "1.0"),
        ("menuinst", "2.0"),
        ("six", "1.16.0"),
        ("numpy", "2.0"),
        ("app", "1.0"),
    ):
        filename = f"{name}-{version}-py_0"
        record = PrefixRecord(
            name=name,
            version=version,
            build="py_0",
            build_number=0,
            subdir="noarch",
            channel="conda-forge",
            url=f"https://conda.anaconda.org/conda-forge/noarch/{filename}.conda",
            files=(),
        )
        (metadata / f"{filename}.json").write_text(json.dumps(record.dump()))
        records.append(record)
    history = History(tmp_path)
    Path(history.path).write_text(
        "==> 2026-12-01 10:00:00 <==\n"
        "# cmd: constructor construct.yaml\n"
        + "".join(
            f"+{record.channel.canonical_name}::"
            f"{record.name}-{record.version}-{record.build}\n"
            for record in records[:4]
        )
    )
    history.write_specs(update_specs=["conda", "installer-shortcut", "six >=1.15"])
    return history, tuple(MatchSpec(record.url) for record in records[:4])


@pytest.mark.parametrize(
    "requests, expected",
    [
        ([], []),
        ([{"update_specs": ["numpy", "six=1.16.0"]}], ["numpy", "six=1.16.0"]),
        ([{"update_specs": ["six=1.16.0"]}], ["six=1.16.0"]),
        (
            [
                {"update_specs": ["six=1.16.0"]},
                {"remove_specs": ["six"], "update_specs": ["app"]},
            ],
            ["app"],
        ),
        (
            [{"remove_specs": ["six"]}, {"update_specs": ["six=1.16.0"]}],
            ["six=1.16.0"],
        ),
        (
            [{"remove_specs": ["six"], "update_specs": ["six=1.16.0"]}],
            ["six=1.16.0"],
        ),
        (
            [{"update_specs": ["conda"], "neutered_specs": ["six >=1.15"]}],
            ["conda"],
        ),
        (
            [
                {"update_specs": ["six=1.16.0"]},
                {"update_specs": ["app"], "neutered_specs": ["six >=1.15"]},
            ],
            ["app", "six >=1.15"],
        ),
        (
            [{"update_specs": ["conda-forge::six==1.16.0=py_0"]}],
            ["conda-forge::six==1.16.0=py_0"],
        ),
    ],
    ids=[
        "installer-only",
        "user-packages",
        "recorded-same-version-request",
        "removed-then-dependency",
        "removed-then-requested",
        "removed-and-requested-together",
        "neutered-installer",
        "neutered-user-request",
        "channel-version-build",
    ],
)
def test_later_recorded_requests_keep_native_constraints(
    installer_history, requests, expected
):
    history, snapshot = installer_history
    for request in requests:
        history.write_changes(set(), set())
        history.write_specs(**request)

    assert user_requested_specs(history, snapshot) == {
        spec.name: spec for spec in map(MatchSpec, expected)
    }


@pytest.mark.parametrize(
    "case",
    [
        "no-snapshot",
        "inexact-snapshot",
        "missing-history",
        "partial-history",
        "different-version",
        "different-build",
        "extra-package",
        "unlink",
        "ordinary-conda",
        "cmdless-first-entry",
        "invalid-dist",
    ],
)
def test_unconfirmed_installer_history_keeps_native_requests(installer_history, case):
    history, snapshot = installer_history
    path = Path(history.path)
    contents = path.read_text()
    six_record = PrefixData(history.prefix).get("six")
    six = (
        f"+{six_record.channel.canonical_name}::"
        f"{six_record.name}-{six_record.version}-{six_record.build}\n"
    )
    assert six in contents
    if case == "no-snapshot":
        snapshot = ()
    elif case == "inexact-snapshot":
        snapshot = (MatchSpec("six"),)
    elif case == "missing-history":
        path.unlink()
    else:
        if case == "partial-history":
            contents = contents.replace(six, "")
        elif case == "different-version":
            contents = contents.replace(six, six.replace("1.16.0", "1.15.0"))
        elif case == "different-build":
            contents = contents.replace(six, six.replace("py_0", "py_1"))
        elif case == "extra-package":
            contents += "+conda-forge::numpy-2.0-py_0\n"
        elif case == "unlink":
            contents += "-conda-forge::six-1.15.0-py_0\n"
        elif case == "ordinary-conda":
            contents += "# conda version: 26.10.0\n"
        elif case == "cmdless-first-entry":
            contents = (
                contents.replace("# cmd: constructor construct.yaml\n", "") + contents
            )
        elif case == "invalid-dist":
            contents = contents.replace(six, "+invalid\n")
        path.write_text(contents)
        if case == "cmdless-first-entry":
            history.write_specs(update_specs=["six=1.16.0"])

    assert user_requested_specs(history, snapshot) == history.get_requested_specs_map()


def test_native_request_after_history_loss_is_not_installer_history(installer_history):
    history, _ = installer_history
    records = tuple(PrefixData(history.prefix).iter_records())
    snapshot = tuple(MatchSpec(record.url) for record in records)
    Path(history.path).unlink()

    history.update()
    history.write_specs(update_specs=["six=1.16.0"])

    assert "conda_version" in history.get_user_requests()[0]
    assert user_requested_specs(history, snapshot) == {"six": MatchSpec("six=1.16.0")}
