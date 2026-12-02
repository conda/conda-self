# Understanding conda-self

## Conda and conda-self

Conda manages the software environments you use for coursework and projects.
Conda-self helps you maintain conda itself. The name `conda self` means
"conda managing itself."

You do not need conda-self to install Python or create an environment. If you
are new to conda, start with its
[getting-started guide](inv:conda:std:doc#user-guide/getting-started).

## Base and your working environments

Conda is installed in a special environment called `base`, together with the
packages it needs to run. Your project can have its own environment containing
Python and any packages your work requires, such as NumPy or pandas.

Keeping these environments separate lets you change your project's packages
without changing conda's dependencies. You can use conda while a project
environment is active. You do not have to return to base to manage another
environment or to run `conda self update`.

| Your goal | Command and target |
| --- | --- |
| Install a package for your work | `conda install numpy` in your active project environment |
| Update conda and its plugins | `conda self update`, which targets the conda installation in base |
| Add an extension to conda | `conda plugins install -n base conda-spawn`, which installs into base |

Use `conda self update --conda-only` to update conda without targeting all its
plugins. The native `conda plugins install` command checks that the requested
packages provide conda plugins. Use ordinary `conda install` for packages your
Python code imports.

## What is a plugin?

A plugin adds capabilities to conda. For example, conda-spawn adds the
`conda spawn` command for opening a shell in an environment. Other plugins
provide solvers, authentication, or environment-file formats.

A plugin must be installed alongside conda to be discovered. Installing a
plugin in a project environment does not extend the conda executable in base.
Conda and its extensions still need maintenance even when you keep all your
project packages elsewhere.

The {doc}`tutorials/managing-plugins` tutorial demonstrates an extension you
can use. Plugin authors can read conda's
[plugin development guide](inv:conda:std:doc#dev-guide/plugins/index).

## Why protect base?

Installing project packages in base can introduce dependencies that conflict
with conda's own requirements. A damaged conda installation can also be unable
to run the commands needed to repair it.

Base protection makes ordinary conda commands refuse to change base. Conda-self
provides explicit commands for the maintenance operations that still belong
there. This turns advice about keeping environments separate into a safeguard
against accidental changes.

Protection is optional. Conda-self's installation, update, and removal commands
also work without it. Protection does not stop programs such as pip or a file
editor from modifying base.

## If you already work in base

Adopting conda-self does not by itself move your packages or protect base.
Enabling protection is a separate operation.

Protection asks your configured conda solver to prepare a fresh environment
named `default` for your user applications. It shows the proposed packages and
any version, build, or channel changes before asking for confirmation. The
new environment can use different package versions from base. Applications
that depend on conda or a plugin stay in the requests. Migration rejects a
proposal that omits an application or includes conda or a known plugin in
`default`.

After confirmation, conda-self saves a recovery snapshot, prepares and checks
`default`, then reduces base to conda, its plugins, and the other packages
needed to maintain the installation. It preserves ordinary user files. This
version requires Python packages to be tracked by conda. Pip-installed
packages, external editable installations, and untracked Python code in
package directories stop migration before environment changes.

Two other effects are part of the confirmation:

- If an environment named `default` already exists, accepting its replacement
  deletes and recreates it. Protection does not merge environments.
- Protection changes conda's `default_activation_env` setting to the new
  environment's path. This replaces any previous value in your user
  configuration. Your current shell still needs explicit activation, and
  editors or notebooks may need their Python environment reselected.

Read {doc}`guides/protecting-base` for the procedure and its prerequisites.

## Recovery is a separate task

Conda-self saves an exact snapshot of base's conda packages before migration.
Protection stops if this snapshot cannot be prepared. The snapshot records
package URLs and any available checksums. It does not back up your project
files or the complete state of your machine.

An exact reset can downgrade packages and remove plugins not recorded in the
snapshot, including conda-self. It requires conda to still be runnable and the
required packages to be available. See {doc}`guides/resetting-base` before
choosing a reset mode.

For implementation choices, see {doc}`features`.
