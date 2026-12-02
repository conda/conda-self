from __future__ import annotations

import os
import sys
from subprocess import run


def install_command_to_run(
    specs: list[str],
    *,
    force_reinstall: bool = False,
    update_dependencies: bool = False,
    update_all: bool = False,
    dry_run: bool = False,
    json: bool = False,
    yes: bool = False,
    quiet: bool = False,
    plugins_only: bool = False,
    console: str | None = None,
    verbosity: int = 0,
) -> list[str]:
    """Build the conda install command for the running installation."""
    if update_all:
        update_flag = "--all"
    elif update_dependencies:
        update_flag = "--update-deps"
    else:
        update_flag = "--update-specs"

    if plugins_only:
        install_command = ["plugins", "install", "-n", "base"]
    else:
        install_command = ["install", f"--prefix={sys.prefix}", "--override-frozen"]

    cmd = [
        sys.executable,
        "-m",
        "conda",
        *install_command,
        *(("--force-reinstall",) if force_reinstall else ()),
        *(("--dry-run",) if dry_run else ()),
        *(("--json",) if json else ()),
        *(("--yes",) if yes else ()),
        *(("--quiet",) if quiet else ()),
        *(("--console", console) if console else ()),
        *(["--verbose"] * verbosity),
        update_flag,
        *(("--",) if plugins_only else ()),
        *specs,
    ]
    return cmd


def install_specs_in_protected_env(
    specs: list[str],
    force_reinstall: bool = False,
    update_dependencies: bool = False,
    update_all: bool = False,
    dry_run: bool = False,
    json: bool = False,
    yes: bool = False,
    quiet: bool = False,
    *,
    check_channel_changes: bool = False,
    allow_channel_changes: bool = False,
    plugins_only: bool = False,
    console: str | None = None,
    verbosity: int = 0,
) -> int:
    """Install or update specs in the running conda installation."""
    env = None
    if check_channel_changes:
        env = {
            **os.environ,
            "CONDA_SELF_CHECK_CHANNEL_CHANGES": "1",
            "CONDA_SELF_ALLOW_CHANNEL_CHANGES": "1" if allow_channel_changes else "0",
        }
    cmd = install_command_to_run(
        specs,
        force_reinstall=force_reinstall,
        update_dependencies=update_dependencies,
        update_all=update_all,
        dry_run=dry_run,
        json=json,
        yes=yes,
        quiet=quiet,
        plugins_only=plugins_only,
        console=console,
        verbosity=verbosity,
    )
    return run(cmd, env=env).returncode
