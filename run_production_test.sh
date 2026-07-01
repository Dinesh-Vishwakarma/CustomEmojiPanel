#!/usr/bin/env bash
# run_production_test.sh: End-to-end integration test of the production GTK4/Libadwaita Emoji Panel app

export MUTTER_DEBUG_DUMMY_MODE_SPECS=1024x768
export WAYLAND_DISPLAY=wayland-test-1
export GTK_IM_MODULE=wayland
export QT_IM_MODULE=wayland
export XMODIFIERS=""

echo "[Test] Starting nested GNOME Shell..."
gnome-shell --wayland-display=$WAYLAND_DISPLAY --nested &
SHELL_PID=$!

# Wait for Wayland socket to appear
echo "[Test] Waiting for Wayland socket $WAYLAND_DISPLAY..."
XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
while [ ! -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]; do
    sleep 0.5
done
echo "[Test] Wayland display socket is ready."

echo "[Test] Enabling extension via GSettings..."
gsettings set org.gnome.shell enabled-extensions "['emoji-bridge@cyberyogesh.com']"
sleep 2

# 1. Start target application
echo "[Test] Starting target text editor..."
python3 -u "/home/cyberyogesh/Documents/project Emjoi/poc/target_app.py" > target_app.log 2>&1 &
TARGET_PID=$!

# Wait for target app window to be tracked by the extension
echo "[Test] Waiting for target window focus to be active..."
LIMIT=35
ELAPSED=0
TARGET_ACTIVE=false

while [ $ELAPSED -lt $LIMIT ]; do
    TITLE=$(gdbus call --session \
      --dest org.gnome.Shell \
      --object-path /org/gnome/Shell/Extensions/EmojiBridge \
      --method org.gnome.Shell.Extensions.EmojiBridge.GetTargetWindow 2>/dev/null)
    
    # Clean title string e.g. "('Target Text Editor',)" -> "Target Text Editor"
    TITLE=${TITLE#*\'}
    TITLE=${TITLE%\'*}
    
    if [[ "$TITLE" == *"Target Text Editor"* ]]; then
        echo "[Test] Success: Found active target window: '$TITLE' after ${ELAPSED}s."
        TARGET_ACTIVE=true
        break
    fi
    sleep 1
    ELAPSED=$((ELAPSED + 1))
done

if [ "$TARGET_ACTIVE" = false ]; then
    echo "[Test] WARNING: Timeout waiting for Target Text Editor focus!"
fi

# 2. Launch the production emoji panel in test mode (bypasses GSettings onboarding)
echo "[Test] Launching production emoji panel..."
EMOJI_PANEL_TEST=1 python3 -u "/home/cyberyogesh/Documents/project Emjoi/src/main.py" > main_app.log 2>&1 &
PANEL_PID=$!
sleep 4

# 3. Trigger D-Bus CommitText through the extension to verify the insertion
echo "[Test] Triggering text commit through the D-Bus bridge..."
gdbus call --session \
  --dest org.gnome.Shell \
  --object-path /org/gnome/Shell/Extensions/EmojiBridge \
  --method org.gnome.Shell.Extensions.EmojiBridge.CommitText "🚀"
sleep 3

# 4. Terminate processes gracefully so Python flushes file logs
echo "[Test] Tearing down processes..."
kill $PANEL_PID
kill $TARGET_PID
kill $SHELL_PID
sleep 2

# Clean shutdown check
kill -9 $PANEL_PID $TARGET_PID $SHELL_PID 2>/dev/null
wait $SHELL_PID 2>/dev/null

echo "=== TARGET APP LOG ==="
cat target_app.log
echo "=== MAIN APP LOG ==="
cat main_app.log

echo "[Test] E2E production test finished."
