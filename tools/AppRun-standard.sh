#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -eu
APPDIR=${APPDIR:-$(dirname "$(readlink -f "$0")")}
app="$APPDIR/usr/bin/bbk-cappuccino-desktop"

# Why: 动态加载器报错时 Tauri 尚未启动，双击用户也需要看到缺少的库名和安装办法。
show_error() {
    printf '%s\n' "$1" >&2
    if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
        if command -v zenity >/dev/null; then
            zenity --error --no-markup --title="BBK Cappuccino" --text="$1" || :
        elif command -v kdialog >/dev/null; then
            kdialog --title "BBK Cappuccino" --error "$1" || :
        elif command -v notify-send >/dev/null; then
            notify-send "BBK Cappuccino" "$1" || :
        fi
    fi
    exit 1
}

missing=
if command -v ldd >/dev/null; then
    libs=$(LC_ALL=C ldd "$app" 2>&1) || missing=$libs
    if [ -z "$missing" ]; then
        missing=$(printf '%s\n' "$libs" | awk '/=> not found/ {print $1} /version .* not found/ {print}')
    fi
fi
if [ -n "$missing" ]; then
    # shellcheck disable=SC1091
    if [ -r /etc/os-release ]; then . /etc/os-release; fi
    case " ${ID:-} ${ID_LIKE:-} " in
        *" arch "*) install="sudo pacman -S --needed webkit2gtk-4.1 gst-plugins-base gst-plugins-good" ;;
        *" ubuntu "*|*" debian "*) install="sudo apt install libwebkit2gtk-4.1-0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good" ;;
        *" fedora "*|*" rhel "*) install="sudo dnf install webkit2gtk4.1 gstreamer1-plugins-base gstreamer1-plugins-good" ;;
        *) install="WebKitGTK 4.1 / GTK 3 / GStreamer (base, good)" ;;
    esac
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
        zh*) hint="普通版缺少兼容的系统库。请安装下列依赖，或下载文件名以 -full.AppImage 结尾的完整版。" ;;
        *) hint="The standard build needs compatible system libraries. Install the dependencies below or download the Full build ending in -full.AppImage." ;;
    esac
    show_error "$hint

$missing

$install"
fi
exec "$app" "$@"
