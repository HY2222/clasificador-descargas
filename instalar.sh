#!/bin/bash
# Activa el clasificador sobre una carpeta. macOS lo lanzará solo cada vez que cambie
# (y cada 6 h para revisar los temporales).
#
#   ./instalar.sh                      -> vigila Descargas (~/Downloads)
#   ./instalar.sh ~/Documents/Escaneos -> vigila la carpeta que digas
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
CARPETA="${1:-$HOME/Downloads}"
if [ ! -d "$CARPETA" ]; then
  echo "No existe la carpeta: $CARPETA"
  exit 1
fi
CARPETA="$(cd "$CARPETA" && pwd)"
PLIST="$HOME/Library/LaunchAgents/local.clasificador-archivos.plist"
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

# Solo se compila si no existe: recompilarlo haría que macOS olvide el permiso de acceso
if [ "$DIR/lanzador.c" -nt "$DIR/Clasificador" ]; then
  clang -O2 -o "$DIR/Clasificador" "$DIR/lanzador.c"
fi

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>local.clasificador-archivos</string>
  <key>ProgramArguments</key>
  <array>
    <string>$DIR/Clasificador</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict><key>CLASIFICADOR_CARPETA</key><string>$CARPETA</string></dict>
  <key>WatchPaths</key><array><string>$CARPETA</string></array>
  <key>StartInterval</key><integer>21600</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardErrorPath</key><string>$DIR/datos/errores.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "✅ Clasificador activado sobre: $CARPETA"

if [ ! -f "$DIR/datos/estado.json" ]; then
  echo
  echo "👉 Puede faltar un permiso: macOS no deja que programas en segundo plano lean carpetas"
  echo "   como Descargas, Documentos o Escritorio. Te abro Ajustes y la carpeta del programa."
  echo "   Arrastra «Clasificador» a la lista de «Acceso total al disco» (o pulsa + y elígelo),"
  echo "   actívalo y ejecuta este script otra vez."
  open -R "$DIR/Clasificador"
  open "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"
fi
