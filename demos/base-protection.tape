Source demos/_settings.tape

Output demos/base-protection.gif
Output demos/base-protection.mp4

Env TMPDIR "/tmp"

Hide
Type `source demos/_setup.sh`
Enter
Wait /\$\s*$/
Type `DEMO_NATIVE_VERSION="$(python -c 'import conda; print(conda.__version__)')"`
Enter
Wait /\$\s*$/
Type `conda install --yes --quiet "conda>=$DEMO_NATIVE_VERSION" numpy > "$DEMO_ROOT/user-package-setup.log" 2>&1 || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Check if your base environment is protected"
Enter
Sleep 500ms

Type@80ms "conda doctor -n base base-protection"
Enter
Wait /\$\s*$/
Sleep 3s

Type "# Review the migration plan before protecting base"
Enter
Sleep 500ms

Type@80ms "conda doctor -n base base-protection --fix"
Enter
Wait /Proceed.*\[n\]/
Sleep 3s
Type "y"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `test "$?" -eq 0 || exit 1`
Enter
Wait /\$\s*$/
Type `python -c "from pathlib import Path; import sys; assert (Path(sys.prefix) / 'conda-meta' / 'frozen').is_file()" || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Verify protection status"
Enter
Sleep 500ms

Type@80ms "conda doctor -n base base-protection"
Enter
Wait /\$\s*$/
Sleep 3s

Type "# Use the migrated user packages in default"
Enter
Type@80ms "conda activate default"
Enter
Wait /\$\s*$/
Type@80ms `python -c "import numpy; print(numpy.__version__)"`
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `test "$?" -eq 0 || exit 1`
Enter
Wait /\$\s*$/
Type `conda config --show default_activation_env --json | python -c 'import json, os, sys; assert json.load(sys.stdin)["default_activation_env"] == os.environ["CONDA_PREFIX"]' || exit 1`
Enter
Wait /\$\s*$/
Type "exit"
Enter
Sleep 1s
