#!/bin/bash
# Run the development version of Sticky from this source tree,
# instead of the version installed in /usr.
#
# - Compiles this tree's GSettings schema into a private directory
#   (so new settings keys work without installing anything).
# - Uses the system Python (/usr/bin/python3), which has PyGObject (gi);
#   a pyenv or venv Python usually does not.
# - Any arguments are passed through to sticky.py.
#
# Note: notes are read from and saved to the real ~/.config/sticky/notes.json.

set -e

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
SCHEMA_DIR="${XDG_RUNTIME_DIR:-/tmp}/sticky-dev-schemas"

# Sticky is single-instance: if the installed copy is running, launching
# this one would just activate it.
if pgrep -f '^(/usr/bin/)?python3 /usr/lib/sticky/sticky.py' >/dev/null; then
    echo "The installed Sticky is running. Quit it (tray icon > Quit) and try again." >&2
    exit 1
fi

# Recompiles the repo's settings schema on every launch, so changes to the
#     .gschema.xml file are picked up automatically. It puts the compiled schema
#     in $XDG_RUNTIME_DIR/sticky-dev-schemas (falling back to /tmp) and stops
#     with an error if the schema is invalid.
mkdir -p "$SCHEMA_DIR"
glib-compile-schemas --strict --targetdir="$SCHEMA_DIR" "$SRC_DIR/usr/share/glib-2.0/schemas"

export GDK_BACKEND=x11
export GSETTINGS_SCHEMA_DIR="$SCHEMA_DIR"

exec /usr/bin/python3 "$SRC_DIR/usr/lib/sticky/sticky.py" "$@"
