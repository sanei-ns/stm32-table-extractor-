#!/usr/bin/env bash
set -euo pipefail

# allow arbitrary command overriding
if [ "$#" -gt 0 ]; then
  exec "$@"
fi

# default: run a shell
exec bash
