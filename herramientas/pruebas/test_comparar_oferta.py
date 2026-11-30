"""Pruebas de la calculadora de ofertas, sin red.

Uso:
    python3 -I -B -m unittest discover -s herramientas/pruebas

Cada prueba arma una copia ficticia con el script, un 04 con el bloque del paquete actual (04/PREF-PAQUETE) y una
tabla fiscal ficticia de números redondos, para calcular a mano el resultado; la oferta va en un archivo JSON. El
script se corre por su línea de comandos con --copia y --salida, y se revisan su JSON, su código de salida y las
líneas del resumen. Los paquetes y las ofertas son datos sintéticos, marcados como tales en sus fuentes. La tabla
fiscal real solo se revisa en su formato (TablaFiscal), como la tabla de países.
"""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "herramientas" / "comparar_oferta.py"
ESTE_AÑO = dt.date.today().year

# Tabla fiscal ficticia: 10 % hasta 100,000 al año y 20 % sobre el excedente; subsidio de 100 al mes (10 % de una
# UMA mensual de 1,000) si el ingreso gravado mensual no pasa de 5,000
TABLA_FISCAL = {
    "año": ESTE_AÑO,
    "fuente": "Tabla ficticia para las pruebas (datos sintéticos)",
    "uma": {"fuente": "Ficticia", "url": "https://example.com/uma", "diaria": 1000 / 30.4, "mensual": 1000,
            "anual": 12000},
    "isr_anual": {"fuente": "Ficticia", "url": "https://example.com/isr", "tramos": [
        {"limite_inferior": 0.01, "limite_superior": 100000, "cuota_fija": 0, "porcentaje": 10},
        {"limite_inferior": 100000.01, "limite_superior": None, "cuota_fija": 10000, "porcentaje": 20}]},
    "subsidio_empleo": {"fuente": "Ficticia", "url": "https://example.com/subsidio", "porcentaje_uma_mensual": 10,
                        "limite_ingreso_mensual": 5000, "nota": "Ficticia."},
}

LECTOR_CP1252 = """import runpy, sys
for flujo in (sys.stdout, sys.stderr):
    flujo.reconfigure(encoding="cp1252")
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def componente(nombre, monto, periodicidad="mensual", base=False, fuente="Dato sintético de prueba"):
    c = {"nombre": nombre, "tipo": "efectivo", "periodicidad": periodicidad, "monto": monto, "moneda": "MXN",
         "fuente": fuente}
    if base:
        c["base"] = True
    return c


def paquete(base, *otros):
    """Un paquete (el bloque de 04 o la oferta): el sueldo base mensual y otros componentes."""
    return {"componentes": [componente("Sueldo base", base, base=True), *otros]}


def modulo_04(bloque):
    texto = bloque if isinstance(bloque, str) else json.dumps(bloque, ensure_ascii=False, indent=2)
    return ("# 04 — Preferencias laborales\n\n## PREF-COMPENSACION — Objetivo y mínimo\n\nTabla.\n\n"
            f"### PREF-PAQUETE — Paquete actual\n\nPaquete.\n\n```json\n{texto}\n```\n\n**Campos.**\n\n"
            "## PREF-CONTRATACION — Duración\n\nOtra.\n")


class CopiaFicticia(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self._tmp.name)
        (self.dir / "herramientas").mkdir()
        shutil.copy(SCRIPT, self.dir / "herramientas")
        self.tabla(TABLA_FISCAL)
        self.oferta_ruta = self.dir / "oferta.json"
        self.salida = self.dir / "salida.json"

    def tearDown(self):
        self._tmp.cleanup()

    def tabla(self, tabla):
        (self.dir / "herramientas" / "fiscal_mx.json").write_text(json.dumps(tabla, ensure_ascii=False),
                                                                  encoding="utf-8")

    def correr(self, actual, oferta, *argumentos, terminal=None):
        """Escribe el 04 (si actual no es None) y la oferta, y corre el script de la copia con --copia y --salida."""
        if actual is not None:
            (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(actual), encoding="utf-8")
        self.oferta_ruta.write_text(oferta if isinstance(oferta, str) else json.dumps(oferta, ensure_ascii=False),
                                    encoding="utf-8")
        lanzador = [] if terminal is None else ["-c", LECTOR_CP1252]
        return subprocess.run([sys.executable, "-I", "-B", *lanzador, str(self.dir / "herramientas" /
                               "comparar_oferta.py"), str(self.oferta_ruta), "--copia", str(self.dir),
                               "--salida", str(self.salida), *argumentos],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def resultado(self, actual, oferta, codigo=0, **opciones):
        r = self.correr(actual, oferta, **opciones)
        self.assertEqual(r.returncode, codigo, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return json.loads(self.salida.read_text(encoding="utf-8")), r.stdout

    def assertNoCalcula(self, r, *fragmentos):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertFalse(self.salida.exists(), "con código 2 no se escribe la salida")
        for f in fragmentos:
            self.assertIn(f, r.stderr)


class Totales(CopiaFicticia):
    def test_neto_de_cada_lado_diferencia_y_base_equivalente(self):
        # Actual: 10,000 al mes + 30,000 al año = 150,000; ISR 10,000 + 20 % de 50,000 = 20,000; neto 130,000.
        # Oferta: 12,000 al mes = 144,000; ISR 10,000 + 20 % de 44,000 = 18,800; neto 125,200.
        actual = paquete(10000, componente("Bono anual garantizado", 30000, "anual"))
        res, resumen = self.resultado(actual, paquete(12000))
        self.assertEqual(res["actual"]["bruto_anual"], 150000)
        self.assertEqual(res["actual"]["isr_anual"], 20000)
        self.assertEqual(res["actual"]["neto_anual"], 130000)
        self.assertEqual(res["actual"]["neto_mensual"], 10833.33)
        self.assertEqual(res["oferta"]["isr_anual"], 18800)
        self.assertEqual(res["oferta"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["neto_mensual"], 10433.33)
        # (125,200 - 130,000) / 130,000
        self.assertEqual(res["diferencia_porcentaje"], -3.69)
        # 0.8 x 12B + 10,000 = 130,000 → B = 12,500
        self.assertEqual(res["base_equivalente"], 12500)
        self.assertEqual(res["pendientes"], [])
        self.assertIn("-3.69 %", resumen)
        self.assertIn("$12,500.00", resumen)
        self.assertIn("$10,833.33", resumen)

    def test_la_base_equivalente_mueve_solo_el_sueldo_base_de_la_oferta(self):
        # Oferta: 8,000 al mes + 20,000 al año; para igualar 130,000 de neto: 0.8 (12B + 20,000) + 10,000 = 130,000
        # → 12B = 130,000 → B = 10,833.333..., redondeada hacia arriba al centavo
        actual = paquete(10000, componente("Bono anual garantizado", 30000, "anual"))
        oferta = paquete(8000, componente("Bono anual garantizado", 20000, "anual"))
        res, _ = self.resultado(actual, oferta)
        self.assertEqual(res["base_equivalente"], 10833.34)

    def test_el_subsidio_se_resta_del_isr_sin_dejarlo_negativo(self):
        # 4,000 al mes = 48,000: ISR 4,800 - subsidio 1,200 = 3,600. 500 al mes = 6,000: ISR 600 - 1,200 → 0
        res, _ = self.resultado(paquete(4000), paquete(500))
        self.assertEqual(res["actual"]["subsidio_anual"], 1200)
        self.assertEqual(res["actual"]["isr_anual"], 3600)
        self.assertEqual(res["actual"]["neto_anual"], 44400)
        self.assertEqual(res["oferta"]["isr_anual"], 0)
        self.assertEqual(res["oferta"]["neto_anual"], 6000)

    def test_la_base_equivalente_no_cae_en_el_precipicio_del_subsidio(self):
        # Actual: 5,000 al mes = 60,000; ISR 6,000 - 1,200 = 4,800; neto 55,200. Con 5,000.01 la oferta pierde el
        # subsidio y su neto baja; la base mínima que iguala el neto es la de la zona con subsidio: 0.9 x 12B + 1,200
        # = 55,200 → B = 5,000
        res, _ = self.resultado(paquete(5000), paquete(4000))
        self.assertEqual(res["base_equivalente"], 5000)
        # Actual: 5,500 al mes = 66,000; ISR 6,600; neto 59,400. Ninguna base con subsidio llega (el máximo es
        # 55,200): 0.9 x 12B = 59,400 → B = 5,500
        res, _ = self.resultado(paquete(5500), paquete(4000))
        self.assertEqual(res["base_equivalente"], 5500)


class SubsidioPorMes(CopiaFicticia):
    def test_un_pago_anual_solo_quita_el_subsidio_del_mes_en_que_se_paga(self):
        # 4,000 al mes + 2,000 al año: el mes del pago anual (6,000) pasa del límite de 5,000 y los otros 11 no.
        # 50,000 al año: ISR 5,000 - 11 x 100 = 3,900
        res, _ = self.resultado(paquete(4000, componente("Bono anual garantizado", 2000, "anual")), paquete(4000))
        self.assertEqual(res["actual"]["subsidio_anual"], 1100)
        self.assertEqual(res["actual"]["isr_anual"], 3900)

    def test_la_base_equivalente_cruza_los_dos_precipicios(self):
        # Actual: 5,000 al mes, 12 meses con subsidio: neto 55,200. Oferta: B al mes + 500 al año.
        # Con B hasta 4,500, 12 meses: 10.8B + 1,650, que llega a 50,250. Hasta 5,000, 11 meses: 10.8B + 1,550 =
        # 55,200 → B = 4,967.5925..., redondeada hacia arriba al centavo
        oferta = paquete(4000, componente("Bono anual garantizado", 500, "anual"))
        res, _ = self.resultado(paquete(5000), oferta)
        self.assertEqual(res["base_equivalente"], 4967.60)


class NetoActualEnCero(CopiaFicticia):
    def test_sin_porcentaje_y_sin_llamarlo_pendiente(self):
        res, resumen = self.resultado(paquete(0), paquete(1000))
        self.assertIsNone(res["diferencia_porcentaje"])
        self.assertEqual(res["base_equivalente"], 0)
        self.assertIn("el neto del paquete actual es $0.00", resumen)
        self.assertNotIn("pendiente", resumen)


class Pendientes(CopiaFicticia):
    def test_un_monto_pendiente_de_la_oferta_no_se_toma_como_cero(self):
        oferta = paquete(12000, componente("Bono anual garantizado", "pendiente", "anual"))
        res, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertIsNone(res["oferta"]["neto_anual"])
        self.assertIsNone(res["oferta"]["neto_mensual"])
        self.assertIsNone(res["diferencia_porcentaje"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["actual"]["neto_anual"], 106000)
        self.assertEqual(res["pendientes"], ["Oferta: Bono anual garantizado"])
        self.assertIn("Bono anual garantizado", resumen)

    def test_con_el_sueldo_base_de_la_oferta_pendiente_sigue_dando_la_base_equivalente(self):
        res, _ = self.resultado(paquete(10000), paquete("pendiente"), codigo=1)
        self.assertIsNone(res["diferencia_porcentaje"])
        # Actual: 120,000; ISR 14,000; neto 106,000 = 0.8 x 12B + 10,000 → B = 10,000
        self.assertEqual(res["base_equivalente"], 10000)
        self.assertEqual(res["pendientes"], ["Oferta: Sueldo base"])

    def test_un_monto_pendiente_del_paquete_actual(self):
        actual = paquete(10000, componente("Bono anual garantizado", "pendiente", "anual"))
        res, _ = self.resultado(actual, paquete(12000), codigo=1)
        self.assertIsNone(res["actual"]["neto_anual"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["oferta"]["neto_anual"], 125200)
        self.assertEqual(res["pendientes"], ["Paquete actual: Bono anual garantizado"])


class NoCalcula(CopiaFicticia):
    def test_sin_el_modulo_04(self):
        self.assertNoCalcula(self.correr(None, paquete(1000)), "04_PREFERENCIAS_LABORALES.md")

    def test_sin_la_seccion_o_sin_su_bloque(self):
        (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text("# 04\n\n## PREF-COMPENSACION\n\nNada.\n",
                                                               encoding="utf-8")
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-PAQUETE")
        self.assertNoCalcula(self.correr("no es json", paquete(1000)), "PREF-PAQUETE", "JSON")

    def test_con_el_bloque_sin_llenar_como_en_la_plantilla(self):
        self.assertNoCalcula(self.correr(paquete(None), paquete(1000)), "PREF-PAQUETE", "sin llenar")

    def test_el_bloque_de_la_plantilla_real_esta_sin_llenar(self):
        shutil.copy(RAIZ / "04_PREFERENCIAS_LABORALES.md", self.dir)
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-PAQUETE", "sin llenar")

    def test_con_el_bloque_que_no_cumple_sus_reglas(self):
        casos = {
            "sin sueldo base": {"componentes": [componente("Bono", 1000, "anual")]},
            "dos sueldos base": paquete(1000, componente("Otro", 1000, base=True)),
            "base anual": {"componentes": [componente("Sueldo base", 1000, "anual", base=True)]},
            "tipo desconocido": paquete(1000, {**componente("Vales", 500), "tipo": "especie"}),
            "periodicidad desconocida": paquete(1000, componente("Bono", 500, "quincenal")),
            "monto negativo": paquete(1000, componente("Bono", -1, "anual")),
            "monto en texto": paquete(1000, componente("Bono", "mil", "anual")),
            "otra moneda": paquete(1000, {**componente("Bono", 500, "anual"), "moneda": "USD"}),
            "sin fuente": paquete(1000, {**componente("Bono", 500, "anual"), "fuente": ""}),
            "campo desconocido": paquete(1000, {**componente("Bono", 500, "anual"), "exento": 100}),
            "nombre repetido": paquete(1000, componente("Bono", 500, "anual"), componente("Bono", 600, "anual")),
            "base en false": paquete(1000, {**componente("Bono", 500, "anual"), "base": False}),
        }
        for caso, bloque in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(bloque, paquete(1000)), "PREF-PAQUETE")

    def test_un_campo_que_falta_se_nombra_en_lugar_de_decir_sin_llenar(self):
        sin_monto = {k: v for k, v in componente("Bono", 500, "anual").items() if k != "monto"}
        r = self.correr(paquete(1000, sin_monto), paquete(1000))
        self.assertNoCalcula(r, "PREF-PAQUETE", "«Bono» no tiene monto")
        self.assertNotIn("sin llenar", r.stderr)

    def test_si_no_puede_escribir_la_salida(self):
        r = self.correr(paquete(1000), paquete(1000), "--salida", str(self.dir / "no-existe" / "salida.json"))
        self.assertNoCalcula(r, "no se pudo escribir la salida")

    def test_con_la_oferta_invalida(self):
        self.assertNoCalcula(self.correr(paquete(1000), "{no es json"), "oferta", "JSON")
        self.assertNoCalcula(self.correr(paquete(1000), {"componentes": []}), "oferta", "sueldo base")
        self.assertNoCalcula(self.correr(paquete(1000), paquete(None)), "oferta")

    def test_sin_el_archivo_de_la_oferta(self):
        (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(paquete(1000)), encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", "-B", str(self.dir / "herramientas" / "comparar_oferta.py"),
                            str(self.dir / "no-existe.json"), "--copia", str(self.dir)],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertNoCalcula(r, "no-existe.json")

    def test_sin_la_tabla_fiscal_o_con_una_mal_formada(self):
        (self.dir / "herramientas" / "fiscal_mx.json").unlink()
        self.assertNoCalcula(self.correr(paquete(1000), paquete(1000)), "fiscal_mx.json")
        self.tabla({**TABLA_FISCAL, "isr_anual": {"fuente": "Ficticia", "tramos": []}})
        self.assertNoCalcula(self.correr(paquete(1000), paquete(1000)), "fiscal_mx.json")


class AñoDeLaTablaFiscal(CopiaFicticia):
    def test_de_otro_año_calcula_igual_y_lo_avisa_en_la_primera_linea(self):
        self.tabla({**TABLA_FISCAL, "año": ESTE_AÑO - 1})
        res, resumen = self.resultado(paquete(10000), paquete(12000))
        primera = resumen.splitlines()[0]
        self.assertIn(str(ESTE_AÑO - 1), primera)
        self.assertIn(str(ESTE_AÑO), primera)
        self.assertEqual(res["oferta"]["neto_anual"], 125200)
        self.assertTrue(any(str(ESTE_AÑO - 1) in a for a in res["avisos"]))

    def test_del_año_actual_no_avisa(self):
        res, resumen = self.resultado(paquete(10000), paquete(12000))
        self.assertEqual(res["avisos"], [])
        self.assertNotIn("AVISO", resumen)


class TerminalDeWindows(CopiaFicticia):
    def test_con_la_terminal_en_cp1252_el_resumen_se_escribe_sin_fallar(self):
        actual = paquete(10000, componente("Compensación garantizada ★", 30000, "anual"))
        res, resumen = self.resultado(actual, paquete(12000), terminal="cp1252")
        self.assertEqual(res["actual"]["neto_anual"], 130000)
        self.assertIn("$10,833.33", resumen)

    def test_el_resumen_solo_usa_caracteres_de_cp1252(self):
        self.tabla({**TABLA_FISCAL, "año": ESTE_AÑO - 1})
        oferta = paquete(12000, componente("Bono anual", "pendiente", "anual"))
        _, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        resumen.encode("cp1252")


class TablaFiscal(unittest.TestCase):
    """La tabla real de la plantilla. Solo su formato: su contenido sale del DOF y las pruebas usan una ficticia."""

    @classmethod
    def setUpClass(cls):
        cls.tabla = json.loads((RAIZ / "herramientas" / "fiscal_mx.json").read_text(encoding="utf-8"))

    def assertTexto(self, valor):
        self.assertIsInstance(valor, str)
        self.assertTrue(valor.strip())

    def assertNumero(self, valor):
        self.assertIsInstance(valor, (int, float))
        self.assertNotIsInstance(valor, bool)
        self.assertGreater(valor, 0)

    def test_lleva_arriba_el_año_y_la_fuente(self):
        self.assertEqual(list(self.tabla)[:2], ["año", "fuente"])
        self.assertIsInstance(self.tabla["año"], int)
        self.assertGreaterEqual(self.tabla["año"], 2026)
        self.assertTexto(self.tabla["fuente"])

    def test_cada_seccion_cita_su_fuente_oficial(self):
        for seccion in ("uma", "isr_anual", "subsidio_empleo"):
            with self.subTest(seccion):
                self.assertTexto(self.tabla[seccion]["fuente"])
                self.assertRegex(self.tabla[seccion]["url"], r"^https://www\.inegi\.org\.mx/|^https://dof\.gob\.mx/")

    def test_la_uma_trae_sus_tres_valores(self):
        for campo in ("diaria", "mensual", "anual"):
            self.assertNumero(self.tabla["uma"][campo])

    def test_los_tramos_del_isr_estan_completos_ordenados_y_seguidos(self):
        tramos = self.tabla["isr_anual"]["tramos"]
        self.assertGreater(len(tramos), 3)
        for t in tramos:
            self.assertEqual(set(t), {"limite_inferior", "limite_superior", "cuota_fija", "porcentaje"})
        self.assertEqual(tramos[0]["limite_inferior"], 0.01)
        self.assertEqual(tramos[0]["cuota_fija"], 0)
        self.assertIsNone(tramos[-1]["limite_superior"])
        for anterior, t in zip(tramos, tramos[1:]):
            with self.subTest(t["limite_inferior"]):
                self.assertNumero(t["limite_inferior"])
                self.assertNumero(t["cuota_fija"])
                self.assertEqual(round(anterior["limite_superior"] + 0.01, 2), t["limite_inferior"])
                self.assertGreater(t["cuota_fija"], anterior["cuota_fija"])
                self.assertGreater(t["porcentaje"], anterior["porcentaje"])
        for t in tramos:
            self.assertGreater(t["porcentaje"], 0)
            self.assertLess(t["porcentaje"], 100)

    def test_el_subsidio_trae_su_porcentaje_y_su_limite(self):
        s = self.tabla["subsidio_empleo"]
        self.assertNumero(s["porcentaje_uma_mensual"])
        self.assertLess(s["porcentaje_uma_mensual"], 100)
        self.assertNumero(s["limite_ingreso_mensual"])


if __name__ == "__main__":
    unittest.main()
