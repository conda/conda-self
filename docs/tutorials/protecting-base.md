# Protecting your base environment

This tutorial walks through setting up base environment protection
from scratch and understanding what happens at each step.

## Before you start

Verify conda-self is available (install with `conda install -n base conda-self`):

```bash
conda self --version
```

## Check current status

First, see if base is already protected with [conda doctor](inv:conda:std:doc#commands/doctor):

```bash
conda doctor -n base base-protection
```

If base is not protected, you will see a message indicating that the
health check found an issue.

## Enable protection

![Base protection demo](../../demos/base-protection.gif)

Run the fix:

```bash
conda doctor -n base base-protection --fix
```

The command uses your configured conda solver to plan a fresh `default`
environment for your user packages. It starts with your conda package requests
from history and fills missing history from installed top-level user packages.
Dependencies shared with conda are included when your user packages need them.
Dependencies used only by conda or its plugins are not requested independently.

Before confirmation, the command shows both final package sets and any version,
build, or channel changes, including in quiet mode. Versions in `default` can
differ from those currently in base. The preview also shows whether an existing
`default` will be replaced and how default activation will change. The existing
environment is preserved until you confirm its replacement.

An application that depends on conda or one of its plugins stays in the user
request list. Migration stops if the solver's proposal omits a selected user
package or includes conda or a known conda plugin. Resolve that application's
requirements before retrying. The prepared environment is checked again for
conda plugins before base is reset, including plugins introduced by new packages.

To inspect the plan without changing environments:

```bash
conda doctor -n base base-protection --fix --dry-run
```

After confirmation, these steps run:

### Step 1: Save a snapshot

conda-self saves a snapshot of base in conda's explicit format to
`conda-meta/base-protection-state.explicit.txt`. The file contains an
`@EXPLICIT` marker followed by the complete URL for each conda package in the
environment before the reset, enabling exact restoration later. Migration stops
before making changes if this recovery snapshot cannot be prepared.

### Step 2: Prepare default

The approved package choices are installed in `default` without another solve.
User files are preserved alongside the conda packages. The resulting packages
and user files are checked against the plan before base is reset. If destination
preparation fails, base remains unchanged.

### Step 3: Reset base

Base retains conda, conda-self, all detected conda plugins, configured permanent
packages, and installed conda packages named in the installer snapshot when that
file exists. Their current dependencies are retained as well. Other conda
packages are removed according to the plan.

### Step 4: Mark base as frozen

The `conda-meta/frozen` environment marker file is written, marking base as
frozen. Regular conda commands refuse to modify it unless `--override-frozen`
is passed. `conda self update` and `conda self remove` pass that option to
conda. For plugin installation, see {doc}`managing-plugins`.

Default activation is then set to the prepared `default` environment.

## Verify protection

Run the health check again:

```bash
conda doctor -n base base-protection
```

It should now report that base is protected.

Try installing a regular package into base:

```bash
conda install -n base numpy
```

This will fail with a frozen environment error. That is the expected
behavior.

## Use the default environment

The user packages installed from the approved plan are in `default`:

```bash
conda activate default
python -c "import numpy; print(numpy.__version__)"
```

## Supported packages and user files

This migration supports conda-managed packages. It stops before changing
environments if it finds external Python packages, external editable installations,
or untracked Python code in package directories. External `.pth` and `.egg-link`
import redirects are also unsupported. Move these installations to a separate
environment or replace them with conda packages before retrying.

Ordinary user files are preserved. Migration also stops if package metadata
cannot be read, or if source packages or user files change after planning.

## Recovery

If protection fails after resetting base, keep the prepared `default`
environment and recovery snapshot. Restore base with
`conda self reset --snapshot base-protection` before retrying. If base was
frozen successfully but activation configuration failed, finish with
`conda config --set default_activation_env default`.

## Existing protected installations

This command continues to skip an already protected base. It does not clean up
`default` environments created by earlier migrations.

## Next steps

- {doc}`managing-plugins` -- Install plugins safely in the protected base
- {doc}`../guides/resetting-base` -- Restore base from a snapshot
- {doc}`../reference/cli` -- Full CLI reference
