# Managing plugins

This tutorial covers the complete lifecycle of
[conda plugins](inv:conda:std:doc#dev-guide/plugins/index) in a protected base
environment: installing, updating, and removing them.

## Prerequisites

- Python 3.11 or later and conda 26.11.0 or later, or a supported
  development build from the [contributor setup](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only)
- conda-self installed in base for the update and remove steps
- Base environment protected (see {doc}`protecting-base`)

## Install a plugin

Target base by name, even if another environment is active.

```bash
conda plugins install -n base conda-index
```

Conda checks the freeze marker and verifies that the package provides a
plugin before installing it. See the {doc}`../reference/cli` for freeze
prompt details.

:::{dropdown} Watch an installation with the older command
![Installing a plugin with conda self install](../../demos/install-plugin.gif)
:::

### Multiple plugins at once

```bash
conda plugins install -n base conda-index conda-spawn
```

## Update plugins

![Update demo](../../demos/update.gif)

{download}`Watch the MP4 recording <../../demos/update.mp4>`.

Update conda and its dependencies without targeting all conda plugins:

```bash
conda self update --conda-only
```

Update a specific plugin:

```bash
conda self update --plugin conda-index
```

Update conda and all installed conda plugins (the default):

```bash
conda self update
```

You can also pass `--all` explicitly for the same behavior. Dependencies may
also be updated, but unrelated packages in base are not update targets.

Force reinstall conda:

```bash
conda self update --conda-only --force-reinstall
```

## Remove a plugin

![Remove demo](../../demos/remove.gif)

```bash
conda self remove conda-index
```

Conda-self protects conda, conda-self, configured permanent packages, and their
dependencies from direct removal requests unless `--force` is passed. If you
try without `--force`, you will see a `PluginRemoveError`. Conda's own
transaction checks still apply with `--force`.

## Channel configuration

conda-self uses your configured channels. Use
[conda config](inv:conda:std:doc#commands/config) to add or change channels
before installing. To install plugins from a custom channel:

```bash
# Add the channel first
conda config --add channels my-channel -n base

# Then install
conda plugins install -n base my-plugin
```

Configuring the channel also makes it available to later updates. The older
`conda self install` command rejects channel-qualified package specs such as
`conda-forge::my-plugin`.

## Next steps

- {doc}`../guides/resetting-base` -- Restore base from a snapshot
- {doc}`../guides/custom-channels` -- Use custom channels for plugins
- {doc}`../reference/cli` -- Full CLI reference
