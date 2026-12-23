#!/usr/bin/env bash
# An isolated Plasma desktop for trying the app: its own home, session bus and virtual screen, so nothing
# here can touch the desktop of whoever runs it.
#   desk.sh DIR [WIDTH] [HEIGHT] [SCALE]    runs until killed; DIR/env holds what clients need to join it
# DESK_OUTPUTS=2 gives it two screens; DESK_SCHEME and DESK_LOOK choose its first color scheme and theme.
set -euo pipefail
dir=${1:?usage: desk.sh DIR [WIDTH] [HEIGHT] [SCALE]}
width=${2:-1600} height=${3:-1000} scale=${4:-1}
mkdir -p "$dir"/{home,config,cache,data,state,run}
chmod 700 "$dir/run"
export HOME="$dir/home" XDG_CONFIG_HOME="$dir/config" XDG_CACHE_HOME="$dir/cache" XDG_DATA_HOME="$dir/data" XDG_STATE_HOME="$dir/state"
export XDG_RUNTIME_DIR="$dir/run" XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6
export KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_LOGGING_RULES='*.debug=false'
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS SESSION_MANAGER XDG_ACTIVATION_TOKEN
if [ ! -e "$XDG_CONFIG_HOME/kdeglobals" ]; then
  printf '[General]\nColorScheme=%s\n[KDE]\nLookAndFeelPackage=%s\n' "${DESK_SCHEME:-BreezeDark}" "${DESK_LOOK:-org.kde.breezedark.desktop}" > "$XDG_CONFIG_HOME/kdeglobals"
  printf '[General]\nshowWelcomeCenter=false\n' > "$XDG_CONFIG_HOME/plasma-welcomerc"
fi
cat > "$dir/start" <<'END'
#!/bin/sh
# Services started by the bus need to know the display too.
dbus-update-activation-environment WAYLAND_DISPLAY DISPLAY
exec plasmashell
END
chmod +x "$dir/start"
exec dbus-run-session -- bash -c '
  dir=$1
  printf "export WAYLAND_DISPLAY=desk XDG_RUNTIME_DIR=%q DBUS_SESSION_BUS_ADDRESS=%q XDG_CONFIG_HOME=%q\n" "$XDG_RUNTIME_DIR" "$DBUS_SESSION_BUS_ADDRESS" "$XDG_CONFIG_HOME" > "$dir/env"
  exec kwin_wayland --virtual --width "$2" --height "$3" --scale "$4" --output-count "${DESK_OUTPUTS:-1}" --xwayland --socket desk --no-lockscreen --no-global-shortcuts "$dir/start"
' desk "$dir" "$width" "$height" "$scale"
