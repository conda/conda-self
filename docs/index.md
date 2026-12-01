# conda-self

Manage conda and its plugins in the `base` environment.

conda-self provides commands to install, update, and remove
[conda plugins](inv:conda:std:doc#dev-guide/plugins/index)
in a protected base environment. It integrates with
[conda doctor](inv:conda:std:doc#commands/doctor) to set up base
protection -- preparing a `default` environment for your user packages,
retaining conda and its plugins in base, and marking base as frozen so
regular conda commands refuse to modify it unless
`--override-frozen` is passed.

## Quick example

Conda-self requires Python 3.11 or later and conda 26.11.0 or later,
or a supported development build as described in the
[contributor setup](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only).
See the {doc}`reference/cli` for how conda handles a frozen base.

```bash
# Protect base if the installer hasn't already done so
$ conda doctor -n base base-protection --fix

# Install a plugin in the protected base environment
$ conda plugins install -n base conda-index

# Update conda and all installed conda plugins
$ conda self update

# Remove a plugin
$ conda self remove conda-index

# Reset base if things go wrong
$ conda self reset
```

:::{dropdown} Watch the quick start with the older install command
![Quick start with conda self install](../demos/quickstart.gif)
:::

## What it does

`conda self` keeps your base environment minimal and stable:

1. **Base protection** -- `conda doctor -n base base-protection --fix` solves
   a `default` environment for your user packages, shows the proposed changes,
   and prepares it before resetting and freezing base
2. **Plugin management** -- `conda self update` and `conda self remove`
   maintain plugins in protected base. For installation, use
   `conda plugins install`
3. **Reset** -- `conda self reset` restores base from an installer or
   base-protection snapshot, or removes conda packages not retained by `current`

## Navigation

:::::::{grid} 1 1 2 2
:gutter: 3

::::::{grid-item-card} {octicon}`rocket;1em` Getting started
:link: quickstart
:link-type: doc

Protect your base environment and manage plugins in under a minute.
::::::

::::::{grid-item-card} {octicon}`mortar-board;1em` Tutorials
:link: tutorials/index
:link-type: doc

Step-by-step guides for protecting base, managing plugins, and more.
::::::

::::::{grid-item-card} {octicon}`star;1em` Features
:link: features
:link-type: doc

Base protection, plugin validation, snapshots, and health checks.
::::::

::::::{grid-item-card} {octicon}`gear;1em` Configuration
:link: configuration
:link-type: doc

Settings, snapshot files, and environment variables.
::::::

::::::{grid-item-card} {octicon}`terminal;1em` CLI reference
:link: reference/cli
:link-type: doc

Every `conda self` subcommand and `conda doctor` integration.
::::::

::::::{grid-item-card} {octicon}`light-bulb;1em` Motivation
:link: motivation
:link-type: doc

Why conda-self exists and how it keeps base safe.
::::::

:::::::

```{toctree}
:hidden:
:caption: Tutorials

quickstart
tutorials/index
```

```{toctree}
:hidden:
:caption: How-to guides

guides/resetting-base
guides/custom-channels
```

```{toctree}
:hidden:
:caption: Reference

reference/cli
configuration
```

```{toctree}
:hidden:
:caption: Explanation

features
motivation
```

```{toctree}
:hidden:
:caption: Project

changelog
```
