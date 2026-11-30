# Clasificador de archivos

Ordena una carpeta de tu Mac (por defecto **Descargas**) con ayuda de una **IA que funciona en tu
propio ordenador**. Cada vez que entra un archivo nuevo, el programa lo lee, la IA propone a qué
subcarpeta va y **te pregunta antes de mover nada**:

- **Sí, mover**: lo mueve a la subcarpeta propuesta.
- **Otras opciones…**: eliges otra subcarpeta, **creas una nueva** o lo dejas donde está.
  Cuando corriges, el programa lo recuerda y acierta más la próxima vez.
- **Temporal (7 días)**: va a `_Temporales`. Pasados 7 días te pregunta si lo manda a la
  **Papelera** (nunca borra del todo).

Los archivos que ya había en la carpeta al activarlo **no se tocan**, salvo que se lo pidas
con `ordenar`.

## Privacidad
Todo pasa en tu ordenador. La IA es [Ollama](https://ollama.com) con el modelo `gemma3:4b`,
que funciona sin internet una vez descargado. La única conexión del programa es a Ollama en
`127.0.0.1` (tu propio Mac): puedes comprobarlo buscando `OLLAMA` en `clasificador.py`.
No hace falta clave de API ni cuenta de nada.

## Requisitos
- macOS. Recomendado un Mac con chip Apple (M1 o posterior) y 8 GB de RAM o más.
- Herramientas de línea de comandos de Xcode (`xcode-select --install`), que traen `python3` y `clang`.
- [Ollama](https://ollama.com), unos 3 GB de disco para el modelo.

## Instalar
1. Instala Ollama y ábrelo (se queda en la barra de menú).
2. Clona este repositorio donde quieras y, dentro de su carpeta, ejecuta:
   ```bash
   ./instalar.sh                        # vigila Descargas
   ./instalar.sh ~/Documents/Escaneos   # o la carpeta que quieras
   ```
   La primera vez descarga el modelo.
3. El instalador te abre **Ajustes → Privacidad y seguridad → Acceso total al disco** y la carpeta
   del programa: arrastra **Clasificador** a la lista, actívalo y vuelve a ejecutar `./instalar.sh`
   (con la misma carpeta). El permiso es solo para ese lanzador (no para todo Python); él solo
   arranca `clasificador.py`.
4. Te pedirá que describas cada subcarpeta (ver abajo). A partir de ahí, funciona solo.

Para cambiar de carpeta vigilada, vuelve a ejecutar `./instalar.sh` con la nueva.

## Cómo conoce tus subcarpetas
- **Lee los archivos de cada subcarpeta** (los 6 más recientes) y la IA escribe un resumen.
- **Te pide contexto de cada una**: te enseña lo que ha entendido y tú lo corriges o amplías
  (p. ej. *"Apuntes y exámenes de la carrera, sobre todo Cálculo y Física"*).
  Lo que escribes tú pesa más que lo que deduce la IA.
- Lo pregunta al activarlo, cuando creas una subcarpeta desde el programa y cuando la creas a mano.
- Si una subcarpeta recibe 5 archivos nuevos o más, la vuelve a leer para actualizar su resumen.

## Uso diario
No tienes que hacer nada: cuando llegue un archivo, te saldrá la ventanita.

```bash
python3 clasificador.py ordenar    # ordenar también lo que ya estaba suelto (uno a uno, con progreso)
python3 clasificador.py contexto   # cambiar la descripción de tus subcarpetas
python3 clasificador.py deshacer   # deshacer el último movimiento
./desinstalar.sh                   # desactivarlo (no borra nada)
```

Ajustes al principio de `clasificador.py`: `MODELO` (cualquier modelo de Ollama) y `DIAS_TEMPORAL`.

## Si no aparece ninguna ventana
- Mira `datos/errores.log`.
- Comprueba que Ollama está abierto. Si no lo está, el programa te preguntará igualmente, pero sin propuesta.
- Si el error dice *Operation not permitted*: falta el permiso del paso 3.

## Archivos
- `clasificador.py`: el programa.
- `lanzador.c`: el lanzador `Clasificador` que tiene el permiso de acceso (lo compila el instalador).
- `instalar.sh` / `desinstalar.sh`: activar y desactivar.
- `test_clasificador.py`: pruebas con archivos falsos (`python3 test_clasificador.py`).
- `datos/` (se crea al usarlo, nunca se sube a git): descripciones de tus subcarpetas, lo que ha
  aprendido de tus decisiones, temporales e historial de movimientos.
