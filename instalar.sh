#!/bin/bash
# Activa el clasificador: macOS lo lanzará solo cada vez que cambie Descargas (y cada 6 h para los temporales).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/local.clasificador-descargas.plist"
MODELO=$(/usr/bin/python3 -c "import sys; sys.path.insert(0, '$DIR'); import clasificador; print(clasificador.MODELO)")

if ! command -v ollama >/dev/null; then
  echo "⚠️  Ollama no está instalado. Descárgalo de https://ollama.com y vuelve a ejecutar este script."
  exit 1
fi
if ! ollama list | grep -q "^$MODELO"; then
  echo "Descargando el modelo $MODELO (unos 3 GB, solo la primera vez)…"
  ollama pull "$MODELO"
fi

mkdir -p "$DIR/datos" "$HOME/Library/LaunchAgents"

# Solo se compila si no existe: recompilarlo haría que macOS olvide el permiso de Descargas
if [ "$DIR/lanzador.c" -nt "$DIR/Clasificador" ]; then
  clang -O2 -o "$DIR/Clasificador" "$DIR/lanzador.c"
fi
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>local.clasificador-descargas</string>
  <key>ProgramArguments</key>
  <array>
    <string>$DIR/Clasificador</string>
  </array>
  <key>WatchPaths</key><array><string>$HOME/Downloads</string></array>
  <key>StartInterval</key><integer>21600</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardErrorPath</key><string>$DIR/datos/errores.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "✅ Clasificador activado."

if [ ! -f "$DIR/datos/estado.json" ]; then
  echo
  echo "👉 Falta un permiso: macOS no deja que programas en segundo plano lean Descargas."
  echo "   Te abro Ajustes y la carpeta. Arrastra «Clasificador» a la lista de"
  echo "   «Acceso total al disco» (o pulsa + y elígelo) y actívalo."
  echo "   Luego ejecuta ./instalar.sh otra vez."
  open -R "$DIR/Clasificador"
  open "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"
fi
