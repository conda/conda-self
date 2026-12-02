Source demos/_settings.tape

Output demos/update.gif
Output demos/update.mp4

Env TMPDIR "/tmp"

Hide
Type `source demos/_setup.sh`
Enter
Wait /\$\s*$/
# Keep the native runtime while preparing a previous plugin version.
Type `DEMO_NATIVE_VERSION="$(python -c 'import conda; print(conda.__version__)')"`
Enter
Wait /\$\s*$/
Type `conda install --yes --quiet "conda>=$DEMO_NATIVE_VERSION" conda-index=0.12.1 > "$DEMO_ROOT/plugin-setup.log" 2>&1 || exit 1`
Enter
Wait /\$\s*$/
Type `python -c "import conda,sys; assert conda.__version__ == sys.argv[1]" "$DEMO_NATIVE_VERSION" || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Update conda and all installed conda plugins"
Enter
Sleep 500ms

Type@80ms "conda self update --yes"
Enter
Wait /\$\s*$/
Sleep 3s

Hide
Type `test "$?" -eq 0 || exit 1`
Enter
Wait /\$\s*$/
Type `python -c "from conda.core.prefix_data import PrefixData; from conda.models.version import VersionOrder; import sys; assert VersionOrder(PrefixData(sys.prefix).get('conda-index').version) > VersionOrder('0.12.1')" || exit 1`
Enter
Wait /\$\s*$/
Type "clear"
Enter
Wait /\$\s*$/
Show

Type "# Verify that conda-index was updated"
Enter
Type@80ms "conda list conda-index"
Enter
Wait /\$\s*$/
Sleep 3s
