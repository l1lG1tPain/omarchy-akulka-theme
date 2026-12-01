#!/bin/sh
# Всё, что тема не может поставить сама.
exec python3 -B "$(dirname "$(readlink -f "$0")")/desktop/theme.py" "$@"
