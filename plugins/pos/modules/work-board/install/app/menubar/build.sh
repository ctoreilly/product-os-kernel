#!/bin/zsh
# Builds the work board's menu bar count with the Mac's own Swift compiler (command line tools);
# nothing third-party installs. The app lands in the board's folder in POS_DATA (default ~/POS-Data),
# where install.sh's login job starts it at login. Run on its own, it only rebuilds the app.
set -e
HERE="${0:A:h}"
POS="${POS_DATA:-$HOME/POS-Data}"
APP="${WORK_BOARD_MENU_APP:-$POS/projects/work-board/Work board menu.app}"   # the override is for a test build
mkdir -p "$APP/Contents/MacOS"
cp "$HERE/Info.plist" "$APP/Contents/Info.plist"
swiftc -O -swift-version 5 -framework AppKit -o "$APP/Contents/MacOS/WorkBoardMenu" "$HERE/WorkBoardMenu.swift"
codesign --force --sign - "$APP" >/dev/null 2>&1 || true   # a local signature, so macOS runs it as one app
echo "Built: $APP"
