#!/bin/bash
# Desactiva el clasificador. No borra tus archivos ni tus carpetas.
PLIST="$HOME/Library/LaunchAgents/local.clasificador-descargas.plist"
launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
rm -f "$PLIST"
echo "Clasificador desactivado."
