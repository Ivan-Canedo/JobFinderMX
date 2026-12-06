"""Pruebas de la herramienta del archivo de registros, por su línea de comandos y sin red.

Uso, con el Python de un entorno virtual que tiene openpyxl (CONTRIBUTING, «Pruebas»):
    .venv/bin/python -I -B -m unittest discover -s herramientas/pruebas

Sin openpyxl, se saltan. Cada prueba arma una copia ficticia con el script, el 08 y el 11 de la plantilla,
un 04 con la zona horaria y un 06 con empresas ficticias. Los datos son sintéticos. La entrada de importar
sale de correr buscar.py en la copia contra el portal falso de Workday de sus pruebas o, para una bolsa de empleo,
con un archivo de extracción y sin red.
"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import test_buscar
from test_buscar import TABLA_DE_PAISES, WorkdayFalso, ficha, grupo, preferencias, terminos
from test_buscar import modulo_04 as modulo_04_con_region, modulo_06 as modulo_06_con_fichas

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "herramientas" / "registros.py"
SIN_OPENPYXL = importlib.util.find_spec("openpyxl") is None

PESTANAS = ["vacantes", "observaciones", "habilidades_vacante", "documentos", "busquedas", "evaluaciones",
            "informes"]


def modulo_04(zona_horaria="UTC"):
    bloque = {"paises": {}, "localidades": [], "remoto": {"alcance": "cualquiera", "paises": []},
              "zona_horaria": zona_horaria, "moneda": "XTS"}
    return ("# 04 — Preferencias laborales\n\n## PREF-UBICACION — Región\n\nRegión.\n\n```json\n"
            + json.dumps(bloque, indent=2) + "\n```\n")


def modulo_06(ids):
    filas = "".join(f"| {eid} | Empresa ficticia | Objetivo | 0.1 | 2026-10-16 |\n" for eid in ids)
    return ("# 06 — Empresas objetivo y fichas\n\n## CAT-EMPRESAS — Catálogo\n\n"
            "| ID | Empresa | Estado | Versión de ficha | Fecha de comprobación |\n"
            "| --- | --- | --- | --- | --- |\n" + filas + "\n## CAT-REGLAS — Mantenimiento\n\n- Reglas.\n")


def busqueda_ficticia():
    """Lo que registra una búsqueda ficticia, en todas las pestañas. VAC-0001 y OBS-0001 se citan entre sí."""
    return {
        "busquedas": [{"busqueda_id": "BUS-0001", "fecha_hora": "2026-03-02 09:30",
                       "solicitud_alcance": "Búsqueda ficticia", "recursos_versiones": "07 v1.0 | 11 v1.0",
                       "fuentes_consultas_filtros": "herramientas/buscar.py v1.0 | portal ficticio",
                       "cobertura_limitaciones": "2 únicos de 2, completa", "no_revisado_pendientes": "Ninguno",
                       "comparacion_anterior": "Sin búsqueda comparable"}],
        "vacantes": [
            {"vacante_id": "VAC-0001", "empresa_id": "EMP-XA", "job_id": "000123", "titulo": "Puesto ficticio",
             "url_oficial": "https://example.com/empleo/000123", "ubicacion_literal": "Ciudad A1, País A",
             "modalidad_literal": "Hybrid", "region_relacionada": "Dentro", "fecha_publicacion": "2026-02-20",
             "primera_deteccion": "2026-03-02", "ultima_observacion_id": "OBS-0001"},
            {"vacante_id": "VAC-0002", "empresa_id": "EMP-XA", "job_id": "No publicado", "titulo": "Otro puesto",
             "ubicacion_literal": "No publicado", "modalidad_literal": "No publicado",
             "region_relacionada": "Indeterminada", "primera_deteccion": "2026-03-02",
             "ultima_observacion_id": "OBS-0002"}],
        "observaciones": [
            {"observacion_id": "OBS-0001", "vacante_id": "VAC-0001", "busqueda_id": "BUS-0001",
             "fecha_verificacion": "2026-03-02", "estado_vigencia": "Confirmada abierta",
             "motivo": "En listado oficial; detalle no consultado", "url_fuente": "https://example.com/empleo/000123",
             "tipo_fuente": "Oficial"},
            {"observacion_id": "OBS-0002", "vacante_id": "VAC-0002", "busqueda_id": "BUS-0001",
             "fecha_verificacion": "2026-03-02 10:05", "estado_vigencia": "No verificable", "motivo": "error 404",
             "tipo_fuente": "Oficial"}],
        "habilidades_vacante": [
            {"habilidad_observacion_id": "HV-00001", "vacante_id": "VAC-0001", "observacion_id": "OBS-0001",
             "habilidad_literal": "Experience with Python", "habilidad_normalizada": "Python",
             "tipo_requisito": "Obligatorio"}],
        "documentos": [
            {"documento_id": "DOC-0001", "vacante_id": "VAC-0001", "fecha_generacion": "2026-03-03",
             "version_perfil": "1.10", "version_cv_base": "1.0", "idioma": "ES", "formato": "PDF",
             "archivo": "CV_ficticio.pdf", "revision_visual": "Satisfactoria", "texto_extraible": "Satisfactoria"}],
        "evaluaciones": [
            {"evaluacion_id": "EVA-0001", "vacante_id": "VAC-0001", "observacion_id": "OBS-0001",
             "fecha_evaluacion": "2026-03-02", "version_perfil": "1.10", "version_evaluacion": "1.0",
             "condiciones": "Sin exclusiones", "condiciones_detalle": "Sueldo | Remoto",
             "cobertura": "3/4", "nucleos": "Núcleo A: Directa | Núcleo B: Directa | Núcleo C: Insuficiente"}],
        "informes": [{"busqueda_id": "BUS-0001", "vacante_id": "VAC-0001", "evaluacion_id": "EVA-0001"}],
    }


# Lo que leer agrega a las filas de busqueda_ficticia(): el encaje de EVA-0001, calculado desde sus núcleos D D I,
# con su valor exacto.
CALCULADAS_AL_LEER = {"evaluaciones": {"encaje": "★★★☆☆ (3.3)"}}

# Corre el script como `python registros.py ...`, con stdout y stderr en otra codificación. -I ignora
# PYTHONIOENCODING, así que la terminal de Windows se imita en el mismo proceso.
LANZADOR_CON_TERMINAL = """import runpy, sys
for flujo in (sys.stdout, sys.stderr):
    flujo.reconfigure(encoding="{terminal}")
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


@unittest.skipIf(SIN_OPENPYXL, "falta openpyxl: corre las pruebas con el Python del entorno virtual")
class CopiaFicticia(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self._tmp.name)
        (self.dir / "herramientas").mkdir()
        shutil.copy(SCRIPT, self.dir / "herramientas")
        shutil.copy(RAIZ / "11_ESQUEMAS_DE_REGISTROS.md", self.dir)
        shutil.copy(RAIZ / "08_EVALUACION_DE_VACANTES.md", self.dir)
        (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(), encoding="utf-8")
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(modulo_06(["EMP-XA", "EMP-PRUEBA"]), encoding="utf-8")
        self.archivo = self.dir / "Registros.xlsx"

    def tearDown(self):
        self._tmp.cleanup()

    def correr(self, *argumentos, entrada=None, terminal=None):
        """El script de la copia por su línea de comandos; entrada, el JSON que recibe por stdin. terminal: la
        codificación de su stdout y stderr, como la cp1252 de una terminal de Windows; su salida se lee como UTF-8."""
        lanzador = [] if terminal is None else ["-c", LANZADOR_CON_TERMINAL.format(terminal=terminal)]
        return subprocess.run([sys.executable, "-I", "-B", *lanzador, str(self.dir / "herramientas" / "registros.py"),
                               *argumentos], input=None if entrada is None else json.dumps(entrada),
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def ok(self, *argumentos, entrada=None, terminal=None):
        r = self.correr(*argumentos, entrada=entrada, terminal=terminal)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return json.loads(r.stdout)

    def leer(self, pestana, *argumentos):
        return self.ok("leer", pestana, *argumentos)

    def assertRechazaSinEscribir(self, orden, entrada, *textos):
        antes = self.archivo.read_bytes()
        r = self.correr(orden, entrada=entrada)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for t in textos:
            self.assertIn(t, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.archivo.read_bytes(), antes)


class Crear(CopiaFicticia):
    def test_crea_el_archivo_con_las_pestanas_del_esquema_vacias(self):
        creado = self.ok("crear")
        self.assertTrue(self.archivo.is_file())
        self.assertEqual(list(creado["pestanas"]), PESTANAS)
        self.assertEqual(creado["pestanas"]["busquedas"][0], "busqueda_id")
        # informes guarda solo los IDs; las columnas calculadas las da el comando informe.
        self.assertEqual(creado["pestanas"]["informes"], ["busqueda_id", "vacante_id", "evaluacion_id"])
        for pestana in PESTANAS:
            with self.subTest(pestana=pestana):
                self.assertEqual(self.leer(pestana), [])

    def test_no_sobrescribe_un_archivo_que_ya_existe(self):
        self.ok("crear")
        self.ok("agregar", entrada={"busquedas": busqueda_ficticia()["busquedas"]})
        r = self.correr("crear")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("ya existe", r.stderr)
        self.assertEqual(len(self.leer("busquedas")), 1)

    def test_si_11_cambia_una_columna_avisa_que_el_archivo_no_coincide(self):
        self.ok("crear")
        modulo = self.dir / "11_ESQUEMAS_DE_REGISTROS.md"
        texto = modulo.read_text(encoding="utf-8")
        modulo.write_text(texto.replace('{"nombre": "comparacion_anterior",', '{"nombre": "comparacion_nueva",'), encoding="utf-8")
        r = self.correr("leer", "busquedas")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("comparacion_nueva", r.stderr)
        self.assertIn("Encabezados", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class Copia(CopiaFicticia):
    """--copia: los módulos, el archivo y la instantánea de otra carpeta, no los de la del script."""

    def test_con_copia_lee_los_modulos_y_escribe_el_archivo_y_la_instantanea_en_esa_carpeta(self):
        otra = self.dir / "otra copia"
        otra.mkdir()
        for modulo in ("04_PREFERENCIAS_LABORALES.md", "06_EMPRESAS_OBJETIVO.md", "08_EVALUACION_DE_VACANTES.md",
                       "11_ESQUEMAS_DE_REGISTROS.md"):
            (self.dir / modulo).rename(otra / modulo)
        self.ok("--copia", str(otra), "crear")
        self.ok("--copia", str(otra), "agregar", entrada=busqueda_ficticia())
        self.assertTrue((otra / "Registros.xlsx").is_file())
        self.assertTrue((otra / "instantanea" / "vacantes.md").is_file())
        self.assertFalse(self.archivo.exists())
        self.assertFalse((self.dir / "instantanea").exists())
        self.assertEqual(self.ok("--copia", str(otra), "leer", "vacantes", "--id", "VAC-0001")[0]["titulo"],
                         "Puesto ficticio")

    def test_con_una_copia_que_no_existe_falla_y_la_nombra(self):
        r = self.correr("--copia", str(self.dir / "no existe"), "crear")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("--copia", r.stderr)
        self.assertIn("no existe", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class Agregar(CopiaFicticia):
    def setUp(self):
        super().setUp()
        self.columnas = self.ok("crear")["pestanas"]

    def test_agrega_las_filas_de_todas_las_pestanas_y_se_leen_tal_como_se_escribieron(self):
        busqueda = busqueda_ficticia()
        agregadas = self.ok("agregar", entrada=busqueda)
        self.assertEqual(agregadas["agregadas"], {p: len(filas) for p, filas in busqueda.items()})
        for pestana, filas in busqueda.items():
            with self.subTest(pestana=pestana):
                # Las columnas que la fila no trae se leen vacías; «000123» y «1.10» siguen siendo texto.
                esperadas = [{c: f.get(c, "") for c in self.columnas[pestana]} | CALCULADAS_AL_LEER.get(pestana, {})
                             for f in filas]
                self.assertEqual(self.leer(pestana), esperadas)

    def test_un_texto_que_empieza_con_igual_se_guarda_como_texto_y_no_como_formula(self):
        import openpyxl
        busqueda = busqueda_ficticia()
        busqueda["habilidades_vacante"][0]["habilidad_literal"] = '=HYPERLINK("https://example.com","Python")'
        self.ok("agregar", entrada=busqueda)
        self.ok("actualizar", entrada={"observaciones": [{"observacion_id": "OBS-0002", "motivo": "=1+1"}]})
        libro = openpyxl.load_workbook(self.archivo)
        for pestana, celda in (("habilidades_vacante", "D2"), ("observaciones", "F3")):
            with self.subTest(pestana=pestana):
                self.assertEqual(libro[pestana][celda].data_type, "s")
        self.assertEqual(self.leer("observaciones", "--id", "OBS-0002")[0]["motivo"], "=1+1")

    def test_rechaza_las_filas_que_no_cumplen_el_esquema_y_no_escribe_ninguna(self):
        def con(pestana, cambios, indice=0):
            busqueda = busqueda_ficticia()
            busqueda[pestana][indice].update(cambios)
            return busqueda

        def sin(pestana, columna):
            busqueda = busqueda_ficticia()
            del busqueda[pestana][0][columna]
            return busqueda

        repetida = busqueda_ficticia()
        repetida["habilidades_vacante"].append(dict(repetida["habilidades_vacante"][0], habilidad_literal="Python"))
        informe_doble = busqueda_ficticia()
        informe_doble["informes"].append(dict(informe_doble["informes"][0]))
        casos = {
            "fecha irreal": (con("vacantes", {"fecha_publicacion": "2026-13-45"}), "fecha_publicacion"),
            "hora donde no se admite": (con("evaluaciones", {"fecha_evaluacion": "2026-03-02 10:00"}),
                                        "fecha_evaluacion"),
            "hora irreal": (con("observaciones", {"fecha_verificacion": "2026-03-02 25:00"}, 1),
                            "fecha_verificacion"),
            "URL sin protocolo": (con("vacantes", {"url_oficial": "example.com/empleo/000123"}), "url_oficial"),
            "valor fuera de la lista": (con("vacantes", {"region_relacionada": "Cerca"}), "region_relacionada"),
            "empresa fuera de 06": (con("vacantes", {"empresa_id": "EMP-ZZ"}), "empresa_id", "06"),
            "ID mal formado": (con("documentos", {"documento_id": "DOC-1"}), "documento_id"),
            "ID repetido": (repetida, "habilidad_observacion_id", "HV-00001"),
            "obligatoria vacía": (sin("vacantes", "titulo"), "titulo"),
            "obligatoria vacía sin duplicado_de": (con("vacantes", {"ultima_observacion_id": ""}),
                                                   "ultima_observacion_id"),
            "referencia inexistente": (con("observaciones", {"busqueda_id": "BUS-0099"}), "busqueda_id", "BUS-0099"),
            "observación de otra vacante": (con("evaluaciones", {"observacion_id": "OBS-0002"}), "observacion_id"),
            "duplicada de sí misma": (con("vacantes", {"duplicado_de": "VAC-0001"}), "duplicado_de"),
            "pareja repetida en informes": (informe_doble, "vacante_id"),
            "patrón": (con("documentos", {"version_perfil": "1"}), "version_perfil"),
            "columna desconocida": (con("vacantes", {"salario": "1000"}), "salario"),
            "columna calculada": (con("informes", {"encaje": "★★★☆☆"}), "encaje"),
            "encaje escrito en evaluaciones": (con("evaluaciones", {"encaje": "★★★☆☆"}), "encaje", "nucleos"),
            "núcleo sin categoría": (con("evaluaciones", {"nucleos": "Núcleo A: Directa | Núcleo B"}), "nucleos",
                                     "Núcleo B"),
            "núcleo con categoría inexistente": (con("evaluaciones", {"nucleos": "Núcleo A: Parcial"}), "nucleos",
                                                 "Parcial", "Académica/formativa"),
            "valor que no es texto": (con("vacantes", {"job_id": 123}), "job_id"),
            "pestaña desconocida": ({"postulaciones": [{"vacante_id": "VAC-0001"}]}, "postulaciones"),
            "filas que no son lista": ({"vacantes": {"vacante_id": "VAC-0001"}}, "vacantes"),
            "entrada que no es objeto": ([busqueda_ficticia()], "objeto"),
        }
        for caso, (entrada, *textos) in casos.items():
            with self.subTest(caso):
                self.assertRechazaSinEscribir("agregar", entrada, *textos)

    def test_una_fila_que_repite_un_id_ya_registrado_se_rechaza(self):
        self.ok("agregar", entrada=busqueda_ficticia())
        self.assertRechazaSinEscribir("agregar", {"busquedas": busqueda_ficticia()["busquedas"]}, "busqueda_id",
                                      "BUS-0001")

    def test_las_referencias_se_resuelven_con_las_filas_ya_registradas(self):
        busqueda = busqueda_ficticia()
        self.ok("agregar", entrada={p: busqueda[p] for p in ("busquedas", "vacantes", "observaciones")})
        self.ok("agregar", entrada={p: busqueda[p] for p in ("evaluaciones", "informes")})
        self.assertEqual([f["evaluacion_id"] for f in self.leer("informes")], ["EVA-0001"])


class Actualizar(CopiaFicticia):
    def setUp(self):
        super().setUp()
        self.ok("crear")
        self.ok("agregar", entrada=busqueda_ficticia())

    def test_cambia_solo_las_columnas_dadas_de_la_fila_con_ese_id(self):
        antes = self.leer("vacantes")
        segunda = busqueda_ficticia()["busquedas"][0] | {"busqueda_id": "BUS-0002"}
        observacion = busqueda_ficticia()["observaciones"][0] | {"observacion_id": "OBS-0003", "busqueda_id": "BUS-0002"}
        self.ok("agregar", entrada={"busquedas": [segunda], "observaciones": [observacion]})
        cambio = {"vacante_id": "VAC-0001", "titulo": "Puesto ficticio (nuevo título)", "ultima_observacion_id": "OBS-0003"}
        self.assertEqual(self.ok("actualizar", entrada={"vacantes": [cambio]}), {"actualizadas": {"vacantes": 1}})
        self.assertEqual(self.leer("vacantes"), [antes[0] | cambio, antes[1]])

    def test_una_fila_absorbida_puede_quedar_sin_ultima_observacion(self):
        cambio = {"vacante_id": "VAC-0002", "duplicado_de": "VAC-0001", "ultima_observacion_id": ""}
        self.ok("actualizar", entrada={"vacantes": [cambio]})
        self.assertEqual(self.leer("vacantes", "--id", "VAC-0002")[0]["duplicado_de"], "VAC-0001")

    def test_rechaza_los_cambios_invalidos_y_no_escribe_ninguno(self):
        casos = {
            "ID inexistente": ({"vacantes": [{"vacante_id": "VAC-0099", "titulo": "x"}]}, "VAC-0099"),
            "valor inválido": ({"vacantes": [{"vacante_id": "VAC-0001", "titulo": "x"},
                                             {"vacante_id": "VAC-0002", "fecha_publicacion": "2026-02-30"}]},
                               "VAC-0002", "fecha_publicacion"),
            "sin el ID de la fila": ({"vacantes": [{"titulo": "x"}]}, "vacante_id"),
            "pestaña sin ID propio": ({"informes": [{"busqueda_id": "BUS-0001", "evaluacion_id": "EVA-0001"}]},
                                      "informes"),
            "encaje escrito": ({"evaluaciones": [{"evaluacion_id": "EVA-0001", "encaje": "★★★★★"}]}, "encaje"),
            "núcleo con categoría inexistente": ({"evaluaciones": [{"evaluacion_id": "EVA-0001",
                                                                    "nucleos": "Núcleo A: Directa | Núcleo B: Media"}]},
                                                 "EVA-0001", "nucleos", "Media"),
        }
        for caso, (entrada, *textos) in casos.items():
            with self.subTest(caso):
                self.assertRechazaSinEscribir("actualizar", entrada, *textos)


class Leer(CopiaFicticia):
    def test_filtra_por_id_en_la_primera_columna_o_en_la_que_se_pida(self):
        self.ok("crear")
        self.ok("agregar", entrada=busqueda_ficticia())
        self.assertEqual([f["vacante_id"] for f in self.leer("vacantes", "--id", "VAC-0002", "VAC-0099")], ["VAC-0002"])
        self.assertEqual([f["observacion_id"] for f in self.leer("observaciones", "--columna", "vacante_id",
                                                                 "--id", "VAC-0001")], ["OBS-0001"])

    def test_evaluaciones_trae_el_encaje_calculado_en_su_lugar_y_la_excluida_sin_encaje(self):
        self.ok("crear")
        busqueda = busqueda_ficticia()
        busqueda["evaluaciones"].append(dict(busqueda["evaluaciones"][0], evaluacion_id="EVA-0002",
                                             vacante_id="VAC-0002", observacion_id="OBS-0002", condiciones="Excluida",
                                             condiciones_detalle="Duración: «6-month contract»", cobertura="",
                                             nucleos=""))
        self.ok("agregar", entrada=busqueda)
        evaluaciones = self.leer("evaluaciones")
        self.assertEqual([e["encaje"] for e in evaluaciones], ["★★★☆☆ (3.3)", ""])
        columnas = list(evaluaciones[0])
        self.assertEqual(columnas[columnas.index("encaje") - 1:columnas.index("encaje") + 2],
                         ["condiciones_detalle", "encaje", "cobertura"])
        self.assertEqual(self.leer("evaluaciones", "--id", "EVA-0001")[0]["encaje"], "★★★☆☆ (3.3)")

    def test_sin_el_archivo_dice_que_lo_crea_configurar(self):
        r = self.correr("leer", "vacantes")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("/configurar", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class TerminalEnCp1252(CopiaFicticia):
    """Con la terminal de Windows en cp1252, el script escribe en UTF-8 lo que cp1252 no tiene, como «★»."""

    def test_leer_e_informe(self):
        self.ok("crear")
        self.ok("agregar", entrada=busqueda_ficticia())
        self.assertEqual(self.ok("leer", "evaluaciones", terminal="cp1252")[0]["encaje"], "★★★☆☆ (3.3)")
        self.assertIn("★★★☆☆", json.dumps(self.ok("informe", "BUS-0001", terminal="cp1252"), ensure_ascii=False))

    def test_la_ayuda(self):
        r = self.correr("--help", terminal="cp1252")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("★", r.stdout)


def hoy():
    """La fecha de hoy en la zona horaria del 04 ficticio (UTC), la que usa el comando informe."""
    return dt.datetime.now(dt.timezone.utc).date()


def hace(dias):
    return (hoy() - dt.timedelta(days=dias)).isoformat()


class Informe(CopiaFicticia):
    def setUp(self):
        super().setUp()
        self.ok("crear")

    def test_la_tabla_de_una_busqueda_calcula_las_columnas_de_informes(self):
        def vacante(n, job_id, publicada, detectada, url=""):
            return {"vacante_id": f"VAC-000{n}", "empresa_id": "EMP-XA", "job_id": job_id, "titulo": f"Puesto {n}",
                    "url_oficial": url, "region_relacionada": "Dentro", "fecha_publicacion": publicada,
                    "primera_deteccion": detectada, "ultima_observacion_id": f"OBS-000{n}"}

        def observacion(n):
            return {"observacion_id": f"OBS-000{n}", "vacante_id": f"VAC-000{n}", "busqueda_id": "BUS-0002",
                    "fecha_verificacion": hace(0), "estado_vigencia": "Confirmada abierta", "motivo": "En listado",
                    "tipo_fuente": "Oficial"}

        def evaluacion(n, condiciones, detalle, cobertura="", nucleos=""):
            return {"evaluacion_id": f"EVA-000{n}", "vacante_id": f"VAC-000{n}", "observacion_id": f"OBS-000{n}",
                    "fecha_evaluacion": hace(0), "version_perfil": "1.0", "version_evaluacion": "1.0",
                    "condiciones": condiciones, "condiciones_detalle": detalle,
                    "cobertura": cobertura, "nucleos": nucleos}

        busqueda = busqueda_ficticia()
        busqueda["busquedas"].append(dict(busqueda["busquedas"][0], busqueda_id="BUS-0002", fecha_hora=hace(0)))
        busqueda["vacantes"] += [
            vacante(3, "R-3", hace(25), hace(3), "https://example.com/empleo/R-3"),
            # Sin distinguir mayúsculas: también es «sin Job ID».
            vacante(4, "no publicado", "", hace(3)),
            vacante(5, "", "", hace(0)),
            vacante(6, "R-6", hace(20), hace(0)),
            vacante(7, "R-7", hace(19), hace(25)),
            vacante(8, "R-8", hace(0), hace(0))]
        busqueda["observaciones"] += [observacion(n) for n in range(3, 9)]
        busqueda["evaluaciones"] += [
            evaluacion(3, "Sin exclusiones", "Sueldo | Duración | Relación | Horario", "4/4",
                       "Núcleo A: Directa | Núcleo B: Transferible"),
            evaluacion(4, "Excluida", "Duración: «6-month contract» | Relación: «Freelance»"),
            evaluacion(5, "Sin exclusiones", "Ninguno", "", "Núcleo A: Directa | Núcleo B: Insuficiente"),
            evaluacion(6, "Sin exclusiones", "Sueldo | Modalidad | Viajes", "2/3, 1 solo académico",
                       "Núcleo C: Académica/formativa | Núcleo D: Directa"),
            evaluacion(7, "Sin exclusiones", "Ubicación", "1/4", "Núcleo A: Insuficiente"),
            evaluacion(8, "Sin exclusiones", "Ninguno", "0/2", "Núcleo A: Académica/formativa")]
        busqueda["informes"] += [{"busqueda_id": "BUS-0002", "vacante_id": f"VAC-000{n}", "evaluacion_id": f"EVA-000{n}"}
                                 for n in (3, 4, 5, 6, 7, 8)]
        self.ok("agregar", entrada=busqueda)
        tabla = self.ok("informe", "BUS-0002")
        # Por estrellas, con la excluida al final.
        self.assertEqual([[f[c] for c in ("empresa", "vacante", "encaje", "antiguedad", "alertas", "url_oficial")]
                          for f in tabla], [
            ["XA", "R-3 — Puesto 3", "★★★★☆ · 4/4", "25 d · antigua", "—", "https://example.com/empleo/R-3"],
            ["XA", "R-6 — Puesto 6", "★★★☆☆ · 2/3, 1 solo académico", "20 d · antigua",
             "Académica: Núcleo C · Pendiente: modalidad, viajes", ""],
            ["XA", "sin Job ID — Puesto 5", "★★☆☆☆", "—", "Insuficiente: Núcleo B", ""],
            ["XA", "R-8 — Puesto 8", "★☆☆☆☆ · 0/2", "0 d", "Académica: Núcleo A", ""],
            # Detectada antes de su fecha de publicación: cuenta desde la más antigua de las dos.
            ["XA", "R-7 — Puesto 7", "☆☆☆☆☆ · 1/4", "25 d · antigua", "Insuficiente: Núcleo A · Pendiente: ubicación",
             ""],
            ["XA", "sin Job ID — Puesto 4", "—", "≥ 3 d", "Excluida: Duración: «6-month contract»; Relación: «Freelance»",
             ""]])
        self.assertEqual([(f["busqueda_id"], f["vacante_id"], f["evaluacion_id"]) for f in tabla],
                         [("BUS-0002", f"VAC-000{n}", f"EVA-000{n}") for n in (3, 6, 5, 8, 7, 4)])
        self.assertEqual(len(self.ok("informe", "BUS-0001")), 1)

    def busqueda_con(self, registradas):
        """busqueda_ficticia() con una vacante evaluada en BUS-0001 por cada (patrón, días), desde R-3, en ese orden
        de registro y sin la de la ficticia. El patrón son las categorías de sus núcleos (D directa, T transferible,
        A académica/formativa, I insuficiente), o «Excluida»; los días, desde su fecha de publicación, o None para
        dejar las fechas de la ficticia."""
        letras = {"D": "Directa", "T": "Transferible", "A": "Académica/formativa", "I": "Insuficiente"}
        busqueda = busqueda_ficticia()
        base = (busqueda["vacantes"][0], busqueda["observaciones"][0], busqueda["evaluaciones"][0])
        busqueda["informes"] = []
        for n, (patron, dias) in enumerate(registradas, 3):
            vacante, observacion, evaluacion = (dict(f) for f in base)
            vacante.update(vacante_id=f"VAC-{n:04}", job_id=f"R-{n}", ultima_observacion_id=f"OBS-{n:04}")
            if dias is not None:
                vacante.update(fecha_publicacion=hace(dias), primera_deteccion=hace(0))
            observacion.update(observacion_id=f"OBS-{n:04}", vacante_id=f"VAC-{n:04}")
            evaluacion.update(evaluacion_id=f"EVA-{n:04}", vacante_id=f"VAC-{n:04}", observacion_id=f"OBS-{n:04}")
            if patron == "Excluida":
                evaluacion.update(condiciones="Excluida", condiciones_detalle="Duración: «6-month contract»",
                                  cobertura="", nucleos="")
            else:
                evaluacion["nucleos"] = " | ".join(f"Núcleo {i}: {letras[x]}" for i, x in enumerate(patron.split(), 1))
            busqueda["vacantes"].append(vacante)
            busqueda["observaciones"].append(observacion)
            busqueda["evaluaciones"].append(evaluacion)
            busqueda["informes"].append({"busqueda_id": "BUS-0001", "vacante_id": f"VAC-{n:04}",
                                         "evaluacion_id": f"EVA-{n:04}"})
        return busqueda

    def test_las_estrellas_son_el_promedio_de_los_nucleos_redondeado_con_los_empates_hacia_abajo(self):
        patrones = {"D D I": "★★★☆☆", "D I": "★★☆☆☆", "D T A": "★★★☆☆", "T I I": "★☆☆☆☆", "A I I": "★☆☆☆☆",
                    "I I I": "☆☆☆☆☆", "D D D": "★★★★★"}
        self.ok("agregar", entrada=self.busqueda_con([(patron, None) for patron in patrones]))
        encajes = {f["vacante"].split(" — ")[0]: f["encaje"] for f in self.ok("informe", "BUS-0001")}
        self.assertEqual(encajes, {f"R-{n}": f"{estrellas} · 3/4"
                                   for n, estrellas in enumerate(patrones.values(), 3)})

    def test_ordena_por_estrellas_luego_por_encaje_exacto_y_luego_por_la_mas_nueva_con_las_excluidas_al_final(self):
        # En el orden en que se registran.
        self.ok("agregar", entrada=self.busqueda_con([("Excluida", 1), ("D T A", 2), ("D D I", 9), ("D D I", 3),
                                                      ("T I I", 0)]))
        tabla = self.ok("informe", "BUS-0001")
        # D D I (3.3) arriba de D T A (3.2), las dos ★★★☆☆; entre las dos D D I, la más nueva primero.
        self.assertEqual([(f["vacante"].split(" — ")[0], f["encaje"]) for f in tabla], [
            ("R-6", "★★★☆☆ · 3/4"), ("R-5", "★★★☆☆ · 3/4"), ("R-4", "★★★☆☆ · 3/4"), ("R-7", "★☆☆☆☆ · 3/4"),
            ("R-3", "—")])
        informes = (self.dir / "instantanea" / "informes.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\| \[(R-\d+) ", informes, re.M), ["R-6", "R-5", "R-4", "R-7", "R-3"])

    def test_una_busqueda_inexistente_falla_con_un_mensaje_claro(self):
        r = self.correr("informe", "BUS-0099")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("BUS-0099", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_sin_una_zona_horaria_usable_en_04_dice_que_falta(self):
        self.ok("agregar", entrada={"busquedas": busqueda_ficticia()["busquedas"]})
        for zona, textos in ((None, ("zona_horaria", "/configurar", "paso 4")),
                             ("Region/Inexistente", ("Region/Inexistente", "tzdata"))):
            with self.subTest(zona=zona):
                (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(zona), encoding="utf-8")
                r = self.correr("informe", "BUS-0001")
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                for t in textos:
                    self.assertIn(t, r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_el_umbral_de_antigua_sale_de_eval_acuerdos_en_08(self):
        modulo = self.dir / "08_EVALUACION_DE_VACANTES.md"
        texto = modulo.read_text(encoding="utf-8")
        linea = "- **Marca «antigua»:** a partir de 20 días publicada"
        self.assertEqual(texto.count(linea), 1)
        busqueda = busqueda_ficticia()
        busqueda["vacantes"][0].update(fecha_publicacion=hace(25), primera_deteccion=hace(0))
        self.ok("agregar", entrada=busqueda)
        self.assertEqual(self.ok("informe", "BUS-0001")[0]["antiguedad"], "25 d · antigua")
        # En cifras, con negritas o sin ellas.
        for nueva in ("a partir de 30 días", "a partir de **30 días**"):
            with self.subTest(nueva=nueva):
                modulo.write_text(texto.replace(linea, linea.replace("a partir de 20 días", nueva)), encoding="utf-8")
                self.assertEqual(self.ok("informe", "BUS-0001")[0]["antiguedad"], "25 d")
        self.ok("instantanea")
        self.assertIn("- **antigüedad:** 25 d\n", (self.dir / "instantanea" / "vacantes.md").read_text(encoding="utf-8"))

    def test_sin_acuerdo_en_08_el_umbral_es_de_20_dias(self):
        modulo = self.dir / "08_EVALUACION_DE_VACANTES.md"
        texto = modulo.read_text(encoding="utf-8")
        modulo.write_text(re.sub(r"^- \*\*Marca «antigua»:\*\*.*\n", "", texto, count=1, flags=re.M), encoding="utf-8")
        busqueda = busqueda_ficticia()
        busqueda["vacantes"][0].update(fecha_publicacion=hace(20), primera_deteccion=hace(0))
        self.ok("agregar", entrada=busqueda)
        self.assertEqual(self.ok("informe", "BUS-0001")[0]["antiguedad"], "20 d · antigua")

    def test_un_umbral_sin_numero_en_08_dice_donde_corregirlo(self):
        self.ok("agregar", entrada={"busquedas": busqueda_ficticia()["busquedas"]})
        modulo = self.dir / "08_EVALUACION_DE_VACANTES.md"
        texto = modulo.read_text(encoding="utf-8")
        modulo.write_text(texto.replace("a partir de 20 días publicada", "a partir de veinte días publicada", 1),
                          encoding="utf-8")
        # Las escrituras también la necesitan, para la instantánea: no escriben nada.
        otra = {"busquedas": [dict(busqueda_ficticia()["busquedas"][0], busqueda_id="BUS-0002")]}
        for argumentos, entrada in ((("informe", "BUS-0001"), None), (("agregar",), otra)):
            with self.subTest(orden=argumentos[0]):
                antes = self.archivo.read_bytes()
                r = self.correr(*argumentos, entrada=entrada)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                for t in ("08_EVALUACION_DE_VACANTES.md", "EVAL-ACUERDOS", "Marca «antigua»"):
                    self.assertIn(t, r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertEqual(self.archivo.read_bytes(), antes)

    PESOS = "Directa 5, Transferible 3, Académica/formativa 1.5, Insuficiente 0"

    def con_pesos(self, pesos):
        """El 08 ficticio con otros pesos en su línea «Pesos del encaje», o sin la línea con None."""
        modulo = self.dir / "08_EVALUACION_DE_VACANTES.md"
        texto = (RAIZ / "08_EVALUACION_DE_VACANTES.md").read_text(encoding="utf-8")
        linea = re.search(r"^- \*\*Pesos del encaje:\*\*.*\n", texto, re.M).group(0)
        self.assertEqual(linea.count(self.PESOS), 1)
        modulo.write_text(texto.replace(linea, "" if pesos is None else linea.replace(self.PESOS, pesos)),
                          encoding="utf-8")

    def test_los_pesos_del_encaje_salen_de_eval_acuerdos_y_recalculan_las_evaluaciones_guardadas(self):
        self.ok("agregar", entrada=self.busqueda_con([("D I", None), ("T I I", None), ("D T A", None)]))

        def encajes():
            return [f["encaje"] for f in self.ok("informe", "BUS-0001")]

        self.assertEqual(encajes(), ["★★★☆☆ · 3/4", "★★☆☆☆ · 3/4", "★☆☆☆☆ · 3/4"])
        # Las ya guardadas toman el nivel nuevo sin reevaluarse; con decimales con punto y negritas o sin ellas.
        for pesos in ("Directa 5, Transferible 3, Académica/formativa 1.5, Insuficiente 1",
                      "Directa **5**, Transferible **3**, Académica/formativa **1.5**, Insuficiente **1.0**",
                      "Directa: 5, Transferible: 3, Académica/formativa: 1.5, Insuficiente: 1"):
            with self.subTest(pesos=pesos):
                self.con_pesos(pesos)
                self.assertEqual(encajes(), ["★★★☆☆ · 3/4", "★★★☆☆ · 3/4", "★★☆☆☆ · 3/4"])
        self.assertEqual(self.leer("evaluaciones", "--id", "EVA-0003")[0]["encaje"], "★★★☆☆ (3.0)")
        self.ok("instantanea")
        self.assertIn("- **encaje:** ★★★☆☆ (3.0)\n",
                      (self.dir / "instantanea" / "vacantes.md").read_text(encoding="utf-8"))

    def test_sin_la_linea_de_pesos_en_08_valen_los_de_por_defecto(self):
        self.con_pesos(None)
        self.ok("agregar", entrada=self.busqueda_con([("D D I", None), ("D I", None), ("A I I", None)]))
        self.assertEqual([f["encaje"] for f in self.ok("informe", "BUS-0001")],
                         ["★★★☆☆ · 3/4", "★★☆☆☆ · 3/4", "★☆☆☆☆ · 3/4"])
        self.assertEqual(self.leer("evaluaciones", "--id", "EVA-0003")[0]["encaje"], "★★★☆☆ (3.3)")

    def test_una_linea_de_pesos_que_no_se_puede_leer_dice_donde_corregirla(self):
        self.ok("agregar", entrada={"busquedas": busqueda_ficticia()["busquedas"]})
        otra = {"busquedas": [dict(busqueda_ficticia()["busquedas"][0], busqueda_id="BUS-0002")]}
        for pesos in ("Directa 5, Transferible 3, Académica/formativa 1.5, Insuficiente cero",
                      "Directa 5, Transferible 3, Insuficiente 0",
                      "Directa 6, Transferible 3, Académica/formativa 1.5, Insuficiente 0",
                      "Directa 5, Transferible 3, Académica/formativa 1,5, Insuficiente 0",
                      "Directa 5, Transferible 3, Académica/formativa 1.5, Insuficiente -1"):
            self.con_pesos(pesos)
            # Las escrituras también los necesitan, para la instantánea: no escriben nada.
            for argumentos, entrada in ((("informe", "BUS-0001"), None), (("agregar",), otra)):
                with self.subTest(pesos=pesos, orden=argumentos[0]):
                    antes = self.archivo.read_bytes()
                    r = self.correr(*argumentos, entrada=entrada)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    for t in ("08_EVALUACION_DE_VACANTES.md", "EVAL-ACUERDOS", "Pesos del encaje", pesos):
                        self.assertIn(t, r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertEqual(self.archivo.read_bytes(), antes)


class Instantanea(CopiaFicticia):
    """La instantánea que lee el canal Web (11/REG-INSTANTANEA): informes.md y vacantes.md en instantanea/."""

    def setUp(self):
        super().setUp()
        self.ok("crear")
        self.carpeta = self.dir / "instantanea"

    def vista(self, nombre):
        return (self.carpeta / nombre).read_text(encoding="utf-8")

    def seccion(self, texto, encabezado):
        """La sección `## ...` que empieza con encabezado, hasta la siguiente."""
        m = re.search(rf"^## {re.escape(encabezado)}.*?(?=^## |\Z)", texto, re.M | re.S)
        self.assertIsNotNone(m, f"falta la sección «## {encabezado}»")
        return m.group(0)

    def test_agregar_y_actualizar_la_regeneran_y_un_rechazo_no_la_toca(self):
        self.assertFalse(self.carpeta.exists())
        self.ok("agregar", entrada=busqueda_ficticia())
        self.assertIn("«Puesto ficticio»", self.vista("vacantes.md"))
        self.ok("actualizar", entrada={"vacantes": [{"vacante_id": "VAC-0001", "titulo": "Título nuevo"}]})
        self.assertIn("«Título nuevo»", self.vista("vacantes.md"))
        self.assertNotIn("«Puesto ficticio»", self.vista("vacantes.md"))
        antes = {n: self.vista(n) for n in ("informes.md", "vacantes.md")}
        self.assertRechazaSinEscribir("agregar", {"vacantes": [{"vacante_id": "VAC-1"}]}, "vacante_id")
        self.assertRechazaSinEscribir("actualizar", {"vacantes": [{"vacante_id": "VAC-0099", "titulo": "x"}]},
                                      "VAC-0099")
        self.assertEqual({n: self.vista(n) for n in antes}, antes)

    def test_la_orden_instantanea_la_regenera_si_se_borro_o_se_edito(self):
        self.ok("agregar", entrada=busqueda_ficticia())
        original = self.vista("vacantes.md")
        (self.carpeta / "vacantes.md").write_text("editada a mano\n", encoding="utf-8")
        (self.carpeta / "informes.md").unlink()
        res = self.ok("instantanea")
        self.assertEqual(sorted(res["archivos"]), ["instantanea/informes.md", "instantanea/vacantes.md"])
        self.assertEqual(self.vista("vacantes.md").split("\n", 3)[3], original.split("\n", 3)[3])
        self.assertIn("BUS-0001", self.vista("informes.md"))

    def test_sin_zona_horaria_en_04_no_escribe_ni_el_archivo_ni_la_instantanea(self):
        (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(None), encoding="utf-8")
        antes = self.archivo.read_bytes()
        r = self.correr("agregar", entrada=busqueda_ficticia())
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("zona_horaria", r.stderr)
        self.assertEqual(self.archivo.read_bytes(), antes)
        self.assertFalse(self.carpeta.exists())

    def test_las_dos_vistas_llevan_la_fecha_de_exportacion(self):
        self.ok("agregar", entrada=busqueda_ficticia())
        for nombre in ("informes.md", "vacantes.md"):
            with self.subTest(nombre):
                encabezado = self.vista(nombre).split("\n## ", 1)[0]
                self.assertRegex(encabezado, rf"Exportada:\*\* {hoy().isoformat()} \d\d:\d\d \(UTC\)")
                self.assertIn("antigüedad está calculada a esa fecha", encabezado)
                self.assertIn("no se edita a mano", encabezado)

    def test_informes_trae_las_ultimas_10_busquedas_con_su_fila_y_su_tabla(self):
        busqueda = busqueda_ficticia()
        base = busqueda["busquedas"][0]
        busqueda["busquedas"] = [dict(base, busqueda_id=f"BUS-{n:04}", fecha_hora=f"2026-03-{n:02} 09:30",
                                      solicitud_alcance=f"Alcance {n}", cobertura_limitaciones=f"Cobertura {n}",
                                      no_revisado_pendientes=f"Pendientes {n}", comparacion_anterior=f"Comparación {n}")
                                 for n in range(1, 13)]
        busqueda["vacantes"][0].update(fecha_publicacion=hace(25), primera_deteccion=hace(0))
        busqueda["evaluaciones"].append(dict(busqueda["evaluaciones"][0], evaluacion_id="EVA-0002",
                                             vacante_id="VAC-0002", observacion_id="OBS-0002",
                                             condiciones="Excluida", condiciones_detalle="Duración: «6-month contract»",
                                             cobertura="", nucleos=""))
        busqueda["informes"] = [{"busqueda_id": "BUS-0012", "vacante_id": "VAC-0001", "evaluacion_id": "EVA-0001"},
                                {"busqueda_id": "BUS-0012", "vacante_id": "VAC-0002", "evaluacion_id": "EVA-0002"}]
        self.ok("agregar", entrada=busqueda)
        texto = self.vista("informes.md")
        self.assertEqual(re.findall(r"^## (BUS-\d+)", texto, re.M), [f"BUS-{n:04}" for n in range(12, 2, -1)])
        ultima = self.seccion(texto, "BUS-0012")
        self.assertIn("2026-03-12 09:30", ultima.splitlines()[0])
        for valor in ("Alcance 12", "Cobertura 12", "Pendientes 12", "Comparación 12"):
            self.assertIn(valor, ultima)
        filas = [linea for linea in ultima.splitlines() if linea.startswith("|")]
        self.assertEqual(filas, [
            "| Vacante | Encaje | Antigüedad | Alertas |",
            "| --- | --- | --- | --- |",
            "| [000123 — Puesto ficticio](https://example.com/empleo/000123) | ★★★☆☆ · 3/4 | 25 d · antigua "
            "| Insuficiente: Núcleo C · Pendiente: remoto |",
            f"| sin Job ID — Otro puesto | — | ≥ {(hoy() - dt.date(2026, 3, 2)).days} d · antigua "
            "| Excluida: Duración: «6-month contract» |"])
        sin_informes = self.seccion(texto, "BUS-0011")
        self.assertFalse([linea for linea in sin_informes.splitlines() if linea.startswith("|")])
        self.assertIn("Sin vacantes evaluadas", sin_informes)

    def test_vacantes_trae_solo_las_evaluadas_no_cerradas_con_su_ultima_observacion_y_evaluacion(self):
        busqueda = busqueda_ficticia()
        busqueda["busquedas"].append(dict(busqueda["busquedas"][0], busqueda_id="BUS-0002"))
        busqueda["vacantes"].append(dict(busqueda["vacantes"][0], vacante_id="VAC-0003", job_id="000999",
                                         titulo="Puesto cerrado", ultima_observacion_id="OBS-0003"))
        busqueda["observaciones"] += [
            dict(busqueda["observaciones"][0], observacion_id="OBS-0003", vacante_id="VAC-0003",
                 estado_vigencia="Cerrada", motivo="«No longer accepting applications»"),
            dict(busqueda["observaciones"][0], observacion_id="OBS-0004", busqueda_id="BUS-0002",
                 fecha_verificacion="2026-03-09", motivo="Sigue en el listado")]
        busqueda["vacantes"][0]["ultima_observacion_id"] = "OBS-0004"
        busqueda["evaluaciones"] += [
            dict(busqueda["evaluaciones"][0], evaluacion_id="EVA-0002", vacante_id="VAC-0003",
                 observacion_id="OBS-0003"),
            dict(busqueda["evaluaciones"][0], evaluacion_id="EVA-0003", fecha_evaluacion="2026-03-09",
                 cobertura="4/4", nucleos="Núcleo A: Directa | Núcleo B: Transferible")]
        # Los requisitos de otra observación de la misma vacante no son los de la evaluada.
        busqueda["observaciones"].append(dict(busqueda["observaciones"][0], observacion_id="OBS-0005",
                                              motivo="Otra lectura"))
        busqueda["habilidades_vacante"].append(dict(busqueda["habilidades_vacante"][0],
                                                    habilidad_observacion_id="HV-00009", observacion_id="OBS-0005",
                                                    habilidad_literal="Requisito de otra observación"))
        self.ok("agregar", entrada=busqueda)
        texto = self.vista("vacantes.md")
        # VAC-0002 no tiene evaluación y VAC-0003 está cerrada.
        self.assertEqual(re.findall(r"^## (.*)", texto, re.M), ["VAC-0001 · 000123 · EMP-XA · «Puesto ficticio»"])
        seccion = self.seccion(texto, "VAC-0001")
        for valor in ("<https://example.com/empleo/000123>", "Ciudad A1, País A", "Hybrid", "Dentro", "2026-02-20",
                      "2026-03-02", "### Última observación: OBS-0004", "2026-03-09", "Sigue en el listado",
                      "### Última evaluación: EVA-0003", "- **encaje:** ★★★★☆ (4.0)\n", "4/4", "Núcleo A: Directa",
                      "### Requisitos de OBS-0001", "Experience with Python"):
            self.assertIn(valor, seccion)
        # Ni el historial de observaciones, ni las evaluaciones anteriores, ni documentos.
        for ausente in ("En listado oficial", "EVA-0001", "Requisito de otra observación", "CV_ficticio.pdf",
                        "DOC-0001"):
            self.assertNotIn(ausente, texto)

    def test_los_requisitos_van_agrupados_por_frase_literal(self):
        busqueda = busqueda_ficticia()
        hv = busqueda["habilidades_vacante"][0]
        busqueda["habilidades_vacante"] = [
            dict(hv, habilidad_observacion_id="HV-00001", habilidad_literal="Python or R", habilidad_normalizada="Python"),
            dict(hv, habilidad_observacion_id="HV-00002", habilidad_literal="Excel | Sheets", habilidad_normalizada="Excel",
                 tipo_requisito="Deseable"),
            dict(hv, habilidad_observacion_id="HV-00003", habilidad_literal="Python or R", habilidad_normalizada="R"),
            dict(hv, habilidad_observacion_id="HV-00004", habilidad_literal="Strong *communication*",
                 habilidad_normalizada="", tipo_requisito="Ambiguo")]
        self.ok("agregar", entrada=busqueda)
        seccion = self.seccion(self.vista("vacantes.md"), "VAC-0001")
        self.assertIn("### Requisitos de OBS-0001", seccion)
        filas = [linea for linea in seccion.splitlines() if linea.startswith("|")]
        self.assertEqual(filas, [
            "| Frase literal | Normalizados | Tipo |",
            "| --- | --- | --- |",
            "| Python or R | Python; R | Obligatorio |",
            r"| Excel \| Sheets | Excel | Deseable |",
            r"| Strong \*communication\* | — | Ambiguo |"])

    def test_avisa_en_stderr_si_pasa_de_300_kb_sin_fallar(self):
        busqueda = busqueda_ficticia()
        hv = busqueda["habilidades_vacante"][0]
        busqueda["habilidades_vacante"] = [dict(hv, habilidad_observacion_id=f"HV-{n:05}",
                                                habilidad_literal=f"Requisito {n} " + "x" * 400) for n in range(1, 801)]
        r = self.correr("agregar", entrada=busqueda)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("300 KB", r.stderr)
        self.assertGreater(sum(f.stat().st_size for f in self.carpeta.iterdir()), 300 * 1024)
        self.ok("actualizar", entrada={"habilidades_vacante": [{"habilidad_observacion_id": f"HV-{n:05}",
                                                                "habilidad_literal": f"Requisito {n}"}
                                                               for n in range(1, 801)]})
        self.assertNotIn("300 KB", self.correr("instantanea").stderr)

    @unittest.skipIf(shutil.which("markdownlint-cli2") is None, "falta markdownlint-cli2")
    def test_pasa_markdownlint_sin_advertencias(self):
        busqueda = busqueda_ficticia()
        # Textos con Markdown, URLs sueltas y barras, como los que trae un anuncio.
        busqueda["vacantes"][0]["titulo"] = "Analyst [Remote] <EMEA> | #1 *team*:"
        busqueda["observaciones"][0]["motivo"] = "Visto en https://example.com/a_b_c y en `código`\nsegunda línea"
        busqueda["habilidades_vacante"][0]["habilidad_literal"] = "_SQL_ or ~~Excel~~ | > 3 years"
        self.ok("agregar", entrada=busqueda)
        shutil.copy(RAIZ / ".markdownlint-cli2.jsonc", self.dir)
        # La ruta de which: en Windows es un .cmd, que subprocess no encuentra solo por su nombre.
        r = subprocess.run([shutil.which("markdownlint-cli2"), "--no-globs", "instantanea/informes.md", "instantanea/vacantes.md"],
                           cwd=self.dir, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class WorkdaySinDetalle(WorkdayFalso):
    """El portal falso de Workday, con error en el detalle de los anuncios de sin_detalle."""

    def __init__(self, anuncios, sin_detalle=()):
        super().__init__(anuncios)
        self.sin_detalle = set(sin_detalle)

    def __call__(self, url, *argumentos, **opciones):
        if url.startswith(self.API + "/job/") and url.rsplit("_", 1)[-1] in self.sin_detalle:
            raise self.script.Fallo(f"HTTP 500 en {url}", 500)
        return super().__call__(url, *argumentos, **opciones)


def anuncio(job_id, ubicacion, **otros):
    pais = "País C" if "País C" in ubicacion else "País A"
    return {"id": job_id, "pais": pais, "ubicaciones": [ubicacion], **otros}


PRIMERA = [anuncio("R-1", "Ciudad A1, País A"),
           anuncio("R-2", "País A"),  # solo el país: «revisar ubicación»
           anuncio("R-4", "Ciudad A1, País A"),  # su detalle falla: «revisar vigencia»
           anuncio("R-3", "Ciudad C1, País C", modalidad="Remote")]  # remota fuera de la región
DETALLE_R4 = WorkdayFalso.API + "/job/Lugar/Puesto_R-4"


class Importar(CopiaFicticia):
    """importar registra la salida de buscar.py con un archivo de decisiones (07/BUS-REGISTRO)."""

    def setUp(self):
        super().setUp()
        shutil.copy(RAIZ / "herramientas" / "buscar.py", self.dir / "herramientas")
        (self.dir / "herramientas" / "paises.json").write_text(json.dumps(TABLA_DE_PAISES, ensure_ascii=False),
                                                                encoding="utf-8")
        (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(
            modulo_04_con_region(preferencias([grupo("XA", ["Estado A"], ["Ciudad A1"])], alcance="cualquiera")),
            encoding="utf-8")
        fichas = {"EMP-ACME": ficha("EMP-ACME", {"plataforma": "workday", "portal": WorkdayFalso.PORTAL}),
                  "EMP-ROTA": ficha("EMP-ROTA", {"plataforma": "inexistente", "portal": "https://x"})}
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(modulo_06_con_fichas(fichas), encoding="utf-8")
        self.sesion = self.dir / "sesion"
        self.sesion.mkdir()
        self.ok("crear")

    def buscar(self, anuncios, *empresas, sin_detalle=(), codigo_esperado=0):
        """Corre buscar.py de la copia con el portal falso y devuelve la ruta de su salida JSON."""
        portal = WorkdaySinDetalle(anuncios, sin_detalle)
        especificacion = importlib.util.spec_from_file_location("buscar_copia", self.dir / "herramientas" / "buscar.py")
        script = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(script)
        script.pedir, portal.script = portal, script
        salida = self.sesion / f"busqueda_{len(list(self.sesion.iterdir()))}.json"
        errores, codigo = io.StringIO(), 0
        with mock.patch.object(sys, "argv", ["buscar.py", *(empresas or ["EMP-ACME"]), "--salida", str(salida)]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errores):
            try:
                script.main()
            except SystemExit as e:
                codigo = e.code
        self.assertEqual(codigo, codigo_esperado, errores.getvalue())
        return salida

    def importar(self, salida, decisiones):
        ruta = self.sesion / "decisiones.json"
        ruta.write_text(json.dumps(decisiones, ensure_ascii=False), encoding="utf-8")
        return self.correr("importar", str(salida), str(ruta))

    def decisiones(self, revisar=None, pendientes="Ninguno"):
        return {"solicitud_alcance": "Todas las empresas de 06 con la región de 04",
                "recursos_versiones": "07 v1.4 | 06/EMP-ACME v0.1 | 04 v1.0", "no_revisado_pendientes": pendientes,
                "revisar": revisar or {}}

    def primeras_decisiones(self):
        return self.decisiones({"EMP-ACME": {
            "R-2": {"region_relacionada": "Dentro", "motivo_region": "el portal solo publica Ciudad A1 en País A"},
            DETALLE_R4: {"estado_vigencia": "Confirmada abierta", "motivo": "En listado oficial; detalle no consultado"}}})

    def assertRechazaSinEscribirNada(self, r, *textos):
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for t in textos:
            self.assertIn(t, r.stderr)
        self.assertIn("No se escribió ninguna fila.", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.stdout, "")
        for pestana in ("busquedas", "vacantes", "observaciones"):
            self.assertEqual(self.leer(pestana), [])
        self.assertFalse((self.dir / "instantanea").exists())

    def test_con_la_terminal_en_cp1252_escribe_en_utf8_lo_que_cp1252_no_tiene(self):
        salida = self.buscar(PRIMERA, sin_detalle=["R-4"])
        salida.write_text(salida.read_text(encoding="utf-8").replace("Puesto R-1", "Puesto ★ R-1"), encoding="utf-8")
        ruta = self.sesion / "decisiones.json"
        ruta.write_text(json.dumps(self.primeras_decisiones(), ensure_ascii=False), encoding="utf-8")
        r = self.ok("importar", str(salida), str(ruta), terminal="cp1252")
        self.assertIn("VAC-0001 · Puesto ★ R-1 · —", r["vacantes"])

    def test_una_primera_busqueda_crea_su_fila_sus_vacantes_y_una_observacion_por_cada_una(self):
        salida = self.buscar(PRIMERA, sin_detalle=["R-4"])
        de_buscar = json.loads(salida.read_text(encoding="utf-8"))
        r = self.importar(salida, self.primeras_decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["busqueda_id"], "BUS-0001")
        fecha = de_buscar["fecha_hora"][:10]

        [busqueda] = self.leer("busquedas")
        self.assertEqual(busqueda["fecha_hora"], de_buscar["fecha_hora"])
        self.assertEqual(busqueda["solicitud_alcance"], "Todas las empresas de 06 con la región de 04")
        self.assertEqual(busqueda["recursos_versiones"], "07 v1.4 | 06/EMP-ACME v0.1 | 04 v1.0")
        self.assertRegex(busqueda["fuentes_consultas_filtros"],
                         r"^herramientas/buscar\.py v[0-9.]+ \| EMP-ACME: API de Workday")
        self.assertIn("Location_Country = País A (3 únicos de 3)", busqueda["fuentes_consultas_filtros"])
        self.assertIn("remoteType = Remote", busqueda["fuentes_consultas_filtros"])
        self.assertEqual(busqueda["cobertura_limitaciones"], "EMP-ACME: 4 únicos de 4, completa; detalle leído en 3 de 4")
        self.assertEqual(busqueda["no_revisado_pendientes"], "Ninguno")
        self.assertEqual(busqueda["comparacion_anterior"], "Sin búsqueda comparable")

        vacantes = self.leer("vacantes")
        self.assertEqual([(v["vacante_id"], v["job_id"], v["region_relacionada"], v["ultima_observacion_id"])
                          for v in vacantes],
                         [("VAC-0001", "R-1", "Dentro", "OBS-0001"), ("VAC-0002", "R-2", "Dentro", "OBS-0002"),
                          ("VAC-0003", "", "Dentro", "OBS-0003"), ("VAC-0004", "R-3", "Fuera", "OBS-0004")])
        self.assertEqual({v["primera_deteccion"] for v in vacantes}, {fecha})
        self.assertEqual(vacantes[0] | {"vacante_id": ""}, {
            "vacante_id": "", "empresa_id": "EMP-ACME", "bolsa_id": "", "empresa_literal": "", "job_id": "R-1",
            "titulo": "Puesto R-1", "url_oficial": WorkdayFalso.PORTAL + "/job/Lugar/Puesto_R-1",
            "ubicacion_literal": "Ciudad A1, País A", "modalidad_literal": "", "sueldo_literal": "",
            "region_relacionada": "Dentro", "fecha_publicacion": "2026-10-01",
            "primera_deteccion": fecha, "ultima_observacion_id": "OBS-0001", "duplicado_de": ""})

        observaciones = self.leer("observaciones")
        self.assertEqual([(o["observacion_id"], o["vacante_id"], o["busqueda_id"]) for o in observaciones],
                         [(f"OBS-000{n}", f"VAC-000{n}", "BUS-0001") for n in range(1, 5)])
        self.assertEqual({(o["fecha_verificacion"], o["tipo_fuente"], o["estado_vigencia"]) for o in observaciones},
                         {(fecha, "Oficial", "Confirmada abierta")})
        self.assertEqual(observaciones[0]["motivo"], "Detalle oficial: canApply: true")
        self.assertEqual(observaciones[0]["url_fuente"], WorkdayFalso.API + "/job/Lugar/Puesto_R-1")
        # La decisión de región queda con su motivo en la observación; la de vigencia reemplaza la sugerida.
        self.assertEqual(observaciones[1]["motivo"], "Detalle oficial: canApply: true; región Dentro: el portal solo "
                                                     "publica Ciudad A1 en País A")
        self.assertEqual(observaciones[2]["motivo"], "En listado oficial; detalle no consultado")
        self.assertIn("## BUS-0001", (self.dir / "instantanea" / "informes.md").read_text(encoding="utf-8"))

    def test_devuelve_solo_la_lista_compacta_de_las_vacantes_de_la_busqueda(self):
        r = self.importar(self.buscar(PRIMERA, sin_detalle=["R-4"]), self.primeras_decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"busqueda_id": "BUS-0001", "vacantes": [
            "VAC-0001 · Puesto R-1 · —", "VAC-0002 · Puesto R-2 · —", "VAC-0003 · Puesto R-4 · —",
            "VAC-0004 · Puesto R-3 · —"]})
        self.assertNotIn("Descripción ficticia", r.stdout)

    def test_una_segunda_busqueda_actualiza_las_conocidas_y_compara_con_la_anterior(self):
        self.assertEqual(self.importar(self.buscar(PRIMERA, sin_detalle=["R-4"]), self.primeras_decisiones()).returncode, 0)
        antes = {v["vacante_id"]: v for v in self.leer("vacantes")}
        segunda = [anuncio("R-1", "Ciudad A1, Estado A, País A"), anuncio("R-5", "Ciudad A1, País A"),
                   anuncio("R-3", "Ciudad C1, País C", modalidad="Remote")]
        r = self.importar(self.buscar(segunda), self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout)
        self.assertEqual(res, {"busqueda_id": "BUS-0002", "vacantes": [
            "VAC-0001 · Puesto R-1 · —", "VAC-0005 · Puesto R-5 · —", "VAC-0004 · Puesto R-3 · —"]})

        busqueda = self.leer("busquedas", "--id", "BUS-0002")[0]
        self.assertEqual(busqueda["comparacion_anterior"],
                         "EMP-ACME, contra BUS-0001: nuevos VAC-0005; ya conocidos VAC-0001, VAC-0004; no observados "
                         "esta vez, sin declararlos cerrados: VAC-0002, VAC-0003; cambios: VAC-0001 (ubicacion_literal)")
        vacantes = {v["vacante_id"]: v for v in self.leer("vacantes")}
        self.assertEqual(len(vacantes), 5)
        # La conocida conserva su primera detección y toma lo último observado.
        self.assertEqual(vacantes["VAC-0001"], antes["VAC-0001"] | {
            "ubicacion_literal": "Ciudad A1, Estado A, País A", "ultima_observacion_id": "OBS-0005"})
        self.assertEqual(vacantes["VAC-0004"]["ultima_observacion_id"], "OBS-0007")
        # Las no observadas no cambian ni reciben observación: no se declaran cerradas.
        for vid in ("VAC-0002", "VAC-0003"):
            self.assertEqual(vacantes[vid], antes[vid])
        self.assertEqual(vacantes["VAC-0005"]["primera_deteccion"], busqueda["fecha_hora"][:10])
        observaciones = self.leer("observaciones", "--columna", "busqueda_id", "--id", "BUS-0002")
        self.assertEqual([(o["observacion_id"], o["vacante_id"]) for o in observaciones],
                         [("OBS-0005", "VAC-0001"), ("OBS-0006", "VAC-0005"), ("OBS-0007", "VAC-0004")])
        self.assertEqual(observaciones[0]["motivo"], "Detalle oficial: canApply: true; ubicacion_literal: «Ciudad A1, "
                                                     "País A» → «Ciudad A1, Estado A, País A»")

    def test_la_misma_salida_no_se_importa_dos_veces(self):
        salida = self.buscar(PRIMERA, sin_detalle=["R-4"])
        self.assertEqual(self.importar(salida, self.primeras_decisiones()).returncode, 0)
        antes = self.archivo.read_bytes()
        r = self.importar(salida, self.primeras_decisiones())
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("BUS-0001", r.stderr)
        self.assertEqual(self.archivo.read_bytes(), antes)

    def test_rechaza_sin_escribir_si_queda_una_linea_revisar_o_un_fallo_sin_declarar(self):
        salida = self.buscar(PRIMERA, "EMP-ACME", "EMP-ROTA", sin_detalle=["R-4"], codigo_esperado=1)
        # Sin la decisión de región de R-2 y sin declarar el [FALLO] de EMP-ROTA.
        decisiones = self.primeras_decisiones()
        del decisiones["revisar"]["EMP-ACME"]["R-2"]
        self.assertRechazaSinEscribirNada(self.importar(salida, decisiones), "EMP-ACME, R-2", "revisar ubicación",
                                          "region_relacionada", "EMP-ROTA", "[FALLO]", "no_revisado_pendientes")
        # Un EMP-ID que solo aparece dentro de otro no declara el [FALLO].
        decisiones = self.primeras_decisiones()
        decisiones["no_revisado_pendientes"] = "EMP-ROTAS: sin buscar"
        self.assertRechazaSinEscribirNada(self.importar(salida, decisiones), "EMP-ROTA: salió como [FALLO]")
        # Sin la de vigencia de R-4.
        decisiones = self.primeras_decisiones()
        del decisiones["revisar"]["EMP-ACME"][DETALLE_R4]
        decisiones["no_revisado_pendientes"] = "EMP-ROTA: [FALLO], sin buscar"
        self.assertRechazaSinEscribirNada(self.importar(salida, decisiones), DETALLE_R4, "revisar vigencia",
                                          "estado_vigencia")
        # Con todo atendido, el [FALLO] queda en las fuentes y la cobertura.
        decisiones = self.primeras_decisiones()
        decisiones["no_revisado_pendientes"] = "EMP-ROTA: [FALLO], sin buscar"
        r = self.importar(salida, decisiones)
        self.assertEqual(r.returncode, 0, r.stderr)
        busqueda = self.leer("busquedas")[0]
        for columna in ("fuentes_consultas_filtros", "cobertura_limitaciones"):
            self.assertIn("EMP-ROTA: [FALLO] la plataforma 'inexistente' no tiene adaptador", busqueda[columna])

    DE_BOLSA = ("bolsa_id", "empresa_literal", "sueldo_literal")

    def con_11_anterior(self):
        """Deja la copia con el 11 de antes de las bolsas de empleo, con vacantes sin bolsa_id, empresa_literal ni
        sueldo_literal, que importar sí trae, y quita esas columnas del archivo, que sigue coincidiendo con su 11."""
        import openpyxl
        modulo = self.dir / "11_ESQUEMAS_DE_REGISTROS.md"
        texto = modulo.read_text(encoding="utf-8").replace(', "o_bien": "bolsa_id"', "")
        texto = "".join(linea for linea in texto.splitlines(keepends=True)
                        if not re.search(r'\{"nombre": "(%s)"' % "|".join(self.DE_BOLSA), linea))
        modulo.write_text(texto, encoding="utf-8")
        libro = openpyxl.load_workbook(self.archivo)
        for columna in self.DE_BOLSA:
            libro["vacantes"].delete_cols(next(c.column for c in libro["vacantes"][1] if c.value == columna))
        libro.save(self.archivo)
        self.leer("vacantes")

    def assertRechazaElImporteDeUn11Anterior(self, salida):
        antes = self.archivo.read_bytes()
        instantanea = {p.name: p.read_bytes() for p in (self.dir / "instantanea").glob("*")}
        r = self.importar(salida, self.primeras_decisiones())
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for t in ("vacantes", *self.DE_BOLSA, "/actualizar", "No se escribió ninguna fila."):
            self.assertIn(t, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertEqual(self.archivo.read_bytes(), antes)
        self.assertEqual({p.name: p.read_bytes() for p in (self.dir / "instantanea").glob("*")}, instantanea)

    def test_con_un_11_anterior_a_las_columnas_de_bolsa_rechaza_sin_tocar_el_archivo(self):
        self.con_11_anterior()
        self.assertRechazaElImporteDeUn11Anterior(self.buscar(PRIMERA, sin_detalle=["R-4"]))

    def test_con_un_11_anterior_y_vacantes_ya_registradas_rechaza_sin_tocar_el_archivo(self):
        primera = self.buscar(PRIMERA, sin_detalle=["R-4"])
        self.assertEqual(self.importar(primera, self.primeras_decisiones()).returncode, 0)
        self.con_11_anterior()
        segunda = json.loads(primera.read_text(encoding="utf-8")) | {"fecha_hora": "2030-01-01 10:00"}
        primera.write_text(json.dumps(segunda, ensure_ascii=False), encoding="utf-8")
        self.assertRechazaElImporteDeUn11Anterior(primera)

    def test_una_decision_invalida_rechaza_todo_y_dice_todos_los_errores(self):
        salida = self.buscar(PRIMERA, sin_detalle=["R-4"])
        decisiones = self.primeras_decisiones()
        del decisiones["recursos_versiones"]
        decisiones["revisar"]["EMP-ACME"]["R-2"]["region_relacionada"] = "Cerca"
        decisiones["revisar"]["EMP-ACME"][DETALLE_R4] = {"estado_vigencia": "Abierta"}
        decisiones["revisar"]["EMP-ACME"]["R-99"] = {"region_relacionada": "Dentro", "motivo_region": "x"}
        decisiones["revisar"]["EMP-OTRA"] = {}
        self.assertRechazaSinEscribirNada(
            self.importar(salida, decisiones), "recursos_versiones", "«Cerca»", "«Abierta»", "motivo", "R-99",
            "EMP-OTRA")


def escribir_libro(ruta, pestanas):
    """Un .xlsx con {pestaña: [fila 1, filas...]}, cada fila una lista de valores."""
    import openpyxl
    libro = openpyxl.Workbook()
    libro.remove(libro.active)
    for nombre, filas in pestanas.items():
        pestana = libro.create_sheet(nombre)
        for fila in filas:
            pestana.append(fila)
    libro.save(ruta)


class Migrar(CopiaFicticia):
    """migrar pone al día un archivo de registros de una versión anterior (ADR 0006)."""

    def setUp(self):
        super().setUp()
        self.columnas = self.columnas_de_crear()
        self.sesion = self.dir / "sesion"
        self.sesion.mkdir()
        self.anterior = self.sesion / "anterior.xlsx"

    def columnas_de_crear(self):
        """Las columnas de cada pestaña según crear; el archivo que deja se borra."""
        columnas = self.ok("crear")["pestanas"]
        self.archivo.unlink()
        return columnas

    def test_quita_el_encaje_guardado_en_evaluaciones_y_lo_calcula_desde_los_nucleos(self):
        pestanas = self.libro_1x(busqueda_ficticia())
        # Un archivo 2.x guardaba el encaje que escribía el agente, aquí distinto del que dan sus núcleos.
        pestanas["evaluaciones"][0].insert(pestanas["evaluaciones"][0].index("cobertura"), "encaje")
        pestanas["evaluaciones"][1].insert(pestanas["evaluaciones"][0].index("encaje"), "★☆☆☆☆")
        escribir_libro(self.archivo, pestanas)
        r = self.migrar(self.archivo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["columnas_quitadas"], {"busquedas": ["canal"], "evaluaciones": ["encaje"]})
        self.assertEqual(self.leer("evaluaciones")[0]["encaje"], "★★★☆☆ (3.3)")
        self.assertIn("★★★☆☆ · 3/4", (self.dir / "instantanea" / "informes.md").read_text(encoding="utf-8"))

    def libro_1x(self, busqueda):
        """{pestaña: [encabezados, filas...]} con la forma 1.x: busquedas con canal."""
        pestanas = {}
        for p, columnas in self.columnas.items():
            encabezados = columnas + (["canal"] if p == "busquedas" else [])
            filas = [[f.get(c, "") or None for c in columnas] + (["Code"] if p == "busquedas" else [])
                     for f in busqueda.get(p, [])]
            pestanas[p] = [encabezados] + filas
        return pestanas

    def libro_invalido(self):
        """El libro 1.x de la búsqueda ficticia con tres celdas que no pasan la comprobación, editadas a mano, y una
        fila vacía en medio."""
        busqueda = busqueda_ficticia()
        busqueda["vacantes"][1]["region_relacionada"] = "Cerca"
        busqueda["observaciones"][0]["fecha_verificacion"] = "2026-13-45"
        busqueda["informes"][0]["evaluacion_id"] = "EVA-0099"
        pestanas = self.libro_1x(busqueda)
        pestanas["vacantes"].insert(2, [None] * len(pestanas["vacantes"][0]))
        return pestanas

    def correcciones(self, correcciones):
        ruta = self.sesion / "correcciones.json"
        ruta.write_text(json.dumps(correcciones, ensure_ascii=False), encoding="utf-8")
        return str(ruta)

    def migrar(self, entrada, *argumentos):
        return self.correr("migrar", str(entrada), *argumentos)

    def assertNoEscribe(self, r, codigo, *textos):
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        for t in textos:
            self.assertIn(t, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertFalse(self.archivo.exists())
        self.assertFalse((self.dir / "instantanea").exists())

    def test_con_filas_invalidas_no_escribe_nada_y_lista_todos_los_errores(self):
        escribir_libro(self.anterior, self.libro_invalido())
        r = self.migrar(self.anterior)
        # Pestaña, fila de la entrada y columna; la fila vacía cuenta para el número de fila.
        self.assertNoEscribe(r, 1, "vacantes, fila 4 (VAC-0002): region_relacionada: «Cerca»",
                             "observaciones, fila 2 (OBS-0001): fecha_verificacion: «2026-13-45»",
                             "informes, fila 2: evaluacion_id: «EVA-0099»", "No se escribió ninguna fila.")

    def test_con_correcciones_migra_quita_canal_y_da_los_conteos(self):
        escribir_libro(self.anterior, self.libro_invalido())
        antes = self.anterior.read_bytes()
        correcciones = self.correcciones({
            "vacantes": {"VAC-0002": {"region_relacionada": "Indeterminada"}},
            "observaciones": {"OBS-0001": {"fecha_verificacion": "2026-03-02"}},
            "informes": {"fila 2": {"evaluacion_id": "EVA-0001"}}})
        r = self.migrar(self.anterior, "--correcciones", correcciones)
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout)
        esperadas = {p: len(f) for p, f in busqueda_ficticia().items()}
        self.assertEqual(res["conteos"], {p: {"entrada": n, "archivo": n} for p, n in esperadas.items()})
        self.assertEqual(res["columnas_quitadas"], {"busquedas": ["canal"]})
        self.assertEqual(res["corregidas"], 3)
        for pestana, filas in busqueda_ficticia().items():
            with self.subTest(pestana=pestana):
                self.assertEqual(self.leer(pestana), [{c: f.get(c, "") for c in self.columnas[pestana]}
                                                      | CALCULADAS_AL_LEER.get(pestana, {}) for f in filas])
        self.assertIn("## BUS-0001", (self.dir / "instantanea" / "informes.md").read_text(encoding="utf-8"))
        # Solo lee la entrada.
        self.assertEqual(self.anterior.read_bytes(), antes)

    def test_las_celdas_que_no_son_texto_se_guardan_como_texto(self):
        pestanas = self.libro_1x(busqueda_ficticia())
        columnas = pestanas["vacantes"][0]
        pestanas["vacantes"][1][columnas.index("fecha_publicacion")] = dt.datetime(2026, 2, 20)
        pestanas["busquedas"][1][pestanas["busquedas"][0].index("fecha_hora")] = dt.datetime(2026, 3, 2, 9, 30)
        pestanas["vacantes"][1][columnas.index("job_id")] = 123
        escribir_libro(self.anterior, pestanas)
        r = self.migrar(self.anterior, "--correcciones", self.correcciones({}))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.leer("vacantes", "--id", "VAC-0001")[0]["fecha_publicacion"], "2026-02-20")
        self.assertEqual(self.leer("busquedas")[0]["fecha_hora"], "2026-03-02 09:30")
        self.assertEqual(self.leer("vacantes", "--id", "VAC-0001")[0]["job_id"], "123")

    def test_rechaza_correcciones_que_no_se_pueden_aplicar(self):
        escribir_libro(self.anterior, self.libro_invalido())
        casos = {
            "ID inexistente": ({"vacantes": {"VAC-0099": {"titulo": "x"}}}, "VAC-0099"),
            "fila inexistente": ({"informes": {"fila 9": {"evaluacion_id": "EVA-0001"}}}, "fila 9"),
            "pestaña sin ID propio": ({"informes": {"BUS-0001": {"evaluacion_id": "EVA-0001"}}}, "fila N"),
            "columna que no se guarda": ({"informes": {"fila 2": {"encaje": "★"}}}, "encaje"),
            "pestaña desconocida": ({"postulaciones": {}}, "postulaciones"),
            "valor que no es texto": ({"vacantes": {"VAC-0002": {"titulo": 1}}}, "titulo"),
        }
        for caso, (correcciones, texto) in casos.items():
            with self.subTest(caso):
                self.assertNoEscribe(self.migrar(self.anterior, "--correcciones", self.correcciones(correcciones)),
                                     1, texto)

    def test_un_id_repetido_se_corrige_por_su_fila(self):
        busqueda = busqueda_ficticia()
        busqueda["habilidades_vacante"].append(dict(busqueda["habilidades_vacante"][0], habilidad_literal="Python"))
        escribir_libro(self.anterior, self.libro_1x(busqueda))
        self.assertNoEscribe(self.migrar(self.anterior), 1, "habilidades_vacante, fila 3 (HV-00001)")
        self.assertNoEscribe(self.migrar(self.anterior, "--correcciones", self.correcciones(
            {"habilidades_vacante": {"HV-00001": {"habilidad_literal": "x"}}})), 1, "HV-00001", "fila N")
        r = self.migrar(self.anterior, "--correcciones", self.correcciones(
            {"habilidades_vacante": {"fila 3": {"habilidad_observacion_id": "HV-00002"}}}))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([f["habilidad_observacion_id"] for f in self.leer("habilidades_vacante")],
                         ["HV-00001", "HV-00002"])

    def test_rechaza_una_entrada_sin_la_forma_de_los_registros(self):
        def sin_pestana():
            pestanas = self.libro_1x(busqueda_ficticia())
            del pestanas["documentos"]
            return pestanas

        def con_columna(pestana, encabezado, valor):
            pestanas = self.libro_1x(busqueda_ficticia())
            pestanas[pestana][0].append(encabezado)
            pestanas[pestana][1].append(valor)
            return pestanas

        def sin_columna(pestana, columna):
            pestanas = self.libro_1x(busqueda_ficticia())
            i = pestanas[pestana][0].index(columna)
            for fila in pestanas[pestana]:
                del fila[i]
            return pestanas

        casos = {
            "pestaña que falta": (sin_pestana(), "documentos"),
            "columna desconocida": (con_columna("vacantes", "salario", "1000"), "salario"),
            "columna sin encabezado con datos": (con_columna("vacantes", None, "nota"),
                                                 "vacantes, fila 2: la columna P no tiene encabezado"),
            "columna que falta": (sin_columna("vacantes", "titulo"), "titulo"),
            # Una hoja de Google descargada nombraba con fórmulas las calculadas de informes; ya no se aceptan.
            "encabezado que es fórmula": (con_columna("informes", '={"encaje";MAP(B2:B,LAMBDA(v,v))}', "★★★☆☆"),
                                          "informes, fila 2: la columna"),
        }
        for caso, (pestanas, texto) in casos.items():
            with self.subTest(caso):
                escribir_libro(self.anterior, pestanas)
                self.assertNoEscribe(self.migrar(self.anterior), 1, texto)
        self.assertNoEscribe(self.migrar(self.sesion / "no_existe.xlsx"), 2, "no_existe.xlsx")
        (self.sesion / "roto.xlsx").write_text("no es un xlsx", encoding="utf-8")
        self.assertNoEscribe(self.migrar(self.sesion / "roto.xlsx"), 2, "roto.xlsx")

    def test_pone_al_dia_el_archivo_1x_de_la_copia_en_su_lugar(self):
        escribir_libro(self.archivo, self.libro_1x(busqueda_ficticia()))
        self.assertEqual(self.correr("leer", "busquedas").returncode, 2)
        r = self.migrar(self.archivo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["columnas_quitadas"], {"busquedas": ["canal"]})
        self.assertEqual(self.leer("busquedas"), [{c: f.get(c, "") for c in self.columnas["busquedas"]}
                                                  for f in busqueda_ficticia()["busquedas"]])
        self.assertTrue((self.dir / "instantanea" / "vacantes.md").is_file())

    def test_agrega_vacias_las_columnas_de_bolsa_a_un_archivo_anterior_a_ellas(self):
        nuevas = ["bolsa_id", "empresa_literal", "sueldo_literal"]
        pestanas = self.libro_1x(busqueda_ficticia())
        for c in nuevas:
            i = pestanas["vacantes"][0].index(c)
            for fila in pestanas["vacantes"]:
                del fila[i]
        escribir_libro(self.archivo, pestanas)
        r = self.migrar(self.archivo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["columnas_agregadas"], {"vacantes": nuevas})
        self.assertEqual([{c: v[c] for c in nuevas} for v in self.leer("vacantes")], [dict.fromkeys(nuevas, "")] * 2)

    def test_no_sobrescribe_un_archivo_de_registros_con_filas(self):
        escribir_libro(self.anterior, self.libro_1x(busqueda_ficticia()))
        self.ok("crear")
        self.ok("agregar", entrada={"busquedas": [dict(busqueda_ficticia()["busquedas"][0], busqueda_id="BUS-0009")]})
        antes = self.archivo.read_bytes()
        r = self.migrar(self.anterior)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("ya tiene filas", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(self.archivo.read_bytes(), antes)

    def test_reemplaza_el_archivo_vacio_que_dejo_crear(self):
        escribir_libro(self.anterior, self.libro_1x(busqueda_ficticia()))
        self.ok("crear")
        r = self.migrar(self.anterior)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.leer("vacantes")), 2)


EN_A1 = preferencias([grupo("XA", ["Estado A"], ["Ciudad A1"])])
TERMINOS = terminos(ROL_01=(["analista de datos"], ["analista de datos"]))
ANUNCIO = test_buscar.BOLSA_FICTICIA + "/vacante/"
BOLSA = test_buscar.ConExtraccion.BOLSA


def slug(termino):
    return re.sub(r"[^a-z0-9]+", "-", termino.lower()).strip("-")


def de_los_terminos(jid, titulo, *slugs, **campos):
    """Una tarjeta de la bolsa en Ciudad A1 que traen esos términos (sus slugs); campos, los de la tarjeta."""
    return {**test_buscar.tarjeta_nav(jid, titulo, "Ciudad A1, Estado A", **campos), "en": list(slugs)}


def tarjetas(**titulos):
    """Tarjetas de la bolsa en Ciudad A1, traídas por «analista de datos»: {job ID con «j» delante: título o
    (título, {campos de la tarjeta})}."""
    return [de_los_terminos(jid[1:], *((t, {}) if isinstance(t, str) else t)[:1], "analista-de-datos",
                            **((t, {}) if isinstance(t, str) else t)[1]) for jid, t in titulos.items()]


# 101 encaja; 102 y 103 son dudosas; 104 es ruido.
PRIMERA_BOLSA = tarjetas(j101=("Analista de datos", {"sueldo": "$20,000 - $25,000 Mensual", "fecha": "2026-11-20"}),
                   j102=("Analista de Estrategia y Datos", {"empresa": "Empresa Literal B"}),
                   j103="Analista Comercial (Datos)", j104="Ejecutivo de ventas")


class ConBolsaEnLaCopia(CopiaFicticia):
    """Una copia con buscar.py y la bolsa BOL-01 por navegador, para importar sus búsquedas. buscar.py se corre como
    proceso y sin red, con un archivo de extracción armado con las tarjetas de cada prueba."""

    def setUp(self):
        super().setUp()
        shutil.copy(RAIZ / "herramientas" / "buscar.py", self.dir / "herramientas")
        (self.dir / "herramientas" / "paises.json").write_text(json.dumps(TABLA_DE_PAISES, ensure_ascii=False),
                                                                encoding="utf-8")
        self.sesion = self.dir / "sesion"
        self.sesion.mkdir()
        test_buscar.CopiaFicticia.escribir(self, test_buscar.modulo_04(EN_A1),
                                           modulo_06_con_fichas({}, {"BOL-01": BOLSA}))
        self.ok("crear")

    def buscar(self, anuncios, terminos=TERMINOS, detalles=(), cortes=None, corte_detalle=None, explorar=(),
               estado=None, fecha_hora=None, codigo_esperado=0):
        """Corre buscar.py de la copia con esos términos en 05 y un archivo de extracción con un listado por término
        en Estado A, con las tarjetas que trae cada uno (su «en»). detalles: los job IDs cuyo detalle leyó el
        agente; cortes: {slug del término: corte de su listado}; explorar: los términos de una exploración, que
        reemplazan a los de 05; estado: la ruta del estado de bolsas; fecha_hora: la de la salida, para que cada
        búsqueda sea distinta. Devuelve (la ruta de su salida JSON, stderr)."""
        test_buscar.CopiaFicticia.escribir(self, modulo_05_texto=test_buscar.modulo_05(terminos))
        lista = explorar or dict.fromkeys(t for f in terminos.values() for t in f["terminos"])
        listados = [test_buscar.listado_nav(t, "Estado A",
                                            *({k: v for k, v in a.items() if k != "en"} for a in anuncios
                                              if slug(t) in a["en"]), corte=(cortes or {}).get(slug(t)))
                    for t in lista]
        extraccion = {"formato": "extraccion-bolsa", "version": 1, "bolsa_id": "BOL-01", "copia": str(self.dir),
                      "fecha_hora": "2026-12-05 10:30", "listados": listados,
                      "detalles": {jid: test_buscar.detalle_nav(jid) for jid in detalles},
                      "corte_detalle": corte_detalle}
        n = len(list(self.sesion.iterdir()))
        entrada, salida = self.sesion / f"extraccion_{n}.json", self.sesion / f"busqueda_{n}.json"
        entrada.write_text(json.dumps(extraccion, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", "-B", "-c", test_buscar.SIN_RED,
                            str(self.dir / "herramientas" / "buscar.py"), "BOL-01", "--extraccion", str(entrada),
                            "--salida", str(salida), *(("--explorar", *explorar) if explorar else ()),
                            *(("--estado", str(estado)) if estado else ())],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, codigo_esperado, r.stderr)
        if fecha_hora:
            datos = json.loads(salida.read_text(encoding="utf-8"))
            datos["fecha_hora"] = fecha_hora
            salida.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        return salida, r.stderr

    def buscar_empresa(self, portal):
        """Corre buscar.py de la copia en EMP-ACME con el portal falso de Workday y devuelve la ruta de su salida."""
        especificacion = importlib.util.spec_from_file_location("buscar_copia", self.dir / "herramientas" / "buscar.py")
        script = importlib.util.module_from_spec(especificacion)
        especificacion.loader.exec_module(script)
        script.pedir, portal.script = portal, script
        salida = self.sesion / f"busqueda_{len(list(self.sesion.iterdir()))}.json"
        errores, codigo = io.StringIO(), 0
        with mock.patch.object(sys, "argv", ["buscar.py", "EMP-ACME", "--salida", str(salida)]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errores):
            try:
                script.main()
            except SystemExit as e:
                codigo = e.code
        self.assertEqual(codigo, 0, errores.getvalue())
        return salida

    def importar(self, salida, decisiones):
        ruta = self.sesion / "decisiones.json"
        ruta.write_text(json.dumps(decisiones, ensure_ascii=False), encoding="utf-8")
        return self.correr("importar", str(salida), str(ruta))

    def decisiones(self, revisar=None, pendientes="Ninguno"):
        return {"solicitud_alcance": "BOL-01 con la región de 04", "recursos_versiones": "07 v1.17 | 05 v1.1",
                "no_revisado_pendientes": pendientes, "revisar": revisar or {}}

    def de_los_titulos(self, **mas):
        """La 102 se conserva y la 103 se descarta."""
        return {"102": {"titulo": "Conservar", "motivo_titulo": "la estrategia de datos es de la familia"},
                "103": {"titulo": "Descartar", "motivo_titulo": "es un puesto comercial"}, **mas}

    def importar_primera(self):
        salida, _ = self.buscar(PRIMERA_BOLSA, detalles=("101", "102", "103"))
        r = self.importar(salida, self.decisiones({"BOL-01": self.de_los_titulos()}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def assertRechaza(self, r, *textos):
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for t in textos:
            self.assertIn(t, r.stderr)
        self.assertIn("No se escribió ninguna fila.", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class ImportarBolsa(ConBolsaEnLaCopia):
    """importar registra las vacantes de una bolsa de empleo (07/BUS-REGISTRO, 11/REG-IDENTIDAD)."""

    def test_registra_las_que_encajan_y_las_dudosas_conservadas_con_la_bolsa_como_fuente(self):
        res = self.importar_primera()
        self.assertEqual(res["vacantes"], ["VAC-0001 · Analista de datos · —",
                                           "VAC-0002 · Analista de Estrategia y Datos · —"])
        vacantes = self.leer("vacantes")
        # La descartada y el ruido no llegan; la empresa es la literal, también «Empresa confidencial».
        self.assertEqual([(v["job_id"], v["empresa_id"], v["bolsa_id"], v["empresa_literal"]) for v in vacantes],
                         [("101", "", "BOL-01", "Empresa confidencial"), ("102", "", "BOL-01", "Empresa Literal B")])
        self.assertEqual(vacantes[0]["sueldo_literal"], "$20,000 - $25,000 Mensual")
        self.assertEqual(vacantes[0]["url_oficial"], ANUNCIO + "101")
        self.assertEqual(vacantes[0]["region_relacionada"], "Dentro")
        self.assertEqual(vacantes[0]["fecha_publicacion"], "2026-11-20")
        observaciones = self.leer("observaciones")
        self.assertEqual({(o["tipo_fuente"], o["estado_vigencia"]) for o in observaciones},
                         {("Bolsa de empleo", "Confirmada abierta")})
        self.assertTrue(observaciones[0]["motivo"].startswith("En el listado oficial de la bolsa"))
        self.assertIn("título conservado: la estrategia de datos es de la familia", observaciones[1]["motivo"])

        [busqueda] = self.leer("busquedas")
        self.assertIn("BOL-01: Listado leído con el navegador del agente", busqueda["fuentes_consultas_filtros"])
        self.assertIn("términos: «analista de datos»", busqueda["fuentes_consultas_filtros"])
        self.assertEqual(busqueda["cobertura_limitaciones"],
                         "BOL-01: 4 únicos de 4, completa; detalle leído en 2 de 2; títulos: 1 encajan, 2 dudosas "
                         "(1 conservadas), 1 ruido; rendimiento: «analista de datos»: 4 traídas, 1 encajan, 2 dudosas, "
                         "3 candidatas; detalle de la bolsa: 3 candidatas, 0 anteriores, 3 leídos («101», «102», "
                         "«103»), 0 por leer, sin corte")
        self.assertEqual(busqueda["comparacion_anterior"], "Sin búsqueda comparable")

    def test_la_segunda_importacion_reconoce_la_vacante_por_bolsa_y_job_id(self):
        self.importar_primera()
        segunda = tarjetas(j101=("Analista de datos", {"sueldo": "$22,000 - $26,000 Mensual", "fecha": "2026-11-20"}),
                           j105="Analista de datos Jr.")
        r = self.importar(self.buscar(segunda)[0], self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["vacantes"], ["VAC-0001 · Analista de datos · —",
                                                            "VAC-0003 · Analista de datos Jr. · —"])
        vacantes = {v["vacante_id"]: v for v in self.leer("vacantes")}
        self.assertEqual(len(vacantes), 3)
        self.assertEqual(vacantes["VAC-0001"]["sueldo_literal"], "$22,000 - $26,000 Mensual")
        self.assertEqual(vacantes["VAC-0001"]["ultima_observacion_id"], "OBS-0003")
        [o] = self.leer("observaciones", "--id", "OBS-0003")
        self.assertIn("sueldo_literal: «$20,000 - $25,000 Mensual» → «$22,000 - $26,000 Mensual»", o["motivo"])
        busqueda = self.leer("busquedas", "--id", "BUS-0002")[0]
        self.assertEqual(busqueda["comparacion_anterior"],
                         "BOL-01, contra BUS-0001: nuevos VAC-0003; ya conocidos VAC-0001; no observados esta vez, sin "
                         "declararlos cerrados: VAC-0002; cambios: VAC-0001 (sueldo_literal)")

    def test_una_dudosa_sin_decidir_o_una_decision_de_titulo_invalida_se_rechaza(self):
        salida, _ = self.buscar(PRIMERA_BOLSA)
        r = self.importar(salida, self.decisiones({"BOL-01": {"102": self.de_los_titulos()["102"]}}))
        self.assertRechaza(r, "BOL-01, 103", "revisar título", "titulo")
        r = self.importar(salida, self.decisiones({"BOL-01": self.de_los_titulos(
            **{"102": {"titulo": "Tal vez", "motivo_titulo": "x"}, "101": {"titulo": "Conservar",
                                                                            "motivo_titulo": "x"}})}))
        self.assertRechaza(r, "«Tal vez»", "Conservar / Descartar", "BOL-01, 101", "no tiene línea «revisar título»")
        self.assertEqual(self.leer("vacantes"), [])

    def test_rechaza_la_salida_de_una_exploracion_de_terminos(self):
        salida, _ = self.buscar(PRIMERA_BOLSA, explorar=("analista de datos",))
        self.assertIn("exploracion", json.loads(salida.read_text(encoding="utf-8")))
        r = self.importar(salida, self.decisiones({"BOL-01": self.de_los_titulos()}))
        self.assertRechaza(r, "exploración de términos", "--explorar", "BOL-01")
        self.assertEqual(self.leer("busquedas"), [])

    def test_bolsa_id_fuera_del_catalogo_o_sin_ninguna_fuente_se_rechaza(self):
        salida, _ = self.buscar(PRIMERA_BOLSA)
        datos = json.loads(salida.read_text(encoding="utf-8"))
        datos["bolsas"][0]["bolsa_id"] = "BOL-99"
        for v in datos["bolsas"][0]["vacantes"]:
            v["bolsa_id"] = "BOL-99"
        salida.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        self.assertRechaza(self.importar(salida, self.decisiones({"BOL-99": self.de_los_titulos()})), "BOL-99",
                           "CAT-BOLSAS")

        def vacante(**fuente):
            fila = busqueda_ficticia()["vacantes"][0] | {"empresa_id": ""} | fuente
            return {"vacantes": [fila], "observaciones": [busqueda_ficticia()["observaciones"][0]],
                    "busquedas": busqueda_ficticia()["busquedas"]}

        self.ok("agregar", entrada=vacante(bolsa_id="BOL-01", empresa_literal="Empresa confidencial"))
        self.archivo.unlink()
        self.ok("crear")
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(
            modulo_06_con_fichas({"EMP-XA": ficha("EMP-XA", {})}, {"BOL-01": BOLSA}), encoding="utf-8")
        for caso, (entrada, texto) in {
                "sin fuente": (vacante(), "empresa_id: es obligatoria"),
                "con las dos": (vacante(empresa_id="EMP-XA", bolsa_id="BOL-01"), "no de las dos")}.items():
            with self.subTest(caso):
                self.assertRechazaSinEscribir("agregar", entrada, texto)

    def test_una_vacante_de_bolsa_y_la_de_su_empresa_se_ligan_con_duplicado_de(self):
        acme = ficha("EMP-ACME", {"plataforma": "workday", "portal": WorkdayFalso.PORTAL, "consulta": None})
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(modulo_06_con_fichas({"EMP-ACME": acme}, {"BOL-01": BOLSA}),
                                                          encoding="utf-8")
        self.importar_primera()
        portal = WorkdayFalso([anuncio("R-1", "Ciudad A1, País A")])
        self.assertEqual(self.importar(self.buscar_empresa(portal), self.decisiones()).returncode, 0)
        empresa = self.leer("vacantes", "--id", "VAC-0003")[0]
        self.assertEqual((empresa["empresa_id"], empresa["job_id"]), ("EMP-ACME", "R-1"))
        # El agente confirma el duplicado y lo fusiona (11/REG-IDENTIDAD): la de bolsa, más antigua, es la canónica.
        self.ok("actualizar", entrada={
            "observaciones": [{"observacion_id": "OBS-0003", "vacante_id": "VAC-0001"}],
            "vacantes": [{"vacante_id": "VAC-0001", "ultima_observacion_id": "OBS-0003"},
                         {"vacante_id": "VAC-0003", "duplicado_de": "VAC-0001", "ultima_observacion_id": ""}]})
        bolsa = self.leer("vacantes", "--id", "VAC-0001")[0]
        portal = WorkdayFalso([anuncio("R-1", "Ciudad A1, País A"), anuncio("R-2", "Ciudad A1, País A")])
        r = self.importar(self.buscar_empresa(portal), self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        # El anuncio de la empresa suma su observación a la canónica, sin otra fila ni cambiarle los campos.
        self.assertEqual(json.loads(r.stdout)["vacantes"], ["VAC-0001 · Puesto R-1 · —", "VAC-0004 · Puesto R-2 · —"])
        self.assertEqual(self.leer("vacantes", "--id", "VAC-0001")[0], bolsa | {"ultima_observacion_id": "OBS-0004"})
        [o] = self.leer("observaciones", "--id", "OBS-0004")
        self.assertEqual((o["vacante_id"], o["tipo_fuente"]), ("VAC-0001", "Oficial"))
        self.assertIn("anuncio de EMP-ACME", o["motivo"])
        tercera = json.loads(r.stdout)["busqueda_id"]
        self.assertIn("ya conocidos VAC-0001", self.leer("busquedas", "--id", tercera)[0]["comparacion_anterior"])

    def test_la_tabla_resumen_muestra_la_empresa_literal_y_las_que_les_falta_el_detalle(self):
        anuncios = tarjetas(j101=("Analista de datos", {"fecha": hace(3)}),
                            j105=("Analista de datos Sr.", {"sueldo": "$30,000 Mensual"}),
                            j106=("Becario analista de datos", {"empresa": "Empresa Literal C"}))
        r = self.importar(self.buscar(anuncios, detalles=("101",))[0], self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        ids = {v["job_id"]: v["vacante_id"] for v in self.leer("vacantes")}
        observacion = {o["vacante_id"]: o["observacion_id"] for o in self.leer("observaciones")}
        evaluacion = {"fecha_evaluacion": hoy().isoformat(), "version_perfil": "1.0", "version_evaluacion": "1.5"}
        # 101 se evaluó con su detalle; 106 se excluyó por su tarjeta («Tipo de puesto», 08), sin detalle.
        self.ok("agregar", entrada={
            "evaluaciones": [
                {"evaluacion_id": "EVA-0001", "vacante_id": ids["101"], "observacion_id": observacion[ids["101"]],
                 "condiciones": "Sin exclusiones", "condiciones_detalle": "Sueldo", "cobertura": "2/2",
                 "nucleos": "Núcleo A: Directa | Núcleo B: Directa", **evaluacion},
                {"evaluacion_id": "EVA-0002", "vacante_id": ids["106"], "observacion_id": observacion[ids["106"]],
                 "condiciones": "Excluida", "condiciones_detalle": "Tipo de puesto: «Becario»", **evaluacion}],
            "informes": [{"busqueda_id": "BUS-0001", "vacante_id": ids["101"], "evaluacion_id": "EVA-0001"},
                         {"busqueda_id": "BUS-0001", "vacante_id": ids["106"], "evaluacion_id": "EVA-0002"}]})
        tabla = self.ok("informe", "BUS-0001")
        self.assertEqual([(f["vacante_id"], f["empresa"], f["encaje"], f["alertas"]) for f in tabla], [
            (ids["101"], "Empresa confidencial", "★★★★★ · 2/2", "—"),
            (ids["105"], "Empresa confidencial", "Falta el detalle",
             "Sueldo: $30,000 Mensual · Región: Dentro"),
            (ids["106"], "Empresa Literal C", "—", "Excluida: Tipo de puesto: «Becario»")])
        self.assertEqual(tabla[1]["evaluacion_id"], "")
        self.assertEqual(tabla[1]["vacante"], "105 — Analista de datos Sr.")
        # La instantánea las trae con la misma forma.
        informes = (self.dir / "instantanea" / "informes.md").read_text(encoding="utf-8")
        self.assertIn("| Falta el detalle | ", informes)
        vacantes = (self.dir / "instantanea" / "vacantes.md").read_text(encoding="utf-8")
        self.assertIn(f"## {ids['101']} · 101 · BOL-01 · «Analista de datos»", vacantes)
        self.assertIn("- **empresa_literal:** Empresa confidencial", vacantes)


# «analista de datos» y «cientifico de datos» en la primera búsqueda; «analista de datos» y «ingeniero de datos» en la
# segunda: uno común, uno quitado y uno nuevo.
ANTES = terminos(ROL_01=(["analista de datos", "cientifico de datos"],
                         ["analista de datos", "cientifico de datos", "ingeniero de datos"]))
DESPUES = terminos(ROL_01=(["analista de datos", "ingeniero de datos"],
                           ["analista de datos", "cientifico de datos", "ingeniero de datos"]))


class ComparacionDeBolsas(ConBolsaEnLaCopia):
    """comparacion_anterior de una bolsa cuyos términos cambiaron: solo cuentan los términos comunes (07/BUS-COBERTURA).
    """

    def importar_busqueda(self, anuncios, terminos=TERMINOS, **opciones):
        r = self.importar(self.buscar(anuncios, terminos, **opciones)[0], self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)

    def dos_busquedas(self, primera, segunda):
        self.importar_busqueda(primera, ANTES)
        self.importar_busqueda(segunda, DESPUES)
        return {v["job_id"]: v["vacante_id"] for v in self.leer("vacantes")}, self.leer("busquedas")[-1]

    def test_solo_cuentan_como_no_observadas_las_que_trajo_un_termino_comun(self):
        ids, busqueda = self.dos_busquedas(
            [de_los_terminos("201", "Analista de datos", "analista-de-datos"),
             de_los_terminos("202", "Cientifico de datos", "cientifico-de-datos"),
             de_los_terminos("203", "Analista de datos Sr.", "analista-de-datos", "cientifico-de-datos"),
             de_los_terminos("204", "Cientifico de datos Sr.", "cientifico-de-datos")],
            [de_los_terminos("204", "Cientifico de datos Sr.", "analista-de-datos"),
             de_los_terminos("205", "Ingeniero de datos", "ingeniero-de-datos")])
        # 201 y 203 las trajo «analista de datos», que se volvió a usar; 202 solo el quitado; 204 sigue, ahora por
        # otro término; 205 la trae el término nuevo.
        self.assertEqual(busqueda["comparacion_anterior"],
                         "BOL-01, contra BUS-0001, en los términos comunes «analista de datos» (quitados: «cientifico "
                         f"de datos»; nuevos: «ingeniero de datos»): nuevos {ids['205']}; ya conocidos {ids['204']}; "
                         f"no observados esta vez, sin declararlos cerrados: {ids['201']}, {ids['203']}; "
                         f"no comparables, sin un término común que las trajera: {ids['202']}")

    def test_la_observacion_anota_los_terminos_que_trajeron_la_vacante(self):
        self.importar_busqueda([de_los_terminos("201", "Analista de datos", "analista-de-datos",
                                                "cientifico-de-datos")], ANTES)
        [o] = self.leer("observaciones")
        self.assertTrue(o["motivo"].endswith("; traída por «analista de datos», «cientifico de datos»"), o["motivo"])

    def test_los_terminos_cierran_el_motivo_aunque_cambie_un_campo(self):
        self.importar_busqueda([de_los_terminos("201", "Analista de datos", "analista-de-datos"),
                                de_los_terminos("202", "Analista de datos Sr.", "analista-de-datos")], ANTES)
        self.importar_busqueda([de_los_terminos("201", "Analista de datos II", "analista-de-datos",
                                                "cientifico-de-datos")], ANTES)
        o = self.leer("observaciones")[-1]
        self.assertIn("titulo: «Analista de datos» → «Analista de datos II»", o["motivo"])
        self.assertTrue(o["motivo"].endswith("; traída por «analista de datos», «cientifico de datos»"), o["motivo"])
        # En la tercera, sin «cientifico de datos», la 201 la trajo un término común
        self.importar_busqueda([], DESPUES)
        self.assertIn("no observados esta vez, sin declararlos cerrados: VAC-0001; no comparables",
                      self.leer("busquedas")[-1]["comparacion_anterior"])

    def test_una_bolsa_cortada_en_el_listado_no_es_comparable(self):
        """«analista de datos» lista Estado A completo y un captcha corta «ingeniero de datos»: los lugares
        coinciden, pero los términos que no se listaron no pueden dar no observadas."""
        self.importar_busqueda([de_los_terminos("201", "Analista de datos", "analista-de-datos")], ANTES)
        self.importar_busqueda([], DESPUES, cortes={"ingeniero-de-datos": "captcha"})
        self.assertEqual(self.leer("busquedas")[-1]["comparacion_anterior"], "Sin búsqueda comparable")

    def test_sin_terminos_comunes_no_hay_busqueda_comparable(self):
        self.importar_busqueda([de_los_terminos("202", "Cientifico de datos", "cientifico-de-datos")],
                               terminos(ROL_01=(["cientifico de datos"], ["cientifico de datos"])))
        self.importar_busqueda([de_los_terminos("201", "Analista de datos", "analista-de-datos")])
        self.assertEqual(self.leer("busquedas")[-1]["comparacion_anterior"], "Sin búsqueda comparable")

    def anterior_sin_sus_terminos(self):
        """Una primera búsqueda cuya observación se registró antes de anotar los términos que trajeron la vacante."""
        self.importar_busqueda([de_los_terminos("201", "Analista de datos", "analista-de-datos")], ANTES)
        [o] = self.leer("observaciones")
        self.ok("actualizar", entrada={"observaciones": [
            {"observacion_id": o["observacion_id"], "motivo": o["motivo"].split("; traída por")[0]}]})

    def test_sin_los_terminos_de_cada_vacante_compara_todo_si_no_se_quito_ningun_termino(self):
        self.anterior_sin_sus_terminos()
        self.importar_busqueda([], terminos(ROL_01=(["analista de datos", "cientifico de datos", "ingeniero de datos"],
                                                    ["analista de datos"])))
        self.assertIn("no observados esta vez, sin declararlos cerrados: VAC-0001",
                      self.leer("busquedas")[-1]["comparacion_anterior"])

    def test_sin_los_terminos_de_cada_vacante_no_compara_ninguna_si_se_quito_un_termino(self):
        self.anterior_sin_sus_terminos()
        self.importar_busqueda([], DESPUES)
        self.assertIn("no observados esta vez, sin declararlos cerrados: ninguno; no comparables, sin un término común "
                      "que las trajera: VAC-0001", self.leer("busquedas")[-1]["comparacion_anterior"])


class ReanudacionDeBolsas(ConBolsaEnLaCopia):
    """estado-bolsas y buscar.py --estado: la reanudación del detalle, por las dos líneas de comandos (07/BUS-BOLSAS)."""

    def buscar_e_importar(self, anuncios, dia, **opciones):
        """Busca con esas opciones e importa la salida con la fecha_hora del día dado, para que cada búsqueda sea
        distinta. Devuelve la bolsa de la salida y stderr del script."""
        salida, errores = self.buscar(anuncios, fecha_hora=f"2026-11-{dia:02d} 10:00", **opciones)
        r = self.importar(salida, self.decisiones())
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(salida.read_text(encoding="utf-8"))["bolsas"][0], errores

    def estado(self):
        """El estado de bolsas, en un archivo de la sesión: (su contenido, su ruta)."""
        estado = self.ok("estado-bolsas")
        ruta = self.sesion / "estado.json"
        ruta.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
        return estado, ruta

    def test_tras_un_corte_en_el_detalle_la_siguiente_busqueda_lee_primero_los_pendientes(self):
        anuncios = tarjetas(j501=("Analista de datos", {"fecha": "2026-11-20"}),
                            j502=("Analista de datos Sr.", {"fecha": "2026-11-19"}),
                            j503=("Analista de datos Jr.", {"fecha": "2026-11-18"}))
        self.buscar_e_importar(anuncios, 20, detalles=("501",), corte_detalle="bloqueo")
        [busqueda] = self.leer("busquedas")
        self.assertIn("; detalle de la bolsa: 3 candidatas, 0 anteriores, 1 leídos («501»), 0 por leer, corte por "
                      "bloqueo en el detalle", busqueda["cobertura_limitaciones"])
        estado, ruta = self.estado()
        # La versión 2 del estado, sin bloqueos_seguidos: el freno salió con OCC por script
        self.assertEqual(estado, {"formato": "estado-bolsas", "version": 2,
                                  "copia": str(self.dir.resolve()), "generado": estado["generado"],
                                  "bolsas": {"BOL-01": {"con_detalle_o_evaluacion": ["501"],
                                                        "pendientes": ["502", "503"]}}})

        # Otro día, la primera vuelta dice que lea los pendientes, y la segunda los trae
        mas_nueva = tarjetas(j504=("Analista de datos", {"fecha": "2026-11-21"}))
        r, errores = self.buscar_e_importar(anuncios + mas_nueva, 21, estado=ruta)
        self.assertEqual(r["detalle"]["por_leer"], ["502", "503", "504"])
        self.assertIn("1 con detalle o evaluación de búsquedas anteriores", errores)
        r, _ = self.buscar_e_importar(anuncios + mas_nueva, 22, estado=ruta, detalles=("502", "503", "504"))
        busqueda = self.leer("busquedas")[-1]
        self.assertIn("; detalle de la bolsa: 3 candidatas, 1 anteriores, 3 leídos («502», «503», «504»), 0 por "
                      "leer, sin corte", busqueda["cobertura_limitaciones"])
        self.assertEqual(self.estado()[0]["bolsas"]["BOL-01"],
                         {"con_detalle_o_evaluacion": ["501", "502", "503", "504"], "pendientes": []})

    def test_una_vacante_evaluada_sin_detalle_no_queda_pendiente(self):
        self.buscar_e_importar(tarjetas(j601="Becario analista de datos", j602="Analista de datos"), 20)
        ids = {v["job_id"]: v["vacante_id"] for v in self.leer("vacantes")}
        observacion = {o["vacante_id"]: o["observacion_id"] for o in self.leer("observaciones")}
        # Excluida por su tarjeta («Tipo de puesto», 08), sin detalle
        self.ok("agregar", entrada={"evaluaciones": [
            {"evaluacion_id": "EVA-0001", "vacante_id": ids["601"], "observacion_id": observacion[ids["601"]],
             "condiciones": "Excluida", "condiciones_detalle": "Tipo de puesto: «Becario»",
             "fecha_evaluacion": "2026-11-20", "version_perfil": "1.0", "version_evaluacion": "1.5"}]})
        self.assertEqual(self.estado()[0]["bolsas"]["BOL-01"],
                         {"con_detalle_o_evaluacion": ["601"], "pendientes": ["602"]})

    def test_sin_bolsas_en_06_el_estado_no_trae_ninguna(self):
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(modulo_06(["EMP-XA"]), encoding="utf-8")
        self.assertEqual(self.ok("estado-bolsas")["bolsas"], {})


def ficha_de_bolsa(bid, configuracion):
    """La ficha de una bolsa como la escribía el paso 7 de `/configurar` en una copia, con su primera línea y su
    bloque de configuración con sangría de dos espacios."""
    return (f"## {bid} — Bolsa ficticia\n\n**Ficha 1.0** — comprobada el 2026-11-22.\n\n### Configuración\n\n```json\n"
            + json.dumps(configuracion, indent=2) + "\n```\n\n### Acceso\n\n- El adaptador «occ» del script.\n")


class MigrarBolsas(ConBolsaEnLaCopia):
    """migrar-bolsas: una copia que buscaba OCC con el script la conserva como bolsa por navegador (ADR 0017)."""

    OCC = {"adaptador": "occ", "pais": "XA"}

    def con_fichas(self, saltos="\n"):
        """06 con BOL-01 en OCC por script y BOL-02 ya por navegador, con esos saltos de línea. Devuelve su texto."""
        texto = modulo_06_con_fichas({}, {"BOL-01": ficha_de_bolsa("BOL-01", self.OCC),
                                          "BOL-02": ficha_de_bolsa("BOL-02", {"adaptador": "navegador", "pais": "XA"})})
        texto = texto.replace("\n", saltos)
        (self.dir / "06_EMPRESAS_OBJETIVO.md").write_bytes(texto.encode("utf-8"))
        return texto

    def test_cambia_occ_por_navegador_sin_tocar_nada_mas_y_otra_vez_no_cambia_nada(self):
        for caso, saltos in {"LF": "\n", "CRLF de Windows": "\r\n"}.items():
            with self.subTest(caso):
                antes = self.con_fichas(saltos)
                self.assertEqual(self.ok("migrar-bolsas"), {"migradas": ["BOL-01"]})
                despues = (self.dir / "06_EMPRESAS_OBJETIVO.md").read_bytes().decode("utf-8")
                # Solo el adaptador de la ficha: el texto que nombra «occ» fuera del bloque no cambia
                self.assertEqual(despues, antes.replace('"adaptador": "occ"', '"adaptador": "navegador"'))
                self.assertIn("El adaptador «occ» del script", despues)
                self.assertEqual(self.ok("migrar-bolsas"), {"migradas": []})
                self.assertEqual((self.dir / "06_EMPRESAS_OBJETIVO.md").read_bytes().decode("utf-8"), despues)

    def test_el_script_acepta_la_ficha_migrada(self):
        self.con_fichas()
        _, errores = self.buscar(tarjetas(j101="Analista de datos"), codigo_esperado=1)
        self.assertIn("registros.py migrar-bolsas", errores)
        self.ok("migrar-bolsas")
        salida, errores = self.buscar(tarjetas(j101="Analista de datos"))
        [r] = json.loads(salida.read_text(encoding="utf-8"))["bolsas"]
        self.assertNotIn("error", r)
        self.assertIn("[OK] BOL-01", errores)

    def test_no_toca_una_ficha_que_no_se_puede_leer_ni_las_de_otro_adaptador(self):
        casos = {"sin bloque": "## BOL-01 — Bolsa ficticia\n\n### Acceso\n\n- «adaptador»: «occ».\n",
                 "JSON inválido": ficha_de_bolsa("BOL-01", self.OCC).replace('"pais"', "pais"),
                 "otro adaptador": ficha_de_bolsa("BOL-01", {"adaptador": "otra", "pais": "XA"})}
        for caso, texto in casos.items():
            with self.subTest(caso):
                (self.dir / "06_EMPRESAS_OBJETIVO.md").write_text(modulo_06_con_fichas({}, {"BOL-01": texto}),
                                                                  encoding="utf-8")
                antes = (self.dir / "06_EMPRESAS_OBJETIVO.md").read_bytes()
                self.assertEqual(self.ok("migrar-bolsas"), {"migradas": []})
                self.assertEqual((self.dir / "06_EMPRESAS_OBJETIVO.md").read_bytes(), antes)

    def test_las_vacantes_de_occ_ya_registradas_conservan_su_estado(self):
        """Una búsqueda de OCC por script registró 201 con detalle; 202 quedó pendiente y 203 se excluyó por su
        tarjeta. Tras migrar, el estado es el mismo, y la primera búsqueda por navegador lee primero la 202."""
        self.con_fichas()
        entrada = {"busquedas": [{
            "busqueda_id": "BUS-0001", "fecha_hora": "2026-11-23 10:00", "solicitud_alcance": "BOL-01",
            "recursos_versiones": "07 v1.13", "fuentes_consultas_filtros": "herramientas/buscar.py v1.2",
            "cobertura_limitaciones": "BOL-01: 3 únicos de 3, completa; detalle de la bolsa: 3 candidatas, "
                                      "0 anteriores, 2 pedidos, 1 leídos («201»), bloqueo en el detalle, petición 2 "
                                      "(scraping abuse, HTTP 403)",
            "no_revisado_pendientes": "BOL-01: [FALLO] señal anti-bot", "comparacion_anterior": "Sin búsqueda comparable"}],
            "vacantes": [], "observaciones": [], "evaluaciones": []}
        for n, jid in enumerate(("201", "202", "203"), 1):
            entrada["vacantes"].append({
                "vacante_id": f"VAC-000{n}", "bolsa_id": "BOL-01", "job_id": jid, "titulo": "Analista de datos",
                "url_oficial": f"https://www.occ.com.mx/empleo/oferta/{jid}", "ubicacion_literal": "Ciudad A1",
                "modalidad_literal": "No publicado", "region_relacionada": "Dentro", "primera_deteccion": "2026-11-23",
                "ultima_observacion_id": f"OBS-000{n}"})
            entrada["observaciones"].append({
                "observacion_id": f"OBS-000{n}", "vacante_id": f"VAC-000{n}", "busqueda_id": "BUS-0001",
                "fecha_verificacion": "2026-11-23", "estado_vigencia": "Confirmada abierta",
                "motivo": "En el listado oficial de la bolsa", "url_fuente": "https://www.occ.com.mx/empleos/",
                "tipo_fuente": "Bolsa de empleo"})
        entrada["evaluaciones"].append({
            "evaluacion_id": "EVA-0001", "vacante_id": "VAC-0003", "observacion_id": "OBS-0003",
            "condiciones": "Excluida", "condiciones_detalle": "Tipo de puesto: «Becario»",
            "fecha_evaluacion": "2026-11-23", "version_perfil": "1.0", "version_evaluacion": "1.5"})
        self.ok("agregar", entrada=entrada)
        antes = self.ok("estado-bolsas")["bolsas"]
        self.assertEqual(antes["BOL-01"], {"con_detalle_o_evaluacion": ["201", "203"], "pendientes": ["202"]})

        self.ok("migrar-bolsas")
        self.assertEqual(self.ok("estado-bolsas")["bolsas"], antes)
        ruta = self.sesion / "estado.json"
        ruta.write_text(json.dumps(self.ok("estado-bolsas"), ensure_ascii=False), encoding="utf-8")
        salida, _ = self.buscar(tarjetas(j204=("Analista de datos", {"fecha": "2026-12-04"}), j201="Analista de datos",
                                         j202="Analista de datos", j203="Analista de datos"), estado=ruta)
        [r] = json.loads(salida.read_text(encoding="utf-8"))["bolsas"]
        self.assertEqual((r["detalle"]["anteriores"], r["detalle"]["por_leer"]), (2, ["202", "204"]))


class ImportarBolsaPorNavegador(CopiaFicticia):
    """importar registra la salida de una bolsa por navegador, leída de su archivo de extracción, como la de una bolsa
    por script (ADR 0017)."""

    def setUp(self):
        super().setUp()
        shutil.copy(RAIZ / "herramientas" / "buscar.py", self.dir / "herramientas")
        (self.dir / "herramientas" / "paises.json").write_text(json.dumps(TABLA_DE_PAISES, ensure_ascii=False),
                                                                encoding="utf-8")
        self.sesion = self.dir / "sesion"
        self.sesion.mkdir()
        bolsa = test_buscar.ConExtraccion.BOLSA
        test_buscar.CopiaFicticia.escribir(self, test_buscar.modulo_04(EN_A1),
                                           modulo_06_con_fichas({}, {"BOL-01": bolsa}), test_buscar.modulo_05(TERMINOS))
        self.ok("crear")

    def buscar(self, *listados, detalles=None, corte_detalle=None, fecha_hora="2026-12-05 10:30", explorar=()):
        """Corre buscar.py de la copia, sin red, con un archivo de extracción de esos listados y detalles, y con
        --explorar si se dan términos; devuelve la ruta de su salida, con la fecha_hora dada para que cada búsqueda
        sea distinta. Sus líneas de pantalla quedan en self.pantalla."""
        extraccion = {"formato": "extraccion-bolsa", "version": 1, "bolsa_id": "BOL-01", "copia": str(self.dir),
                      "fecha_hora": fecha_hora, "listados": list(listados), "detalles": detalles or {},
                      "corte_detalle": corte_detalle}
        n = len(list(self.sesion.iterdir()))
        entrada, salida = self.sesion / f"extraccion_{n}.json", self.sesion / f"busqueda_{n}.json"
        entrada.write_text(json.dumps(extraccion, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", "-B", "-c", test_buscar.SIN_RED,
                            str(self.dir / "herramientas" / "buscar.py"), "BOL-01", "--extraccion", str(entrada),
                            "--salida", str(salida), *(("--explorar", *explorar) if explorar else ())],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.pantalla = r.stderr
        datos = json.loads(salida.read_text(encoding="utf-8"))
        datos["fecha_hora"] = fecha_hora
        salida.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        return salida

    def importar(self, salida, revisar=None):
        decisiones = {"solicitud_alcance": "BOL-01 con la región de 04", "recursos_versiones": "07 v1.15",
                      "no_revisado_pendientes": "Ninguno", "revisar": {"BOL-01": revisar or {}}}
        ruta = self.sesion / "decisiones.json"
        ruta.write_text(json.dumps(decisiones, ensure_ascii=False), encoding="utf-8")
        r = self.correr("importar", str(salida), str(ruta))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rechaza_la_salida_de_una_exploracion_por_navegador(self):
        salida = self.buscar(test_buscar.listado_nav("analista bi", "Estado A", test_buscar.tarjeta_nav(
            "101", "Analista de datos BI", "Ciudad A1, Estado A")), explorar=("analista bi",))
        self.assertIn("exploracion", json.loads(salida.read_text(encoding="utf-8")))
        decisiones = self.sesion / "decisiones.json"
        decisiones.write_text(json.dumps({"solicitud_alcance": "BOL-01", "recursos_versiones": "07 v1.16",
                                          "no_revisado_pendientes": "Ninguno", "revisar": {"BOL-01": {}}}),
                              encoding="utf-8")
        r = self.correr("importar", str(salida), str(decisiones))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("exploración de términos en BOL-01", r.stderr)
        self.assertEqual(self.leer("busquedas"), [])
        self.assertEqual(self.leer("vacantes"), [])

    def test_registra_las_candidatas_como_bolsa_de_empleo_y_quedan_pendientes_del_detalle(self):
        tarjeta = test_buscar.tarjeta_nav
        salida = self.buscar(test_buscar.listado_nav(
            "analista de datos", "Estado A",
            tarjeta("101", "Analista de datos", "Ciudad A1, Estado A", sueldo="$20,000 Mensual", fecha="2026-12-01"),
            tarjeta("102", "Analista Comercial (Datos)", "Ciudad A1, Estado A"),
            tarjeta("103", "Ejecutivo de ventas", "Ciudad A1, Estado A")))
        decisiones = {"solicitud_alcance": "BOL-01 con la región de 04", "recursos_versiones": "07 v1.14",
                      "no_revisado_pendientes": "Ninguno",
                      "revisar": {"BOL-01": {"102": {"titulo": "Conservar", "motivo_titulo": "datos comerciales"}}}}
        ruta = self.sesion / "decisiones.json"
        ruta.write_text(json.dumps(decisiones, ensure_ascii=False), encoding="utf-8")
        r = self.correr("importar", str(salida), str(ruta))
        self.assertEqual(r.returncode, 0, r.stderr)

        vacantes = self.leer("vacantes")
        self.assertEqual([(v["job_id"], v["bolsa_id"], v["empresa_id"]) for v in vacantes],
                         [("101", "BOL-01", ""), ("102", "BOL-01", "")])
        self.assertEqual((vacantes[0]["sueldo_literal"], vacantes[0]["fecha_publicacion"]),
                         ("$20,000 Mensual", "2026-12-01"))
        self.assertEqual({o["tipo_fuente"] for o in self.leer("observaciones")}, {"Bolsa de empleo"})
        [busqueda] = self.leer("busquedas")
        self.assertIn("BOL-01: Listado leído con el navegador del agente", busqueda["fuentes_consultas_filtros"])
        self.assertIn("; detalle de la bolsa: 2 candidatas, 0 anteriores, 0 leídos (ninguno), 2 por leer, sin corte",
                      busqueda["cobertura_limitaciones"])
        estado = self.ok("estado-bolsas")["bolsas"]["BOL-01"]
        self.assertEqual((estado["pendientes"], estado["con_detalle_o_evaluacion"]), (["101", "102"], []))

    def test_con_detalles_las_leidas_quedan_listas_para_el_encaje_y_las_demas_pendientes(self):
        tarjeta, detalle = test_buscar.tarjeta_nav, test_buscar.detalle_nav
        salida = self.buscar(
            test_buscar.listado_nav("analista de datos", "Estado A",
                                    tarjeta("101", "Analista de datos", "Ciudad A1, Estado A", fecha="2026-12-01"),
                                    tarjeta("102", "Analista de datos Jr.", "Ciudad A1, Estado A")),
            detalles={"101": detalle("101", fecha="2026-12-02", sueldo="$25,000 mensuales")}, corte_detalle="captcha")
        self.importar(salida)
        # La descripción no se guarda (11/REG-DECISIONES, «Evidencia»): el encaje la lee de la salida
        v101, v102 = self.leer("vacantes")
        self.assertEqual((v101["fecha_publicacion"], v102["fecha_publicacion"]), ("2026-12-02", ""))
        o101, o102 = self.leer("observaciones")
        vigencia = "En el listado oficial de la bolsa (07/BUS-VIGENCIA); "
        self.assertTrue(o101["motivo"].startswith(vigencia + "detalle leído;"))
        self.assertTrue(o102["motivo"].startswith(vigencia + "detalle sin leer"))
        [busqueda] = self.leer("busquedas")
        self.assertIn("BOL-01: 2 únicos de 2, incompleta; detalle leído en 1 de 2", busqueda["cobertura_limitaciones"])
        self.assertIn("; detalle de la bolsa: 2 candidatas, 0 anteriores, 1 leídos («101»), 0 por leer, corte por "
                      "captcha en el detalle", busqueda["cobertura_limitaciones"])
        estado = self.ok("estado-bolsas")["bolsas"]["BOL-01"]
        self.assertEqual((estado["con_detalle_o_evaluacion"], estado["pendientes"]), (["101"], ["102"]))

    def test_una_busqueda_cortada_en_el_listado_no_se_compara(self):
        tarjeta = test_buscar.tarjeta_nav
        primera = tarjeta("101", "Analista de datos", "Ciudad A1, Estado A")
        self.importar(self.buscar(test_buscar.listado_nav("analista de datos", "Estado A", primera,
                                                          tarjeta("102", "Analista de datos Jr.", "Ciudad A1")),
                                  fecha_hora="2026-12-05 10:30"))
        self.importar(self.buscar(test_buscar.listado_nav("analista de datos", "Estado A", primera, total=30,
                                                          corte="bloqueo"), fecha_hora="2026-12-06 10:30"))
        segunda = self.leer("busquedas")[-1]
        self.assertIn("corte por bloqueo en el listado", segunda["cobertura_limitaciones"])
        self.assertEqual(segunda["comparacion_anterior"], "Sin búsqueda comparable")
        # Y la siguiente se compara con la primera, no con la cortada
        self.importar(self.buscar(test_buscar.listado_nav("analista de datos", "Estado A", primera),
                                  fecha_hora="2026-12-07 10:30"))
        self.assertIn("BOL-01, contra BUS-0001: nuevos ninguno; ya conocidos VAC-0001; no observados esta vez, sin "
                      "declararlos cerrados: VAC-0002", self.leer("busquedas")[-1]["comparacion_anterior"])

    def test_una_remota_en_el_alcance_con_region_indeterminada_no_pide_decision_al_importar(self):
        """Como en la pantalla de buscar.py (07, «Modalidad»): una remota en el alcance cuya ubicación solo nombra la
        división o el país no sale como «revisar ubicación» ni pide su región al importar."""
        test_buscar.CopiaFicticia.escribir(self, test_buscar.modulo_04(
            preferencias([grupo("XA", ["Estado A"], ["Ciudad A1"])], alcance="paises", paises_remoto=["XA"])))
        tarjeta = test_buscar.tarjeta_nav
        salida = self.buscar(
            test_buscar.listado_nav("analista de datos", None, tarjeta("201", "Analista de datos", "Estado A"),
                                    tarjeta("202", "Analista de datos Sr.", "País A"), remoto=True),
            test_buscar.listado_nav("analista de datos", "Estado A",
                                    tarjeta("203", "Analista de datos Jr.", "Ciudad A1, Estado A")))
        self.assertNotIn("revisar ubicación", self.pantalla)
        self.importar(salida)
        vacantes = {v["job_id"]: v for v in self.leer("vacantes")}
        self.assertEqual({j: v["region_relacionada"] for j, v in vacantes.items()},
                         {"201": "Indeterminada", "202": "Indeterminada", "203": "Dentro"})
        job_id = {v["vacante_id"]: j for j, v in vacantes.items()}
        motivos = {job_id[o["vacante_id"]]: o["motivo"] for o in self.leer("observaciones")}
        for j in ("201", "202"):
            self.assertIn("; región Indeterminada: remota en el alcance del remoto", motivos[j])
        self.assertNotIn("región", motivos["203"])

    def test_las_ubicaciones_que_salen_como_revisar_en_pantalla_piden_su_decision_al_importar(self):
        """La otra mitad de la paridad con buscar.py: una ubicación por revisar y una vacante sin ubicación publicada
        salen como «revisar ubicación» y piden su región; con ella, se registran con el motivo decidido."""
        tarjeta = test_buscar.tarjeta_nav
        salida = self.buscar(test_buscar.listado_nav("analista de datos", "Estado A",
                                                     tarjeta("301", "Analista de datos", "Estado A"),
                                                     tarjeta("302", "Analista de datos Jr.", "")))
        self.assertIn("revisar ubicación: Estado A (1 vacante: 301)", self.pantalla)
        self.assertIn("revisar ubicación: sin ubicación publicada (1 vacante: 302)", self.pantalla)
        decisiones = self.sesion / "sin_decision.json"
        decisiones.write_text(json.dumps({"solicitud_alcance": "BOL-01", "recursos_versiones": "07 v1.16",
                                          "no_revisado_pendientes": "Ninguno", "revisar": {"BOL-01": {}}}),
                              encoding="utf-8")
        r = self.correr("importar", str(salida), str(decisiones))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("BOL-01, 301: falta la decisión de la línea «revisar ubicación: Estado A»", r.stderr)
        self.assertIn("BOL-01, 302: falta la decisión de la línea «revisar ubicación", r.stderr)
        decidida = {"region_relacionada": "Dentro", "motivo_region": "el anuncio dice Ciudad A1"}
        self.importar(salida, {"301": decidida, "302": decidida})
        self.assertEqual([v["region_relacionada"] for v in self.leer("vacantes")], ["Dentro", "Dentro"])
        for o in self.leer("observaciones"):
            self.assertIn("; región Dentro: el anuncio dice Ciudad A1", o["motivo"])
            self.assertNotIn("remota en el alcance", o["motivo"])

    def remota_en_el_alcance(self):
        """La salida de una búsqueda con la remota en el alcance 201, Indeterminada por «Estado A», y la región de 04
        con remoto desde XA."""
        test_buscar.CopiaFicticia.escribir(self, test_buscar.modulo_04(
            preferencias([grupo("XA", ["Estado A"], ["Ciudad A1"])], alcance="paises", paises_remoto=["XA"])))
        return self.buscar(test_buscar.listado_nav("analista de datos", None, test_buscar.tarjeta_nav(
            "201", "Analista de datos", "Estado A"), remoto=True), test_buscar.listado_nav("analista de datos",
                                                                                         "Estado A"))

    def cambiar_salida(self, salida, cambio):
        """Reescribe la salida de buscar.py con cambio(resultado de la bolsa), para un caso que hoy no da ninguna
        fuente."""
        datos = json.loads(salida.read_text(encoding="utf-8"))
        cambio(datos["bolsas"][0])
        salida.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")

    def importar_sin_decisiones(self, salida):
        decisiones = self.sesion / "sin_decision.json"
        decisiones.write_text(json.dumps({"solicitud_alcance": "BOL-01", "recursos_versiones": "07 v1.20",
                                          "no_revisado_pendientes": "Ninguno", "revisar": {"BOL-01": {}}}),
                              encoding="utf-8")
        return self.correr("importar", str(salida), str(decisiones))

    def test_una_decision_explicita_de_region_manda_sobre_la_remota_en_el_alcance(self):
        self.importar(self.remota_en_el_alcance(),
                      {"201": {"region_relacionada": "Dentro", "motivo_region": "el anuncio dice Ciudad A1"}})
        self.assertEqual([v["region_relacionada"] for v in self.leer("vacantes")], ["Dentro"])
        [o] = self.leer("observaciones")
        self.assertIn("; región Dentro: el anuncio dice Ciudad A1", o["motivo"])
        self.assertNotIn("remota en el alcance", o["motivo"])

    def test_una_requisicion_con_publicaciones_de_regiones_distintas_pide_su_region(self):
        """Las publicaciones de una misma vacante se registran juntas (listadas): si una es remota en el alcance y otra
        está Dentro, la región de la primera no vale para todas, así que se pide (07/BUS-REGISTRO)."""
        salida = self.remota_en_el_alcance()

        def otra_publicacion(r):
            r["vacantes"].append(dict(r["vacantes"][0], ubicacion_literal="Ciudad A1, Estado A",
                                      region_relacionada="Dentro"))
        self.cambiar_salida(salida, otra_publicacion)
        r = self.importar_sin_decisiones(salida)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("BOL-01, 201: falta la decisión de la línea «revisar ubicación: Estado A | Ciudad A1, Estado A",
                      r.stderr)

    def test_una_indeterminada_sin_ubicaciones_por_revisar_que_no_es_remota_pide_su_region(self):
        """El motivo «remota en el alcance» solo vale para una remota: otra Indeterminada sin ubicaciones por revisar,
        que hoy no da ninguna fuente, pide su región en lugar de recibirlo."""
        salida = self.remota_en_el_alcance()
        self.cambiar_salida(salida, lambda r: r["vacantes"][0].update(modalidad_literal="Presencial"))
        r = self.importar_sin_decisiones(salida)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("BOL-01, 201: falta la decisión de la línea «revisar ubicación: Estado A»", r.stderr)

    def test_estado_bolsas_toma_los_leidos_de_la_forma_vieja_y_de_la_nueva(self):
        """Las búsquedas de OCC por script registraron su detalle con pedidos, freno o bloqueo; siguen contando."""
        coberturas = [
            "detalle de la bolsa: 2 candidatas, 0 anteriores, 2 pedidos, 1 leídos («201»), bloqueo en el detalle, "
            "petición 2 (scraping abuse, HTTP 403)",
            "detalle de la bolsa: 1 candidatas, 0 anteriores, 1 pedidos, 1 leídos («202»), sin bloqueo",
            "detalle de la bolsa: 1 candidatas, 0 anteriores, 0 pedidos, 0 leídos (ninguno), freno activo",
            "detalle de la bolsa: 2 candidatas, 1 anteriores, 2 leídos («203», «204»), 0 por leer, corte por tope "
            "en el listado"]
        entrada = {"busquedas": [], "vacantes": [], "observaciones": []}
        for n, texto in enumerate(coberturas, 1):
            entrada["busquedas"].append({
                "busqueda_id": f"BUS-000{n}", "fecha_hora": f"2026-11-2{n} 10:00", "solicitud_alcance": "BOL-01",
                "recursos_versiones": "07 v1.14", "fuentes_consultas_filtros": "herramientas/buscar.py v1.3",
                "cobertura_limitaciones": f"BOL-01: 2 únicos de 2, completa; {texto}",
                "no_revisado_pendientes": "Ninguno", "comparacion_anterior": "Sin búsqueda comparable"})
        for n, jid in enumerate(("201", "202", "203", "204", "205"), 1):
            entrada["vacantes"].append({
                "vacante_id": f"VAC-000{n}", "bolsa_id": "BOL-01", "job_id": jid, "titulo": "Analista de datos",
                "url_oficial": f"https://bolsa.example/vacante/{jid}", "ubicacion_literal": "Ciudad A1",
                "modalidad_literal": "No publicado", "region_relacionada": "Dentro", "primera_deteccion": "2026-11-21",
                "ultima_observacion_id": f"OBS-000{n}"})
            entrada["observaciones"].append({
                "observacion_id": f"OBS-000{n}", "vacante_id": f"VAC-000{n}", "busqueda_id": "BUS-0001",
                "fecha_verificacion": "2026-11-21", "estado_vigencia": "Confirmada abierta",
                "motivo": "En el listado oficial de la bolsa", "url_fuente": "https://bolsa.example/buscar",
                "tipo_fuente": "Bolsa de empleo"})
        self.ok("agregar", entrada=entrada)
        estado = self.ok("estado-bolsas")["bolsas"]["BOL-01"]
        self.assertEqual((estado["con_detalle_o_evaluacion"], estado["pendientes"]),
                         (["201", "202", "203", "204"], ["205"]))


if __name__ == "__main__":
    unittest.main()
