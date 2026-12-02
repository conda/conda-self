# Features

An overview of what conda-self provides and how the pieces fit
together.

## Base environment protection

The base environment contains conda itself. Installing arbitrary packages into
base risks breaking conda. conda-self provides a health check that protects
base:

```bash
conda doctor -n base base-protection --fix
```

This:

1. **Plans default** with your configured conda solver, using your installed
   user package requests and their dependencies
2. **Shows the migration plan** before confirmation, including both final
   package sets and version, build, and channel changes
3. **Saves a recovery snapshot** to `conda-meta/base-protection-state.explicit.txt`
   before changing environments
4. **Prepares default** with the approved packages and preserves user files.
   It checks the result before resetting base
5. **Resets base** to conda, conda-self, installed plugins, configured permanent
   packages, installed installer-snapshot packages, and their current dependencies
6. **Marks base as frozen** and selects default for automatic activation

Default's versions can differ from base. The approved package choices are reused
without another solve. Migration refuses a result that omits a selected user
package or includes conda or a known conda plugin. It also stops if the recovery
snapshot cannot be prepared or the destination does not match the plan. See
{doc}`tutorials/protecting-base` for supported inputs and recovery.

Regular conda commands refuse to modify the frozen base environment unless
`--override-frozen` is passed. `conda self update` and `conda self remove` pass
that option to conda.

### Checking protection status

```bash
conda doctor -n base base-protection
```

This reports whether base is currently protected.

## Plugin management

### Install

With conda 26.11.0 or later, use the native command to install plugins in base.

```bash
conda plugins install -n base conda-index
```

If base is frozen, conda handles the freeze check. The pending-deprecation
`conda self install` command delegates to the same native command.

### Update

![Update plugins](../demos/update.gif)

```bash
conda self update                    # conda and all installed conda plugins
conda self update --conda-only        # conda and its dependencies
conda self update --plugin conda-index
conda self update --all              # explicitly request the default
conda self update --force-reinstall
```

Bare `conda self update` and `--all` target conda and all installed conda
plugins, not every package in base. All modes use `conda install --update-deps`
so conda can update dependencies of the requested packages. Use `--conda-only`
to retain the previous default behavior.

### Remove

![Remove a plugin](../demos/remove.gif)

```bash
conda self remove conda-index
```

Conda-self protects conda, conda-self, packages listed in
`plugins.self_permanent_packages`, and their dependencies from direct removal
requests unless `--force` is passed. Conda's own transaction checks still
apply.

## Snapshots and reset

Before enabling base protection, conda-self saves a snapshot of the
pre-protection state. Migration stops before changing environments if the
snapshot cannot be prepared. Use this snapshot to restore base:

```bash
conda self reset                              # auto-detect the reset mode
conda self reset --snapshot installer-exact    # restore exact installer state
conda self reset --snapshot installer-updated  # retain installed versions
conda self reset --snapshot base-protection    # restore protection snapshot
conda self reset --snapshot current           # remove all other conda packages
```

Without `--snapshot`, conda-self selects `base-protection` when that
snapshot exists, otherwise `installer-updated` when the installer snapshot
exists, and otherwise `current`. Automatic reset does not select the
`installer-exact` mode because an exact reset may downgrade packages.

`installer-exact` and `base-protection` can reuse an installed conda package when
its package URL and any recorded checksum match the corresponding values in the
snapshot. For every other conda package, conda makes it available in a
package cache, downloading, verifying, and extracting it as needed.
`installer-updated` retains currently installed conda packages whose names
appear in the installer snapshot. It also retains conda, conda-self, installed
conda plugins, configured permanent packages, and their dependencies, so it is
not a substitute for an exact reset when removing an accidentally installed
plugin. This mode does not update packages or install missing packages.

The bare `--snapshot installer` option reports a migration error before
confirmation or environment changes. Replace it with `installer-exact` to
restore the recorded packages, or `installer-updated` to retain their currently
installed versions. See {doc}`guides/resetting-base` for details and exact-reset
limitations.

Snapshots are stored in conda's explicit format in `conda-meta/`. Each file
contains an `@EXPLICIT` marker followed by complete package URLs:

- `base-protection-state.explicit.txt` -- saved by
  `conda doctor -n base base-protection --fix` before migration
- `initial-state.explicit.txt` -- saved by the installer (if available)

## Health check integration

conda-self registers a `base-protection` health check with conda's
[conda doctor](inv:conda:std:doc#commands/doctor) system:

```bash
conda doctor --list              # see all health checks
conda doctor -n base base-protection     # check protection status
conda doctor -n base base-protection --fix  # enable protection
```

This uses conda's `conda_health_checks` plugin hook, so the health
check appears alongside any other registered checks.

## Plugin validation

`conda plugins install` checks the requested packages before changing the
environment. `conda self install` delegates to this native command and uses
the same validation.

## Permanent packages

The `plugins.self_permanent_packages` setting configures packages protected
from `conda self remove` and retained by the `current` and `installer-updated`
reset modes. Exact snapshot modes may remove them when they are absent from the
selected snapshot.

Configure it in the [`.condarc` configuration file](inv:conda:std:doc#configuration):

```yaml
plugins:
  self_permanent_packages:
    - pip
    - setuptools
```
