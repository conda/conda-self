# Quick start

This guide uses native conda to install a plugin and conda-self to protect
and maintain base.

## Prerequisites

- Use Python 3.11 or later and conda 26.11.0 or later, or a supported
  development build from the [contributor setup](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only).
- Install conda-self in base.

## Protect your base environment

![Base protection demo](../demos/base-protection.gif)

If your installer already protected base, skip to {ref}`quickstart-install-plugin`.
Otherwise, check whether base is protected with
[conda doctor](inv:conda:std:doc#commands/doctor).

```bash
conda doctor -n base base-protection
```

For an unprotected base, enable protection with this command.

```bash
conda doctor -n base base-protection --fix
```

This does four things:

1. Uses your configured solver to plan `default` and shows both final package
   sets, including version, build, and channel changes
2. After confirmation, saves a recovery snapshot, prepares `default` with the
   approved packages and your user files, and checks the result
3. Retains conda, its plugins, configured permanent packages, installer-snapshot
   packages, and their dependencies in base
4. Marks base as frozen so regular conda commands refuse to modify it unless
   `--override-frozen` is passed

Versions in `default` can differ from those in base. External Python packages
and external editable installs must be handled before migration. See
{doc}`tutorials/protecting-base` for supported inputs and recovery.

(quickstart-install-plugin)=
## Install a plugin

With conda 26.11.0 or later, use the native command to install `conda-index`
into base. Conda checks that the package provides a plugin before installing it.

```bash
conda plugins install -n base conda-index
```

For frozen base, see the {doc}`reference/cli` for the prompt and version
details.

## Update conda and plugins

```bash
conda self update
```

This updates conda and all installed conda plugins, allowing their dependencies
to update too. To target only conda and its dependencies, use
`conda self update --conda-only` instead.

## Remove a plugin

![Remove plugin demo](../demos/remove.gif)

```bash
conda self remove conda-index
```

Conda-self protects conda, conda-self, configured permanent packages, and their
dependencies from direct removal requests unless `--force` is passed. Conda's
own transaction checks still apply.

## Reset base

![Reset demo](../demos/reset.gif)

If something goes wrong, automatically select a reset mode:

```bash
conda self reset
```

## Next steps

- {doc}`tutorials/protecting-base` -- A deeper walkthrough of base
  protection and what happens under the hood
- {doc}`tutorials/managing-plugins` -- Install, update, and remove
  plugins with confidence
- {doc}`features` -- How base protection, snapshots, and plugin
  validation work
- {doc}`reference/cli` -- Every command and flag
