from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import argparse

HELP = "Update conda, one conda plugin, or all packages in the base environment."


def configure_parser(parser: argparse.ArgumentParser) -> None:
    from conda.cli.helpers import add_output_and_prompt_options

    parser.description = HELP
    add_output_and_prompt_options(parser)
    parser.add_argument(
        "--force-reinstall",
        action="store_true",
        help=(
            "Uninstall and reinstall each requested package, even if it is "
            "already installed."
        ),
    )
    parser.add_argument(
        "--allow-channel-changes",
        action="store_true",
        help=(
            "Allow updates that move installed packages to a different channel. "
            "Without this flag, such updates require interactive confirmation "
            "and default to 'No'."
        ),
    )
    update_group = parser.add_mutually_exclusive_group()
    update_group.add_argument(
        "--plugin",
        help="Name of a conda plugin to update",
    )
    update_group.add_argument(
        "--all",
        action="store_true",
        help="Update all installed packages in the base environment.",
    )
    parser.set_defaults(func=execute)


def execute(args: argparse.Namespace) -> int:
    from conda.base.context import context
    from conda.core.prefix_data import PrefixData
    from conda.exceptions import CondaValueError, PackageNotInstalledError
    from conda.models.match_spec import MatchSpec
    from conda.plugins.subcommands.plugins.package_validation import (
        get_installed_plugin_package_names,
        require_installed_plugin_specs,
    )

    from ..install import install_specs_in_protected_env

    if args.plugin is not None:
        plugin_spec = MatchSpec(args.plugin)
        if not plugin_spec.is_name_only_spec:
            raise CondaValueError("--plugin requires an installed conda package name.")
        plugin_name = plugin_spec.name
        if plugin_name == "conda-self":
            raise CondaValueError("Use 'conda self update --all' to update conda-self.")
        require_installed_plugin_specs(
            [plugin_spec], context.root_prefix, command="update"
        )
        package_names = [plugin_name]
    elif args.all:
        package_names = [
            "conda",
            *sorted(
                get_installed_plugin_package_names(context.root_prefix) - {"conda-self"}
            ),
        ]
    else:
        package_names = ["conda"]

    prefix_data = PrefixData(context.root_prefix)

    specs = []
    info_parts = []
    for name in package_names:
        installed = prefix_data.get(name)
        if not installed:
            raise PackageNotInstalledError(context.root_prefix, name)
        specs.append(f"{name}>={installed.version}")
        info_parts.append(f"{name} (installed: {installed.version})")

    quiet = context.quiet or bool(args.quiet)
    if not context.json and not quiet:
        if args.all:
            print("Updating all installed packages...")
        else:
            print(f"Updating {', '.join(info_parts)}...")

    return install_specs_in_protected_env(
        specs=specs,
        force_reinstall=args.force_reinstall,
        update_dependencies=not args.all,
        update_all=args.all,
        dry_run=context.dry_run,
        json=context.json,
        yes=context.always_yes,
        quiet=quiet,
        check_channel_changes=True,
        allow_channel_changes=args.allow_channel_changes,
    )
