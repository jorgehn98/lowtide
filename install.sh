#!/bin/sh
# Installs Lowtide for the person who runs it, without sudo. Run it from the unpacked release.
#   ./install.sh               installs it, or updates it keeping the settings, and opens it
#   ./install.sh --uninstall   removes everything except the settings
set -eu

here=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}
config=${XDG_CONFIG_HOME:-$HOME/.config}
program=$HOME/.local/bin/lowtide
entry=$data/applications/lowtide.desktop
icon=$data/icons/hicolor/scalable/apps/lowtide.svg
papers=$data/doc/lowtide

fail() { echo "lowtide: $1" >&2; exit 1; }

# Asks the session bus who the running copy is, so no other program can be taken for it.
stop_running() {
    command -v busctl >/dev/null || return 0
    pid=$(busctl --user call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetConnectionUnixProcessID s io.github.lowtide 2>/dev/null | cut -d' ' -f2) || return 0
    [ -n "$pid" ] || return 0
    kill "$pid" 2>/dev/null || return 0
    for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.2; done
}

case ${1:-} in
--uninstall)
    stop_running
    rm -f "$program" "$entry" "$icon" "$config/autostart/lowtide.desktop"
    rm -rf "$papers"
    echo "Lowtide is gone. Your settings are still in $config/lowtide."
    exit 0
    ;;
"") ;;
*) fail "usage: install.sh [--uninstall]" ;;
esac

[ "$(uname -sm)" = "Linux x86_64" ] || fail "this package is for Linux on x86-64"
# What the compiler takes for granted: any Intel or AMD computer since about 2013 to 2015.
grep -qw avx2 /proc/cpuinfo || fail "this processor is too old: it lacks AVX2"
command -v curl >/dev/null || fail "it needs curl, which is not installed"
[ -f "$here/lowtide" ] || fail "run it from the unpacked release"
case $program in *[\"\\\`\$%]*) fail "the path of your home directory has characters that a menu entry cannot hold" ;; esac

mkdir -p "$(dirname "$program")" "$(dirname "$entry")" "$(dirname "$icon")" "$papers"
# Next to its place and then moved, so a copy that is running keeps its own.
cp "$here/lowtide" "$program.new"
chmod 755 "$program.new"
mv -f "$program.new" "$program"
cp "$here/lowtide.svg" "$icon"
cp -R "$here/LICENSE" "$here/THIRD-PARTY-NOTICES.md" "$here/licenses" "$papers/"
cat > "$entry" <<END
[Desktop Entry]
Type=Application
Name=Lowtide
Comment=What is left of your AI subscriptions
Comment[es]=Lo que queda de tus suscripciones de IA
Icon=lowtide
Exec="$program"
Categories=Utility;
Keywords=Codex;Claude;OpenCode;MiniMax;
END

stop_running
if [ -n "${WAYLAND_DISPLAY:-}" ]; then
    setsid -f "$program" >/dev/null 2>&1
    echo "Lowtide is installed and in your tray. Turn on «Abrir al iniciar sesión» in Ajustes to have it always there."
else
    echo "Lowtide is installed. Open it from the menu of your desktop."
fi
