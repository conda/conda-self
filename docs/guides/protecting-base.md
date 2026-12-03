# Protect your base environment

Use this guide when you want to keep conda separate from packages you have
installed for your work. Protection prepares an environment named `default`
for your user packages and makes ordinary conda commands refuse changes to base.

You can create environments and use Python without enabling protection.
For the reasoning behind it, see {doc}`../motivation`.

## Check before making changes

You need Python 3.11 or later and conda 26.11.0 or later, or a supported
development build from the [contributor setup](https://github.com/conda/conda-self/blob/main/CONTRIBUTING.md#with-conda-only).
Conda-self must be installed in base. Check that the command is available,
list existing environments, and check protection:

```bash
conda self --version
conda env list
conda doctor -n base base-protection
```

If base is already protected, the fix skips it. It does not change `default`
environments created by earlier migrations.

Automatic migration supports packages managed by conda. It stops before changing
your environments if it finds Python packages or code installed outside conda,
such as with pip or for local development. Missing or unreadable package
information also stops migration.

You can leave base unchanged and use a separate environment for your work.
Follow {doc}`../quickstart` to create one, then install the packages you need and
check that your work runs there.

:::{warning}
Protection uses an environment named `default`. If that environment already
exists, accepting "Remove and recreate?" deletes it and installs the approved
package set in its place. The two environments are not merged. An existing
directory that is not a conda environment also requires confirmation before
its contents are removed.

Cancel if you need to keep the existing destination. Preserve it under another
name first, following conda's
[environment-management guide](inv:conda:std:doc#user-guide/tasks/manage-environments).
The existing destination remains unchanged until you confirm its replacement.
:::

Keep your usual backups of project files and external data. The migration
preserves ordinary user files from base, but does not back up files elsewhere
on your machine.

## Preview the migration

Inspect the plan without changing environments or writing a snapshot:

```bash
conda doctor -n base base-protection --fix --dry-run
```

Your configured conda solver plans a fresh `default` environment. User package
requests come from conda's history, with missing history filled from installed
top-level user packages. Dependencies shared with conda are included when your
user packages need them. Dependencies used only by conda or its plugins are not
requested independently.

Packages supplied by the installer stay in base. When the installer snapshot
and original installer history are available, those initial requests are left
out of `default`. Later explicit requests recorded in conda's history are
preserved. For example, a recorded `six=1.16.0` request still selects that
version for `default`, even if the installer supplied `six`. Conda may not
record an install that makes no package changes, so those requests cannot be
recovered during migration.

The preview shows the final package sets for base and `default`, including
version, build, and channel changes. Versions in `default` can differ from
those currently in base. The plan also shows packages removed from both
environments, whether an existing destination will be replaced, and the new
default activation target. It is shown even with `--quiet`.

An application that depends on conda or a conda plugin stays in the user request
list. Migration stops if the solver's proposal omits a selected user package or
includes conda or a known conda plugin. Resolve the application's requirements
before retrying.

## Enable protection

Run the fix and review the plan before accepting confirmation:

```bash
conda doctor -n base base-protection --fix
```

After confirmation, conda-self:

1. Saves a recovery snapshot of base in conda's explicit format. Migration stops
   before changing environments if this snapshot cannot be prepared.
2. Installs the approved package choices in `default` without another solve and
   copies ordinary user files from base. It checks the packages and copied files
   before resetting base. This includes checking for conda plugins introduced by
   newly installed packages.
3. Removes unretained conda packages from base. It keeps conda, conda-self, all
   detected conda plugins, configured permanent packages, installed packages named
   in an available installer snapshot, and their current dependencies.
4. Marks base as frozen.
5. Sets `default_activation_env` in your user configuration to the prepared
   environment's path, replacing any previous value while preserving unrelated
   settings.

If destination preparation fails, base's packages remain unchanged. Migration
also stops if source packages or user files change after planning.

The demo starts with NumPy already installed in base.

![Review the migration, protect base, and run NumPy in default](../../demos/base-protection.gif)

{download}`Watch the MP4 recording <../../demos/base-protection.mp4>`.

## Continue your work

Activate the prepared environment in your current shell:

```bash
conda activate default
```

Check a package you used before protection. For the NumPy example:

```bash
python -c "import numpy; print(numpy.__version__)"
```

The stored default activation target now points to `default`. Whether a new
shell automatically activates it also depends on conda's `auto_activate`
setting. The configuration change does not switch an already-running shell
or change an editor or notebook's selected Python interpreter. Select the
prepared environment there explicitly if necessary.

## Verify protection

```bash
conda doctor -n base base-protection
```

The health check should report that base is protected. Ordinary conda install,
update, and remove commands targeting base now fail with a frozen-environment
error.

## Install packages after protection

Install working packages in `default` or another project environment. For
conda plugins, see {doc}`../tutorials/managing-plugins`. For deliberate
protection bypasses, see {ref}`overriding-base-protection`.

## Recover after a failure

The pre-protection snapshot is saved as
`conda-meta/base-protection-state.explicit.txt` in base. It records the conda
package URLs needed for an exact reset.

If protection fails after resetting base, keep the prepared `default`
environment and recovery snapshot. Review {doc}`resetting-base`, then restore
base before retrying protection:

```bash
conda self reset --snapshot base-protection --dry-run
conda self reset --snapshot base-protection
```

If base was frozen successfully but activation configuration failed, finish
with:

```bash
conda config --set default_activation_env default
```
