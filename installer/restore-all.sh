#!/bin/bash
set -eu
exec /usr/bin/python3 -B "$(dirname "$0")/snapshot.py" restore "$@"
