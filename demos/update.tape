Source demos/_settings.tape
Env TMPDIR "/tmp"

Output demos/update.gif
Output demos/update.mp4

Hide
Type `source demos/_setup.sh`
Enter
Wait /\$\s*$/
Type `conda plugins install -n base --yes conda-spawn > "$DEMO_ROOT/prepare.log" 2>&1 || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Update conda and all installed conda plugins"
Enter
Type@60ms "conda self update --yes"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `test "$?" -eq 0 || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Select one plugin for an update"
Enter
Type@60ms "conda self update --plugin conda-spawn --yes"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `test "$?" -eq 0 && conda spawn --help > "$DEMO_ROOT/plugin.log" || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Check the installed plugin version"
Enter
Type@60ms "conda list -n base conda-spawn"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type "exit"
Enter
Sleep 1s
