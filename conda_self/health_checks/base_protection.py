"""Health check: Base environment protection.

Checks if the base environment is protected (frozen) and offers to
protect it by moving user packages to default and resetting base.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conda.base.constants import OK_MARK, PREFIX_FROZEN_FILE, X_MARK
from conda.core.prefix_data import PrefixData

if TYPE_CHECKING:
    from argparse import Namespace

    from conda.core.link import UnlinkLinkTransaction
    from conda.models.records import PackageRecord, PrefixRecord
    from conda.plugins.types import ConfirmCallback

    from ..migration import MigrationPlan


BASE_PROTECTION_FROZEN_MESSAGE = """\
Your base environment is protected from direct modifications.

To install a plugin with conda 26.11 or later, run
  conda plugins install -n base PACKAGE

For other base maintenance commands, run
  conda self --help"""


def check(prefix: str, _verbose: bool) -> None:
    """Health check: Verify base environment protection status.

    Only runs when checking the base environment.
    """
    if prefix != sys.prefix:
        print("Skipping base protection: not running on the base environment.\n")
        return

    if PrefixData(prefix).is_frozen():
        print(f"{OK_MARK} Base environment is marked as frozen.\n")
    else:
        print(f"{X_MARK} Base environment is not marked as frozen.\n")
        print("Run 'conda doctor -n base base-protection --fix' to protect it.\n")


def _default_destination() -> Path:
    """Choose a destination without creating or touching environment directories."""
    import os

    from conda.base.context import context, locate_prefix_by_name
    from conda.exceptions import EnvironmentNameNotFound, NoWritableEnvsDirError

    from ..constants import DEFAULT_ENV_NAME

    try:
        return Path(locate_prefix_by_name(DEFAULT_ENV_NAME))
    except EnvironmentNameNotFound:
        for directory in context.envs_dirs:
            if directory == os.devnull:
                continue
            parent = Path(directory)
            while not parent.exists() and parent != parent.parent:
                parent = parent.parent
            if parent.is_dir() and os.access(parent, os.W_OK | os.X_OK):
                return Path(directory, DEFAULT_ENV_NAME)
    raise NoWritableEnvsDirError(context.envs_dirs)


def _untracked_manifest(prefix: Path, destination: Path) -> dict[str, tuple[str, str]]:
    """Record the user files expected after text-prefix replacement."""
    import hashlib
    import os

    from conda.exceptions import CondaOSError
    from conda.misc import untracked

    def raise_scan_error(error: OSError) -> None:
        raise error

    # Conda's untracked-file walker suppresses directory read errors.
    try:
        for directory, children, _ in os.walk(prefix, onerror=raise_scan_error):
            children[:] = [
                name for name in children if Path(directory, name) != destination
            ]
            if Path(directory) == prefix:
                children[:] = [
                    name
                    for name in children
                    if name not in {"envs", "pkgs", "conda-bld"}
                ]
    except OSError as error:
        raise CondaOSError("Cannot inspect base files before migration.") from error
    manifest = {}
    for filename in untracked(str(prefix)):
        path = prefix / filename
        if path.is_relative_to(destination):
            continue
        try:
            if path.is_symlink():
                manifest[filename] = ("symlink", str(path.readlink()))
                continue
            if not path.is_file():
                raise OSError("Not a regular file")
            content = path.read_bytes()
            try:
                content = (
                    content.decode("utf-8")
                    .replace(str(prefix), str(destination))
                    .encode("utf-8")
                )
            except UnicodeDecodeError:
                pass
            manifest[filename] = ("file", hashlib.sha256(content).hexdigest())
        except OSError as error:
            raise CondaOSError(
                f"Cannot prepare untracked file {filename}: {error}"
            ) from error
    return manifest


def _verify_untracked(prefix: Path, manifest: dict[str, tuple[str, str]]) -> None:
    from conda.exceptions import CondaValueError, PathNotFoundError
    from conda.gateways.disk.read import compute_sum

    for filename, (kind, expected) in manifest.items():
        path = prefix / filename
        try:
            actual = (
                str(path.readlink())
                if kind == "symlink"
                else compute_sum(path, "sha256")
            )
            matches = actual == expected and path.is_symlink() == (kind == "symlink")
        except (OSError, PathNotFoundError):
            matches = False
        if not matches:
            raise CondaValueError(
                f"Untracked files do not match the migration plan: {filename}. "
                "Base was not changed."
            )


def _invalidate_prefix(prefix: Path) -> None:
    """Discard cached views of exactly this prefix."""
    for key in tuple(PrefixData._cache_):
        if Path(key[0]) == prefix:
            del PrefixData._cache_[key]


def _solve_default(destination: Path, plan: MigrationPlan) -> UnlinkLinkTransaction:
    """Solve against an empty prefix, retaining the exact choices for execution."""
    from tempfile import TemporaryDirectory

    from conda.base.context import context
    from conda.core.link import PrefixSetup, UnlinkLinkTransaction
    from conda.models.channel import Channel

    if not plan.requested_specs:
        return UnlinkLinkTransaction(PrefixSetup(str(destination), (), (), (), (), ()))
    # An existing default must neither influence the solve nor be removed yet.
    with TemporaryDirectory(prefix="conda-self-plan-") as temporary:
        prefix = str(Path(temporary) / "default")
        solver = context.plugin_manager.get_solver_backend(context.solver)(
            prefix,
            tuple(Channel(value) for value in context.channels),
            context.subdirs,
            specs_to_add=plan.requested_specs,
        )
        transaction = solver.solve_for_transaction()
        setup = transaction.prefix_setups[prefix]
        return UnlinkLinkTransaction(setup._replace(target_prefix=str(destination)))


def _copy_untracked(
    source: Path, destination: Path, manifest: dict[str, tuple[str, str]]
) -> None:
    """Copy user files using the same text-prefix replacement as conda clone."""
    import shutil

    from conda.exceptions import CondaValueError

    for filename in manifest:
        src, dst = source / filename, destination / filename
        if (
            dst.exists()
            or dst.is_symlink()
            or any(
                (destination / parent).is_symlink() for parent in Path(filename).parents
            )
        ):
            raise CondaValueError(
                f"User file conflicts with a destination package: {filename}. "
                "Base was not reset."
            )
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            dst.symlink_to(src.readlink(), target_is_directory=src.is_dir())
        else:
            content = src.read_bytes()
            try:
                content = (
                    content.decode("utf-8")
                    .replace(str(source), str(destination))
                    .encode("utf-8")
                )
            except UnicodeDecodeError:
                pass
            dst.write_bytes(content)
            shutil.copystat(src, dst)


def _print_plan(
    records: dict[str, PrefixRecord],
    plan: MigrationPlan,
    destination: Path,
    existing_destination: bool,
    planned: dict[str, PackageRecord],
) -> None:
    from ..channels import find_channel_changes

    print("Migration plan:")
    print("Conda solved a new default environment from your requested packages.")
    print("\nUser packages selected for default:")
    for spec in plan.requested_specs:
        print(f"  {spec}")
    print("\nRetained in base:")
    for name in sorted(plan.base_names):
        record = records[name]
        print(f"  {name} {record.version} {record.build}")
    print("\nInstalled in default (version and build changes shown from base):")
    if not planned:
        print("  (none)")
    for name, record in sorted(planned.items()):
        previous = records.get(name)
        old = (
            f"{previous.version} {previous.build} -> "
            if previous
            and (previous.version, previous.build) != (record.version, record.build)
            else ""
        )
        print(f"  {name} {old}{record.version} {record.build}")
    changes = find_channel_changes(
        records.values(), [r.dump() for r in planned.values()]
    )
    if changes:
        print("\nChannel changes from base to default:")
        for change in changes:
            print(
                f"  {change.name}: {change.installed_channel} -> "
                f"{change.planned_channel}"
            )
    print("\nRemoved from base:")
    for name in sorted(records.keys() - plan.base_names):
        print(f"  {name}")
    print("\nRemoved from both environments:")
    for name in sorted(records.keys() - plan.base_names - planned.keys()):
        print(f"  {name}")
    print(f"\nDefault environment: {destination}")
    if existing_destination:
        print(
            "  The existing destination will be removed and recreated "
            "after confirmation."
        )
    print("User files will be copied to default. Base will be marked as frozen.")
    print(f"Default activation will change to: {destination}\n")


def fix(prefix: str, args: Namespace, confirm: ConfirmCallback) -> int:
    """Preview a solved default environment, verify it, then reset base."""
    import io
    import json
    from contextlib import nullcontext, redirect_stdout

    from conda.base.context import context
    from conda.cli.condarc import ConfigurationFile
    from conda.exceptions import CondaOSError, CondaValueError, DryRunExit
    from conda.gateways.disk.delete import rm_rf
    from conda.gateways.disk.read import yield_lines
    from conda.history import History
    from conda.misc import _match_specs_from_explicit
    from conda.models.environment import Environment

    from ..constants import (
        DEFAULT_ENV_NAME,
        RESET_FILE_BASE_PROTECTION,
        RESET_FILE_INSTALLER,
        SELF_PERMANENT_PACKAGES_SETTING,
    )
    from ..migration import plan_migration, user_requested_specs
    from ..migration_inventory import inspect_migration_inventory
    from ..reset import names_from_explicit, reset, verify_installed_records

    if prefix != sys.prefix:
        print("Skipping: not running on the base environment.")
        return 0
    if PrefixData(prefix).is_frozen():
        print("Base environment is already protected.")
        return 0

    with context._override("prefix_data_interoperability", False):
        base_prefix = Path(prefix)
        records = {
            record.name: record
            for record in PrefixData(base_prefix, interoperability=False)
            .reload()
            .iter_records()
        }
        plugin_names = inspect_migration_inventory(base_prefix, records.values())
        base_roots: set[str] = set(
            getattr(context.plugins, SELF_PERMANENT_PACKAGES_SETTING, ())
        )
        installer_snapshot = base_prefix / "conda-meta" / RESET_FILE_INSTALLER
        installer_specs = (
            tuple(_match_specs_from_explicit(yield_lines(installer_snapshot)))
            if installer_snapshot.exists()
            else ()
        )
        plan = plan_migration(
            records.values(),
            plugin_names=plugin_names,
            requested_specs=user_requested_specs(History(prefix), installer_specs),
            base_roots=base_roots,
            installer_names={spec.name for spec in installer_specs},
            virtual_records=context.plugin_manager.get_virtual_package_records(),
        )
        destination = _default_destination()
        destination_data = PrefixData(destination, interoperability=False)
        if base_prefix.resolve().is_relative_to(destination.resolve()):
            raise CondaValueError(
                "The default destination must not contain the base environment."
            )
        existing_environment = destination_data.is_environment()
        existing_destination = destination_data.exists() or destination.is_symlink()
        snapshot_file = base_prefix / "conda-meta" / RESET_FILE_BASE_PROTECTION
        if snapshot_file.exists():
            if names_from_explicit(snapshot_file) - records.keys():
                raise CondaValueError(
                    "An earlier migration may have already reset base. The existing "
                    "default environment and recovery snapshot have been preserved. "
                    "Restore base with 'conda self reset --snapshot base-protection' "
                    "before retrying protection."
                )
        env = Environment(
            name="base",
            prefix=prefix,
            platform=context.subdir,
            explicit_packages=list(records.values()),
        )
        try:
            exporter = context.plugin_manager.get_environment_exporter_by_format(
                "explicit"
            )
            export = exporter.export
            assert export is not None
            snapshot_content = export(env)
        except CondaValueError as error:
            raise CondaValueError(
                "Cannot prepare the recovery snapshot. No environments were changed."
            ) from error
        untracked_manifest = _untracked_manifest(base_prefix, destination)
        transaction = _solve_default(destination, plan)
        planned = {
            r.name: r for r in transaction.prefix_setups[str(destination)].link_precs
        }
        management = {"conda", "conda-self", *plugin_names}
        if management.intersection(planned) or any(
            spec.name not in planned or not spec.match(planned[spec.name])
            for spec in plan.requested_specs
        ):
            raise CondaValueError(
                "The solved default environment cannot keep all selected user packages "
                "without conda or its plugins. No environments were changed. "
                "Review the requested packages and configured channels before retrying."
            )
        _print_plan(
            records,
            plan,
            destination,
            existing_destination,
            planned,
        )
        confirm("Proceed?")
        # Also protect direct fixer callers whose callback does not implement dry-run.
        if context.dry_run:
            raise DryRunExit()
        if existing_destination:
            confirm(
                f"Environment '{DEFAULT_ENV_NAME}' already exists. Remove and recreate?"
                if existing_environment
                else f"Directory exists at '{destination}'. Remove and recreate?"
            )

        verify_installed_records(base_prefix, records.values())
        if _untracked_manifest(base_prefix, destination) != untracked_manifest:
            raise CondaValueError(
                "Base files changed after migration planning. "
                "Review a new plan before proceeding."
            )
        if not existing_destination and (
            destination.exists() or destination.is_symlink()
        ):
            raise CondaValueError(
                "The default destination appeared after planning. Review a new plan."
            )
        snapshot_file.write_text(snapshot_content)

        if existing_destination:
            rm_rf(destination)
            if destination.exists():
                raise CondaOSError("Could not remove the existing default destination.")
        _invalidate_prefix(destination)
        stdout_ctx = redirect_stdout(io.StringIO()) if context.quiet else nullcontext()
        with stdout_ctx:
            transaction.execute()
            _invalidate_prefix(destination)
            actual = {
                r.name: r
                for r in PrefixData(destination, interoperability=False).iter_records()
            }
            if actual.keys() != planned.keys() or any(
                not record.to_match_spec().match(actual[name])
                or (record.url and record.url != actual[name].url)
                for name, record in planned.items()
            ):
                raise CondaValueError(
                    "Default packages do not match the approved plan. "
                    "Base was not reset."
                )
            if any(
                context.plugin_manager.is_conda_plugin_package(
                    record, prefix=destination
                )
                for record in actual.values()
            ):
                raise CondaValueError(
                    "Default contains a conda plugin. Base was not reset."
                )
            _copy_untracked(base_prefix, destination, untracked_manifest)
            _verify_untracked(destination, untracked_manifest)
            verify_installed_records(base_prefix, records.values())
            if _untracked_manifest(base_prefix, destination) != untracked_manifest:
                raise CondaValueError(
                    "Base files changed during migration. Base was not reset."
                )
            try:
                reset(
                    prefix=prefix,
                    uninstallable_packages=set(plan.base_names),
                    expected_records=tuple(records.values()),
                )
            finally:
                _invalidate_prefix(base_prefix)

    try:
        (base_prefix / PREFIX_FROZEN_FILE).write_text(
            json.dumps({"message": BASE_PROTECTION_FROZEN_MESSAGE})
        )
    except OSError as error:
        raise CondaOSError(
            f"Could not protect the base environment: {error}. "
            "Base was reset and default is ready. The recovery snapshot "
            "has been preserved. Restore base with "
            "'conda self reset --snapshot base-protection' before retrying."
        ) from error
    try:
        with ConfigurationFile.from_user_condarc() as config:
            config.set_key("default_activation_env", str(destination))
    except OSError as error:
        raise CondaOSError(
            "Base is protected and default is ready, but activation configuration "
            "could not be updated. Run "
            "'conda config --set default_activation_env default' "
            "to finish, or run 'conda activate default' to use it now."
        ) from error
    if not context.quiet:
        print(f"\nDone! To use your packages: conda activate {DEFAULT_ENV_NAME}")
    return 0
