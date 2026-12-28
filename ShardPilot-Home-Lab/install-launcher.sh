#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 - <<'PY'
from pathlib import Path
import os
base=Path.cwd()
out=Path.home()/".local/share/applications/shardpilot-home-lab.desktop"
out.parent.mkdir(parents=True,exist_ok=True)
# Quote per desktop entry Exec argument rules.
def quote(s):
    return '"' + str(s).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%') + '"'
out.write_text("[Desktop Entry]\nType=Application\nName=ShardPilot Home Lab\nComment=Start the lab in your browser (offline)\nTerminal=true\nExec=/bin/bash "+quote(base/"start.sh")+"\nIcon=utilities-system-monitor\nCategories=Development;\n")
out.chmod(0o755)
print("Installed ShardPilot Home Lab in your desktop application menu.")
PY
