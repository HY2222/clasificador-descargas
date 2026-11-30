"""Pruebas con archivos falsos en una carpeta temporal. No toca ninguna carpeta real.

Ejecutar:  python3 test_clasificador.py
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

_TMP = Path(tempfile.mkdtemp())
os.environ["CLASIFICADOR_CARPETA"] = str(_TMP / "Downloads")
import clasificador as c  # noqa: E402


def pdf_minimo(ruta, texto):
    """Escribe un PDF real de una página con `texto`."""
    stream = "BT /F1 18 Tf 72 720 Td (%s) Tj ET" % texto
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        "<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offs = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += "%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(out)
    out += "xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += "".join("%010d 00000 n \n" % o for o in offs)
    out += "trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    Path(ruta).write_bytes(out.encode("latin-1"))


class Base(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(_TMP, ignore_errors=True)
        self.dl = _TMP / "Downloads"
        self.dl.mkdir(parents=True)
        (self.dl / "Universidad").mkdir()
        (self.dl / "Universidad" / "tema1_calculo.pdf").write_text("x")
        (self.dl / "Facturas").mkdir()
        c.DATOS = _TMP / "datos"
        c.ESTADO = c.DATOS / "estado.json"
        c.HISTORIAL = c.DATOS / "historial.jsonl"
        c.ORDENAR = c.DATOS / "ordenar_todo"
        self.dialogos = []
        # nada de ventanas reales ni IA real ni Papelera real durante las pruebas
        self.p = [
            mock.patch.object(c, "dialogo", side_effect=self._dialogo),
            mock.patch.object(c, "lista", side_effect=lambda t, o: self.respuesta_lista),
            mock.patch.object(c, "pedir_texto", side_effect=self._pedir_texto),
            mock.patch.object(c, "preguntar_ia", side_effect=lambda *a: self.propuesta),
            mock.patch.object(c, "_ollama", side_effect=self._ollama),
            mock.patch.object(c, "terminados", side_effect=lambda arch, espera=0: arch),
            mock.patch.object(c, "papelera", side_effect=self._papelera),
        ]
        for x in self.p:
            x.start()
        self.respuesta_dialogo = c.SI
        self.respuesta_lista = None
        self.respuesta_texto = None
        self.propuesta = {"carpeta": "Universidad", "confianza": 90, "resumen": "Apuntes de cálculo",
                          "motivo": "Es material de clase", "carpeta_nueva": ""}
        self.a_papelera = []
        self.textos = []  # ventanas de escribir texto que se han abierto: (pregunta, texto_por_defecto)
        self.contexto = "Lo que diga el usuario"
        self.prompts_ollama = []
        conocida = {"contexto": "x", "resumen": "y", "n": 1}
        c.guardar_estado(dict(c.cargar_estado(), iniciado=True,
                              carpetas={"Universidad": dict(conocida), "Facturas": dict(conocida, n=0)}))

    def tearDown(self):
        for x in self.p:
            x.stop()

    def _dialogo(self, texto, botones, defecto):
        self.dialogos.append(texto)
        return self.respuesta_dialogo if self.respuesta_dialogo in botones else defecto

    def _pedir_texto(self, texto, defecto="", boton="Crear"):
        self.textos.append((texto, defecto))
        return self.contexto if boton == "Guardar" else self.respuesta_texto

    def _ollama(self, mensajes, formato=None):
        self.prompts_ollama.append(mensajes[-1]["content"])
        return "Resumen de la IA"

    def _papelera(self, p):
        self.a_papelera.append(p.name)
        p.unlink()
        return True

    def nuevo(self, nombre="tema3.pdf"):
        f = self.dl / nombre
        f.write_text("contenido")
        return f


class TestFlujo(Base):
    def test_primera_vez_no_toca_lo_que_habia(self):
        c.guardar_estado({})
        viejo = self.nuevo("viejo.pdf")
        c.ejecutar()
        self.assertTrue(viejo.exists())
        c.ejecutar()  # segunda pasada: sigue sin preguntar por él
        self.assertTrue(viejo.exists())
        self.assertEqual(len(self.dialogos), 1)  # solo el aviso de bienvenida

    def test_acepta_propuesta(self):
        self.nuevo()
        c.ejecutar()
        self.assertTrue((self.dl / "Universidad" / "tema3.pdf").exists())
        e = c.cargar_estado()["ejemplos"][-1]
        self.assertEqual((e["carpeta"], e["corregido"]), ("Universidad", False))

    def test_corrige_carpeta_y_aprende(self):
        self.nuevo("ticket.pdf")
        self.respuesta_dialogo, self.respuesta_lista = c.OTRAS, "Facturas"
        c.ejecutar()
        self.assertTrue((self.dl / "Facturas" / "ticket.pdf").exists())
        self.assertTrue(c.cargar_estado()["ejemplos"][-1]["corregido"])

    def test_crea_carpeta_nueva(self):
        self.nuevo("contrato.pdf")
        self.respuesta_dialogo, self.respuesta_lista, self.respuesta_texto = c.OTRAS, c.CREAR, "Contratos"
        c.ejecutar()
        self.assertTrue((self.dl / "Contratos" / "contrato.pdf").exists())

    def test_nombre_de_carpeta_invalido_no_mueve(self):
        f = self.nuevo("x.pdf")
        self.respuesta_dialogo, self.respuesta_lista, self.respuesta_texto = c.OTRAS, c.CREAR, "../fuera"
        c.ejecutar()
        self.assertTrue(f.exists())
        self.assertFalse((_TMP / "fuera").exists())

    def test_ia_sin_carpeta_ofrece_elegir(self):
        self.nuevo("receta.pdf")
        self.propuesta = {"carpeta": None, "confianza": 20, "resumen": "Una receta",
                          "motivo": "", "carpeta_nueva": "Recetas"}
        self.respuesta_dialogo, self.respuesta_lista, self.respuesta_texto = c.ELEGIR, c.CREAR, "Recetas"
        c.ejecutar()
        self.assertTrue((self.dl / "Recetas" / "receta.pdf").exists())

    def test_ollama_apagado_pregunta_igual(self):
        self.nuevo("a.pdf")
        self.propuesta = None
        self.respuesta_dialogo, self.respuesta_lista = c.ELEGIR, "Facturas"
        c.ejecutar()
        self.assertIn("Ollama", self.dialogos[0])
        self.assertTrue((self.dl / "Facturas" / "a.pdf").exists())

    def test_cerrar_ventana_no_mueve_ni_repite(self):
        f = self.nuevo()
        self.respuesta_dialogo = "__cerrado__"
        with mock.patch.object(c, "dialogo", side_effect=lambda *a: self.dialogos.append(1)):
            c.ejecutar()
        self.assertTrue(f.exists())
        self.assertEqual(len(self.dialogos), 1)

    def test_dejar_en_descargas_no_vuelve_a_preguntar(self):
        f = self.nuevo()
        self.respuesta_dialogo, self.respuesta_lista = c.OTRAS, c.DEJAR
        c.ejecutar()
        c.ejecutar()
        self.assertTrue(f.exists())
        self.assertEqual(len(self.dialogos), 1)

    def test_no_sobrescribe(self):
        (self.dl / "Universidad" / "tema3.pdf").write_text("el de antes")
        self.nuevo()
        c.ejecutar()
        self.assertEqual((self.dl / "Universidad" / "tema3.pdf").read_text(), "el de antes")
        self.assertTrue((self.dl / "Universidad" / "tema3 (2).pdf").exists())

    def test_descargas_a_medias_se_ignoran(self):
        self.nuevo("video.mp4.crdownload")
        self.nuevo("libro.pdf")
        self.nuevo("libro.pdf.part")  # Firefox
        c.ejecutar()
        self.assertEqual(self.dialogos, [])

    def test_temporal_y_papelera_a_los_7_dias(self):
        self.nuevo("borrador.pdf")
        self.respuesta_dialogo = c.TEMPORAL
        c.ejecutar()
        self.assertTrue((self.dl / c.TEMPORALES / "borrador.pdf").exists())
        e = c.cargar_estado()
        c.revisar_temporales(e, datetime.now() + timedelta(days=3))
        self.assertEqual(self.a_papelera, [])  # aún no caduca
        self.respuesta_dialogo = "A la Papelera"
        c.revisar_temporales(e, datetime.now() + timedelta(days=8))
        self.assertEqual(self.a_papelera, ["borrador.pdf"])
        self.assertEqual(c.cargar_estado()["temporales"], {})

    def test_temporal_mantener(self):
        self.nuevo("borrador.pdf")
        self.respuesta_dialogo = c.TEMPORAL
        c.ejecutar()
        self.respuesta_dialogo = "Mantener 7 días más"
        luego = datetime.now() + timedelta(days=8)
        c.revisar_temporales(c.cargar_estado(), luego)
        self.assertEqual(self.a_papelera, [])
        f = datetime.fromisoformat(c.cargar_estado()["temporales"]["borrador.pdf"])
        self.assertGreater(f, luego + timedelta(days=6))

    def test_deshacer(self):
        self.nuevo()
        c.ejecutar()
        c.deshacer()
        self.assertTrue((self.dl / "tema3.pdf").exists())
        self.assertEqual(c.cargar_estado()["ejemplos"], [])


class TestOrdenarLoAntiguo(Base):
    def test_ordenar_incluye_lo_que_se_ignoro_al_principio(self):
        c.guardar_estado({})
        self.nuevo("viejo.pdf")
        c.ejecutar()  # primera vez: lo ignora
        self.assertTrue((self.dl / "viejo.pdf").exists())
        c.ORDENAR.touch()
        c.ejecutar()
        self.assertTrue((self.dl / "Universidad" / "viejo.pdf").exists())
        self.assertFalse(c.ORDENAR.exists())

    def test_progreso_y_parar(self):
        for n in ("a.pdf", "b.pdf", "c.pdf"):
            self.nuevo(n)
        respuestas = iter([c.SI, c.OTRAS])
        self.respuesta_lista = c.PARAR
        with mock.patch.object(c, "dialogo", side_effect=lambda t, b, d: (self.dialogos.append(t), next(respuestas))[1]):
            c.ejecutar()
        self.assertTrue(self.dialogos[0].startswith("(1 de 3)"))
        self.assertTrue((self.dl / "Universidad" / "a.pdf").exists())
        self.assertTrue((self.dl / "b.pdf").exists() and (self.dl / "c.pdf").exists())
        c.ejecutar()  # lo que quedó no vuelve a preguntarse hasta pedir `ordenar`
        self.assertEqual(len(self.dialogos), 2)


class TestContextoCarpetas(Base):
    def test_primera_vez_pide_contexto_de_cada_carpeta(self):
        c.guardar_estado({})
        c.ejecutar()
        info = c.cargar_estado()["carpetas"]
        self.assertEqual(set(info), {"Universidad", "Facturas"})
        self.assertEqual(info["Universidad"]["contexto"], "Lo que diga el usuario")
        self.assertEqual(info["Universidad"]["resumen"], "Resumen de la IA")
        self.assertEqual([d for _, d in self.textos], ["", "Resumen de la IA"])  # Facturas vacía: no se inventa nada
        c.ejecutar()
        self.assertEqual(len(self.textos), 2)  # no vuelve a preguntar

    def test_lee_el_contenido_de_los_archivos_de_la_carpeta(self):
        pdf_minimo(self.dl / "Universidad" / "examen.pdf", "Examen de Algebra Lineal")
        c.resumir_carpeta(self.dl / "Universidad")
        self.assertIn("Examen de Algebra Lineal", self.prompts_ollama[-1])

    def test_carpeta_nueva_pide_contexto_al_crearla(self):
        self.nuevo("contrato.pdf")
        self.respuesta_dialogo, self.respuesta_lista, self.respuesta_texto = c.OTRAS, c.CREAR, "Contratos"
        self.contexto = "Contratos de alquiler del piso"
        c.ejecutar()
        self.assertEqual(c.cargar_estado()["carpetas"]["Contratos"]["contexto"], "Contratos de alquiler del piso")

    def test_carpeta_hecha_en_finder_y_cancelar_no_insiste(self):
        (self.dl / "Fotos").mkdir()
        self.contexto = None  # el usuario pulsa Cancelar
        c.ejecutar()
        c.ejecutar()
        self.assertEqual(c.cargar_estado()["carpetas"]["Fotos"]["contexto"], "")
        self.assertEqual(len(self.textos), 1)

    def test_carpeta_borrada_se_olvida(self):
        shutil.rmtree(self.dl / "Facturas")
        c.ejecutar()
        self.assertNotIn("Facturas", c.cargar_estado()["carpetas"])

    def test_vuelve_a_mirar_si_crece(self):
        for i in range(5):
            (self.dl / "Universidad" / ("t%d.txt" % i)).write_text("apuntes")
        c.ejecutar()
        info = c.cargar_estado()["carpetas"]["Universidad"]
        self.assertEqual((info["resumen"], info["contexto"]), ("Resumen de la IA", "x"))  # tu contexto se respeta

    def test_el_contexto_llega_a_la_ia(self):
        t = c.construir_prompt("a.pdf", "hola", False, {"Facturas": []},
                               [], {"Facturas": {"contexto": "Facturas de la luz", "resumen": "PDFs de la compañía eléctrica"}})
        self.assertIn("Lo que dice el usuario: Facturas de la luz", t)
        self.assertIn("Lo que contiene: PDFs de la compañía eléctrica", t)


class TestPiezas(Base):
    def test_limpiar_propuesta(self):
        carps = {"Universidad": [], "Facturas": []}
        p = c.limpiar_propuesta({"carpeta": "facturas", "confianza": 150, "carpeta_nueva": "a/b"}, carps)
        self.assertEqual((p["carpeta"], p["confianza"], p["carpeta_nueva"]), ("Facturas", 100, ""))
        self.assertIsNone(c.limpiar_propuesta({"carpeta": "Inventada"}, carps)["carpeta"])

    def test_prompt_incluye_carpetas_y_correcciones(self):
        t = c.construir_prompt("x.pdf", "hola", False, {"Universidad": ["tema1.pdf"]},
                               [{"archivo": "f.pdf", "resumen": "factura", "carpeta": "Facturas", "corregido": True}])
        self.assertIn("- Universidad\n    Algunos archivos: tema1.pdf", t)
        self.assertIn("corrigió", t)

    def test_carpetas_no_incluye_temporales(self):
        (self.dl / c.TEMPORALES).mkdir()
        self.assertEqual(set(c.carpetas()), {"Universidad", "Facturas"})


class TestLecturaReal(unittest.TestCase):
    """Usa las herramientas reales de macOS sobre documentos inventados."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def test_pdf(self):
        pdf_minimo(self.d / "a.pdf", "Factura numero 42")
        texto, img = c.extraer(self.d / "a.pdf")
        self.assertIn("Factura numero 42", texto)
        self.assertIsNone(img)

    def test_word(self):
        (self.d / "a.html").write_text("<p>Apuntes de Fisica</p>")
        subprocess.run(["textutil", "-convert", "docx", str(self.d / "a.html")], check=True)
        self.assertIn("Apuntes de Fisica", c.extraer(self.d / "a.docx")[0])

    def test_imagen(self):
        pdf_minimo(self.d / "a.pdf", "x")
        subprocess.run(["sips", "-s", "format", "png", str(self.d / "a.pdf"), "--out", str(self.d / "a.png")],
                       capture_output=True, check=True)
        texto, img = c.extraer(self.d / "a.png")
        self.assertTrue(img and len(img) > 100)

    def test_nombre_raro_en_ventana_no_rompe(self):
        # comprueba que los textos van como argumentos; sin abrir ventana (osascript sin display)
        with mock.patch.object(c.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout="Sí, mover\n")
            c.dialogo('a" & (do shell script "rm -rf ~") & "', ["Sí, mover"], "Sí, mover")
            script = run.call_args[0][0][2]
            self.assertNotIn("rm -rf", script)


if __name__ == "__main__":
    unittest.main(verbosity=1)
