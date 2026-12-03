# How conda-self works

This page explains the implementation choices behind conda-self. For the
distinction between conda, project environments, and plugins, start with
{doc}`motivation`. Exact command behaviour is documented in {doc}`reference/cli`.

## Base environment protection

Protection uses your configured conda solver to plan a fresh `default`
environment from your installed user package requests. Conda's history supplies
the requests. When history is missing, conda-self infers top-level user packages
from the installed dependencies. Applications that depend on conda or a plugin
remain requested, so they cannot silently disappear from the plan.

When `conda-meta/initial-state.explicit.txt` matches the original installer
history entry, the installer's requests are excluded. Later explicit requests
recorded in conda's history are preserved, including version constraints on
installer-provided packages.
Installer packages and their current dependencies are not inferred as user
requests. If the original installer history cannot be identified, existing
recorded requests are kept.

The preview shows both final package sets and version, build, and channel
changes. Default's versions can differ from base. After confirmation,
conda-self saves an exact recovery snapshot of base, installs the approved
package choices without another solve, and preserves ordinary user files.
It checks the prepared environment before resetting base. A missing requested
application, an unexpected conda plugin, or a failed snapshot stops migration.

Base retains conda, conda-self, installed plugins, configured permanent
packages, installed packages named in an available installer snapshot, and
their current dependencies. Once `default` is ready and base has been reset,
protection freezes base and changes conda's default activation target to the
new environment's path.

This version supports Python packages tracked by conda. External packages,
external editable installations, and untracked Python code in package
directories stop migration before environment changes. They need a separate
environment setup.

Freezing uses conda's existing environment protection mechanism. Ordinary
conda commands refuse modifications, and the marker's message points readers
to `conda self --help`. Explicit overrides remain possible. Programs that do
not use conda's checks can still modify files.

See {doc}`guides/protecting-base` for the procedure and
{doc}`configuration` for settings and snapshot files.

## Package operations and conda's checks

Conda-self requires conda's native plugin APIs. See the {doc}`reference/cli`
for supported versions.
`conda self install` delegates to `conda plugins install` and is pending
deprecation. Native conda handles plugin validation and frozen-environment
permission for installation. Accepting the usual package prompt with `--yes`
does not grant permission to modify a frozen base.

`conda self update` and `conda self remove` run conda subprocesses targeting
the installation running conda, independently of an active project environment.
They pass `--override-frozen` for these maintenance operations. Conda's other
transaction checks, dependency resolution, channel settings, and reporting
still apply.

Bare `conda self update` and `--all` target conda and all installed conda
plugins, including conda-self when installed as a conda package. They do not
target unrelated packages in base. `--conda-only` targets conda, and `--plugin`
targets one installed plugin. Dependencies can change in every mode.

## Plugin validation

`conda plugins install` checks that the requested packages provide plugins
before changing the environment. The pending-deprecation `conda self install`
command uses the same validation. Native conda reads package metadata, so
third-party plugins do not need to appear in a conda-self allowlist.

## Snapshots and reset

Snapshots use conda's explicit format, containing complete package URLs and
an `@EXPLICIT` marker. Exact reset modes restore the recorded conda package
set without asking the solver to choose new versions. They can reuse matching
installed packages or retrieve required packages from caches and recorded URLs.

The other reset modes retain selected installed packages. In particular,
`installer-updated` does not update anything or install missing packages. It
retains installed versions of installer packages, together with conda,
conda-self, plugins, permanent packages, and their dependencies.

Automatic mode selection avoids an exact installer reset because it may
downgrade packages. Exact modes may also remove plugins or permanent packages
absent from their snapshot. The {doc}`guides/resetting-base` guide helps choose
the appropriate operation. {doc}`reference/cli` describes mode selection and
failure behaviour.

## Channel configuration

Configuring channels makes them available to future plugin installations and
updates. The legacy `conda self install` command rejects channel-qualified
specs such as `conda-forge::my-plugin` because that one-time channel choice
would not configure later updates. The native `conda plugins install` command
accepts channel-qualified specs.

`conda self update` checks the proposed transaction for channel changes and
asks for separate confirmation. Non-interactive updates need an explicit
`--allow-channel-changes` flag to permit them. See {doc}`reference/cli` for the
confirmation rules and {doc}`guides/custom-channels` for channel configuration.

## Health check integration

Base protection is registered with `conda doctor`, alongside other environment
health checks. This reuses conda's inspection and repair workflow.
