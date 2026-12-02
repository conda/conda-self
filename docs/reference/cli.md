# CLI reference

The `conda self` commands maintain the conda installation in base, independently
of the currently active project environment. Installation, update, and removal
work with protected or unprotected base. Base protection itself is a
`conda doctor` health check.

Conda-self requires Python 3.11 or later and the native plugin APIs in conda
26.11.0 or later, or a supported
[development build](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only).

---

## self install

`conda self install` is pending deprecation in conda-self 0.4.0. Install plugins
in base with the native command. The explicit environment name targets base
even when another environment is active.

```bash
conda plugins install -n base conda-index
```

A plugin installation can also change dependencies in base. If base is frozen,
conda shows the reason and asks for permission to proceed. Press Enter to
decline. See
[conda/conda#17013](https://github.com/conda/conda/pull/17013).

During the deprecation period, existing `conda self install` calls still
target the running conda installation. The wrapper delegates installation,
plugin validation, and freeze checks to `conda plugins install`.

```
conda self install <specs>... [--force-reinstall] [--dry-run] [--yes] [--json] [--quiet]
```

`specs`
: One or more package names to install. Channel-qualified package specs
  (`channel::pkg`) are rejected. Use [conda config](inv:conda:std:doc#commands/config)
  to configure channels for this wrapper. The native `conda plugins install`
  command accepts channel-qualified specs.

`--force-reinstall`
: Reinstall each requested package even if it is already installed.

`--dry-run`
: Show what would be installed without making changes.

`--yes`
: Skip the package transaction prompt. This does not grant permission to
  modify a frozen base. Native conda still applies its freeze checks.

`--json`
: Output in JSON format.

`--quiet`
: Suppress non-essential output.

### Deprecation schedule

The notice period starts when conda-self 0.4.0 ships.
During this period Python hides the `PendingDeprecationWarning` by default.
Once at least four months and two regular conda releases have passed, a March
or September conda-self release can begin warning on each use. The following
March or September is the earliest removal window. The preceding conda-self
release will announce the removal.
See [CEP 9](https://conda.org/learn/ceps/cep-0009/).

---

## self remove

Remove conda plugins from the base environment.

```
conda self remove <specs>... [--force] [--dry-run] [--yes] [--json] [--quiet]
```

`specs`
: One or more package names to remove.

`--force`
: Bypass conda-self's check for permanent packages and their dependencies.
  Conda still applies its own transaction checks and may refuse the removal.

`--dry-run`
: Show what would be removed without making changes.

`--yes`
: Skip confirmation prompts.

Without `--force`, conda-self refuses a direct request to remove conda,
conda-self, a package configured in `plugins.self_permanent_packages`, or one
of their dependencies. Conda's own transaction checks still apply with
`--force`.

```bash
conda self remove conda-index
```

---

## self update

Update conda and all installed conda plugins by default, or target conda or
one conda plugin. Dependencies of the requested packages can also be updated.

```
conda self update [--plugin NAME | --all | --conda-only] [--allow-channel-changes] [--force-reinstall] [--dry-run] [--yes] [--json] [--quiet]
```

`--plugin`
: Update a single installed conda plugin, using its conda package name.
  To update conda-self, use the default mode or `--all`.

`--all`
: Update conda and all installed conda plugins (the default).

`--conda-only`
: Update conda and its dependencies without targeting all conda plugins.
  This preserves the previous default behavior, but does not freeze dependencies.

`--plugin`, `--all`, and `--conda-only` are mutually exclusive.

`--force-reinstall`
: Uninstall and reinstall each requested package, even if it is already
  installed.

`--allow-channel-changes`
: Allow updates that move installed packages to another channel. Without this
  flag, channel changes and unknown package channels require interactive
  confirmation and default to No.
  `--yes`, JSON output, and non-interactive calls refuse such changes unless
  this flag is present.

`--dry-run`
: Show what would change without making modifications. Report channel changes
  without prompting.

`--yes`
: Skip the package transaction prompt. Channel changes still require
  `--allow-channel-changes`.

```bash
# Update conda and all installed conda plugins
conda self update

# Update conda and its dependencies
conda self update --conda-only

# Update a plugin
conda self update --plugin conda-libmamba-solver

# Explicitly request the default behavior
conda self update --all
```

All modes use `conda install --update-deps` with the selected packages. The
default and `--all` target conda and its installed plugins, not every package
in the base environment. Unlike earlier versions, `--all` no longer passes
`--all` to `conda install`. Dependencies can still change during the solve.
These updates include `conda-self` when it is installed as a conda package.

---

## self reset

Reset the base environment using a selected reset mode.

```
conda self reset [--snapshot <type>] [--dry-run] [--yes] [--json] [--quiet]
```

`--snapshot`
: Reset mode. Options:

  `current`
  : Remove all conda packages except conda, conda-self, installed conda plugins,
    packages configured in `plugins.self_permanent_packages`, and their
    dependencies.

  `installer-exact`
  : Restore exactly the conda packages saved by the installer in
    `conda-meta/initial-state.explicit.txt`. This may downgrade packages.

  `installer-updated`
  : Retain currently installed conda packages whose names appear in the
    installer snapshot. This does not update packages or install missing
    packages. It also retains conda, conda-self, installed conda plugins,
    configured permanent packages, and their dependencies.

  `base-protection`
  : Reset to the snapshot saved by `conda doctor -n base base-protection --fix`
    (`conda-meta/base-protection-state.explicit.txt`).

  If not specified, conda-self selects `base-protection` when that snapshot
  exists, otherwise `installer-updated` when the installer snapshot exists,
  and otherwise `current`. It does not select `installer-exact` automatically.

  `--snapshot installer` reports a migration error before confirmation or
  environment changes. Replace it with `installer-exact` to restore the exact
  recorded packages, or `installer-updated` to retain their currently installed
  versions alongside the packages kept by `current`.

```bash
# Automatically select a reset mode
conda self reset

# Restore the exact installer state
conda self reset --snapshot installer-exact

# Keep packages recorded by the installer at their installed versions
conda self reset --snapshot installer-updated

# Reset to base-protection snapshot
conda self reset --snapshot base-protection

# Remove all other conda packages
conda self reset --snapshot current
```

Exact snapshot modes can reuse a conda package already installed in base when
its package URL and any recorded checksum match the corresponding values in the
snapshot.
For every other conda package, conda makes it available in a package cache,
downloading, verifying, and extracting it as needed. If a required package
cannot be made available in a package cache, the exact reset stops before the
target environment is changed. This also applies to noarch Python packages
that must be reinstalled after a Python major or minor version change. See
{doc}`../guides/resetting-base` for details.

`installer-updated` does not remove installed conda plugins. Use
`installer-exact` or a suitable `base-protection` snapshot when reset must
remove a plugin that is not part of the selected snapshot.

---

## conda doctor -n base base-protection

Check and fix the base environment protection status. This is a
health check registered via conda's `conda_health_checks`
[plugin hook](inv:conda:std:doc#dev-guide/plugins/index). See also
[conda doctor](inv:conda:std:doc#commands/doctor) for how health checks work.

```
conda doctor -n base base-protection [--fix] [--dry-run]
```

`--fix`
: Enable base protection. This:

  1. Uses the configured solver to plan a fresh `default` from selected user requests
  2. Shows both final package sets and version, build, and channel changes before confirmation
  3. Saves the recovery snapshot to `conda-meta/base-protection-state.explicit.txt`
  4. Installs the approved packages in `default`, preserves user files, and checks the result
  5. Resets base to conda, conda-self, installed plugins, configured permanent
     packages, installed installer-snapshot packages, and their current dependencies
  6. Marks base as frozen and sets the default activation environment

Versions, builds, and channels in `default` can differ from those in base. The plan is also
displayed with `--quiet`. `--dry-run` displays the plan without creating
environments or writing snapshots. A usable recovery snapshot is required.
The approved package choices are installed without another solve. An existing
`default` is preserved until you confirm its replacement. An existing environment
or directory is deleted and recreated only after a separate confirmation.
Neither operation merges environments.

User requests come from conda's history. Missing history is filled from installed
top-level user packages, excluding installer packages and their dependencies.
When the installer snapshot matches the original installer history entry, that
entry's requests are excluded. Later explicit requests recorded in conda's
history and their constraints remain, even for installer-provided packages.
If the original installer entry cannot be identified, existing recorded
requests are kept.

Applications that depend on conda or a plugin remain
in the request list. If the proposed result omits a selected user package or
includes conda or a known conda plugin, migration stops before changes.
The prepared environment is checked again for conda plugins before base is reset.

Successful protection sets `default_activation_env` in the user configuration
to the new environment's path, replacing its previous value while preserving
unrelated settings. It does not activate `default` in the current shell or
change an editor's selected interpreter. Automatic activation in new shells
still depends on conda's `auto_activate` setting.

Without `--fix`, reports whether base is currently protected.

```bash
# Check status
conda doctor -n base base-protection

# Enable protection
conda doctor -n base base-protection --fix

# See all available health checks
conda doctor --list
```

External Python packages, external editable installations, and untracked
Python code in package directories are not supported. Migration stops before changes if it
finds these or cannot read the package metadata. Other user files are preserved.
See {doc}`../guides/protecting-base` for details and recovery after a failed reset.


(overriding-base-protection)=
## Overriding or removing protection

Use a working environment for ordinary project packages. These options allow
modifications that base protection would otherwise prevent:

| Option | Scope |
| --- | --- |
| `--override-frozen` on a conda command | Bypasses frozen-environment protection for that command |
| `CONDA_PROTECT_FROZEN_ENVS=false` | Disables frozen checks for commands receiving that environment variable |
| `protect_frozen_envs: false` in conda configuration | Disables frozen checks for commands using that configuration, including other frozen environments |

To remove base's frozen marker entirely:

```bash
rm "$(conda info --base)/conda-meta/frozen"
```

Removing this marker does not restore removed packages, delete `default`, or
restore the previous `default_activation_env` value. It only removes the
frozen marker from base. Conda's other transaction checks still apply.
