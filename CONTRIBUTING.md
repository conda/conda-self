# How to Contribute

## With `pixi`

1. Make sure `pixi` and `git` are installed. [Instructions for `pixi`](https://pixi.sh/latest/installation/).
2. Clone this repository.
```
git clone https://github.com/conda/conda-self
```
3. Change to that directory.
```
cd conda-self
```

Use a separate conda environment for trying commands so they do not change
Pixi's development environment.

1. Create a demo environment with a compatible conda canary and `conda-pypi`.
```
pixi run -e dev conda create -p .pixi/envs/demo --override-channels -c conda-forge "conda-canary/label/dev::conda>26.10.0.64" conda-pypi
```
2. If your shell is initialized for conda, activate the environment.
```
conda activate .pixi/envs/demo
```
Otherwise, prefix the commands in steps 3 and 4 with
`pixi run -e dev conda run -p .pixi/envs/demo`.

3. Install the checkout as an editable conda package.
```
python -m conda pypi install --editable . --yes
```
4. Play with `python -m conda self`.
   1. `python -m conda self --help`
   2. `python -m conda self update`
   3. `python -m conda self install conda-rich`
   4. `python -m conda self remove conda-rich`

The Pixi environments install conda from `conda-canary/label/dev` and use
`conda-forge` for the other dependencies. The conda dependency names its channel
explicitly so Pixi can select the canary with strict channel priority.
`conda-pypi` installs the editable checkout with conda package records.

The package build uses `conda-forge` and `conda-canary/label/dev` to resolve the
recipe's conda requirement. Flexible channel priority lets it select a compatible
conda canary while preferring conda-forge for the other dependencies. It does not
need a local conda source build.

### Included Tasks

1. `pixi run test` to run the tests. Choose your desired Python version by picking the adequate environment.
2. `pixi run lint` to run the pre-commit linters and formatters.
3. `pixi run docs` to build the docs and `pixi run serve` to serve them in your browser.

### Recording documentation demos

The recordings use [VHS](https://github.com/charmbracelet/vhs), `ffmpeg`,
`ffprobe`, and the JetBrains Mono font. Install these tools before recording.
The terminal appearance is shared through `demos/_settings.tape`.

Record one scenario or all scenarios from the repository root:

```bash
pixi run demos quickstart
pixi run demos
```

Each tape sources `demos/_setup.sh`, which creates and cleans up an isolated
temporary Miniforge installation. Setup installs a compatible conda canary and
the current checkout.
Do not source the setup script in a working shell. Keep
setup hidden in recordings, but keep the demonstrated commands and their
prerequisites on the corresponding page.

When updating a scenario, keep the page, tape, and generated media in the same
change. Updated tapes should emit both `demos/<name>.gif` and
`demos/<name>.mp4`. Keep copyable commands and expected outcomes beside the
recording, so readers do not have to play it to follow the instructions.

Watch each recording before submitting it. Check that its commands match the
page, confirmations and results are readable, and it contains only synthetic
environment names and public channels. Never record private paths, credentials,
or personal configuration. A successful VHS run does not prove the recorded
commands succeeded.

### Test coverage

Tests collect line and branch coverage for `conda_self`, including Python
subprocesses, and write `coverage.xml` for Codecov.
To run the tests and generate an HTML report in `htmlcov/`:

```bash
pixi run -e test-py311 coverage
```

To generate the report and serve it locally:

```bash
pixi run -e test-py311 coverage-serve
```

Open the URL printed by the server and press `Ctrl+C` to stop it. The server
listens on `127.0.0.1` and chooses an available port. Replace `test-py311` with
another test environment to use a different Python version.

The test workflow uploads coverage from each matrix job to Codecov. As in
conda, project and patch coverage checks are informational, and Codecov bot
comments are disabled.

## With `conda` only

This setup uses the same conda canary channel as Pixi and supports Python
3.11 through 3.15. The project requires `conda >26.10.0.64` for native plugin
installation into frozen base.

1. Fork and clone this repository.
```
git clone https://github.com/conda/conda-self
```
2. Change to that directory.
```
cd conda-self
```

3. Create an environment with a compatible conda canary and `conda-pypi`.
```
conda create -n conda-self-dev --override-channels -c conda-forge "python>=3.11" "conda-canary/label/dev::conda>26.10.0.64" conda-pypi
```
4. Activate the environment.
```
conda activate conda-self-dev
```
5. Install the checkout as an editable conda package.
```
python -m conda pypi install --editable . --yes
```
6. Play with `python -m conda self`
   1. `python -m conda self --help`
   2. `python -m conda self install conda-rich`
   3. `python -m conda self update`
   4. `python -m conda self remove conda-rich`
