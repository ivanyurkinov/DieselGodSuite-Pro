#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "[1/4] Installing system dependencies..."
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip can-utils libxcb-cursor0
echo "[2/4] Setting up Python virtual environment..."
python3 -m venv "$HOME/can-env"
"$HOME/can-env/bin/pip" install -r "$DIR/requirements.txt"
echo "[3/4] Configuring CANable USB permissions..."
sudo usermod -aG dialout "$USER"
chmod +x "$DIR/launch.sh"
echo "[4/4] Creating Desktop & Applications shortcuts..."
mkdir -p "$HOME/.local/share/applications" "$HOME/Desktop"
printf "[Desktop Entry]\nType=Application\nName=DieselGodSuite Pro\nExec=%s/launch.sh\nIcon=%s/icon.svg\nTerminal=false\nCategories=Utility;\n" "$DIR" "$DIR" > "$HOME/.local/share/applications/DieselGodSuite.desktop"
cp "$HOME/.local/share/applications/DieselGodSuite.desktop" "$HOME/Desktop/" && chmod +x "$HOME/Desktop/DieselGodSuite.desktop"
echo "[DONE] Log out/in once for USB permissions, then run DieselGodSuite Pro!"
