#!/bin/bash
# Builds dist/LongPsych.app and dist/LongPsych-<version>-mac-<arch>.dmg on macOS.
# Uses Python 3.10–3.13; prefers the python.org install, whose Tcl/Tk works best in the packaged app.
# Override with:  PYTHON=/path/to/python3 bash packaging/build_mac.sh
set -euo pipefail
cd "$(dirname "$0")/.."
ok(){ "$1" -c 'import sys,tkinter;sys.exit(0 if (3,10)<=sys.version_info[:2]<=(3,13) else 1)' >/dev/null 2>&1; }
if [ -z "${PYTHON:-}" ]; then
  for c in /Library/Frameworks/Python.framework/Versions/{3.12,3.13,3.11,3.10}/bin/python3 \
           /opt/homebrew/bin/python3.{12,13,11,10} /usr/local/bin/python3.{12,13,11,10} \
           python3.12 python3.13 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && ok "$c"; then PYTHON="$c";break;fi
  done
fi
if [ -z "${PYTHON:-}" ] || ! ok "${PYTHON}"; then
  echo "没有找到可用的 Python 3.10–3.13（需含 Tkinter）。"
  echo "请从 https://www.python.org/downloads/macos/ 安装 Python 3.12，然后重新运行本脚本。"
  exit 1
fi
echo "使用 Python: ${PYTHON} ($("${PYTHON}" --version))"
rm -rf build dist .build-venv
"${PYTHON}" -m venv .build-venv
.build-venv/bin/python -m pip install --upgrade pip
.build-venv/bin/python -m pip install -r requirements-lock.txt
.build-venv/bin/python -m unittest discover -s tests
.build-venv/bin/python -m PyInstaller --noconfirm packaging/longpsych.spec
VERSION=$(.build-venv/bin/python -c 'import longpsych;print(longpsych.__version__)')
STAGE=dist/dmg;rm -rf "${STAGE}";mkdir -p "${STAGE}"
cp -R dist/LongPsych.app "${STAGE}"/;ln -s /Applications "${STAGE}"/Applications
cp LICENSE "${STAGE}"/LICENSE.txt
DMG="dist/LongPsych-${VERSION}-mac-$(uname -m).dmg"
hdiutil create -volname "LongPsych ${VERSION}" -srcfolder "${STAGE}" -ov -format UDZO "${DMG}"
rm -rf "${STAGE}"
echo "完成：${DMG}"
