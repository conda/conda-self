Source demos/_settings.tape
Env TMPDIR "/tmp"
Env SHELL "/bin/bash"

Output demos/install-plugin.gif
Output demos/install-plugin.mp4

Hide
Type `source demos/_setup.sh`
Enter
Wait /\$\s*$/
Type `conda create --name self-demo python --yes > "$DEMO_ROOT/prepare.log" 2>&1 || exit 1`
Enter
Wait /\$\s*$/
Type `printf 'PS1=%q\n' "$PS1" > "$HOME/.bash_profile"`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Install a plugin for conda"
Enter
Type@60ms "conda plugins install -n base conda-spawn"
Enter
Wait /Proceed/
Sleep 2s
Type "y"
Enter
Wait /\$\s*$/
Sleep 2s

Hide
Type "clear"
Enter
Wait /\$\s*$/
Show
Type "# Open a child shell in your working environment"
Enter
Type@60ms "conda spawn self-demo"
Enter
Wait /\(self-demo\).*\$$/
Type@60ms "python --version"
Enter
Wait /\$\s*$/
Sleep 2s
Type "# Return to the original shell"
Enter
Type@60ms "exit"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `conda run -n self-demo python --version > "$DEMO_ROOT/python.log" && conda spawn --help > "$DEMO_ROOT/plugin.log" || exit 1`
Enter
Wait /\$\s*$/
Type "exit"
Enter
Sleep 1s
