#!/bin/bash
cd -- "$(dirname -- "$0")" || exit 1
python3 launch.py
if [ $? -ne 0 ]; then
 read -r -p '启动失败，请查看提示。按回车退出。' response
fi
