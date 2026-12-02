# conda-self

Maintain conda itself, separately from the Python and packages you use for
your work.

Conda-self provides commands for updating conda and managing its extensions,
called plugins. It also helps protect the `base` environment where conda is
installed from accidental changes.

You do not need conda-self to create an environment or start using Python.
New to conda? Start with
[conda's getting-started guide](https://docs.conda.io/projects/conda/en/stable/user-guide/getting-started.html).

## Install

Use Python 3.11 or later and conda 26.11.0 or later, or a supported
[development build](./CONTRIBUTING.md#with-conda-only). Install conda-self
from a configured channel that provides it:

```bash
conda plugins install -n base conda-self
conda self --help
```

Installing conda-self does not automatically protect base or move existing
packages. Protection is a separate operation.

## Update conda and its plugins

You can maintain conda while a project environment is active:

```bash
conda self update --dry-run
conda self update
```

These commands update conda and its installed plugins in base, allowing their
dependencies to update too. They leave the packages in your active project
environment unchanged. Use `conda install` for project packages and
`conda plugins install -n base` for conda plugins.

## Documentation

- [Quick start](https://conda.github.io/conda-self/quickstart/): learn to keep project packages separate from conda maintenance.
- [Understanding conda-self](https://conda.github.io/conda-self/motivation/): base environments, plugins, and why protection exists.
- [Protecting base](https://conda.github.io/conda-self/guides/protecting-base/): understand the changes before migrating existing work.
- [CLI reference](https://conda.github.io/conda-self/reference/cli/) and [configuration](https://conda.github.io/conda-self/configuration/): command options, settings, and limitations.
- [Resetting base](https://conda.github.io/conda-self/guides/resetting-base/): choose a recovery operation deliberately.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md), including how to record the VHS demos.
