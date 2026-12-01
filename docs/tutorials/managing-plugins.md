# Managing plugins

In this tutorial, you will add a command to conda, use it, and remove it again.
The example is [conda-spawn](https://conda.github.io/conda-spawn/), which opens
a child shell in a conda environment. It is an optional convenience for working
in another environment.

## Before you start

You need Python 3.11 or later and conda 26.11.0 or later, or a supported
development build from the [contributor setup](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only).
Install conda-self in base for the update and remove steps, and configure
channels providing conda-spawn. Base may be protected or unprotected.

Use the `self-demo` environment from the {doc}`../quickstart` tutorial. If you
are starting here, create it with Python and accept the proposed installation:

```bash
conda create --name self-demo python
```

If you already have an unrelated environment with that name, choose an unused
name and substitute it throughout. For channel setup, see
{doc}`../guides/custom-channels`.

## Install and use an extension

Install conda-spawn into base. The explicit environment name targets base even
when another environment is active:

```bash
conda plugins install -n base conda-spawn
```

Conda verifies that the requested package provides a plugin before installing
it. If base is frozen, conda asks whether to override the freeze for this plugin
installation. Press Enter to decline. Accepting the freeze override is separate
from accepting the proposed package changes. Review those changes before
proceeding. See the {doc}`../reference/cli` for prompt and non-interactive usage
details.

You now have a new `conda spawn` command.

![Install conda-spawn and open a shell in self-demo](../../demos/install-plugin.gif)

{download}`Watch the MP4 recording <../../demos/install-plugin.mp4>`.

Open a child shell in your working environment:

```bash
conda spawn self-demo
```

Your prompt normally shows `(self-demo)`. In that shell, check Python:

```bash
python --version
```

The version is the Python installed in `self-demo`. Leave the child shell to
return to your original shell:

```bash
exit
```

## Update the plugin

Back in your original shell, request an update to this plugin:

```bash
conda self update --plugin conda-spawn
```

Review and accept any proposed changes. If the plugin is already current,
conda reports that the requested packages are already installed. An update
that moves packages to another channel requires separate permission.

This operation targets the plugin and its dependencies in base. The Python
installation in `self-demo` is unchanged.

To update conda and all installed conda plugins together, use the default:

```bash
conda self update
```

`--all` explicitly requests the same behavior. Dependencies can also change,
but unrelated packages in base are not update targets. Use `--conda-only` to
update conda and its dependencies without targeting all plugins.

![Update conda and its installed plugins](../../demos/update.gif)

{download}`Watch the MP4 recording <../../demos/update.mp4>`.

## Remove the extension, keep your environment

When you no longer want the added command, remove its plugin:

```bash
conda self remove conda-spawn
```

Review and accept the removal. The `conda spawn` command is no longer available,
but your working environment still exists. Use ordinary conda to run Python:

```bash
conda run -n self-demo python --version
```

![Remove conda-spawn and verify Python still runs in self-demo](../../demos/remove.gif)

{download}`Watch the MP4 recording <../../demos/remove.mp4>`.

For multiple-plugin operations, update scope, force flags, validation failures,
and protected-package removal rules, use the {doc}`../reference/cli`.
For the reasoning behind the distinction, see {doc}`../motivation`.
