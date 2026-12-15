#!/bin/sh
cd "$(dirname "$0")" || exit 1
for python in "$(command -v python3)" /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    if [ -x "$python" ] && "$python" -B -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
        exec "$python" -B -m features
    fi
done
echo "启动需要 Python 3.9 或以上版本。"
exit 1
