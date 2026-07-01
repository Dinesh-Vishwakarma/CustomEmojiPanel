#!/usr/bin/env bash
# run_multi_app_test.sh: Verify D-Bus bridge text insertion with Firefox, Vivaldi, VS Code, Telegram, and Discord

export MUTTER_DEBUG_DUMMY_MODE_SPECS=1024x768
export WAYLAND_DISPLAY=wayland-test-1
export GTK_IM_MODULE=wayland
export QT_IM_MODULE=wayland
export XMODIFIERS=""

echo "[Test] Starting nested GNOME Shell..."
gnome-shell --wayland-display=$WAYLAND_DISPLAY --nested &
SHELL_PID=$!
sleep 6

echo "[Test] Enabling extension via GSettings..."
gsettings set org.gnome.shell enabled-extensions "['emoji-bridge@cyberyogesh.com']"
sleep 2

# Ensure isolated profile directories exist in allowed sandbox locations
mkdir -p "$HOME/.var/app/org.mozilla.firefox/firefox-test-profile"
mkdir -p "$HOME/.var/app/com.vivaldi.Vivaldi/vivaldi-test-profile"
mkdir -p "$HOME/vscode-test-profile"
mkdir -p "$HOME/.var/app/org.telegram.desktop/telegram-test-profile"

# Helper function to poll active window title and trigger commit
test_commit_polled() {
    local expected_substr=$1
    local app_name=$2
    echo "[Test] Polling for target window matching: '$expected_substr'..."
    local limit=35
    local elapsed=0
    while [ $elapsed -lt $limit ]; do
        local title=$(gdbus call --session \
          --dest org.gnome.Shell \
          --object-path /org/gnome/Shell/Extensions/EmojiBridge \
          --method org.gnome.Shell.Extensions.EmojiBridge.GetTargetWindow)
        # Clean title string e.g. "('Firefox',)" -> "Firefox"
        title=${title#*\'}
        title=${title%\'*}
        if [[ "$title" == *"$expected_substr"* ]]; then
            echo "[Test] Success! Found matching window: '$title' after ${elapsed}s."
            break
        fi
        sleep 1
        elapsed=$((elapsed + 1))
    done

    if [ $elapsed -eq $limit ]; then
        echo "[Test] WARNING: Timeout waiting for window '$expected_substr'!"
    fi

    echo "[Test] Triggering D-Bus CommitText('😀') for $app_name..."
    gdbus call --session \
      --dest org.gnome.Shell \
      --object-path /org/gnome/Shell/Extensions/EmojiBridge \
      --method org.gnome.Shell.Extensions.EmojiBridge.CommitText "😀"
    sleep 3
}

# 1. Firefox (Wayland)
echo "[Test] 1/5 testing Firefox..."
MOZ_ENABLE_WAYLAND=1 flatpak run org.mozilla.firefox --new-instance --profile "$HOME/.var/app/org.mozilla.firefox/firefox-test-profile" &
APP_PID=$!
test_commit_polled "Firefox" "Firefox"
kill -9 $APP_PID
sleep 3

# 2. Vivaldi (Chromium / Wayland)
echo "[Test] 2/5 testing Vivaldi (Chromium)..."
flatpak run com.vivaldi.Vivaldi --ozone-platform=wayland --enable-wayland-ime --user-data-dir="$HOME/.var/app/com.vivaldi.Vivaldi/vivaldi-test-profile" &
APP_PID=$!
test_commit_polled "Vivaldi" "Vivaldi (Chromium)"
kill -9 $APP_PID
sleep 3

# 3. VS Code (Wayland / Electron)
echo "[Test] 3/5 testing VS Code..."
code --ozone-platform=wayland --enable-wayland-ime --user-data-dir="$HOME/vscode-test-profile" --new-window &
APP_PID=$!
test_commit_polled "Code" "VS Code"
kill -9 $APP_PID
sleep 3

# 4. Telegram (Wayland / Qt)
echo "[Test] 4/5 testing Telegram..."
QT_QPA_PLATFORM=wayland flatpak run org.telegram.desktop -many -workdir "$HOME/.var/app/org.telegram.desktop/telegram-test-profile" &
APP_PID=$!
test_commit_polled "Telegram" "Telegram"
kill -9 $APP_PID
sleep 3

# 5. Discord (Wayland / Electron)
echo "[Test] 5/5 testing Discord..."
flatpak run com.discordapp.Discord --ozone-platform=wayland --enable-wayland-ime &
APP_PID=$!
test_commit_polled "Discord" "Discord"
kill -9 $APP_PID
sleep 3

echo "[Test] Clean up profiles..."
rm -rf "$HOME/.var/app/org.mozilla.firefox/firefox-test-profile"
rm -rf "$HOME/.var/app/com.vivaldi.Vivaldi/vivaldi-test-profile"
rm -rf "$HOME/vscode-test-profile"
rm -rf "$HOME/.var/app/org.telegram.desktop/telegram-test-profile"

echo "[Test] Multi-app validation completed. Shutting down nested GNOME Shell..."
kill -9 $SHELL_PID
wait $SHELL_PID 2>/dev/null
echo "[Test] Finished."
