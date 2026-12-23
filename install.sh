#!/bin/sh
# Installs Lowtide for the person who runs it, without sudo. Run it from the unpacked release.
#   ./install.sh               installs it, or updates it keeping the settings, and opens it
#   ./install.sh --uninstall   removes everything except the settings
set -eu

fail() { echo "lowtide: $1" >&2; exit 1; }
[ "$(id -u)" != 0 ] || fail "run it as yourself, without sudo"

here=$(cd "$(dirname "$0")" && pwd)
# Like the app does, a path that is not absolute counts as not set.
data=${XDG_DATA_HOME:-}
case $data in /*) ;; *) data=$HOME/.local/share ;; esac
config=${XDG_CONFIG_HOME:-}
case $config in /*) ;; *) config=$HOME/.config ;; esac
program=$HOME/.local/bin/lowtide
entry=$data/applications/lowtide.desktop
icon=$data/icons/hicolor/scalable/apps/lowtide.svg
papers=$data/doc/lowtide

# Which process is the running copy, asked to the session bus so that no other program can be taken for it. Empty when
# there is none; it fails when there is no way to know.
running() {
    command -v busctl >/dev/null && busctl --user list >/dev/null 2>&1 || return 1
    found=$(busctl --user call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetConnectionUnixProcessID s io.github.lowtide 2>/dev/null) || found=
    echo "${found#u }"
}
# Fails when a copy may still be open.
stop_running() {
    pid=$(running) || return 1
    [ -n "$pid" ] || return 0
    kill "$pid" 2>/dev/null || return 1
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.2; done
    return 1
}

case ${1:-} in
--uninstall)
    if stop_running; then left=; else left=" If its icon is still in the tray, close it with «Salir»."; fi
    rm -f "$program" "$program.new" "$entry" "$icon" "$config/autostart/lowtide.desktop"
    rm -rf "$papers"
    echo "Lowtide is uninstalled. Your settings are still in $config/lowtide.$left"
    exit 0
    ;;
"") ;;
*) fail "usage: install.sh [--uninstall]" ;;
esac

[ "$(uname -sm)" = "Linux x86_64" ] || fail "this package is for Linux on x86-64"
# What the compiler takes for granted: most Intel and AMD computers since about 2015.
grep -qw avx2 /proc/cpuinfo || fail "this processor is too old: it lacks AVX2"
command -v curl >/dev/null || fail "it needs curl, which is not installed"
[ -f "$here/lowtide" ] || fail "run it from the unpacked release"
case $program in *[\"\\\`\$%]*) fail "the path of your home directory has characters that a menu entry cannot hold" ;; esac

mkdir -p "$(dirname "$program")" "$(dirname "$entry")" "$(dirname "$icon")" "$papers"
# Next to its place, tried, and only then moved: until here nothing has changed for a version that works.
cp "$here/lowtide" "$program.new"
chmod 755 "$program.new"
"$program.new" --version >/dev/null 2>&1 || { rm -f "$program.new"; fail "it does not run on this computer: it needs glibc 2.38 or later"; }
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

if ! stop_running; then
    echo "Lowtide is installed. If it was open, close it with «Salir»; then open it from the menu of your desktop."
    exit 0
fi
if [ -z "${WAYLAND_DISPLAY:-}" ]; then
    echo "Lowtide is installed. Open it from the menu of your desktop."
    exit 0
fi
setsid -f "$program" >/dev/null 2>&1
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    if [ -n "$(running)" ]; then
        echo "Lowtide is installed and running. «Ajustes» has a switch, «Abrir al iniciar sesión», to have it always there."
        exit 0
    fi
    sleep 0.2
done
fail "it is installed, but it has not opened. To see why, run: $program"
