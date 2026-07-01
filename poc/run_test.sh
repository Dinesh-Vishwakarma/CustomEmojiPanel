#!/usr/bin/env bash
# run_test.sh: Automate the nested session test for the D-Bus bridge and GTK4 client

export MUTTER_DEBUG_DUMMY_MODE_SPECS=1024x768
export WAYLAND_DISPLAY=wayland-test-1

echo "[Test] Starting nested GNOME Shell on Wayland ($WAYLAND_DISPLAY)..."
gnome-shell --wayland-display=$WAYLAND_DISPLAY --nested &
SHELL_PID=$!
echo "[Test] GNOME Shell PID: $SHELL_PID"

# Wait for nested GNOME Shell to initialize
sleep 5

echo "[Test] Enabling D-Bus bridge extension via GSettings..."
gsettings set org.gnome.shell enabled-extensions "['emoji-bridge@cyberyogesh.com']"
sleep 2

echo "[Test] Starting target application..."
GTK_IM_MODULE=wayland QT_IM_MODULE=wayland XMODIFIERS="" WAYLAND_DISPLAY=$WAYLAND_DISPLAY python3 -u "/home/cyberyogesh/Documents/project Emjoi/poc/target_app.py" &
TARGET_PID=$!
echo "[Test] Target app PID: $TARGET_PID"
sleep 2

echo "[Test] Starting PoC emoji panel client..."
GTK_IM_MODULE=wayland QT_IM_MODULE=wayland XMODIFIERS="" WAYLAND_DISPLAY=$WAYLAND_DISPLAY python3 -u "/home/cyberyogesh/Documents/project Emjoi/poc/poc_app.py" &
POC_PID=$!
echo "[Test] PoC app PID: $POC_PID"

# Wait for background processes to finish (so we can interact with them)
wait $SHELL_PID $TARGET_PID $POC_PID
