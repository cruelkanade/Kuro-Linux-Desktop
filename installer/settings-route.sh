#!/bin/bash
set -eu
source "$(dirname "$0")/common.sh"
kd_need_user
exec bash "$(kd_module KuroSettings KuroSettings-Route-0.1.sh)" "${1:-status}"
