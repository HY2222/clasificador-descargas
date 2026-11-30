# Clasificador de Descargas

Cada vez que descargas algo, este programa lee el archivo **en tu Mac**, una IA local
(Ollama + Gemma 3) propone a qué subcarpeta de Descargas va, y **te pregunta antes de mover nada**:

- **Sí, mover**: lo mueve a la carpeta propuesta.
- **Otras opciones…**: eliges otra carpeta, **creas una nueva** o lo dejas en Descargas.
  Cuando corriges, el programa lo recuerda y acierta más la próxima vez.
- **Temporal (7 días)**: va a `Descargas/_Temporales`. Pasados 7 días te pregunta si lo manda
  a la **Papelera** (nunca borra del todo).

Los archivos que ya había en Descargas al activarlo **no se tocan**.

## Cómo conoce tus carpetas
- **Lee los archivos de cada carpeta** (los 6 más recientes) y la IA escribe un resumen de qué guarda.
- **Te pide contexto de cada carpeta**: te enseña lo que ha entendido y tú lo corriges o amplías
  (p. ej. *"Apuntes y exámenes de 2º de carrera, sobre todo Cálculo y Física"*).
  Lo que escribes tú pesa más que lo que deduce la IA.
- Lo pregunta al activarlo, cuando creas una carpeta desde el programa y cuando creas una a mano en Finder.
- Si una carpeta recibe 5 archivos nuevos o más, la vuelve a leer para actualizar su resumen
  (tu contexto no se toca).
- Para cambiar la descripción de tus carpetas más adelante:
  ```bash
  python3 ~/"Clasificador de archivos/clasificador.py" contexto
  ```

## Privacidad
Todo pasa en tu ordenador. La única conexión del programa es a Ollama en `127.0.0.1`
(tu propio Mac); puedes comprobarlo buscando `OLLAMA` en `clasificador.py`.
Ollama funciona sin internet una vez descargado el modelo.

## Instalar
1. Instala Ollama desde https://ollama.com y ábrelo (se queda en la barra de menú).
2. En Terminal:
   ```bash
   cd ~/"Clasificador de archivos" && ./instalar.sh
   ```
   La primera vez descarga el modelo (unos 3 GB).
3. El instalador te abre **Ajustes → Privacidad y seguridad → Acceso total al disco** y la carpeta del
   programa: arrastra **Clasificador** a la lista, actívalo y vuelve a ejecutar `./instalar.sh`.
   El permiso es solo para ese lanzador (no para todo Python); él solo arranca `clasificador.py`.

## Uso diario
No tienes que hacer nada: descarga cosas y te irán saliendo las ventanitas.

- Deshacer el último movimiento:
  ```bash
  python3 ~/"Clasificador de archivos/clasificador.py" deshacer
  ```
- Desactivarlo: `./desinstalar.sh`
- Cambiar modelo o días de temporales: las primeras líneas de `clasificador.py` (`MODELO`, `DIAS_TEMPORAL`).

## Si no aparece ninguna ventana
- Mira `datos/errores.log`.
- Comprueba que Ollama está abierto (si no, el programa te preguntará igualmente, pero sin propuesta).
- Si el error dice *Operation not permitted*: falta el permiso del paso 3 de la instalación.

## Archivos
- `clasificador.py`: el programa.
- `Clasificador` (y su código, `lanzador.c`): el lanzador que tiene el permiso de Descargas.
- `datos/estado.json`: el contexto de tus carpetas, lo que ha aprendido de tus decisiones y la lista de temporales.
- `datos/historial.jsonl`: todos los movimientos (de dónde a dónde).
- `test_clasificador.py`: pruebas con archivos falsos (`python3 test_clasificador.py`).
