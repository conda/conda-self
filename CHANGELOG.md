[//]: # (current developments)

## 0.4.0 (2026-12-03)

### Enhancements

* Require explicit permission when `conda self update` would move base packages
  between channels, for example from `main` to `conda-forge`. Interactive runs
  ask for confirmation, defaulting to No. With `--yes`, `--json`, or other
  non-interactive runs, pass `--allow-channel-changes` to allow the update.
  (#208 via #212)
* Make `conda self update` target conda and all installed conda plugins by
  default, allowing their dependencies to update. Explicit `--all` now uses
  the same targeted update instead of updating every installed package in base.
  These updates include `conda-self` when it is installed as a conda package.
  Use the new `--conda-only` option to retain the previous default of updating
  conda and its dependencies. `--plugin` continues to target one plugin.
  The three explicit update options are mutually exclusive.

### Bug fixes

* Solve the destination environment from scratch before protecting base.
  Show version, build, and channel changes for confirmation,
  then install the approved packages and verify the destination before resetting
  base. Keep conda and its plugins in base without silently dropping user
  applications from the migration (conda/conda-self#233).
* Require an exact recovery snapshot before migration and preserve user files.
  Reject external Python packages, external editable installs, and untracked
  Python code in package directories before changing environments.
* Use the installer snapshot to keep installer-only packages out of
  base-protection migration requests, while preserving later explicit user
  requests and constraints recorded in conda's history. This prevents the
  Miniforge console shortcut from pulling a conda plugin into `default`.
  (#239 via #241)
* Prevent `conda self update` from downgrading conda or a plugin selected for update. (#205)
* Validate requested plugins before changing base and preserve JSON and quiet
  output when installing them. (#222, #229)
* Return conda's failure exit code when removing a plugin. (#229)
* Resolve `conda self update --plugin` arguments as installed conda package names
  and reject version, channel, build, and wildcard specifications. (#216)

### Deprecations

* Mark `conda self install` as pending deprecation in conda-self 0.4.0. Use
  `conda plugins install -n base PACKAGE`. The old
  command delegates plugin validation and frozen-environment permission to
  native conda. Warnings can begin in a March or September conda-self release
  after at least four months and two regular conda releases. The following
  March or September is the earliest removal window. The preceding conda-self
  release will announce the removal. (#222)

### Docs

* Isolate documentation demo installations and stop recordings when setup fails. (#192)
* Document the recording workflow and build documentation for demo-only changes. (#192)
* Separate first-use tutorials, protection and recovery guides, explanation,
  and command reference, while preserving existing documentation URLs.
* Update the documentation and recordings for native plugin installation,
  updates to conda and its plugins, and the migration preview before base
  protection.

### Other

* Require Python 3.11 or later and add support for Python 3.15. (#220 via #225)
* Require `conda >26.10.0.64` for native plugin installation into frozen base.
  Compatible development builds are available from `conda-canary/label/dev`
  before these APIs reach stable conda packages. (#229)

### Contributors

* @conda-bot
* @danyeaw
* @dependabot[bot]
* @ForgottenProgramme
* @jezdez
* @pre-commit-ci[bot]


## 0.3.0 (2026-09-22)

### Enhancements

* Bare and `--plugin` updates now use `conda install --update-deps` so conda can
  update dependencies of the requested package. (#152 via #171)

### Bug fixes

* Reuse an installed conda package when its package URL and any recorded
  checksum match the snapshot and the package does not need to be reinstalled,
  so an unavailable URL does not block the exact reset. (#150 via #177)
* Validate recorded checksums for local snapshot archives and report download,
  extraction, and package-cache lookup failures before changing the target
  environment. (#150 via #177)
* Respect `--json` and `--quiet` when reporting reset progress and completion.
  (#150 via #177)
* Reject the ambiguous `--snapshot installer` option before confirmation or
  environment changes. Explain how to migrate to `installer-exact` to restore
  the recorded conda packages or `installer-updated` to retain their currently
  installed versions without updating or installing missing packages. (#150 via #177)

### Docs

* Correct the documented reset modes, automatic fallback order, installer
  snapshot filename, and exact-reset limitations. (#150 via #177)
* Document how to generate and serve local HTML coverage reports. (#183 via #184)
* Align CLI help, errors, documentation, and recorded demos with Conda
  terminology and the existing behavior of package operations and base
  protection. (#181)
* Update package metadata and documentation links to the conda organization.

### Other

* Add `pytest-cov`, Pixi tasks for line and branch coverage, and Codecov
  uploads to the test workflow. (#183 via #184)
* Exclude local editor and agent files from source distributions.

### Contributors

* @danyeaw
* @jezdez
* @conda-bot
* @dependabot[bot]

## 0.2.1 (2026-07-22)

### Bug fixes

* Make frozen `base` environment errors explain that direct modifications are protected and point to `conda self --help` for supported commands. (#142)
* Keep `conda self update --json` output parseable and forward `--quiet` to the child conda process. (#160)

### Other

* Enable infrastructure-managed Dependabot configuration via conda/infrastructure templates. (#147)

### Contributors

* @danyeaw
* @jezdez
* @kenodegard
* @conda-bot made their first contribution in https://github.com/conda/conda-self/pull/143
* @dependabot[bot]
* @pre-commit-ci[bot]

## 0.2.0 (2026-05-06)

### Enhancements

* Add `conda self reset` to restore the base environment to its installer-provided or post-migration state. (#54, #55 via #83)
* Add `--all` flag to `conda self update` to update conda, all plugins, and all dependencies. (#37 via #79, #80 via #84)
* Add `--yes` support to `conda self remove` and `conda self update` subcommands. (#108)
* Add support for removing non-essential plugins with `conda self remove`, including a `--force` flag to override permanent package protection. (#95, #127)
* Register `base-protection` health check for `conda doctor --fix`. (#88)
* Add configurable `self_permanent_packages` setting. (#116)
* Reject channel specs in `conda self install` (use `.condarc` instead). (#118)
* Split `--snapshot installer` into `installer-exact` and `installer-updated`. Auto-fallback prefers `installer-updated` and no longer downgrades installer-provided packages like `mamba` in Miniforge installs. (#121)
* Build canary packages on merge to `main`. (#90)

### Bug fixes

* Fix `conda self install` bypassing frozen environment protection. (#119)
* Fix `SpecsAreNotPlugins` error for wheel-based conda plugins. (#106)
* Fix missing `context` import in `query.py`. (#128)

### Docs

* Overhaul documentation with [Diátaxis](https://diataxis.fr) structure (tutorials, how-to guides, reference, explanation). (#120)
* Add 6 [VHS](https://github.com/charmbracelet/vhs) terminal demos: quickstart, install-plugin, base-protection, update, remove, reset. (#120)
* Document custom channel configuration for plugin install. (#117)
* Document how to unprotect the base environment. (#115)

### Other

* Remove `conda migrate` subcommand. (#91)
* Bump minimum Python version to 3.10. (#82)
* Add Python 3.14 to test matrix. (#109)
* Speed up test suite with session-scoped environments. (#129)
* Require conda 25.5.0+. (#63)

### Contributors

* @jezdez
* @kenodegard
* @marcoesters

## 0.1.1 (2025-07-21)

### Bug fixes

* Fix `conda self protect` and `conda self remove` help text. (#17)

### Contributors

* @kenodegard

## 0.1.0 (2025-07-17)

Initial release:

```
$ conda self -h
usage: conda self [-V] [-h] {install,protect,remove,reset,update} ...
Manage your conda 'base' environment safely.

options:
  -V, --version         Show the 'conda-self' version number and exit.
  -h, --help            Show this help message and exit.

subcommands:
  {install,protect,remove,reset,update}
    install             Add conda plugins to the 'base' environment.
    protect             Remove conda plugins from the 'base' environment.
    remove              Protect 'base' environment from any further modifications
    reset               Reset 'base' environment to essential packages only.
    update              Update 'conda' and/or its plugins in the 'base' environment.
```

### Contributors

* @jaimergp
* @soapy1
