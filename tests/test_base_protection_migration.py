from __future__ import annotations

import io
import json
import sys
import tarfile
from argparse import Namespace
from pathlib import Path

import pytest
from conda.base.constants import PREFIX_FROZEN_FILE
from conda.base.context import context
from conda.core.prefix_data import PrefixData
from conda.exceptions import CondaSystemExit, DryRunExit
from conda.history import History
from conda.models.match_spec import MatchSpec
from conda.models.records import PrefixRecord

from conda_self.health_checks import base_protection


@pytest.fixture
def migration_env(tmp_path, monkeypatch, tmp_pkgs_dir, request):
    installer = getattr(request, "param", False)
    base = tmp_path / "base"
    meta = base / "conda-meta"
    meta.mkdir(parents=True)
    channel = tmp_path / "channel" / "noarch"
    channel.mkdir(parents=True)
    packages = (
        ("conda", ("shared >=1", "manager-helper >=1"), False),
        ("conda-self", ("conda",), True),
        ("third-party-plugin", ("conda", "plugin-helper"), True),
        ("manager-helper", (), False),
        ("plugin-helper", (), False),
        ("shared", (), False),
        ("user-package", ("shared >=1",), False),
        ("conda-dependent-tool", ("conda",), False),
    )
    if installer:
        packages += (("installer-shortcut", ("third-party-plugin",), False),)
    repodata = {}
    installer_records = []
    for name, depends, plugin in packages:
        index = dict(
            name=name,
            version="1.2",
            build="build_0",
            build_number=0,
            subdir="noarch",
            depends=depends,
        )
        payload = f"share/{name}.txt"
        members = {payload: f"{name} installed data\n".encode()}
        if plugin:
            members[
                f"lib/python3.13/site-packages/{name}.dist-info/entry_points.txt"
            ] = b"[conda]\nexample = example:plugin\n"
            members[f"lib/python3.13/site-packages/{name}.dist-info/METADATA"] = (
                f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.2\n".encode()
            )
        archive = channel / f"{name}-1.2-build_0.tar.bz2"
        package_members = {
            **members,
            "info/index.json": json.dumps(index).encode(),
            "info/files": ("\n".join(members) + "\n").encode(),
        }
        with tarfile.open(archive, "w:bz2") as output:
            for path, contents in package_members.items():
                member = tarfile.TarInfo(path)
                member.size = len(contents)
                output.addfile(member, io.BytesIO(contents))
        for path, contents in members.items():
            target = base / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents)
        record = PrefixRecord(
            **index,
            fn=archive.name,
            url=archive.as_uri(),
            channel=channel.parent.as_uri(),
            files=tuple(members),
        )
        (meta / f"{name}-1.2-build_0.json").write_text(json.dumps(record.dump()))
        repodata[archive.name] = index
        if installer and name not in {"user-package", "conda-dependent-tool"}:
            installer_records.append(record)
    # A newer release no longer needs conda. Migration must solve for it, not drop it.
    index = dict(
        name="conda-dependent-tool",
        version="2.0",
        build="build_1",
        build_number=1,
        subdir="noarch",
        depends=["shared >=1"],
    )
    archive = channel / "conda-dependent-tool-2.0-build_1.tar.bz2"
    members = {
        "info/index.json": json.dumps(index).encode(),
        "info/files": b"share/conda-dependent-tool.txt\n",
        "share/conda-dependent-tool.txt": b"new application\n",
    }
    with tarfile.open(archive, "w:bz2") as output:
        for path, contents in members.items():
            member = tarfile.TarInfo(path)
            member.size = len(contents)
            output.addfile(member, io.BytesIO(contents))
    repodata[archive.name] = index
    for subdir in context.subdirs:
        folder = channel.parent / subdir
        folder.mkdir(exist_ok=True)
        (folder / "repodata.json").write_text(
            json.dumps(
                {
                    "info": {"subdir": subdir},
                    "packages": repodata if subdir == "noarch" else {},
                    "packages.conda": {},
                    "repodata_version": 1,
                }
            )
        )
    monkeypatch.setattr(
        type(context), "channels", property(lambda self: (channel.parent.as_uri(),))
    )
    monkeypatch.setitem(vars(context), "notify_outdated_conda", False)
    initial_history = ""
    user_specs = ["user-package", "conda-dependent-tool"]
    if installer:
        (meta / "initial-state.explicit.txt").write_text(
            "@EXPLICIT\n"
            + "".join(f"{record.url}#{'0' * 32}\n" for record in installer_records)
        )
        installer_specs = [
            f"{record.name}={record.version}={record.build}"
            for record in installer_records
        ]
        initial_history = (
            "==> 2026-11-25 10:00:00 <==\n"
            "# cmd: constructor\n"
            + "".join(
                f"+{record.channel.canonical_name}::"
                f"{record.name}-{record.version}-{record.build}\n"
                for record in installer_records
            )
            + f"# update specs: {installer_specs!r}\n"
        )
        user_specs.append("shared=1.2")
    (meta / "history").write_text(
        initial_history
        + "==> 2026-11-26 10:00:00 <==\n"
        + f"# cmd: conda install {' '.join(user_specs)}\n"
        + f"# update specs: {user_specs!r}\n"
    )
    (base / "notes.txt").write_text("keep this untracked file\n")
    destination = base / "envs" / "default"
    condarc = tmp_path / "condarc"
    condarc.write_text("default_activation_env: work\n")
    monkeypatch.setattr(sys, "prefix", str(base))
    monkeypatch.setattr(
        type(context), "envs_dirs", property(lambda self: (str(destination.parent),))
    )
    monkeypatch.setattr("conda.base.context.user_rc_path", str(condarc))
    monkeypatch.setattr(
        "conda.core.envs_manager.get_user_environments_txt_file",
        lambda *args: str(tmp_path / "environments.txt"),
    )
    return base, destination, condarc


@pytest.mark.parametrize("quiet", [False, True])
def test_full_plan_precedes_confirmation(migration_env, capsys, monkeypatch, quiet):
    base, destination, condarc = migration_env
    original = condarc.read_bytes()
    monkeypatch.setitem(vars(context), "quiet", quiet)

    def decline(message):
        output = capsys.readouterr().out
        assert "Migration plan" in output
        assert "Retained in base" in output
        assert "Installed in default" in output
        assert "User packages selected for default" in output
        assert "Removed from both environments" in output
        assert "conda-dependent-tool" in output
        assert "third-party-plugin" in output
        assert "user-package" in output
        assert "1.2" in output
        assert "build_0" in output
        assert "1.2 build_0 -> 2.0 build_1" in output
        raise CondaSystemExit("Aborted")

    with pytest.raises(CondaSystemExit):
        base_protection.fix(str(base), Namespace(), decline)
    assert not destination.exists()
    assert not (base / PREFIX_FROZEN_FILE).exists()
    assert condarc.read_bytes() == original
    assert not (base / "conda-meta" / "base-protection-state.explicit.txt").exists()


def test_dry_run_prints_plan_without_changes(migration_env, monkeypatch, capsys):
    base, destination, condarc = migration_env
    original = condarc.read_bytes()
    monkeypatch.setitem(vars(context), "dry_run", True)

    def confirm(message):
        raise DryRunExit()

    with pytest.raises(DryRunExit):
        base_protection.fix(str(base), Namespace(), confirm)
    assert "Removed from both environments" in capsys.readouterr().out
    assert not destination.exists()
    assert not (base / PREFIX_FROZEN_FILE).exists()
    assert condarc.read_bytes() == original


@pytest.mark.parametrize("solver", ["classic", "libmamba"])
@pytest.mark.parametrize(
    "migration_env, interoperability",
    [(False, False), (False, True), (True, False)],
    indirect=["migration_env"],
    ids=["ordinary", "interoperability", "installer"],
)
def test_migration_uses_approved_native_transaction(
    migration_env, monkeypatch, interoperability, solver
):
    base, destination, condarc = migration_env
    monkeypatch.setitem(vars(context), "prefix_data_interoperability", interoperability)
    monkeypatch.setitem(vars(context), "solver", solver)
    source = {record.name: record for record in PrefixData(base).iter_records()}
    assert base_protection.fix(str(base), Namespace(), lambda message: None) == 0
    expected_base = {
        "conda",
        "conda-self",
        "third-party-plugin",
        "manager-helper",
        "plugin-helper",
        "shared",
    }
    if "installer-shortcut" in source:
        expected_base.add("installer-shortcut")
    for mode in (False, True):
        assert {
            record.name
            for record in PrefixData(base, interoperability=mode).iter_records()
        } == expected_base
    actual = {
        record.name: record
        for record in PrefixData(destination).reload().iter_records()
    }
    assert set(actual) == {"user-package", "shared", "conda-dependent-tool"}
    assert actual["conda-dependent-tool"].version == "2.0"
    for name, record in actual.items():
        if name == "conda-dependent-tool":
            continue
        assert (record.version, record.build, record.channel.base_url) == (
            source[name].version,
            source[name].build,
            source[name].channel.base_url,
        )
    assert not (destination / "share" / "conda.txt").exists()
    assert not (destination / "share" / "third-party-plugin.txt").exists()
    assert (destination / "share" / "user-package.txt").is_file()
    assert (destination / "notes.txt").read_text() == "keep this untracked file\n"
    expected_requests = {
        "user-package": MatchSpec("user-package"),
        "conda-dependent-tool": MatchSpec("conda-dependent-tool"),
    }
    if "installer-shortcut" in source:
        expected_requests["shared"] = MatchSpec("shared=1.2")
        assert (base / "share" / "installer-shortcut.txt").is_file()
        assert not (destination / "share" / "installer-shortcut.txt").exists()
    assert History(str(destination)).get_requested_specs_map() == expected_requests
    assert (base / PREFIX_FROZEN_FILE).exists()
    assert str(destination) in condarc.read_text()
    assert context.prefix_data_interoperability is interoperability


def test_incomplete_destination_does_not_reset_base(migration_env, monkeypatch):
    from conda.core.link import UnlinkLinkTransaction
    from conda.exceptions import CondaValueError

    base, destination, condarc = migration_env
    original_config = condarc.read_bytes()
    execute = UnlinkLinkTransaction.execute

    def incomplete(transaction):
        execute(transaction)
        (destination / "conda-meta" / "user-package-1.2-build_0.json").unlink()

    monkeypatch.setattr(UnlinkLinkTransaction, "execute", incomplete)
    with pytest.raises(CondaValueError, match="match the approved plan"):
        base_protection.fix(str(base), Namespace(), lambda message: None)
    assert (base / "conda-meta" / "user-package-1.2-build_0.json").exists()
    assert not (base / PREFIX_FROZEN_FILE).exists()
    assert condarc.read_bytes() == original_config


def test_empty_default_preserves_untracked_files(migration_env):
    base, destination, _ = migration_env
    (base / "conda-meta" / "user-package-1.2-build_0.json").unlink()
    (base / "share" / "user-package.txt").unlink()
    (base / "conda-meta" / "conda-dependent-tool-1.2-build_0.json").unlink()
    (base / "share" / "conda-dependent-tool.txt").unlink()
    assert base_protection.fix(str(base), Namespace(), lambda message: None) == 0
    assert list(PrefixData(destination).reload().iter_records()) == []
    assert (destination / "notes.txt").is_file()
    assert History(str(destination)).get_requested_specs_map() == {}


def test_existing_cached_destination_is_replaced(migration_env):
    base, destination, _ = migration_env
    (destination / "conda-meta").mkdir(parents=True)
    (destination / "conda-meta" / "history").touch()
    old = PrefixRecord(
        name="old-package",
        version="9",
        build="0",
        build_number=0,
        subdir="noarch",
        files=(),
    )
    (destination / "conda-meta" / "old-package-9-0.json").write_text(
        json.dumps(old.dump())
    )
    for mode in (False, True):
        assert {
            r.name
            for r in PrefixData(destination, interoperability=mode).iter_records()
        } == {"old-package"}
    assert base_protection.fix(str(base), Namespace(), lambda message: None) == 0
    for mode in (False, True):
        assert {
            r.name
            for r in PrefixData(destination, interoperability=mode).iter_records()
        } == {"shared", "user-package", "conda-dependent-tool"}


def test_external_packages_stop_before_confirmation(migration_env):
    from conda.exceptions import CondaValueError

    base, destination, condarc = migration_env
    metadata = base / "lib/python3.13/site-packages/external_app-1.dist-info"
    metadata.mkdir()
    (metadata / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: external-app\nVersion: 1\n"
    )
    original = condarc.read_bytes()
    with pytest.raises(CondaValueError):
        base_protection.fix(
            str(base),
            Namespace(),
            lambda _: pytest.fail("must reject before confirmation"),
        )
    assert not destination.exists()
    assert condarc.read_bytes() == original
    assert not (base / "conda-meta" / "base-protection-state.explicit.txt").exists()


@pytest.mark.parametrize("solver", ["classic", "libmamba"])
def test_required_application_is_not_silently_removed(
    migration_env, monkeypatch, solver
):
    from conda.exceptions import CondaValueError

    base, destination, _ = migration_env
    monkeypatch.setitem(vars(context), "solver", solver)
    history = base / "conda-meta" / "history"
    history.write_text(
        history.read_text().replace(
            "'conda-dependent-tool'", "'conda-dependent-tool=1.2'"
        )
    )
    with pytest.raises(CondaValueError, match="cannot keep all selected user packages"):
        base_protection.fix(
            str(base),
            Namespace(),
            lambda _: pytest.fail("must reject before confirmation"),
        )
    assert not destination.exists()
    assert (base / "conda-meta" / "conda-dependent-tool-1.2-build_0.json").exists()


@pytest.mark.parametrize(
    "field,value",
    [("version", "2.0"), ("depends", ["shared >=2"]), ("files", ["share/changed.txt"])],
)
def test_base_change_during_confirmation_cancels_migration(migration_env, field, value):
    from conda.exceptions import CondaValueError

    base, destination, condarc = migration_env
    original = condarc.read_bytes()

    def change_source(message):
        path = base / "conda-meta" / "user-package-1.2-build_0.json"
        data = json.loads(path.read_text())
        data[field] = value
        path.write_text(json.dumps(data))

    with pytest.raises(CondaValueError, match="Base changed"):
        base_protection.fix(str(base), Namespace(), change_source)
    assert not destination.exists()
    assert condarc.read_bytes() == original


@pytest.mark.parametrize(
    "field,value",
    [("depends", ["shared >=2"]), ("files", ["share/changed.txt"])],
)
def test_reset_rejects_changed_metadata_before_removing_packages(
    migration_env, field, value
):
    from conda.exceptions import CondaValueError

    from conda_self.reset import reset

    base, _, _ = migration_env
    expected = tuple(PrefixData(base, interoperability=False).iter_records())
    path = base / "conda-meta" / "user-package-1.2-build_0.json"
    metadata = json.loads(path.read_text())
    metadata[field] = value
    path.write_text(json.dumps(metadata))

    with pytest.raises(CondaValueError, match="Base changed"):
        reset(prefix=str(base), expected_records=expected)

    assert (base / "share" / "user-package.txt").is_file()
    assert path.is_file()


@pytest.mark.parametrize("dry_run", [False, True])
def test_destination_resolution_does_not_create_directories(
    migration_env, monkeypatch, dry_run
):
    from conda.core.prefix_data import PrefixData as RealPrefixData

    base, _, _ = migration_env
    parent = base / "new-environments"
    monkeypatch.setattr(
        type(context), "envs_dirs", property(lambda self: (str(parent),))
    )
    # Exercise the original destination lookup, not the migration fixture's stub.
    from conda.base.context import locate_prefix_by_name
    from conda.core.prefix_data import first_writable_envs_dir
    from conda.exceptions import EnvironmentNameNotFound

    def real_from_name(name):
        try:
            return RealPrefixData(locate_prefix_by_name(name))
        except EnvironmentNameNotFound:
            return RealPrefixData(Path(first_writable_envs_dir(), name))

    monkeypatch.setattr(RealPrefixData, "from_name", real_from_name)
    monkeypatch.setitem(vars(context), "dry_run", dry_run)

    def decline(message):
        assert not parent.exists()
        raise CondaSystemExit("Aborted")

    with pytest.raises(CondaSystemExit):
        base_protection.fix(str(base), Namespace(), decline)
    assert not parent.exists()


@pytest.mark.parametrize("stop_at", ["confirmation", "installation"])
def test_interoperability_is_restored_after_interrupted_migration(
    migration_env, monkeypatch, stop_at
):
    base, destination, _ = migration_env
    monkeypatch.setitem(vars(context), "prefix_data_interoperability", True)

    def confirm(message):
        assert context.prefix_data_interoperability is False
        if stop_at == "confirmation":
            raise CondaSystemExit("Aborted")

    def install(*args, **kwargs):
        assert context.prefix_data_interoperability is False
        raise CondaSystemExit("Aborted")

    monkeypatch.setattr("conda.core.link.UnlinkLinkTransaction.execute", install)
    with pytest.raises(CondaSystemExit, match="Aborted"):
        base_protection.fix(str(base), Namespace(), confirm)
    assert context.prefix_data_interoperability is True
    assert not destination.exists()


def test_missing_untracked_file_prevents_base_reset(migration_env, monkeypatch):
    from conda.exceptions import CondaValueError

    base, destination, condarc = migration_env
    original = condarc.read_bytes()

    copy = base_protection._copy_untracked

    def incomplete_copy(*args, **kwargs):
        result = copy(*args, **kwargs)
        (destination / "notes.txt").unlink()
        return result

    monkeypatch.setattr(base_protection, "_copy_untracked", incomplete_copy)
    with pytest.raises(CondaValueError, match="Untracked files"):
        base_protection.fix(str(base), Namespace(), lambda message: None)
    assert (base / "conda-meta" / "user-package-1.2-build_0.json").exists()
    assert condarc.read_bytes() == original


def test_base_change_during_installation_prevents_unplanned_removal(
    migration_env, monkeypatch
):
    from conda.exceptions import CondaValueError

    prepare = base_protection._copy_untracked
    base, destination, condarc = migration_env
    original = condarc.read_bytes()

    def changed_source(*args, **kwargs):
        prepare(*args, **kwargs)
        record = PrefixRecord(
            name="late-package",
            version="1",
            build="0",
            build_number=0,
            subdir="noarch",
            files=(),
        )
        (base / "conda-meta" / "late-package-1-0.json").write_text(
            json.dumps(record.dump())
        )

    monkeypatch.setattr(base_protection, "_copy_untracked", changed_source)
    with pytest.raises(CondaValueError, match="Base changed"):
        base_protection.fix(str(base), Namespace(), lambda message: None)
    assert (base / "conda-meta" / "late-package-1-0.json").exists()
    assert (base / "conda-meta" / "user-package-1.2-build_0.json").exists()
    assert condarc.read_bytes() == original


@pytest.mark.parametrize("changed_destination", [False, True])
def test_retry_after_freeze_failure_preserves_default_and_snapshot(
    migration_env, monkeypatch, changed_destination
):
    from conda.exceptions import CondaOSError, CondaValueError

    base, destination, _ = migration_env
    write_text = Path.write_text

    def fail_freeze(path, *args, **kwargs):
        if path == base / PREFIX_FROZEN_FILE:
            raise PermissionError("Cannot write frozen marker")
        return write_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail_freeze)
    with pytest.raises(CondaOSError, match="Restore base with"):
        base_protection.fix(str(base), Namespace(), lambda message: None)
    snapshot = base / "conda-meta" / "base-protection-state.explicit.txt"
    original = snapshot.read_bytes()
    user_record = destination / "conda-meta" / "user-package-1.2-build_0.json"
    record = user_record.read_bytes()
    if changed_destination:
        monkeypatch.setattr(
            type(context),
            "envs_dirs",
            property(lambda self: (str(base / "other-envs"),)),
        )
    with pytest.raises(CondaValueError, match="earlier migration"):
        base_protection.fix(str(base), Namespace(), lambda message: None)
    assert snapshot.read_bytes() == original
    assert user_record.read_bytes() == record


@pytest.mark.parametrize("solver", ["classic", "libmamba"])
def test_approved_choices_are_not_resolved_again(migration_env, monkeypatch, solver):
    base, destination, _ = migration_env
    monkeypatch.setitem(vars(context), "solver", solver)
    backend = context.plugin_manager.get_solvers()[solver].backend
    solve = backend.solve_for_transaction
    calls = []

    def record_solve(*args, **kwargs):
        calls.append(True)
        return solve(*args, **kwargs)

    def confirm(message):
        # Any second solve now fails because its channel no longer exists.
        monkeypatch.setattr(
            type(context),
            "channels",
            property(lambda self: ("https://unavailable.example.test",)),
        )

    monkeypatch.setattr(backend, "solve_for_transaction", record_solve)
    base_protection.fix(str(base), Namespace(), confirm)
    assert len(calls) == 1
    assert PrefixData(destination).reload().get("conda-dependent-tool").version == "2.0"


def test_channel_change_is_shown_before_consent(migration_env, capsys):
    base, destination, _ = migration_env
    path = base / "conda-meta" / "user-package-1.2-build_0.json"
    record = json.loads(path.read_text())
    record["url"] = (
        "https://old.example.test/channel/noarch/user-package-1.2-build_0.tar.bz2"
    )
    record["channel"] = "https://old.example.test/channel"
    path.write_text(json.dumps(record))

    def decline(message):
        output = capsys.readouterr().out
        assert "Channel changes from base to default" in output
        assert "user-package: https://old.example.test/channel -> file://" in output
        raise CondaSystemExit("Aborted")

    with pytest.raises(CondaSystemExit):
        base_protection.fix(str(base), Namespace(), decline)
    assert not destination.exists()


@pytest.mark.parametrize(
    "directory", ["user-data", "lib/python3.13/site-packages/external-code"]
)
def test_unreadable_directory_prevents_migration(migration_env, monkeypatch, directory):
    import os

    from conda import CondaError

    base, destination, _ = migration_env
    hidden = base / directory
    hidden.mkdir(parents=True)
    (hidden / "important.txt").write_text("keep this")
    scandir = os.scandir

    def unreadable(path):
        if Path(path) == hidden:
            raise PermissionError("cannot read directory")
        return scandir(path)

    monkeypatch.setattr(os, "scandir", unreadable)
    with pytest.raises(CondaError, match="Cannot inspect"):
        base_protection.fix(
            str(base),
            Namespace(),
            lambda _: pytest.fail("must reject before confirmation"),
        )
    assert not destination.exists()
    assert not (base / PREFIX_FROZEN_FILE).exists()


@pytest.mark.parametrize("kind", ["text", "binary", "symlink"])
def test_user_files_preserve_contents_and_prefixes(migration_env, kind):
    base, destination, _ = migration_env
    source = base / "user-file"
    if kind == "text":
        source.write_text(f"prefix: {base}\n")
    elif kind == "binary":
        source.write_bytes(b"\xff\xfe" + str(base).encode())
    else:
        try:
            source.symlink_to("notes.txt")
        except OSError:
            if sys.platform == "win32":
                pytest.skip(
                    "Creating symlinks requires Windows Developer Mode or privileges"
                )
            raise
    base_protection.fix(str(base), Namespace(), lambda _: None)
    copied = destination / source.name
    if kind == "text":
        assert copied.read_text() == f"prefix: {destination}\n"
    elif kind == "binary":
        assert copied.read_bytes() == source.read_bytes()
    else:
        assert copied.readlink() == source.readlink()


def test_user_file_conflict_does_not_reset_base(migration_env, monkeypatch):
    from conda.exceptions import CondaValueError

    base, destination, _ = migration_env
    copy = base_protection._copy_untracked

    def conflict(*args, **kwargs):
        (destination / "notes.txt").write_text("installed package payload")
        copy(*args, **kwargs)

    monkeypatch.setattr(base_protection, "_copy_untracked", conflict)
    with pytest.raises(CondaValueError, match="conflicts with a destination package"):
        base_protection.fix(str(base), Namespace(), lambda _: None)
    assert (base / "conda-meta" / "user-package-1.2-build_0.json").exists()
    assert (destination / "notes.txt").read_text() == "installed package payload"


def test_new_plugin_in_destination_prevents_base_reset(migration_env, monkeypatch):
    from conda.exceptions import CondaValueError

    base, destination, _ = migration_env
    detector = context.plugin_manager.is_conda_plugin_package

    def new_plugin(record, *, prefix):
        if Path(prefix) == destination and record.name == "user-package":
            return True
        return detector(record, prefix=prefix)

    monkeypatch.setattr(context.plugin_manager, "is_conda_plugin_package", new_plugin)
    with pytest.raises(CondaValueError, match="contains a conda plugin"):
        base_protection.fix(str(base), Namespace(), lambda _: None)
    assert (base / "conda-meta" / "user-package-1.2-build_0.json").exists()
    assert not (base / PREFIX_FROZEN_FILE).exists()


def test_destination_in_custom_base_subdirectory(migration_env, monkeypatch):
    base, _, _ = migration_env
    directory = base / "custom-envs"
    monkeypatch.setattr(
        type(context), "envs_dirs", property(lambda self: (str(directory),))
    )
    assert base_protection.fix(str(base), Namespace(), lambda _: None) == 0
    assert (directory / "default" / "notes.txt").is_file()
    assert (base / PREFIX_FROZEN_FILE).exists()
