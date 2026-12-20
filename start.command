#!/bin/sh
if command -v python3 >/dev/null 2>&1; then
    python3 -I -X utf8 "$(dirname "$0")/start.py" "$@"
    result=$?
else
    echo "请先安装 Python 3.10 或更高版本。https://www.python.org/downloads/" >&2
    result=1
fi
if [ "$result" -ne 0 ] && [ "$#" -eq 0 ] && [ -t 0 ]; then
    printf '按回车键关闭窗口…'
    read -r _
fi
exit "$result"
