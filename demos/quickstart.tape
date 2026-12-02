Source demos/_settings.tape
Env TMPDIR "/tmp"

Output demos/quickstart.gif
Output demos/quickstart.mp4

Hide
Type `source demos/_setup.sh`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# A working environment for Python"
Enter
Type@60ms "conda create --name self-demo python"
Enter
Wait /Proceed/
Sleep 1s
Enter
Wait /\$\s*$/
Type@60ms "conda activate self-demo"
Enter
Wait /\$\s*$/
Sleep 1s

Type "# Install a package for your work"
Enter
Type@60ms "conda install numpy"
Enter
Wait /Proceed/
Sleep 1s
Enter
Wait /\$\s*$/
Hide
Type "clear"
Enter
Wait /\$\s*$/
Show
Type@60ms `python -c "import numpy; print(numpy.__version__)"`
Enter
Wait /\$\s*$/
Sleep 2s

Hide
Type `conda list -n self-demo --explicit > "$DEMO_ROOT/before.txt"`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Preview updates to conda and its plugins"
Enter
Type@60ms "conda self update --dry-run"
Enter
Wait /\$\s*$/
Sleep 2s
Type@60ms "conda self update --yes"
Enter
Wait /\$\s*$/
Sleep 2s

Hide
Type `test "$?" -eq 0 || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show
Type "# Your working environment is unchanged"
Enter
Type@60ms `python -c "import numpy; print(numpy.__version__)"`
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `conda list -n self-demo --explicit > "$DEMO_ROOT/after.txt" && diff "$DEMO_ROOT/before.txt" "$DEMO_ROOT/after.txt" || exit 1`
Enter
Wait /\$\s*$/
Type "exit"
Enter
Sleep 1s
