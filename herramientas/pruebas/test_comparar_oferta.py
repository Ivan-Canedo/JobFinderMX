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
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "herramientas" / "comparar_oferta.py"
ESTE_AÑO = dt.date.today().year
FUENTES_OFICIALES = r"^https://(www\.inegi\.org\.mx|dof\.gob\.mx|www\.diputados\.gob\.mx)/"

# Tabla fiscal ficticia: 10 % hasta 100,000 al año y 20 % sobre el excedente; subsidio de 100 al mes (10 % de una
# UMA mensual de 1,000) si el ingreso gravado mensual no pasa de 5,000. La UMA diaria (100) y la anual (36,500) no
# guardan la relación de la real con la mensual: son números redondos para calcular a mano los topes. Las cuotas
# obreras del IMSS están vacías y las prestaciones de ley valen 0 días, para que las demás pruebas no las sumen;
# TABLA_CON_IMSS y TABLA_CON_LEY las traen.
TABLA_FISCAL = {
    "año": ESTE_AÑO,
    "fuente": "Tabla ficticia para las pruebas (datos sintéticos)",
    "uma": {"fuente": "Ficticia", "url": "https://example.com/uma", "diaria": 100, "mensual": 1000,
            "anual": 36500},
    "isr_anual": {"fuente": "Ficticia", "url": "https://example.com/isr", "tramos": [
        {"limite_inferior": 0.01, "limite_superior": 100000, "cuota_fija": 0, "porcentaje": 10},
        {"limite_inferior": 100000.01, "limite_superior": None, "cuota_fija": 10000, "porcentaje": 20}]},
    "subsidio_empleo": {"fuente": "Ficticia", "url": "https://example.com/subsidio", "porcentaje_uma_mensual": 10,
                        "limite_ingreso_mensual": 5000, "nota": "Ficticia."},
    # Topes ficticios: aguinaldo 3,000 al año, prima vacacional y PTU 1,500, fondo de ahorro el 13 % del sueldo hasta
    # 47,450; previsión social exenta hasta 7 UMA anuales (255,500) con un mínimo de 36,500; despensa fuera del
    # salario base de cotización hasta 40 al día
    "conceptos": {
        "sueldo": {"exento_isr": "nada", "tope_prevision_social": False, "sbc": "integra", "fuente": "Ficticia"},
        "aguinaldo": {"exento_isr": {"uma_diarias": 30}, "tope_prevision_social": False, "sbc": "integra",
                      "fuente": "Ficticia"},
        "prima_vacacional": {"exento_isr": {"uma_diarias": 15}, "tope_prevision_social": False, "sbc": "integra",
                             "fuente": "Ficticia"},
        "ptu": {"exento_isr": {"uma_diarias": 15}, "tope_prevision_social": False, "sbc": "no_integra",
                "fuente": "Ficticia"},
        "vales_despensa": {"exento_isr": "todo", "tope_prevision_social": True, "sbc": {"porcentaje_uma_diaria": 40},
                           "fuente": "Ficticia"},
        "fondo_ahorro": {"exento_isr": {"porcentaje_del_sueldo": 13, "uma_anuales": 1.3},
                         "tope_prevision_social": False, "sbc": "no_integra", "fuente": "Ficticia"},
        "prevision_social": {"exento_isr": "todo", "tope_prevision_social": True, "sbc": "integra",
                             "fuente": "Ficticia"},
        "reembolso_medico": {"exento_isr": "todo", "tope_prevision_social": False, "sbc": "integra",
                             "fuente": "Ficticia"},
    },
    "tope_prevision_social": {"fuente": "Ficticia", "url": "https://example.com/ps", "veces_uma_anual": 7,
                              "minimo_uma_anual": 1},
    "imss_obrero": {"fuente": "Ficticia", "url": "https://example.com/imss", "dias_por_mes": 30, "dias_del_año": 365,
                    "tope_sbc_uma_diarias": 25, "cuotas": []},
    "prestaciones_ley": {"fuente": "Ficticia", "url": "https://example.com/lft", "dias_por_mes": 30,
                         "aguinaldo_dias": 0, "prima_vacacional_porcentaje": 0, "vacaciones": [
                             {"desde_año": 1, "dias": 12}, {"desde_año": 2, "dias": 14},
                             {"desde_año": 3, "dias": 16}, {"desde_año": 6, "dias": 22}]},
    # Aportaciones patronales ficticias, solo para el valor perdido: retiro 2 %, vivienda 5 % y cesantía y vejez del
    # 3 % hasta un salario mínimo (200 al día), del 4 % hasta 3 UMA diarias (300) y del 6 % después, sobre todo el
    # salario base de cotización
    "aportaciones_patronales": {
        "fuente": "Ficticia", "url": "https://example.com/patronales",
        "salario_minimo": {"fuente": "Ficticia", "url": "https://example.com/sm", "diario": 200},
        "ramas": [
            {"rama": "Retiro", "porcentaje": 2, "fuente": "Ficticia"},
            {"rama": "Cesantía en edad avanzada y vejez", "fuente": "Ficticia", "por_salario": [
                {"hasta_salarios_minimos": 1, "porcentaje": 3}, {"hasta_uma_diarias": 3, "porcentaje": 4},
                {"hasta_uma_diarias": None, "porcentaje": 6}]},
            {"rama": "Vivienda", "porcentaje": 5, "fuente": "Ficticia"}]},
    # RESICO ficticio: la tasa de la fila se aplica a todos los ingresos del año: 1 % hasta 100,000, 2 % hasta 300,000
    # y 3 % hasta 1,000,000
    "resico": {"fuente": "Ficticia", "url": "https://example.com/resico", "tramos_anuales": [
        {"hasta": 100000, "porcentaje": 1}, {"hasta": 300000, "porcentaje": 2}, {"hasta": 1000000, "porcentaje": 3}]},
    "residencia": {"fuente": "Ficticia", "url": "https://example.com/tz", "moneda": "MXN",
                   "zonas_horarias": ["America/Mexico_City", "America/Tijuana"]},
}

# Cuotas obreras ficticias: 2 % del salario base de cotización y 1 % de lo que pasa de 3 UMA diarias (300); el salario
# base de cotización llega hasta 25 UMA diarias (2,500)
TABLA_CON_IMSS = {**TABLA_FISCAL, "imss_obrero": {**TABLA_FISCAL["imss_obrero"], "cuotas": [
    {"rama": "Ficticia fija", "porcentaje": 2, "fuente": "Ficticia"},
    {"rama": "Ficticia excedente", "porcentaje": 1, "sobre_excedente_uma_diarias": 3, "fuente": "Ficticia"}]}}

# Prestaciones de ley ficticias: aguinaldo de 15 días y prima vacacional del 25 %; con un sueldo base de 30,000 al
# mes (1,000 al día), el aguinaldo es 15,000 y la prima del primer año (12 días), 3,000
TABLA_CON_LEY = {**TABLA_FISCAL, "prestaciones_ley": {**TABLA_FISCAL["prestaciones_ley"], "aguinaldo_dias": 15,
                                                      "prima_vacacional_porcentaje": 25}}

LECTOR_CP1252 = """import runpy, sys
for flujo in (sys.stdout, sys.stderr):
    flujo.reconfigure(encoding="cp1252")
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def componente(nombre, monto, periodicidad="mensual", base=False, fuente="Dato sintético de prueba",
               concepto="sueldo"):
    c = {"nombre": nombre, "tipo": "efectivo", "concepto": concepto, "periodicidad": periodicidad, "monto": monto,
         "moneda": "MXN", "fuente": fuente}
    if base:
        c["base"] = True
    return c


def paquete(base, *otros, **claves):
    """Un paquete (el bloque de 04 o la oferta): el sueldo base mensual y otros componentes."""
    return {"componentes": [componente("Sueldo base", base, base=True), *otros], **claves}


def de_ley(concepto, monto="ley", nombre=None):
    return {"nombre": nombre or {"aguinaldo": "Aguinaldo", "prima_vacacional": "Prima vacacional"}[concepto],
            "tipo": "de_ley", "concepto": concepto, "periodicidad": "anual", "monto": monto, "moneda": "MXN",
            "fuente": "Dato sintético de prueba"}


def un_actual(base, *otros):
    """Un paquete actual con el aguinaldo y la prima vacacional de ley, que no avisa que le faltan."""
    return paquete(base, *otros, de_ley("aguinaldo"), de_ley("prima_vacacional"), antiguedad_años=1)


def una_oferta(base, *otros, **claves):
    """Una oferta sin nada por preguntar: el aguinaldo y la prima vacacional confirmados de ley y sin descuentos."""
    return paquete(base, *otros, de_ley("aguinaldo"), de_ley("prima_vacacional"), sin_descuentos=True, **claves)


def textos(pendientes):
    return [p["texto"] for p in pendientes]


def como_json(bloque):
    return bloque if isinstance(bloque, str) else json.dumps(bloque, ensure_ascii=False, indent=2)


# Los paquetes objetivo y mínimo de las pruebas que no los revisan: solo un sueldo base de 0, que cualquier oferta
# alcanza, sin prestaciones que preguntar
NEUTRO = paquete(0)
# La región del titular: solo los campos que lee la calculadora
EN_MEXICO = {"zona_horaria": "America/Mexico_City", "moneda": "MXN"}


def modulo_04(actual, objetivo=NEUTRO, minimo=NEUTRO, ubicacion=EN_MEXICO):
    return ("# 04 — Preferencias laborales\n\n"
            f"## PREF-UBICACION — Región, zona horaria y moneda\n\nRegión.\n\n```json\n{como_json(ubicacion)}\n```\n\n"
            "## PREF-COMPENSACION — Paquete objetivo y mínimo\n\nTabla.\n\n"
            f"### PREF-OBJETIVO — Paquete objetivo\n\nObjetivo.\n\n```json\n{como_json(objetivo)}\n```\n\n"
            f"### PREF-MINIMO — Paquete mínimo\n\nMínimo.\n\n```json\n{como_json(minimo)}\n```\n\n"
            f"### PREF-PAQUETE — Paquete actual\n\nPaquete.\n\n```json\n{como_json(actual)}\n```\n\n**Campos.**\n\n"
            "## PREF-CONTRATACION — Duración\n\nOtra.\n")


def llenar(modulo, seccion, bloque):
    """El módulo con el bloque ```json de la sección `## seccion` o `### seccion` cambiado por bloque."""
    return re.sub(rf"(^###? {seccion}\b.*?^```json\n).*?(^```)",
                  lambda m: m.group(1) + como_json(bloque) + "\n" + m.group(2), modulo, count=1, flags=re.M | re.S)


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

    def correr(self, actual, oferta, *argumentos, terminal=None, objetivo=NEUTRO, minimo=NEUTRO,
               ubicacion=EN_MEXICO):
        """Escribe el 04 (si actual no es None) y la oferta, y corre el script de la copia con --copia y --salida. Una
        oferta sin relación es la de un asalariado, como en casi todas las pruebas; para probarla sin relación, va
        como texto JSON."""
        if actual is not None:
            (self.dir / "04_PREFERENCIAS_LABORALES.md").write_text(modulo_04(actual, objetivo, minimo, ubicacion),
                                                                   encoding="utf-8")
        if isinstance(oferta, dict) and "relacion" not in oferta:
            oferta = {**oferta, "relacion": "asalariado"}
        self.oferta_ruta.write_text(oferta if isinstance(oferta, str) else json.dumps(oferta, ensure_ascii=False),
                                    encoding="utf-8")
        lanzador = [] if terminal is None else ["-c", LECTOR_CP1252]
        return subprocess.run([sys.executable, "-I", "-B", *lanzador, str(self.dir / "herramientas" /
                               "comparar_oferta.py"), str(self.oferta_ruta), "--copia", str(self.dir),
                               "--salida", str(self.salida), *argumentos],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def resultado(self, actual, oferta, codigo=0, argumentos=(), **opciones):
        r = self.correr(actual, oferta, *argumentos, **opciones)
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
        res, resumen = self.resultado(actual, una_oferta(12000))
        self.assertEqual(res["actual"]["conservador"]["bruto_anual"], 150000)
        self.assertEqual(res["actual"]["conservador"]["isr_anual"], 20000)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 130000)
        self.assertEqual(res["actual"]["conservador"]["neto_mensual"], 10833.33)
        self.assertEqual(res["oferta"]["conservador"]["isr_anual"], 18800)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["conservador"]["neto_mensual"], 10433.33)
        # (125,200 - 130,000) / 130,000
        self.assertEqual(res["diferencia_porcentaje"]["conservador"], -3.69)
        # 0.8 x 12B + 10,000 = 130,000 → B = 12,500
        self.assertEqual(res["base_equivalente"], 12500)
        self.assertEqual((res["por_preguntar"], res["por_decidir"]), ([], []))
        self.assertIn("-3.69 %", resumen)
        self.assertIn("$12,500.00", resumen)
        self.assertIn("$10,833.33", resumen)

    def test_la_base_equivalente_mueve_solo_el_sueldo_base_de_la_oferta(self):
        # Oferta: 8,000 al mes + 20,000 al año; para igualar 130,000 de neto: 0.8 (12B + 20,000) + 10,000 = 130,000
        # → 12B = 130,000 → B = 10,833.333..., redondeada hacia arriba al centavo
        actual = paquete(10000, componente("Bono anual garantizado", 30000, "anual"))
        oferta = una_oferta(8000, componente("Bono anual garantizado", 20000, "anual"))
        res, _ = self.resultado(actual, oferta)
        self.assertEqual(res["base_equivalente"], 10833.34)

    def test_el_subsidio_se_resta_del_isr_sin_dejarlo_negativo(self):
        # 4,000 al mes = 48,000: ISR 4,800 - subsidio 1,200 = 3,600. 500 al mes = 6,000: ISR 600 - 1,200 → 0
        res, _ = self.resultado(paquete(4000), una_oferta(500))
        self.assertEqual(res["actual"]["conservador"]["subsidio_anual"], 1200)
        self.assertEqual(res["actual"]["conservador"]["isr_anual"], 3600)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 44400)
        self.assertEqual(res["oferta"]["conservador"]["isr_anual"], 0)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 6000)

    def test_la_base_equivalente_no_cae_en_el_precipicio_del_subsidio(self):
        # Actual: 5,000 al mes = 60,000; ISR 6,000 - 1,200 = 4,800; neto 55,200. Con 5,000.01 la oferta pierde el
        # subsidio y su neto baja; la base mínima que iguala el neto es la de la zona con subsidio: 0.9 x 12B + 1,200
        # = 55,200 → B = 5,000
        res, _ = self.resultado(paquete(5000), una_oferta(4000))
        self.assertEqual(res["base_equivalente"], 5000)
        # Actual: 5,500 al mes = 66,000; ISR 6,600; neto 59,400. Ninguna base con subsidio llega (el máximo es
        # 55,200): 0.9 x 12B = 59,400 → B = 5,500
        res, _ = self.resultado(paquete(5500), una_oferta(4000))
        self.assertEqual(res["base_equivalente"], 5500)


class SubsidioPorMes(CopiaFicticia):
    def test_un_pago_anual_solo_quita_el_subsidio_del_mes_en_que_se_paga(self):
        # 4,000 al mes + 2,000 al año: el mes del pago anual (6,000) pasa del límite de 5,000 y los otros 11 no.
        # 50,000 al año: ISR 5,000 - 11 x 100 = 3,900
        res, _ = self.resultado(paquete(4000, componente("Bono anual garantizado", 2000, "anual")), una_oferta(4000))
        self.assertEqual(res["actual"]["conservador"]["subsidio_anual"], 1100)
        self.assertEqual(res["actual"]["conservador"]["isr_anual"], 3900)

    def test_la_base_equivalente_cruza_los_dos_precipicios(self):
        # Actual: 5,000 al mes, 12 meses con subsidio: neto 55,200. Oferta: B al mes + 500 al año.
        # Con B hasta 4,500, 12 meses: 10.8B + 1,650, que llega a 50,250. Hasta 5,000, 11 meses: 10.8B + 1,550 =
        # 55,200 → B = 4,967.5925..., redondeada hacia arriba al centavo
        oferta = una_oferta(4000, componente("Bono anual garantizado", 500, "anual"))
        res, _ = self.resultado(paquete(5000), oferta)
        self.assertEqual(res["base_equivalente"], 4967.60)


class NetoActualEnCero(CopiaFicticia):
    def test_sin_porcentaje_y_sin_llamarlo_pendiente(self):
        res, resumen = self.resultado(paquete(0), una_oferta(1000))
        self.assertIsNone(res["diferencia_porcentaje"]["conservador"])
        self.assertEqual(res["base_equivalente"], 0)
        self.assertIn("el neto del paquete actual es $0.00", resumen)
        self.assertNotIn("pendiente", resumen)


class Pendientes(CopiaFicticia):
    def test_un_monto_pendiente_de_la_oferta_no_se_toma_como_cero(self):
        oferta = una_oferta(12000, componente("Bono anual garantizado", "pendiente", "anual"))
        res, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertIsNone(res["oferta"]["conservador"]["neto_anual"])
        self.assertIsNone(res["oferta"]["conservador"]["neto_mensual"])
        self.assertIsNone(res["diferencia_porcentaje"]["conservador"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(textos(res["por_preguntar"]), ["Oferta, «Bono anual garantizado»: su monto en bruto"])
        self.assertEqual(res["por_decidir"], [])
        self.assertIn("Bono anual garantizado", resumen)

    def test_con_el_sueldo_base_de_la_oferta_pendiente_sigue_dando_la_base_equivalente(self):
        res, _ = self.resultado(paquete(10000), una_oferta("pendiente"), codigo=1)
        self.assertIsNone(res["diferencia_porcentaje"]["conservador"])
        # Actual: 120,000; ISR 14,000; neto 106,000 = 0.8 x 12B + 10,000 → B = 10,000
        self.assertEqual(res["base_equivalente"], 10000)
        self.assertEqual(textos(res["por_preguntar"]), ["Oferta, «Sueldo base»: su monto en bruto"])

    def test_un_monto_pendiente_del_paquete_actual(self):
        actual = paquete(10000, componente("Bono anual garantizado", "pendiente", "anual"))
        res, _ = self.resultado(actual, una_oferta(12000), codigo=1)
        self.assertIsNone(res["actual"]["conservador"]["neto_anual"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(textos(res["por_decidir"]), ["Paquete actual, «Bono anual garantizado»: su monto en bruto"])
        self.assertEqual(res["por_preguntar"], [])


class NoCalcula(CopiaFicticia):
    def test_sin_el_modulo_04(self):
        self.assertNoCalcula(self.correr(None, paquete(1000)), "04_PREFERENCIAS_LABORALES.md")

    def test_sin_la_seccion_o_sin_su_bloque(self):
        ruta = self.dir / "04_PREFERENCIAS_LABORALES.md"
        ruta.write_text("# 04\n\n## PREF-COMPENSACION\n\nNada.\n", encoding="utf-8")
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-UBICACION")
        ruta.write_text(modulo_04(paquete(1000)).split("## PREF-COMPENSACION")[0] + "## PREF-COMPENSACION\n\nNada.\n",
                        encoding="utf-8")
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-PAQUETE")
        self.assertNoCalcula(self.correr("no es json", paquete(1000)), "PREF-PAQUETE", "JSON")

    def test_con_el_bloque_sin_llenar_como_en_la_plantilla(self):
        self.assertNoCalcula(self.correr(paquete(None), paquete(1000)), "PREF-PAQUETE", "sin llenar")

    def test_los_bloques_de_la_plantilla_real_estan_sin_llenar(self):
        modulo = (RAIZ / "04_PREFERENCIAS_LABORALES.md").read_text(encoding="utf-8")
        ruta = self.dir / "04_PREFERENCIAS_LABORALES.md"
        ruta.write_text(modulo, encoding="utf-8")
        # Primero la región, que dice si el titular reside en México y en qué moneda van los montos
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-UBICACION", "sin llenar")
        modulo = llenar(modulo, "PREF-UBICACION", EN_MEXICO)
        ruta.write_text(modulo, encoding="utf-8")
        self.assertNoCalcula(self.correr(None, paquete(1000)), "PREF-PAQUETE", "sin llenar")
        # Con el paquete actual lleno, se detiene en el objetivo; con el objetivo lleno, en el mínimo
        for seccion, siguiente in (("PREF-PAQUETE", "PREF-OBJETIVO"), ("PREF-OBJETIVO", "PREF-MINIMO")):
            modulo = llenar(modulo, seccion, paquete(1000))
            ruta.write_text(modulo, encoding="utf-8")
            self.assertNoCalcula(self.correr(None, paquete(1000)), siguiente, "sin llenar")

    def test_con_el_bloque_que_no_cumple_sus_reglas(self):
        casos = {
            "sin sueldo base": {"componentes": [componente("Bono", 1000, "anual")]},
            "dos sueldos base": paquete(1000, componente("Otro", 1000, base=True)),
            "base anual": {"componentes": [componente("Sueldo base", 1000, "anual", base=True)]},
            "tipo desconocido": paquete(1000, {**componente("Vales", 500), "tipo": "bono_magico"}),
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

    def test_un_concepto_fiscal_desconocido_se_nombra(self):
        bloque = paquete(1000, con_concepto("Bono", 500, "bono_magico", "anual"))
        self.assertNoCalcula(self.correr(bloque, paquete(1000)), "PREF-PAQUETE", "bono_magico", "vales_despensa")
        self.assertNoCalcula(self.correr(paquete(1000), bloque), "oferta", "bono_magico")

    def test_el_sueldo_base_lleva_el_concepto_sueldo(self):
        bloque = {"componentes": [{**componente("Sueldo base", 1000, base=True), "concepto": "aguinaldo"}]}
        self.assertNoCalcula(self.correr(bloque, paquete(1000)), "PREF-PAQUETE", "sueldo")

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

    def test_con_las_reglas_de_un_concepto_o_del_imss_mal_formadas(self):
        conceptos = TABLA_FISCAL["conceptos"]
        casos = {
            "sin conceptos": {k: v for k, v in TABLA_FISCAL.items() if k != "conceptos"},
            "sin el concepto sueldo": {**TABLA_FISCAL, "conceptos": {k: v for k, v in conceptos.items()
                                                                     if k != "sueldo"}},
            "exención desconocida": {**TABLA_FISCAL, "conceptos": {**conceptos, "ptu": {
                **conceptos["ptu"], "exento_isr": {"dias": 15}}}},
            "integración desconocida": {**TABLA_FISCAL, "conceptos": {**conceptos, "ptu": {
                **conceptos["ptu"], "sbc": "a veces"}}},
            "sin tope de previsión social": {k: v for k, v in TABLA_FISCAL.items() if k != "tope_prevision_social"},
            "cuota sin porcentaje": {**TABLA_FISCAL, "imss_obrero": {**TABLA_FISCAL["imss_obrero"],
                                                                     "cuotas": [{"rama": "X"}]}},
            "sin residencia": {k: v for k, v in TABLA_FISCAL.items() if k != "residencia"},
            "RESICO desordenado": {**TABLA_FISCAL, "resico": {"tramos_anuales": [
                {"hasta": 300000, "porcentaje": 2}, {"hasta": 100000, "porcentaje": 1}]}},
        }
        for caso, tabla in casos.items():
            with self.subTest(caso):
                self.tabla(tabla)
                self.assertNoCalcula(self.correr(paquete(1000), paquete(1000)), "fiscal_mx.json")


def con_concepto(nombre, monto, concepto, periodicidad="mensual"):
    return componente(nombre, monto, periodicidad, concepto=concepto)


def por_nombre(lado, escenario="conservador"):
    """Los componentes de un escenario del lado, por su nombre."""
    return {c["nombre"]: c for c in lado[escenario]["componentes"]}


class Exenciones(CopiaFicticia):
    def test_un_aguinaldo_bajo_su_tope_queda_exento_y_deja_mas_neto_que_el_mismo_monto_en_sueldo(self):
        # Actual: 10,000 al mes + aguinaldo de 2,000, exento (tope 3,000): gravado 120,000; ISR 14,000; neto 108,000.
        # Oferta: lo mismo, pero el pago anual es sueldo: gravado 122,000; ISR 14,400; neto 107,600
        actual = paquete(10000, con_concepto("Aguinaldo", 2000, "aguinaldo", "anual"))
        oferta = una_oferta(10000, componente("Pago anual", 2000, "anual"))
        res, _ = self.resultado(actual, oferta)
        aguinaldo = por_nombre(res["actual"])["Aguinaldo"]
        self.assertEqual((aguinaldo["exento_anual"], aguinaldo["gravado_anual"]), (2000, 0))
        self.assertEqual(res["actual"]["conservador"]["gravado_anual"], 120000)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 108000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 107600)

    def test_un_aguinaldo_sobre_su_tope_paga_isr_por_el_excedente(self):
        # Aguinaldo de 5,000: exento 3,000, gravado 2,000; gravado 122,000; ISR 14,400; neto 125,000 - 14,400
        res, _ = self.resultado(paquete(10000, con_concepto("Aguinaldo", 5000, "aguinaldo", "anual")), una_oferta(10000))
        aguinaldo = por_nombre(res["actual"])["Aguinaldo"]
        self.assertEqual((aguinaldo["exento_anual"], aguinaldo["gravado_anual"]), (3000, 2000))
        self.assertEqual(res["actual"]["conservador"]["exento_anual"], 3000)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 110600)

    def test_el_tope_es_de_cada_concepto_y_no_de_cada_componente(self):
        # Dos pagos de prima vacacional de 1,000 comparten el tope de 1,500: 750 exentos cada uno. PTU de 4,000, en
        # el escenario de referencia: 1,500 exentos y 2,500 gravados
        actual = paquete(10000, con_concepto("Prima de verano", 1000, "prima_vacacional", "anual"),
                         con_concepto("Prima de invierno", 1000, "prima_vacacional", "anual"),
                         {**con_concepto("PTU", 4000, "ptu", "anual"), "tipo": "variable"})
        res, _ = self.resultado(actual, una_oferta(10000))
        c = por_nombre(res["actual"], "referencia")
        self.assertEqual(c["Prima de verano"]["exento_anual"], 750)
        self.assertEqual(c["Prima de invierno"]["exento_anual"], 750)
        self.assertEqual((c["PTU"]["exento_anual"], c["PTU"]["gravado_anual"]), (1500, 2500))
        # Gravado: 120,000 + 500 + 2,500 = 123,000; ISR 14,600; neto 126,000 - 14,600
        self.assertEqual(res["actual"]["referencia"]["neto_anual"], 111400)

    def test_el_fondo_de_ahorro_se_exenta_hasta_el_13_por_ciento_del_sueldo_y_su_tope_en_uma(self):
        casos = {
            # 13 % de 120,000 = 15,600
            "bajo los dos topes": (10000, 1000, 12000, 0),
            "sobre el 13 % del sueldo": (10000, 1500, 15600, 2400),
            # 13 % de 600,000 = 78,000, pero el tope es 1.3 UMA anuales: 47,450
            "sobre el tope en UMA": (50000, 5000, 47450, 12550),
        }
        for caso, (base, fondo, exento, gravado) in casos.items():
            with self.subTest(caso):
                res, _ = self.resultado(paquete(base, con_concepto("Fondo de ahorro", fondo, "fondo_ahorro")),
                                        una_oferta(base))
                f = por_nombre(res["actual"])["Fondo de ahorro"]
                self.assertEqual((f["exento_anual"], f["gravado_anual"]), (exento, gravado))

    def test_unos_vales_dejan_mas_neto_que_el_mismo_monto_en_sueldo(self):
        # Actual: 12,000 al mes = 144,000; ISR 18,800; neto 125,200. Oferta: 10,000 + vales de 2,000, exentos:
        # gravado 120,000; ISR 14,000; neto 130,000; diferencia 4,800 / 125,200
        oferta = una_oferta(10000, con_concepto("Vales de despensa", 2000, "vales_despensa"))
        res, _ = self.resultado(paquete(12000), oferta)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 130000)
        self.assertEqual(res["diferencia_porcentaje"]["conservador"], 3.83)
        # 12B + 24,000 - (10,000 + 0.2 (12B - 100,000)) = 125,200 → 9.6B = 91,200 → B = 9,500
        self.assertEqual(res["base_equivalente"], 9500)


class TopeDePrevisionSocial(CopiaFicticia):
    def test_bajo_el_tope_toda_la_prevision_social_queda_exenta(self):
        # 120,000 + 24,000 = 144,000, bajo 7 UMA anuales (255,500)
        res, _ = self.resultado(paquete(10000, con_concepto("Vales", 2000, "vales_despensa")), una_oferta(10000))
        self.assertEqual(por_nombre(res["actual"])["Vales"]["exento_anual"], 24000)

    def test_sobre_el_tope_solo_queda_exenta_una_uma_anual(self):
        # Sueldo 240,000 + vales 60,000 = 300,000 > 255,500: exento el mayor de 36,500 y 255,500 - 240,000, que es
        # 36,500. Gravado 240,000 + 23,500 = 263,500; ISR 10,000 + 0.2 x 163,500 = 42,700; neto 257,300
        res, _ = self.resultado(paquete(20000, con_concepto("Vales", 5000, "vales_despensa")), una_oferta(20000))
        vales = por_nombre(res["actual"])["Vales"]
        self.assertEqual((vales["exento_anual"], vales["gravado_anual"]), (36500, 23500))
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 257300)

    def test_el_limite_no_deja_la_suma_bajo_siete_uma_anuales(self):
        # Sueldo 180,000 + vales 96,000 = 276,000 > 255,500: exento 255,500 - 180,000 = 75,500, más que una UMA anual
        res, _ = self.resultado(paquete(15000, con_concepto("Vales", 8000, "vales_despensa")), una_oferta(15000))
        self.assertEqual(por_nombre(res["actual"])["Vales"]["exento_anual"], 75500)
        # Gravado 180,000 + 20,500 = 200,500; ISR 10,000 + 0.2 x 100,500 = 30,100; neto 276,000 - 30,100
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 245900)

    def test_el_tope_se_reparte_entre_los_conceptos_de_prevision_social(self):
        # Vales 60,000 y otra previsión social 60,000 sobre 240,000: el exento de 255,500 - 240,000 = 15,500 sería
        # menor que una UMA anual, así que quedan 36,500, mitad y mitad
        actual = paquete(20000, con_concepto("Vales", 5000, "vales_despensa"),
                         con_concepto("Ayuda deportiva", 5000, "prevision_social"))
        res, _ = self.resultado(actual, una_oferta(20000))
        c = por_nombre(res["actual"])
        self.assertEqual(c["Vales"]["exento_anual"], 18250)
        self.assertEqual(c["Ayuda deportiva"]["exento_anual"], 18250)

    def test_la_base_equivalente_cuenta_el_tope(self):
        # Actual: 25,000 al mes = 300,000; ISR 50,000; neto 250,000. Oferta: B + vales de 60,000 al año; con 12B de
        # 219,000 o más solo quedan exentos 36,500: gravado 12B + 23,500; ISR 2.4B - 5,300; neto 9.6B + 65,300 =
        # 250,000 → B = 19,239.583..., redondeada hacia arriba al centavo
        res, _ = self.resultado(paquete(25000), una_oferta(18000, con_concepto("Vales", 5000, "vales_despensa")))
        self.assertEqual(res["base_equivalente"], 19239.59)

    def test_el_reembolso_medico_y_el_fondo_de_ahorro_no_entran_en_el_tope(self):
        # Sueldo 300,000 + reembolso 60,000 + fondo 12,000, todo sobre 255,500 y todo exento: gravado 300,000;
        # ISR 10,000 + 0.2 x 200,000 = 50,000; neto 372,000 - 50,000
        actual = paquete(25000, con_concepto("Reembolso médico", 5000, "reembolso_medico"),
                         con_concepto("Fondo de ahorro", 1000, "fondo_ahorro"))
        res, _ = self.resultado(actual, una_oferta(25000))
        self.assertEqual(res["actual"]["conservador"]["exento_anual"], 72000)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 322000)


class CuotaObreraDelImss(CopiaFicticia):
    def setUp(self):
        super().setUp()
        self.tabla(TABLA_CON_IMSS)

    def test_el_neto_descuenta_la_cuota_obrera(self):
        # 6,000 al mes: 200 al día de salario base de cotización, bajo 3 UMA: 365 x 200 x 2 % = 1,460.
        # Gravado 72,000; ISR 7,200 (sin subsidio: el mes pasa de 5,000); neto 72,000 - 7,200 - 1,460
        res, resumen = self.resultado(paquete(6000), una_oferta(6000))
        self.assertEqual(res["actual"]["conservador"]["sbc_diario"], 200)
        self.assertEqual(res["actual"]["conservador"]["imss_obrero_anual"], 1460)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 63340)
        self.assertIn("IMSS", resumen)
        self.assertIn("$1,460.00", resumen)

    def test_el_salario_base_de_cotizacion_se_integra_desde_los_conceptos(self):
        # Al día: sueldo 15,000 / 30 = 500; aguinaldo 3,650 / 365 = 10; prima vacacional 1,825 / 365 = 5; vales
        # 2,400 / 30 = 80, de los que integran los 40 que pasan del 40 % de la UMA diaria; PTU y fondo de ahorro no
        # integran. 555 al día: 365 x (2 % de 555 + 1 % de 255) = 365 x 13.65
        actual = paquete(15000, con_concepto("Aguinaldo", 3650, "aguinaldo", "anual"),
                         con_concepto("Prima vacacional", 1825, "prima_vacacional", "anual"),
                         con_concepto("Vales", 2400, "vales_despensa"),
                         {**con_concepto("PTU", 7300, "ptu", "anual"), "tipo": "variable"},
                         con_concepto("Fondo de ahorro", 1000, "fondo_ahorro"))
        res, _ = self.resultado(actual, una_oferta(15000))
        c = por_nombre(res["actual"], "referencia")
        self.assertEqual(c["Vales"]["sbc_diario"], 40)
        self.assertEqual(c["PTU"]["sbc_diario"], 0)
        self.assertEqual(c["Fondo de ahorro"]["sbc_diario"], 0)
        self.assertEqual(res["actual"]["referencia"]["sbc_diario"], 555)
        self.assertEqual(res["actual"]["referencia"]["imss_obrero_anual"], 4982.25)

    def test_el_salario_base_de_cotizacion_llega_hasta_su_tope(self):
        # 90,000 / 30 = 3,000 al día, topado en 2,500: 365 x (50 + 22)
        res, _ = self.resultado(paquete(90000), una_oferta(6000))
        self.assertEqual(res["actual"]["conservador"]["sbc_diario"], 2500)
        self.assertEqual(res["actual"]["conservador"]["imss_obrero_anual"], 26280)

    def test_la_base_equivalente_cuenta_la_cuota_obrera(self):
        # Actual: 6,000 al mes, neto 63,340. Oferta sin subsidio: 12B - 1.2B - 365 x 2 % x B / 30 = 63,340 → B = 6,000.
        # Con subsidio (hasta 5,000) el neto no pasa de 53,983
        res, _ = self.resultado(paquete(6000), una_oferta(1000))
        self.assertEqual(res["base_equivalente"], 6000)


def de_tipo(nombre, tipo, monto, periodicidad="mensual", concepto="sueldo", **campos):
    c = {**componente(nombre, monto, periodicidad, concepto=concepto), "tipo": tipo, **campos}
    if tipo in ("temporal", "descuento"):
        del c["concepto"]
    return c


def cuenta(porcentaje, fuente="Declaración sintética [PREF-U01]"):
    return {"porcentaje": porcentaje, "motivo": "Dato sintético de prueba", "fuente": fuente}


PREGUNTA_DESCUENTOS = "¿Qué descuentos aplican (sindicato, comedor, transporte, otros)?"


class Tipos(CopiaFicticia):
    def test_la_especie_cuenta_completa_por_defecto(self):
        # 10,000 + comedor de 2,000 al mes = 144,000; ISR 18,800; neto 125,200, como 12,000 en sueldo
        res, _ = self.resultado(paquete(12000), una_oferta(10000, de_tipo("Comedor", "especie", 2000)))
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(por_nombre(res["oferta"])["Comedor"]["anual"], 24000)

    def test_un_reembolso_sin_cuanto_cuenta_queda_por_decidir(self):
        oferta = una_oferta(10000, de_tipo("Reembolso de colegiaturas", "reembolso", 3000,
                                           concepto="prevision_social"))
        res, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertIsNone(res["oferta"]["conservador"]["neto_anual"])
        self.assertIsNone(res["oferta"]["referencia"]["neto_anual"])
        self.assertEqual(textos(res["por_decidir"]),
                         ["Oferta, «Reembolso de colegiaturas»: cuánto cuenta, de 0 a 100 % (qué parte usarías)"])
        self.assertEqual(res["por_preguntar"], [])
        self.assertIn("Por decidir", resumen)

    def test_un_porcentaje_intermedio_cuenta_esa_parte_del_monto(self):
        # Reembolso médico de 4,000 al mes al 50 %: 2,000 al mes, exentos. Bruto 144,000; gravado 120,000; ISR
        # 14,000; neto 130,000
        oferta = una_oferta(10000, de_tipo("Reembolso médico", "reembolso", 4000, concepto="reembolso_medico",
                                           cuenta=cuenta(50, "El titular, conversación del 2026-11-29")))
        res, _ = self.resultado(paquete(10000), oferta)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 130000)
        reembolso = next(c for c in res["oferta"]["componentes"] if c["nombre"] == "Reembolso médico")
        self.assertEqual(reembolso["cuenta"], 50)

    def test_cuanto_cuenta_en_el_paquete_actual_cita_la_declaracion_del_titular(self):
        actual = paquete(10000, de_tipo("Comedor", "especie", 2000, cuenta=cuenta(50)))
        res, _ = self.resultado(actual, una_oferta(10000))
        # El comedor paga ISR completo: 144,000; ISR 18,800. Pero cuenta la mitad: neto 144,000 - 18,800 - 12,000
        a = res["actual"]["conservador"]
        self.assertEqual((a["isr_anual"], a["no_cuenta_anual"], a["neto_anual"]), (18800, 12000, 113200))
        self.salida.unlink()
        sin_pref = paquete(10000, de_tipo("Comedor", "especie", 2000, cuenta=cuenta(50, "El titular")))
        self.assertNoCalcula(self.correr(sin_pref, una_oferta(10000)), "PREF-PAQUETE", "PREF-U")

    def test_reglas_de_cada_tipo(self):
        casos = {
            "cuenta sin motivo": paquete(1000, de_tipo("Comedor", "especie", 500,
                                                       cuenta={"porcentaje": 50, "fuente": "PREF-U01"})),
            "cuenta sobre 100": paquete(1000, de_tipo("Comedor", "especie", 500, cuenta=cuenta(150))),
            "descuento con cuenta": paquete(1000, de_tipo("Sindicato", "descuento", 50, cuenta=cuenta(50))),
            "descuento con concepto": paquete(1000, {**de_tipo("Sindicato", "descuento", 50),
                                                     "concepto": "sueldo"}),
            "de ley de otro concepto": paquete(1000, de_tipo("Bono", "de_ley", 500, "anual")),
            "de ley mensual": paquete(1000, de_tipo("Aguinaldo", "de_ley", 500, concepto="aguinaldo")),
            "ley en un efectivo": paquete(1000, componente("Bono", "ley", "anual")),
            "PTU que no es variable": paquete(1000, con_concepto("PTU", 500, "ptu", "anual")),
            "temporal sin duración": paquete(1000, de_tipo("Bono de firma", "temporal", 500, "unica")),
            "pago único en un efectivo": paquete(1000, componente("Bono", 500, "unica")),
            "rango al revés": paquete(1000, de_tipo("Bono", "variable", [500, 300], "anual")),
            "rango en un efectivo": paquete(1000, componente("Bono", [300, 500], "anual")),
            "rango en el paquete actual, que lleva el promedio": paquete(1000, de_tipo("Bono", "variable",
                                                                                   [300, 500], "anual")),
            "prima de ley sin antigüedad": paquete(1000, de_ley("prima_vacacional")),
            "antigüedad que no es un entero": paquete(1000, antiguedad_años=1.5),
            "sin descuentos en el paquete actual": paquete(1000, sin_descuentos=True),
        }
        for caso, bloque in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(bloque, una_oferta(1000)), "PREF-PAQUETE")

    def test_una_oferta_sin_descuentos_no_trae_descuentos(self):
        oferta = una_oferta(1000, de_tipo("Sindicato", "descuento", 50))
        self.assertNoCalcula(self.correr(paquete(1000), oferta), "oferta", "sin_descuentos")


class Simetria(CopiaFicticia):
    def test_avisa_cuando_un_componente_cuenta_distinto_en_cada_lado(self):
        actual = paquete(10000, de_tipo("Comedor", "especie", 2000, cuenta=cuenta(50)))
        res, resumen = self.resultado(actual, una_oferta(10000, de_tipo("Comedor", "especie", 2000)))
        aviso = [a for a in res["avisos"] if "Comedor" in a]
        self.assertEqual(len(aviso), 1)
        self.assertIn("50 %", aviso[0])
        self.assertIn("100 %", aviso[0])
        self.assertIn(aviso[0], resumen)

    def test_no_avisa_si_cuenta_igual(self):
        actual = paquete(10000, de_tipo("Comedor", "especie", 2000, cuenta=cuenta(50)))
        oferta = una_oferta(10000, de_tipo("Comedor", "especie", 2000, cuenta=cuenta(50, "El titular")))
        res, _ = self.resultado(actual, oferta)
        self.assertEqual([a for a in res["avisos"] if "Comedor" in a], [])

    def test_avisa_si_el_paquete_actual_no_trae_lo_de_ley_que_la_oferta_si_cuenta(self):
        res, _ = self.resultado(paquete(10000, de_ley("aguinaldo")), una_oferta(10000))
        self.assertEqual(len(res["avisos"]), 1)
        self.assertIn("prima vacacional", res["avisos"][0])
        self.assertNotIn("aguinaldo", res["avisos"][0])


class Escenarios(CopiaFicticia):
    def test_conservador_con_los_variables_en_cero_y_de_referencia_con_su_monto_tipico(self):
        # Actual: 10,000 al mes + bono de 24,000 al año. Conservador: 120,000; ISR 14,000; neto 106,000. Referencia:
        # 144,000; ISR 18,800; neto 125,200. Oferta: 10,000 + bono de 12,000 a 30,000: en la referencia cuenta el
        # punto más bajo, 132,000; ISR 16,400; neto 115,600
        actual = paquete(10000, de_tipo("Bono de desempeño", "variable", 24000, "anual"))
        oferta = una_oferta(10000, de_tipo("Bono de desempeño", "variable", [12000, 30000], "anual"))
        res, resumen = self.resultado(actual, oferta)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["actual"]["referencia"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 115600)
        self.assertEqual(res["diferencia_porcentaje"], {"conservador": 0, "referencia": -7.67})
        # La base equivalente iguala el escenario conservador
        self.assertEqual(res["base_equivalente"], 10000)
        self.assertIn("conservador", resumen)
        self.assertIn("referencia", resumen)
        self.assertIn("$115,600.00", resumen)

    def test_un_variable_sin_monto_tipico_queda_pendiente_y_la_referencia_lo_omite(self):
        oferta = una_oferta(10000, de_tipo("Bono de desempeño", "variable", "pendiente", "anual"))
        res, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["referencia"]["omite"], ["Bono de desempeño"])
        self.assertEqual(res["base_equivalente"], 10000)
        self.assertEqual(textos(res["por_preguntar"]),
                         ["Oferta, «Bono de desempeño»: su monto típico (sin él, el escenario de referencia lo "
                          "omite)"])
        self.assertIn("omite «Bono de desempeño»", resumen)

    def test_la_ptu_es_variable(self):
        # PTU de 4,000: conservador sin ella; referencia con 1,500 exentos y 2,500 gravados: ISR 14,500; neto 109,500
        actual = paquete(10000, de_tipo("PTU", "variable", 4000, "anual", concepto="ptu"))
        res, _ = self.resultado(actual, una_oferta(10000))
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["actual"]["referencia"]["neto_anual"], 109500)
        self.assertEqual(por_nombre(res["actual"], "referencia")["PTU"]["exento_anual"], 1500)


class Temporales(CopiaFicticia):
    def test_van_aparte_con_su_monto_y_su_duracion(self):
        oferta = una_oferta(12000, de_tipo("Bono de firma", "temporal", 50000, "unica", duracion="al firmar"))
        res, resumen = self.resultado(paquete(12000), oferta)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["aparte"], [{"nombre": "Bono de firma", "monto": 50000,
                                                    "periodicidad": "unica", "duracion": "al firmar"}])
        self.assertEqual(res["diferencia_porcentaje"]["conservador"], 0)
        linea = next(l for l in resumen.splitlines() if "Bono de firma" in l)
        self.assertIn("$50,000.00", linea)
        self.assertIn("al firmar", linea)

    def test_con_el_monto_pendiente_se_pregunta_sin_tocar_los_totales(self):
        oferta = una_oferta(12000, de_tipo("Bono de retención", "temporal", "pendiente", duracion="12 meses"))
        res, _ = self.resultado(paquete(12000), oferta, codigo=1)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(textos(res["por_preguntar"]),
                         ["Oferta, «Bono de retención»: su monto en bruto (va aparte, fuera de los totales)"])


class Descuentos(CopiaFicticia):
    def test_se_restan_completos_del_neto_despues_del_isr(self):
        # 12,000 al mes: ISR 18,800 sin cambio; neto 125,200 - 2,400 de cuota sindical
        oferta = paquete(12000, de_ley("aguinaldo"), de_ley("prima_vacacional"),
                         de_tipo("Cuota sindical", "descuento", 200))
        res, _ = self.resultado(paquete(12000), oferta)
        o = res["oferta"]["conservador"]
        self.assertEqual((o["isr_anual"], o["descuentos_anual"], o["neto_anual"]), (18800, 2400, 122800))
        self.assertEqual(res["por_preguntar"], [])
        # 0.8 x 12B + 10,000 - 2,400 = 125,200 → B = 12,250
        self.assertEqual(res["base_equivalente"], 12250)

    def test_una_oferta_sin_descuentos_declarados_pregunta_cuales_aplican(self):
        oferta = paquete(12000, de_ley("aguinaldo"), de_ley("prima_vacacional"))
        res, resumen = self.resultado(paquete(12000), oferta, codigo=1)
        self.assertEqual(textos(res["por_preguntar"]), [PREGUNTA_DESCUENTOS])
        self.assertTrue(res["por_preguntar"][0]["cambia_resultado"])
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertIn("Por preguntar al reclutador: " + PREGUNTA_DESCUENTOS, resumen)


class PrestacionesDeLey(CopiaFicticia):
    def setUp(self):
        super().setUp()
        self.tabla(TABLA_CON_LEY)

    def test_las_no_mencionadas_cuentan_su_minimo_marcadas_y_se_preguntan(self):
        # 30,000 al mes: aguinaldo 15,000 (3,000 exentos) y prima de 12 días al 25 %, 3,000 (1,500 exentos). Bruto
        # 378,000; gravado 373,500; ISR 10,000 + 0.2 x 273,500 = 64,700; neto 313,300
        res, resumen = self.resultado(paquete(30000), paquete(30000, sin_descuentos=True), codigo=1)
        agregados = [c for c in res["oferta"]["componentes"] if c.get("no_confirmado")]
        self.assertEqual([(c["concepto"], c["monto_usado"]) for c in agregados],
                         [("aguinaldo", 15000), ("prima_vacacional", 3000)])
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 313300)
        self.assertEqual(textos(res["por_preguntar"]), ["¿El aguinaldo y la prima vacacional son de ley o mayores?"])
        self.assertIn("de ley, no confirmado", resumen)

    def test_si_falta_solo_una_se_pregunta_por_ella(self):
        oferta = paquete(30000, con_concepto("Aguinaldo", 30000, "aguinaldo", "anual"), sin_descuentos=True)
        res, _ = self.resultado(paquete(30000), oferta, codigo=1)
        self.assertEqual(textos(res["por_preguntar"]), ["¿La prima vacacional es de ley o mayor?"])

    def test_las_vacaciones_del_paquete_actual_siguen_la_antiguedad_y_las_de_la_oferta_el_primer_año(self):
        for antiguedad, dias in ((0, 12), (3, 16), (7, 22)):
            with self.subTest(antiguedad):
                actual = paquete(30000, de_ley("prima_vacacional"), antiguedad_años=antiguedad)
                res, _ = self.resultado(actual, una_oferta(30000))
                prima = next(c for c in res["actual"]["componentes"] if c["nombre"] == "Prima vacacional")
                self.assertEqual(prima["monto_usado"], 0.25 * dias * 1000)
                prima = next(c for c in res["oferta"]["componentes"] if c["nombre"] == "Prima vacacional")
                self.assertEqual(prima["monto_usado"], 3000)

    def test_la_base_equivalente_mueve_tambien_lo_de_ley(self):
        actual = paquete(30000, de_ley("aguinaldo"), de_ley("prima_vacacional"), antiguedad_años=1)
        res, _ = self.resultado(actual, una_oferta(20000))
        self.assertEqual(res["base_equivalente"], 30000)

    def test_con_el_sueldo_base_pendiente_lo_de_ley_tambien_queda_pendiente(self):
        res, _ = self.resultado(paquete(30000), una_oferta("pendiente"), codigo=1)
        self.assertEqual(textos(res["por_preguntar"]), ["Oferta, «Sueldo base»: su monto en bruto"])
        self.assertIsNone(next(c for c in res["oferta"]["componentes"] if c["nombre"] == "Aguinaldo")["monto_usado"])
        # Actual: 360,000; ISR 62,000; neto 298,000. Oferta: 12B + 0.5B de aguinaldo + 0.1B de prima = 12.6B, con
        # 4,500 exentos; ISR 10,000 + 0.2 (12.6B - 104,500); neto 10.08B + 10,900 = 298,000 → B = 28,482.142...
        self.assertEqual(res["base_equivalente"], 28482.15)


class ListasDePendientes(CopiaFicticia):
    def test_lo_del_paquete_actual_es_por_decidir_y_lo_de_la_oferta_por_preguntar(self):
        actual = paquete(10000, de_tipo("Bono de desempeño", "variable", "pendiente", "anual"))
        oferta = paquete(10000, de_ley("aguinaldo"), de_ley("prima_vacacional"))
        res, resumen = self.resultado(actual, oferta, codigo=1)
        self.assertEqual(textos(res["por_decidir"]),
                         ["Paquete actual, «Bono de desempeño»: su monto típico (sin él, el escenario de referencia "
                          "lo omite)"])
        self.assertEqual(textos(res["por_preguntar"]), [PREGUNTA_DESCUENTOS])
        self.assertTrue(all(p["cambia_resultado"] for p in res["por_preguntar"] + res["por_decidir"]))
        lineas = resumen.splitlines()
        self.assertTrue(any(l.startswith("Por preguntar al reclutador: ") for l in lineas))
        self.assertTrue(any(l.startswith("Por decidir: ") for l in lineas))


def sin_monto(nombre, concepto="prevision_social", tipo="especie"):
    """Una prestación de un paquete objetivo o mínimo que solo se revisa por presencia."""
    return de_tipo(nombre, tipo, "cualquiera", concepto=concepto)


VALES = con_concepto("Vales de despensa", 2000, "vales_despensa")
SGMM = "Seguro de gastos médicos mayores"


class PaqueteObjetivo(CopiaFicticia):
    def test_da_la_base_que_alcanza_el_neto_del_objetivo(self):
        # Objetivo: 15,000 al mes = 180,000; ISR 10,000 + 0.2 x 80,000 = 26,000; neto 154,000. Oferta: B + vales de
        # 2,000 al mes, exentos: 12B + 24,000 - (10,000 + 0.2 (12B - 100,000)) = 9.6B + 34,000 = 154,000 → B = 12,500
        res, resumen = self.resultado(un_actual(10000), una_oferta(10000, VALES), objetivo=paquete(15000))
        self.assertEqual(res["objetivo"]["conservador"]["neto_anual"], 154000)
        self.assertEqual(res["base_para_objetivo"], 12500)
        self.assertFalse(res["objetivo"]["alcanza"])
        self.assertIn("Base para el paquete objetivo", resumen)
        self.assertIn("$12,500.00", resumen)

    def test_con_solo_el_sueldo_base_cuenta_las_prestaciones_de_ley(self):
        # Con la tabla de ley, un objetivo de 30,000 sin aguinaldo ni prima vacacional los cuenta en su mínimo, como
        # la oferta: la misma base lo alcanza
        self.tabla(TABLA_CON_LEY)
        res, _ = self.resultado(un_actual(30000), una_oferta(20000), objetivo=paquete(30000))
        self.assertEqual(res["base_para_objetivo"], 30000)
        self.assertEqual(res["avisos"], [])

    def test_una_prestacion_con_monto_suma_al_neto_y_se_pregunta_si_la_oferta_la_trae(self):
        # Objetivo: 12,000 + vales de 2,000: bruto 168,000, gravado 144,000; ISR 18,800; neto 149,200. Oferta sin
        # vales: 9.6B + 10,000 = 149,200 → B = 14,500
        res, resumen = self.resultado(un_actual(10000), una_oferta(10000), codigo=1,
                                      objetivo=paquete(12000, VALES))
        self.assertEqual(res["objetivo"]["conservador"]["neto_anual"], 149200)
        self.assertEqual(res["base_para_objetivo"], 14500)
        self.assertEqual(res["objetivo"]["prestaciones"],
                         [{"nombre": "Vales de despensa", "con_monto": True, "en_la_oferta": "sin_confirmar"}])
        self.assertEqual(textos(res["por_preguntar"]),
                         ["¿La oferta incluye «Vales de despensa»? (en el paquete objetivo)"])
        self.assertIn("«Vales de despensa»", resumen)

    def test_una_prestacion_sin_monto_solo_se_revisa_por_presencia_y_no_suma_al_neto(self):
        objetivo = paquete(15000, sin_monto("Vales de despensa", "vales_despensa"))
        res, resumen = self.resultado(un_actual(10000), una_oferta(10000, VALES), objetivo=objetivo)
        # Los vales sin monto no suman: el neto del objetivo es el de sus 15,000, 154,000
        self.assertEqual(res["objetivo"]["conservador"]["neto_anual"], 154000)
        self.assertEqual(res["base_para_objetivo"], 12500)
        self.assertEqual(res["objetivo"]["prestaciones"],
                         [{"nombre": "Vales de despensa", "con_monto": False, "en_la_oferta": "trae"}])
        aviso = [a for a in res["avisos"] if "Vales de despensa" in a]
        self.assertEqual(len(aviso), 1)
        self.assertIn("no suma al neto del paquete objetivo", aviso[0])
        self.assertIn(aviso[0], resumen)
        self.assertEqual(res["por_preguntar"], [])

    def test_la_oferta_que_lo_alcanza(self):
        res, resumen = self.resultado(un_actual(10000), una_oferta(16000), objetivo=paquete(15000))
        self.assertTrue(res["objetivo"]["alcanza"])
        self.assertIn("alcanza el paquete objetivo", resumen)


class ObjetivoExacto(CopiaFicticia):
    def test_reemplaza_al_de_04_en_la_base_que_diga_el_titular(self):
        # Oferta: 10,000 al mes, neto 9.6B + 10,000. 11,000 netos al mes = 132,000 al año → B = 12,708.333...,
        # redondeada hacia arriba al centavo; 180,000 brutos al año → 12B = 180,000 → B = 15,000
        casos = {"neto_mensual": (11000, 12708.34), "neto_anual": (132000, 12708.34), "bruto_anual": (180000, 15000),
                 "base_mensual": (13000, 13000)}
        for base, (monto, esperada) in casos.items():
            with self.subTest(base):
                res, resumen = self.resultado(un_actual(10000), una_oferta(10000),
                                              argumentos=("--objetivo", str(monto), "--objetivo-base", base),
                                              objetivo=paquete(50000, sin_monto("Gimnasio")))
                self.assertEqual(res["base_para_objetivo"], esperada)
                self.assertEqual(res["objetivo"]["origen"], "comparación")
                self.assertEqual((res["objetivo"]["monto"], res["objetivo"]["en"]), (monto, base))
                self.assertFalse(res["objetivo"]["alcanza"])
                # Las prestaciones del objetivo de 04 tampoco cuentan
                self.assertEqual(res["avisos"], [])
                self.assertIn("reemplaza al de 04", resumen)

    def test_no_pide_el_objetivo_de_04(self):
        res, _ = self.resultado(un_actual(10000), una_oferta(10000), objetivo=paquete(None),
                                argumentos=("--objetivo", "8000", "--objetivo-base", "neto_mensual"))
        self.assertTrue(res["objetivo"]["alcanza"])

    def test_sin_su_base_o_con_un_monto_que_no_es_cifra_no_calcula(self):
        for argumentos in (("--objetivo", "8000"), ("--objetivo-base", "neto_mensual"),
                           ("--objetivo", "mil", "--objetivo-base", "neto_mensual"),
                           ("--objetivo", "-1", "--objetivo-base", "neto_mensual"),
                           ("--objetivo", "8000", "--objetivo-base", "neto_quincenal")):
            with self.subTest(argumentos):
                self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(10000), *argumentos), "--objetivo")


class PaqueteMinimo(CopiaFicticia):
    def test_la_oferta_bajo_el_minimo_en_neto(self):
        # Mínimo: 12,000 al mes, neto 125,200. Oferta: 11,000 = 132,000; ISR 16,400; neto 115,600
        res, resumen = self.resultado(un_actual(10000), una_oferta(11000), minimo=paquete(12000))
        m = res["minimo"]
        self.assertEqual(m["conservador"]["neto_anual"], 125200)
        self.assertEqual((m["cumple_neto"], m["cumple"], m["faltan"]), (False, False, []))
        linea = next(l for l in resumen.splitlines() if l.startswith("La oferta queda bajo"))
        self.assertIn("queda bajo el paquete mínimo", linea)
        self.assertIn("$115,600.00", linea)
        self.assertIn("$125,200.00", linea)

    def test_la_oferta_que_lo_cumple(self):
        res, resumen = self.resultado(un_actual(10000), una_oferta(12000), minimo=paquete(12000))
        self.assertEqual((res["minimo"]["cumple_neto"], res["minimo"]["cumple"]), (True, True))
        self.assertIn("cumple el paquete mínimo", resumen)

    def test_una_prestacion_indispensable_que_la_oferta_no_menciona_se_pregunta(self):
        minimo = paquete(10000, sin_monto(SGMM))
        res, resumen = self.resultado(un_actual(10000), una_oferta(12000), codigo=1, minimo=minimo)
        self.assertEqual((res["minimo"]["cumple_neto"], res["minimo"]["cumple"]), (True, None))
        self.assertEqual(textos(res["por_preguntar"]), [f"¿La oferta incluye «{SGMM}»? (indispensable en el paquete "
                                                        "mínimo)"])
        self.assertIn("Sin decidir si la oferta cumple el paquete mínimo (", resumen)

    def test_la_oferta_bajo_el_minimo_porque_no_incluye_una_prestacion_indispensable(self):
        minimo = paquete(10000, sin_monto(SGMM))
        oferta = {**una_oferta(12000), "no_incluye": [SGMM]}
        res, resumen = self.resultado(un_actual(10000), oferta, minimo=minimo)
        m = res["minimo"]
        self.assertEqual((m["cumple_neto"], m["cumple"], m["faltan"]), (True, False, [SGMM]))
        self.assertEqual(res["por_preguntar"], [])
        linea = next(l for l in resumen.splitlines() if l.startswith("La oferta queda bajo"))
        self.assertIn(f"no incluye «{SGMM}»", linea)

    def test_con_la_prestacion_indispensable_lo_cumple(self):
        minimo = paquete(10000, sin_monto(SGMM))
        oferta = una_oferta(12000, de_tipo(SGMM, "especie", 1500, concepto="prevision_social"))
        res, _ = self.resultado(un_actual(10000), oferta, minimo=minimo)
        self.assertEqual(res["minimo"]["cumple"], True)
        self.assertEqual(res["minimo"]["prestaciones"], [{"nombre": SGMM, "con_monto": False, "en_la_oferta": "trae"}])

    def test_una_prestacion_en_los_dos_se_pregunta_una_vez(self):
        res, _ = self.resultado(un_actual(10000), una_oferta(12000), codigo=1,
                                objetivo=paquete(15000, sin_monto(SGMM)), minimo=paquete(10000, sin_monto(SGMM)))
        self.assertEqual(textos(res["por_preguntar"]), [f"¿La oferta incluye «{SGMM}»? (indispensable en el paquete "
                                                        "mínimo)"])


class SinPaqueteActual(CopiaFicticia):
    def test_da_el_valor_total_de_la_oferta_y_su_comparacion_con_el_objetivo_y_el_minimo(self):
        # Oferta: 10,000 + vales de 2,000 + bono de 12,000 a 30,000. Conservador: 144,000 en bruto; ISR 14,000; neto
        # 130,000. Referencia: 156,000; ISR 16,400; neto 139,600
        oferta = una_oferta(10000, VALES, de_tipo("Bono de desempeño", "variable", [12000, 30000], "anual"))
        res, resumen = self.resultado({"sin_paquete_actual": True}, oferta, objetivo=paquete(15000),
                                      minimo=paquete(12000))
        self.assertIsNone(res["actual"])
        self.assertEqual(res["diferencia_porcentaje"], {"conservador": None, "referencia": None})
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["oferta"]["conservador"]["bruto_anual"], 144000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 130000)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 139600)
        self.assertEqual(res["base_para_objetivo"], 12500)
        self.assertEqual(res["minimo"]["cumple"], True)
        self.assertIn("Sin paquete actual", resumen)
        self.assertNotIn("Paquete actual,", resumen)
        self.assertNotIn("Base equivalente", resumen)
        lineas = resumen.splitlines()
        conservador = next(l for l in lineas if l.startswith("Desglose de la oferta, conservador"))
        referencia = next(l for l in lineas if l.startswith("Desglose de la oferta, referencia"))
        for parte in ("«Sueldo base» $120,000.00", "«Vales de despensa» $24,000.00"):
            self.assertIn(parte, conservador)
            self.assertIn(parte, referencia)
        self.assertIn("«Bono de desempeño» $0.00", conservador)
        self.assertIn("«Bono de desempeño» $12,000.00", referencia)

    def test_con_un_monto_pendiente_da_el_desglose_por_periodo(self):
        oferta = una_oferta(10000, componente("Bono anual garantizado", "pendiente", "anual"))
        _, resumen = self.resultado({"sin_paquete_actual": True}, oferta, codigo=1)
        desglose = next(l for l in resumen.splitlines() if l.startswith("Desglose de la oferta"))
        self.assertIn("«Sueldo base» $10,000.00 al mes", desglose)
        self.assertIn("«Bono anual garantizado» pendiente al año", desglose)


def seguro(nombre=SGMM, suma=5000000, deducible=20000, coaseguro=10, cubre=("titular", "pareja"), cotizacion=None,
           fuente="Dato sintético de prueba"):
    s = {"nombre": nombre, "tipo": "seguro", "suma_asegurada": suma, "deducible": deducible, "coaseguro": coaseguro,
         "cubre": list(cubre) if isinstance(cubre, tuple) else cubre, "moneda": "MXN", "fuente": fuente}
    if cotizacion is not None:
        s["cotizacion"] = cotizacion
    return s


def cotizacion(monto, fuente="Cotización sintética de una aseguradora ficticia [PREF-U02]"):
    return {"monto_anual": monto, "fecha": "2026-11-20", "fuente": fuente}


def linea_del_seguro(resumen, nombre=SGMM):
    return next(l for l in resumen.splitlines() if l.startswith(f"«{nombre}»"))


class Seguros(CopiaFicticia):
    def test_en_los_dos_lados_pone_las_coberturas_lado_a_lado_sin_costo(self):
        actual = un_actual(10000, seguro())
        oferta = una_oferta(12000, seguro(suma=3000000, deducible=15000, coaseguro=20, cubre=("titular",)))
        res, resumen = self.resultado(actual, oferta)
        self.assertEqual(res["seguros"], [{
            "nombre": SGMM,
            "actual": {"suma_asegurada": 5000000, "deducible": 20000, "coaseguro": 10, "cubre": ["titular", "pareja"]},
            "oferta": {"suma_asegurada": 3000000, "deducible": 15000, "coaseguro": 20, "cubre": ["titular"]}}])
        # El seguro no suma ni resta: los netos son los del sueldo base
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertEqual(res["oferta"]["conservador"]["costo_seguros_anual"], 0)
        self.assertIn("no decide cuál es mejor", resumen)
        linea = linea_del_seguro(resumen)
        for parte in ("paquete actual: suma asegurada $5,000,000.00, deducible $20,000.00, coaseguro 10 %, cubre "
                      "titular, pareja", "oferta: suma asegurada $3,000,000.00, deducible $15,000.00, coaseguro 20 %, "
                      "cubre titular"):
            self.assertIn(parte, linea)
        self.assertNotIn("mejor", linea)

    def test_solo_en_el_actual_su_ausencia_cuesta_la_cotizacion_en_la_oferta(self):
        # Oferta: 12,000 al mes, neto 125,200, menos la cotización de 18,000 al año: 107,200. Base equivalente para
        # el neto actual de 106,000: 9.6B + 10,000 - 18,000 = 106,000 → B = 11,875
        actual = un_actual(10000, seguro(cotizacion=cotizacion(18000)))
        oferta = {**una_oferta(12000), "no_incluye": [SGMM]}
        res, resumen = self.resultado(actual, oferta)
        o = res["oferta"]["conservador"]
        self.assertEqual(o["costo_seguros_anual"], 18000)
        self.assertEqual(o["neto_anual"], 107200)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 107200)
        self.assertEqual(res["actual"]["conservador"]["costo_seguros_anual"], 0)
        self.assertEqual(res["base_equivalente"], 11875)
        s = res["seguros"][0]
        self.assertEqual((s["oferta"], s["sin_el_seguro"], s["costo_anual"]), (None, "oferta", 18000))
        self.assertEqual(s["cotizacion"], cotizacion(18000))
        self.assertEqual(res["por_preguntar"], [])
        self.assertEqual(res["por_decidir"], [])
        linea = linea_del_seguro(resumen)
        self.assertIn("oferta: no lo incluye", linea)
        self.assertIn("$18,000.00 al año", linea)
        self.assertIn("2026-11-20", linea)
        self.assertIn("costo de los seguros que no trae $18,000.00", resumen)

    def test_solo_en_la_oferta_su_ausencia_cuesta_la_cotizacion_en_el_actual(self):
        # Actual: 10,000 al mes = 120,000; ISR 10,000 + 0.2 x 20,000 = 14,000; neto 106,000, menos 6,000: 100,000
        oferta = una_oferta(12000, seguro(cotizacion=cotizacion(6000, "Cotización sintética del titular")))
        res, resumen = self.resultado(un_actual(10000), oferta)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 100000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        s = res["seguros"][0]
        self.assertEqual((s["actual"], s["sin_el_seguro"], s["costo_anual"]), (None, "actual", 6000))
        self.assertIn("paquete actual: no lo tiene", linea_del_seguro(resumen))

    def test_sin_cotizacion_el_lado_que_no_lo_tiene_queda_pendiente(self):
        actual = un_actual(10000, seguro())
        res, resumen = self.resultado(actual, {**una_oferta(12000), "no_incluye": [SGMM]}, codigo=1)
        self.assertIsNone(res["oferta"]["conservador"]["neto_anual"])
        self.assertIsNone(res["oferta"]["referencia"]["neto_anual"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertIsNone(res["seguros"][0]["costo_anual"])
        self.assertEqual(res["por_decidir"], [{
            "texto": f"«{SGMM}»: solo lo tiene el paquete actual; da una cotización privada de lo que te costaría por "
                     "tu cuenta (monto anual, fecha y fuente)", "cambia_resultado": True}])
        self.assertIn("sin cotización", linea_del_seguro(resumen))

    def test_un_seguro_del_actual_que_la_oferta_no_menciona_se_pregunta_y_cuenta_como_ausente(self):
        actual = un_actual(10000, seguro(cotizacion=cotizacion(18000)))
        res, resumen = self.resultado(actual, una_oferta(12000), codigo=1)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 107200)
        self.assertEqual(res["seguros"][0]["en_la_oferta"], "sin_confirmar")
        self.assertEqual(textos(res["por_preguntar"]), [f"¿La oferta incluye «{SGMM}»? (lo tiene el paquete actual)"])
        self.assertIn("oferta: no lo menciona", linea_del_seguro(resumen))

    def test_se_pregunta_una_vez_aunque_tambien_sea_indispensable_en_el_minimo(self):
        actual = un_actual(10000, seguro(cotizacion=cotizacion(18000)))
        minimo = paquete(0, {"nombre": SGMM, "tipo": "seguro", "fuente": "Declaración sintética [PREF-U03]"})
        res, _ = self.resultado(actual, una_oferta(12000), codigo=1, minimo=minimo)
        self.assertEqual(textos(res["por_preguntar"]), [f"¿La oferta incluye «{SGMM}»? (indispensable en el paquete "
                                                        "mínimo)"])
        self.assertIsNone(res["minimo"]["cumple"])

    def test_los_campos_de_cobertura_que_faltan_quedan_por_preguntar_sin_cambiar_el_resultado(self):
        actual = un_actual(10000, seguro(coaseguro="pendiente"))
        oferta = una_oferta(12000, seguro(suma="pendiente", cubre="pendiente"))
        res, resumen = self.resultado(actual, oferta)
        self.assertEqual(res["por_preguntar"], [
            {"texto": f"Oferta, «{SGMM}»: suma asegurada (cobertura)", "cambia_resultado": False},
            {"texto": f"Oferta, «{SGMM}»: a quiénes cubre (cobertura)", "cambia_resultado": False}])
        self.assertEqual(res["por_decidir"], [
            {"texto": f"Paquete actual, «{SGMM}»: coaseguro (cobertura)", "cambia_resultado": False}])
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        linea = linea_del_seguro(resumen)
        self.assertIn("coaseguro pendiente", linea)
        self.assertIn("suma asegurada pendiente", linea)
        self.assertIn("cubre pendiente", linea)

    def test_sin_paquete_actual_solo_muestra_la_cobertura_de_la_oferta(self):
        res, resumen = self.resultado({"sin_paquete_actual": True}, una_oferta(12000, seguro()))
        self.assertEqual(res["seguros"], [{"nombre": SGMM, "actual": None, "oferta": {
            "suma_asegurada": 5000000, "deducible": 20000, "coaseguro": 10, "cubre": ["titular", "pareja"]}}])
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        linea = linea_del_seguro(resumen)
        self.assertIn("oferta: suma asegurada $5,000,000.00", linea)
        self.assertNotIn("paquete actual", linea)

    def test_un_seguro_del_minimo_solo_se_revisa_por_presencia(self):
        minimo = paquete(10000, {"nombre": SGMM, "tipo": "seguro", "fuente": "Declaración sintética [PREF-U03]"})
        res, _ = self.resultado(un_actual(10000, seguro()), una_oferta(12000, seguro()), minimo=minimo)
        self.assertEqual(res["minimo"]["cumple"], True)
        self.assertEqual(res["minimo"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["minimo"]["prestaciones"], [{"nombre": SGMM, "con_monto": False, "en_la_oferta": "trae"}])

    def test_reglas_de_un_seguro(self):
        casos = {
            "sin suma asegurada": {k: v for k, v in seguro().items() if k != "suma_asegurada"},
            "con monto": {**seguro(), "monto": 1000},
            "con concepto": {**seguro(), "concepto": "prevision_social"},
            "deducible en texto": seguro(deducible="veinte mil"),
            "coaseguro de más de 100": seguro(coaseguro=120),
            "cubre vacío": seguro(cubre=()),
            "cubre a otro": seguro(cubre=("titular", "amigos")),
            "cubre repetido": seguro(cubre=("titular", "titular")),
            "cotización sin fecha": seguro(cotizacion={"monto_anual": 1000, "fuente": "Sintética"}),
            "cotización con fecha mala": seguro(cotizacion={**cotizacion(1000), "fecha": "20/11/2026"}),
            "cotización negativa": seguro(cotizacion=cotizacion(-1)),
        }
        for caso, s in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(12000, s)), "oferta", SGMM)
        with self.subTest("cotización del actual sin PREF-U"):
            actual = un_actual(10000, seguro(cotizacion=cotizacion(1000, "Cotización sintética")))
            self.assertNoCalcula(self.correr(actual, una_oferta(12000)), "PREF-PAQUETE", "PREF-U")
        with self.subTest("el mismo seguro con otro tipo en la oferta"):
            oferta = una_oferta(12000, de_tipo(SGMM, "especie", 1500, concepto="prevision_social"))
            self.assertNoCalcula(self.correr(un_actual(10000, seguro()), oferta), SGMM, "mismo tipo")
        with self.subTest("seguro del mínimo con cobertura"):
            self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(12000), minimo=paquete(10000, seguro())),
                                 "PREF-MINIMO", SGMM)


def fuera_de_nomina(nombre, monto, periodicidad="mensual"):
    return {**componente(nombre, monto, periodicidad), "fuera_de_nomina": True}


def ramas(valor_perdido):
    return {a["rama"]: a["monto_anual"] for a in valor_perdido["aportaciones_patronales"]}


class ValorPerdido(CopiaFicticia):
    """Con TABLA_CON_LEY: aguinaldo de 15 días y prima vacacional del 25 %, sin cuotas obreras salvo que se diga."""

    def setUp(self):
        super().setUp()
        self.tabla(TABLA_CON_LEY)

    def test_una_oferta_cumplida_no_tiene_valor_perdido(self):
        res, resumen = self.resultado(un_actual(30000), una_oferta(30000))
        self.assertEqual(res["valor_perdido"], {"actual": None, "oferta": None})
        self.assertNotIn("valor perdido", resumen.lower())

    def test_una_prestacion_de_ley_que_la_oferta_no_da(self):
        # Sin aguinaldo: 360,000 + 3,000 de prima (1,500 exentos); gravado 361,500; ISR 10,000 + 0.2 x 261,500 =
        # 62,300; neto 300,700. Perdido: el aguinaldo de ley, 15,000, y el 13 % patronal (2 + 6 + 5) de lo que
        # integraría al salario base de cotización, 15,000 / 365 al día: 1,950 al año
        oferta = paquete(30000, de_ley("prima_vacacional"), no_da_de_ley=["aguinaldo"], sin_descuentos=True)
        res, resumen = self.resultado(un_actual(30000), oferta)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 300700)
        self.assertFalse(any(c["concepto"] == "aguinaldo" for c in res["oferta"]["componentes"]))
        vp = res["valor_perdido"]["oferta"]
        self.assertEqual([(p["concepto"], p["monto_anual"]) for p in vp["prestaciones_de_ley"]],
                         [("aguinaldo", 15000)])
        self.assertEqual(ramas(vp), {"Retiro": 300, "Cesantía en edad avanzada y vejez": 900, "Vivienda": 750})
        self.assertIsNone(vp["servicio_medico"])
        self.assertEqual(vp["total_anual"], 16950)
        self.assertEqual(res["por_preguntar"], [])
        linea = next(l for l in resumen.splitlines() if l.startswith("Oferta, valor perdido"))
        self.assertIn("$16,950.00", linea)
        self.assertIn("no se resta", linea)

    def test_nomina_mixta(self):
        # En nómina, 6,000 al mes (200 al día, un salario mínimo) con aguinaldo de 3,000 y prima de 600, exentos:
        # gravado 72,000, ISR 7,200. Fuera de nómina, 24,000 al mes, sin ISR ni IMSS: neto 68,400 + 288,000
        oferta = una_oferta(6000, fuera_de_nomina("Complemento", 24000))
        res, resumen = self.resultado(un_actual(30000), oferta)
        e = res["oferta"]["conservador"]
        self.assertEqual((e["isr_anual"], e["fuera_de_nomina_anual"], e["neto_anual"]), (7200, 288000, 356400))
        self.assertEqual(e["bruto_anual"], 363600)
        # El salario base de cotización solo integra la nómina: 200 + 3,600 / 365
        self.assertEqual(e["sbc_diario"], round(200 + 3600 / 365, 2))
        vp = res["valor_perdido"]["oferta"]
        # Lo de ley sobre la parte fuera de nómina: 15 días de 800 y el 25 % de 12 días de 800
        self.assertEqual([(p["concepto"], p["monto_anual"]) for p in vp["prestaciones_de_ley"]],
                         [("aguinaldo", 12000), ("prima_vacacional", 2400)])
        # Lo legal integraría 1,000 al día + 18,000 / 365 (383,000 al año, cesantía al 6 %); lo reportado, 76,600 al
        # año (cesantía al 4 %, porque pasa del salario mínimo). Faltan 2 % de 306,400; 6 % de 383,000 menos 4 % de
        # 76,600; y 5 % de 306,400
        self.assertEqual(ramas(vp), {"Retiro": 6128, "Cesantía en edad avanzada y vejez": 19916, "Vivienda": 15320})
        self.assertEqual(vp["total_anual"], 14400 + 41364)
        aviso = next(a for a in res["avisos"] if "fuera de nómina" in a)
        for palabra in ("ilegal", "pensión", "incapacidades", "crédito de vivienda", "liquidación"):
            self.assertIn(palabra, aviso)
        self.assertIn(aviso, resumen)

    def test_fuera_de_nomina_no_paga_cuota_obrera_ni_integra(self):
        self.tabla({**TABLA_CON_LEY, "imss_obrero": TABLA_CON_IMSS["imss_obrero"]})
        solo_nomina, _ = self.resultado(un_actual(30000), una_oferta(6000))
        mixta, _ = self.resultado(un_actual(30000), una_oferta(6000, fuera_de_nomina("Complemento", 24000)))
        for total in ("isr_anual", "imss_obrero_anual", "sbc_diario"):
            self.assertEqual(mixta["oferta"]["conservador"][total], solo_nomina["oferta"]["conservador"][total])
        self.assertGreater(mixta["oferta"]["conservador"]["imss_obrero_anual"], 0)
        self.assertEqual(mixta["oferta"]["conservador"]["neto_anual"],
                         solo_nomina["oferta"]["conservador"]["neto_anual"] + 288000)

    def test_honorarios_que_son_un_empleo(self):
        # ISR como sueldo sobre 360,000: 62,000; sin cuota obrera ni prestaciones de ley: neto 298,000. Perdido: el
        # aguinaldo (15,000) y la prima (3,000) de ley y el 13 % patronal de 383,000 al año, sin tope
        self.tabla({**TABLA_CON_LEY, "imss_obrero": TABLA_CON_IMSS["imss_obrero"]})
        oferta = paquete(30000, honorarios_como_empleo=True, sin_descuentos=True)
        res, resumen = self.resultado(un_actual(30000), oferta, codigo=1)
        e = res["oferta"]["conservador"]
        self.assertEqual((e["isr_anual"], e["imss_obrero_anual"], e["sbc_diario"], e["neto_anual"]),
                         (62000, 0, 0, 298000))
        self.assertEqual([c["nombre"] for c in res["oferta"]["componentes"]], ["Sueldo base"])
        vp = res["valor_perdido"]["oferta"]
        self.assertEqual([(p["concepto"], p["monto_anual"]) for p in vp["prestaciones_de_ley"]],
                         [("aguinaldo", 15000), ("prima_vacacional", 3000)])
        self.assertEqual(ramas(vp), {"Retiro": 7660, "Cesantía en edad avanzada y vejez": 22980, "Vivienda": 19150})
        self.assertEqual(vp["servicio_medico"], {"monto_anual": None, "cotizacion": None})
        self.assertIsNone(vp["total_anual"])
        self.assertEqual(res["por_preguntar"], [])
        self.assertEqual(len(res["por_decidir"]), 1)
        self.assertIn("servicio médico del IMSS", res["por_decidir"][0]["texto"])
        self.assertTrue(res["por_decidir"][0]["cambia_resultado"])
        self.assertTrue(any("honorarios" in a for a in res["avisos"]))
        self.assertIn("servicio médico del IMSS pendiente", resumen)

    def test_honorarios_sin_subsidio_para_el_empleo(self):
        # 4,000 al mes: como sueldo, ISR 4,800 menos 1,200 de subsidio; por honorarios, sin subsidio (el decreto lo da
        # a los sueldos, LISR art. 94, primer párrafo y fr. I)
        sueldo, _ = self.resultado(un_actual(4000), una_oferta(4000))
        self.assertEqual(sueldo["oferta"]["conservador"]["isr_anual"], 3600)
        res, _ = self.resultado(un_actual(4000), paquete(4000, honorarios_como_empleo=True, sin_descuentos=True),
                                codigo=1)
        e = res["oferta"]["conservador"]
        self.assertEqual((e["subsidio_anual"], e["isr_anual"]), (0, 4800))

    def test_honorarios_con_la_cotizacion_del_servicio_medico(self):
        oferta = paquete(30000, honorarios_como_empleo=True, sin_descuentos=True,
                         cotizacion_servicio_medico=cotizacion(12000, "Cotización sintética de un servicio médico"))
        res, _ = self.resultado(un_actual(30000), oferta)
        vp = res["valor_perdido"]["oferta"]
        self.assertEqual(vp["servicio_medico"]["monto_anual"], 12000)
        self.assertEqual(vp["total_anual"], 18000 + 49790 + 12000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 298000)

    def test_el_valor_perdido_no_se_resta_de_ningun_total_ni_de_la_base_equivalente(self):
        sin, _ = self.resultado(un_actual(30000), paquete(30000, de_ley("prima_vacacional"), sin_descuentos=True,
                                                          no_da_de_ley=["aguinaldo"]))
        self.assertEqual(sin["oferta"]["conservador"]["neto_anual"], 300700)
        # Con la base equivalente, el neto de la misma oferta iguala al actual: el valor perdido no se le resta. La
        # base es el primer centavo que lo alcanza, y un centavo al mes mueve el neto anual unos 10 centavos
        con, _ = self.resultado(un_actual(30000), paquete(sin["base_equivalente"], de_ley("prima_vacacional"),
                                                          sin_descuentos=True, no_da_de_ley=["aguinaldo"]))
        self.assertAlmostEqual(con["oferta"]["conservador"]["neto_anual"],
                               sin["actual"]["conservador"]["neto_anual"], delta=0.15)

    def test_el_paquete_actual_puede_tener_una_parte_fuera_de_nomina(self):
        actual = paquete(6000, de_ley("aguinaldo"), de_ley("prima_vacacional"),
                         fuera_de_nomina("Complemento", 24000), antiguedad_años=1)
        res, _ = self.resultado(actual, una_oferta(30000))
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 356400)
        self.assertEqual(res["valor_perdido"]["actual"]["total_anual"], 14400 + 41364)
        self.assertIsNone(res["valor_perdido"]["oferta"])
        self.assertTrue(any("paquete actual" in a and "fuera de nómina" in a for a in res["avisos"]))

    def test_reglas(self):
        base_fuera = paquete(10000)
        base_fuera["componentes"][0]["fuera_de_nomina"] = True
        casos = {
            "fuera de nómina en una especie": una_oferta(10000, de_tipo("Comedor", "especie", 500,
                                                                          fuera_de_nomina=True)),
            "fuera de nómina en el sueldo base": {**base_fuera, "sin_descuentos": True},
            "fuera de nómina que no es true": una_oferta(10000, {**componente("Extra", 500), "fuera_de_nomina": False}),
            "fuera de nómina con otro concepto": una_oferta(10000, {**con_concepto("Vales", 500, "vales_despensa"),
                                                                     "fuera_de_nomina": True}),
            "no da de ley vacío": una_oferta(10000, no_da_de_ley=[]),
            "no da de ley de otro concepto": paquete(10000, no_da_de_ley=["vacaciones"]),
            "no da de ley repetido": paquete(10000, no_da_de_ley=["aguinaldo", "aguinaldo"]),
            "no da de ley lo que trae": una_oferta(10000, no_da_de_ley=["aguinaldo"]),
            "honorarios que no es true": paquete(10000, honorarios_como_empleo=False),
            "honorarios con de ley": una_oferta(10000, honorarios_como_empleo=True),
            "honorarios con no da de ley": paquete(10000, honorarios_como_empleo=True, no_da_de_ley=["aguinaldo"]),
            "honorarios con fuera de nómina": paquete(10000, fuera_de_nomina("Extra", 500),
                                                      honorarios_como_empleo=True),
            "cotización del servicio médico sin honorarios": una_oferta(10000,
                                                                        cotizacion_servicio_medico=cotizacion(1)),
            "cotización del servicio médico mal formada": paquete(10000, honorarios_como_empleo=True,
                                                                  cotizacion_servicio_medico={"monto_anual": 1}),
        }
        for caso, oferta in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(un_actual(10000), oferta), "oferta")
        self.assertNoCalcula(self.correr(paquete(10000, no_da_de_ley=["aguinaldo"]), una_oferta(10000)),
                             "PREF-PAQUETE")
        for seccion, clave in (("PREF-OBJETIVO", "objetivo"), ("PREF-MINIMO", "minimo")):
            with self.subTest(seccion):
                self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(10000),
                                                 **{clave: paquete(10000, fuera_de_nomina("Extra", 500))}), seccion)


def independiente(base, *otros, **claves):
    """Una oferta como independiente, sin descuentos que preguntar."""
    return paquete(base, *otros, relacion="independiente", sin_descuentos=True, **claves)


def resico(**claves):
    return {"situacion_fiscal": {"regimen": "resico"}, **claves}


def actividad(deducciones):
    return {"situacion_fiscal": {"regimen": "actividad_profesional", "deducciones_anuales": {
        "monto_anual": deducciones, "palabras": "renta de oficina y equipo, unos 2 mil al mes",
        "fuente": "Declaración sintética del titular, 2026-11-28"}}}


def en_moneda(p, moneda):
    return {**p, "componentes": [{**c, "moneda": moneda} for c in p["componentes"]]}


class Relacion(CopiaFicticia):
    def test_la_relacion_es_obligatoria(self):
        r = self.correr(paquete(10000), json.dumps(una_oferta(10000)))
        self.assertNoCalcula(r, "oferta", "falta la relación", "asalariado", "independiente")
        self.assertNoCalcula(self.correr(paquete(10000), una_oferta(10000, relacion="freelance")), "oferta",
                             "freelance")

    def test_reglas_de_una_oferta_como_independiente(self):
        casos = {
            "situación fiscal de un asalariado": una_oferta(10000, **resico()),
            "seguridad social de un asalariado": una_oferta(10000, cotizacion_seguridad_social=cotizacion(1)),
            "independiente con de ley": paquete(10000, de_ley("aguinaldo"), relacion="independiente"),
            "independiente que no da de ley": independiente(10000, no_da_de_ley=["aguinaldo"]),
            "independiente por honorarios": independiente(10000, honorarios_como_empleo=True),
            "independiente fuera de nómina": independiente(10000, fuera_de_nomina("Extra", 500)),
            "régimen desconocido": independiente(10000, situacion_fiscal={"regimen": "general"}),
            "situación con otro campo": independiente(10000, situacion_fiscal={"regimen": "resico", "tasa": 1}),
            "deducciones en RESICO": independiente(10000, situacion_fiscal={
                "regimen": "resico", **actividad(1000)["situacion_fiscal"]["deducciones_anuales"]}),
            "deducciones sin palabras": independiente(10000, situacion_fiscal={
                "regimen": "actividad_profesional", "deducciones_anuales": {"monto_anual": 1, "fuente": "X"}}),
            "cotización mal formada": independiente(10000, cotizacion_seguridad_social={"monto_anual": 1}),
        }
        for caso, oferta in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(paquete(10000), oferta), "oferta")


class Independiente(CopiaFicticia):
    def test_sin_situacion_fiscal_compara_todo_en_bruto(self):
        # Actual: 10,000 al mes, en bruto 120,000. Oferta: 12,000 al mes, 144,000, menos 6,000 de seguridad social
        # propia: 138,000. Diferencia +15 %; base equivalente: 12B - 6,000 = 120,000 → B = 10,500
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(6000, "Cotización sintética del IMSS"))
        res, resumen = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertEqual((res["comparacion"], res["motivo_en_bruto"]),
                         ("en_bruto", "independiente_sin_situacion_fiscal"))
        for lado, neto in (("actual", 120000), ("oferta", 138000)):
            e = res[lado]["conservador"]
            self.assertEqual((e["isr_anual"], e["imss_obrero_anual"], e["neto_anual"]), (0, 0, neto))
        self.assertEqual(res["oferta"]["conservador"]["seguridad_social_anual"], 6000)
        self.assertEqual(res["diferencia_porcentaje"]["conservador"], 15)
        self.assertEqual(res["base_equivalente"], 10500)
        # Un independiente no tiene prestaciones de ley: ni se suponen ni se preguntan, y no hay valor perdido
        self.assertFalse(any(c["tipo"] == "de_ley" for c in res["oferta"]["componentes"]))
        self.assertIsNone(res["valor_perdido"]["oferta"])
        self.assertEqual(res["por_preguntar"], [])
        self.assertEqual(len(res["por_decidir"]), 1)
        self.assertIn("RESICO", res["por_decidir"][0]["texto"])
        self.assertTrue(res["por_decidir"][0]["cambia_resultado"])
        self.assertTrue(any("en bruto" in a and "independiente" in a for a in res["avisos"]))
        self.assertTrue(any("IVA" in a for a in res["avisos"]))
        self.assertIn("Comparación en bruto", resumen)
        self.assertIn("Oferta, conservador: total en bruto mensual $11,500.00 · total en bruto anual $138,000.00",
                      resumen)
        self.assertNotIn("ISR anual", resumen)

    def test_sin_la_cotizacion_de_su_seguridad_social_queda_sin_total(self):
        res, resumen = self.resultado(paquete(10000), independiente(12000, **resico()), codigo=1)
        self.assertIsNone(res["oferta"]["conservador"]["neto_anual"])
        self.assertIsNone(res["base_equivalente"])
        self.assertEqual(textos(res["por_preguntar"]), [])
        self.assertTrue(any("seguridad social propia" in t for t in textos(res["por_decidir"])))
        self.assertIn("pendiente", resumen)

    def test_en_resico(self):
        # Actual, asalariado: 120,000 con ISR 10,000 + 20 % de 20,000 = 14,000. Oferta en RESICO: 144,000 al 2 % (su
        # tramo, sobre todo el ingreso) = 2,880, sin subsidio ni IMSS; neto 141,120
        self.tabla(TABLA_CON_IMSS)
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(0), **resico())
        res, resumen = self.resultado(paquete(10000), oferta)
        self.assertEqual(res["comparacion"], "en_neto")
        e = res["oferta"]["conservador"]
        self.assertEqual((e["tasa_resico"], e["isr_anual"], e["imss_obrero_anual"], e["subsidio_anual"]),
                         (2, 2880, 0, 0))
        self.assertEqual(e["neto_anual"], 141120)
        self.assertGreater(res["actual"]["conservador"]["imss_obrero_anual"], 0)
        self.assertIn("RESICO", resumen)
        self.assertIn("113-F", resumen)
        self.assertTrue(any("IVA" in a for a in res["avisos"]))

    def test_en_resico_la_base_equivalente_salta_los_tramos(self):
        # Neto actual 106,000: en el tramo del 2 %, 0.98 x 12B = 106,000 → B = 9,013.61
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(0), **resico())
        res, _ = self.resultado(paquete(10000), oferta)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["base_equivalente"], 9013.61)
        # Neto actual 98,500 (0.8 x 110,625 + 10,000): el tramo del 1 % llega hasta 99,000 de neto y el del 2 % empieza
        # en 98,000, así que también lo alcanzan bases mayores; la menor es la del 1 %: 0.99 x 12B = 98,500 → B =
        # 8,291.25
        res, _ = self.resultado(paquete(9218.75), oferta)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 98500)
        self.assertEqual(res["base_equivalente"], 8291.25)

    def test_en_resico_con_ingresos_sobre_su_tope_no_calcula(self):
        oferta = independiente(100000, cotizacion_seguridad_social=cotizacion(0), **resico())
        self.assertNoCalcula(self.correr(paquete(10000), oferta), "RESICO", "actividad_profesional")

    def test_en_actividad_profesional_con_sus_deducciones(self):
        # 144,000 menos 24,000 de deducciones: 120,000; ISR 10,000 + 20 % de 20,000 = 14,000; neto 130,000. Base
        # equivalente frente a 106,000: 12B - 0.1 (12B - 24,000) = 106,000 → B = 9,592.60
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(0), **actividad(24000))
        res, resumen = self.resultado(paquete(10000), oferta)
        e = res["oferta"]["conservador"]
        self.assertEqual((e["isr_anual"], e["subsidio_anual"], e["imss_obrero_anual"], e["neto_anual"]),
                         (14000, 0, 0, 130000))
        self.assertEqual(res["base_equivalente"], 9592.6)
        self.assertEqual(res["situacion_fiscal"]["deducciones_anuales"]["monto_anual"], 24000)
        self.assertIn("«renta de oficina y equipo, unos 2 mil al mes»", resumen)

    def test_en_actividad_profesional_sin_deducciones_compara_en_bruto(self):
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(0),
                               situacion_fiscal={"regimen": "actividad_profesional"})
        res, _ = self.resultado(paquete(10000), oferta, codigo=1)
        self.assertEqual((res["comparacion"], res["motivo_en_bruto"]),
                         ("en_bruto", "independiente_sin_situacion_fiscal"))
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 144000)
        self.assertTrue(any("actividad profesional" in a and "deducciones" in a for a in res["avisos"]))

    def test_la_situacion_fiscal_no_se_guarda_en_04(self):
        modulo = self.dir / "04_PREFERENCIAS_LABORALES.md"
        oferta = independiente(12000, cotizacion_seguridad_social=cotizacion(0), **resico())
        self.resultado(paquete(10000), oferta)
        self.assertNotIn("resico", modulo.read_text(encoding="utf-8"))


class FueraDeMexico(CopiaFicticia):
    """Con TABLA_CON_LEY: fuera de México no se suponen ni se valoran las prestaciones de la ley mexicana."""

    def setUp(self):
        super().setUp()
        self.tabla(TABLA_CON_LEY)

    def comparar(self, actual, oferta, moneda, zona="Europe/Madrid", **opciones):
        """Con los cuatro paquetes en esa moneda y la región del titular fuera de México."""
        neutro = en_moneda(NEUTRO, moneda)
        return self.resultado(en_moneda(actual, moneda), en_moneda(oferta, moneda), objetivo=neutro, minimo=neutro,
                              ubicacion={"zona_horaria": zona, "moneda": moneda}, **opciones)

    def test_compara_en_bruto_sin_la_parte_fiscal(self):
        # Actual 3,000 al mes = 36,000; oferta 3,500 = 42,000, sin aguinaldo ni prima de ley supuestos: +16.67 %
        res, resumen = self.comparar(paquete(3000), paquete(3500, sin_descuentos=True), "EUR")
        self.assertEqual((res["comparacion"], res["motivo_en_bruto"]), ("en_bruto", "fuera_de_mexico"))
        self.assertEqual(res["residencia"], {"zona_horaria": "Europe/Madrid", "moneda": "EUR", "en_mexico": False})
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 36000)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 42000)
        self.assertEqual(res["oferta"]["conservador"]["isr_anual"], 0)
        self.assertEqual([c["nombre"] for c in res["oferta"]["componentes"]], ["Sueldo base"])
        self.assertEqual(res["diferencia_porcentaje"]["conservador"], 16.67)
        self.assertEqual(res["base_equivalente"], 3000)
        self.assertEqual(res["valor_perdido"], {"actual": None, "oferta": None})
        self.assertEqual((res["por_preguntar"], res["por_decidir"]), ([], []))
        aviso = next(a for a in res["avisos"] if "no son de México" in a)
        self.assertIn("Europe/Madrid", aviso)
        self.assertIn(aviso, resumen.splitlines()[0])

    def test_sin_avisos_de_la_ley_ni_de_los_datos_fiscales_de_mexico(self):
        # Un paquete actual sin aguinaldo, una tabla de otro año y una oferta como independiente
        self.tabla({**TABLA_CON_LEY, "año": ESTE_AÑO - 1})
        res, _ = self.comparar(paquete(3000), independiente(3500, cotizacion_seguridad_social=cotizacion(0)), "EUR")
        self.assertEqual(len(res["avisos"]), 2)
        self.assertIn("no son de México", res["avisos"][0])
        for palabra in ("SAT", "Seguro Social", "datos fiscales"):
            self.assertFalse(any(palabra in a for a in res["avisos"]), palabra)
        self.assertIn("independiente", res["avisos"][1])

    def test_el_minimo_de_ley_no_vale_fuera_de_mexico(self):
        neutro = en_moneda(NEUTRO, "EUR")
        r = self.correr(en_moneda(un_actual(3000), "EUR"), en_moneda(paquete(3500, sin_descuentos=True), "EUR"),
                        objetivo=neutro, minimo=neutro, ubicacion={"zona_horaria": "Europe/Madrid", "moneda": "EUR"})
        self.assertNoCalcula(r, "PREF-PAQUETE", "«Aguinaldo»", "ley mexicana")
        con_monto = en_moneda(paquete(3000, de_ley("aguinaldo", 1500)), "EUR")
        res, _ = self.comparar(con_monto, paquete(3500, sin_descuentos=True), "EUR")
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 37500)

    def test_basta_una_moneda_que_no_es_de_mexico(self):
        res, _ = self.comparar(paquete(3000), paquete(3500, sin_descuentos=True), "USD", "America/Tijuana")
        self.assertEqual(res["motivo_en_bruto"], "fuera_de_mexico")

    def test_en_mexico_compara_en_neto(self):
        res, _ = self.resultado(un_actual(30000), una_oferta(30000),
                                ubicacion={"zona_horaria": "America/Tijuana", "moneda": "MXN"})
        self.assertEqual((res["comparacion"], res["motivo_en_bruto"]), ("en_neto", None))
        self.assertEqual(res["residencia"]["en_mexico"], True)

    def test_los_montos_van_en_la_moneda_de_04(self):
        ubicacion = {"zona_horaria": "Europe/Madrid", "moneda": "EUR"}
        self.assertNoCalcula(self.correr(paquete(3000), en_moneda(paquete(3500), "EUR"), ubicacion=ubicacion),
                             "PREF-PAQUETE", '"EUR"', "PREF-UBICACION")
        for caso, ubicacion in (("sin moneda", {"zona_horaria": "Europe/Madrid", "moneda": None}),
                                ("moneda que no es ISO", {"zona_horaria": "Europe/Madrid", "moneda": "euros"}),
                                ("sin zona", {"moneda": "EUR"})):
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(paquete(3000), paquete(3500), ubicacion=ubicacion),
                                     "PREF-UBICACION", "sin llenar")


class ReglasDeLosPaquetes(CopiaFicticia):
    def test_reglas_del_objetivo_y_del_minimo(self):
        casos = {
            "monto pendiente": paquete(10000, componente("Bono", "pendiente", "anual")),
            "descuento": paquete(10000, de_tipo("Sindicato", "descuento", 50)),
            "sueldo base cualquiera": paquete("cualquiera"),
            "de ley cualquiera": paquete(10000, de_ley("aguinaldo", "cualquiera")),
            "antigüedad": paquete(10000, antiguedad_años=1),
            "sin descuentos": paquete(10000, sin_descuentos=True),
            "cuenta sin PREF-U": paquete(10000, de_tipo("Comedor", "especie", 500, cuenta=cuenta(50, "El titular"))),
        }
        for caso, bloque in casos.items():
            for seccion, clave in (("PREF-OBJETIVO", "objetivo"), ("PREF-MINIMO", "minimo")):
                with self.subTest(caso, seccion=seccion):
                    self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(10000), **{clave: bloque}),
                                         seccion)

    def test_cualquiera_va_solo_en_el_objetivo_y_el_minimo(self):
        self.assertNoCalcula(self.correr(paquete(10000, sin_monto("Gimnasio")), una_oferta(10000)), "PREF-PAQUETE",
                             "cualquiera")
        self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(10000, sin_monto("Gimnasio"))), "oferta")

    def test_reglas_de_no_incluye_y_de_sin_paquete_actual(self):
        casos = {
            "no incluye vacío": ({**una_oferta(10000), "no_incluye": []}, "oferta"),
            "no incluye lo que trae": ({**una_oferta(10000, VALES), "no_incluye": ["vales de despensa"]}, "oferta"),
        }
        for caso, (oferta, fragmento) in casos.items():
            with self.subTest(caso):
                self.assertNoCalcula(self.correr(un_actual(10000), oferta), fragmento, "no_incluye")
        for bloque in ({"sin_paquete_actual": False}, {"sin_paquete_actual": True, "componentes": []}):
            with self.subTest(bloque):
                self.assertNoCalcula(self.correr(bloque, una_oferta(10000)), "PREF-PAQUETE")
        self.assertNoCalcula(self.correr(un_actual(10000), una_oferta(10000), objetivo={"sin_paquete_actual": True}),
                             "PREF-OBJETIVO")


CADA_AÑO_4 = [{"mes": 12 * n, "porcentaje": 25} for n in range(1, 5)]
FECHA = "2026-11-27"


def precio(monto):
    return {"monto": monto, "fecha": FECHA, "fuente": "Precio de cierre ficticio (dato sintético)"}


def accion(subtipo, nombre="Plan de acciones", empresa="en_bolsa", moneda="MXN", **campos):
    """Un componente de acciones. Con una moneda que no es la de 04, lleva un tipo de cambio ficticio de 20."""
    c = {"nombre": nombre, "tipo": "acciones", "subtipo": subtipo, "empresa": empresa, "moneda": moneda,
         "fuente": "Dato sintético de prueba", **campos}
    if moneda != "MXN" and "tipo_de_cambio" not in c:
        c["tipo_de_cambio"] = {"valor": 20, "fecha": FECHA, "fuente": "Tipo de cambio ficticio (dato sintético)"}
    return c


def plan_en_dolares(**campos):
    """400 acciones a 25 dólares, con un tipo de cambio de 20: 200,000 pesos; en 4 años, 50,000 al año."""
    return accion("maduracion", moneda="USD", **{"numero": 400, "precio": precio(25), "calendario": CADA_AÑO_4,
                                                 **campos})


class Acciones(CopiaFicticia):
    # Paquete actual y oferta de 10,000 al mes: 120,000 al año; ISR 10,000 + 20 % de 20,000 = 14,000; neto 106,000

    def test_un_plan_con_maduracion_vale_lo_que_madura_en_un_año_tipico_solo_en_la_referencia(self):
        # 300 acciones a 25 dólares, por 20: 150,000 en 4 años, 37,500 al año
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares(numero=300)))
        o = res["oferta"]
        self.assertEqual(o["conservador"]["neto_anual"], 106000)
        self.assertEqual(o["conservador"]["acciones_anual"], 0)
        # Referencia: 157,500 gravados; ISR 10,000 + 20 % de 57,500 = 21,500
        self.assertEqual(o["referencia"]["acciones_anual"], 37500)
        self.assertEqual(o["referencia"]["gravado_anual"], 157500)
        self.assertEqual(o["referencia"]["isr_anual"], 21500)
        self.assertEqual(o["referencia"]["neto_anual"], 136000)
        plan = o["acciones"][0]
        self.assertEqual((plan["valor_total"], plan["valor_anual"], plan["años"]), (150000, 37500, 4))
        # La base equivalente usa el escenario conservador: las acciones no la mueven
        self.assertEqual(res["base_equivalente"], 10000)
        # Sin las acciones, el neto de referencia sería 106,000: aportan 30,000 de 136,000
        self.assertEqual(o["referencia"]["acciones_neto_anual"], 30000)
        self.assertEqual(o["referencia"]["acciones_parte_porcentaje"], 22.06)
        self.assertIn("22.06 %", resumen)
        self.assertIn("$25.00 USD", resumen)
        self.assertIn(FECHA, resumen)

    def test_las_asignaciones_se_capturan_como_planes_de_un_año(self):
        por_numero = accion("asignacion_numero", numero=100, precio=precio(50))
        por_monto = accion("asignacion_monto", nombre="Asignación anual", moneda="USD", monto=1000)
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, por_numero, por_monto))
        valores = {a["nombre"]: (a["valor_anual"], a["años"]) for a in res["oferta"]["acciones"]}
        self.assertEqual(valores, {"Plan de acciones": (5000, 1), "Asignación anual": (20000, 1)})
        self.assertEqual(res["oferta"]["referencia"]["acciones_anual"], 25000)
        self.assertIn("termina en el año 1", resumen)

    def test_las_opciones_valen_solo_su_valor_actual_sin_isr(self):
        opciones = accion("opciones", numero=1000, precio=precio(30), precio_compra=20,
                          calendario=[{"mes": 12, "porcentaje": 50}, {"mes": 24, "porcentaje": 50}])
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, opciones))
        ref = res["oferta"]["referencia"]
        # (30 - 20) x 1,000 = 10,000 en 2 años: 5,000 al año, sin ISR
        self.assertEqual(ref["acciones_anual"], 5000)
        self.assertEqual(ref["gravado_anual"], 120000)
        self.assertEqual(ref["neto_anual"], 111000)
        self.assertIn("opciones al ejercerlas", resumen)

    def test_unas_opciones_bajo_el_precio_de_compra_valen_cero(self):
        opciones = accion("opciones", numero=1000, precio=precio(30), precio_compra=40, calendario=CADA_AÑO_4)
        res, _ = self.resultado(paquete(10000), una_oferta(10000, opciones))
        self.assertEqual(res["oferta"]["referencia"]["acciones_anual"], 0)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 106000)

    def test_un_plan_de_compra_vale_el_descuento_por_la_aportacion_del_titular_y_paga_isr(self):
        cuenta = {"porcentaje": 50, "motivo": "Aportaría la mitad del máximo", "fuente": "Titular (dato sintético)"}
        compra = accion("compra_con_descuento", monto=20000, descuento_porcentaje=15, cuenta=cuenta)
        res, _ = self.resultado(paquete(10000), una_oferta(10000, compra))
        # 20,000 x 50 % x 15 % = 1,500, gravado como sueldo: ISR 10,000 + 20 % de 21,500 = 14,300
        self.assertEqual(res["oferta"]["referencia"]["acciones_anual"], 1500)
        self.assertEqual(res["oferta"]["referencia"]["isr_anual"], 14300)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 107200)

    def test_un_plan_de_compra_sin_la_aportacion_del_titular_queda_por_decidir(self):
        compra = accion("compra_con_descuento", monto=20000, descuento_porcentaje=15)
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, compra), codigo=1)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["referencia"]["omite"], ["Plan de acciones"])
        self.assertTrue(any("«Plan de acciones»" in t and "cuánto cuenta" in t for t in textos(res["por_decidir"])))

    def test_las_de_una_empresa_privada_van_aparte_fuera_de_todo_total(self):
        privada = plan_en_dolares(empresa="privada")
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, privada))
        o = res["oferta"]
        self.assertEqual(o["referencia"]["neto_anual"], 106000)
        self.assertEqual(o["referencia"]["acciones_anual"], 0)
        self.assertEqual(o["acciones_privadas"][0]["valor_anual"], 50000)
        self.assertEqual(o["acciones"], [])
        self.assertIn("empresa privada", resumen)
        self.assertIn("$50,000.00", resumen)

    def test_el_periodo_de_espera_sale_aparte_como_un_temporal(self):
        # 200,000 en 2 años: 100,000 al año; el 50 % madura de golpe al mes 12, y luego cada 6 meses
        calendario = [{"mes": 12, "porcentaje": 50}, {"mes": 18, "porcentaje": 25}, {"mes": 24, "porcentaje": 25}]
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares(calendario=calendario)))
        self.assertEqual(res["oferta"]["referencia"]["acciones_anual"], 100000)
        espera = [a for a in res["oferta"]["aparte"] if a.get("espera_meses")]
        self.assertEqual(len(espera), 1)
        self.assertEqual((espera[0]["espera_meses"], espera[0]["monto"]), (12, 100000))
        self.assertIn("periodo de espera de 12 meses", resumen)

    def test_un_calendario_parejo_no_tiene_periodo_de_espera(self):
        res, _ = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares()))
        self.assertEqual(res["oferta"]["aparte"], [])

    def test_sin_saber_si_hay_asignaciones_nuevas_lo_pregunta_y_avisa_cuando_termina(self):
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares()))
        pregunta = [p for p in res["por_preguntar"] if "asignaciones nuevas" in p["texto"]]
        self.assertEqual(len(pregunta), 1)
        self.assertFalse(pregunta[0]["cambia_resultado"])
        self.assertTrue(any("termina en el año 4" in a for a in res["avisos"]))

    def test_con_asignaciones_nuevas_cada_año_ni_pregunta_ni_avisa(self):
        res, _ = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares(asignaciones_nuevas=True)))
        self.assertFalse(any("asignaciones nuevas" in t for t in textos(res["por_preguntar"])))
        self.assertFalse(any("termina en el año" in a for a in res["avisos"]))

    def test_el_valor_al_madurar_paga_isr_sin_integrar_el_salario_base_de_cotizacion(self):
        self.tabla(TABLA_CON_IMSS)
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares()))
        o = res["oferta"]
        self.assertEqual(o["referencia"]["sbc_diario"], o["conservador"]["sbc_diario"])
        self.assertEqual(o["referencia"]["imss_obrero_anual"], o["conservador"]["imss_obrero_anual"])
        self.assertEqual(o["referencia"]["isr_anual"], 24000)
        aviso = next(a for a in res["avisos"] if "al madurar" in a)
        self.assertIn("salario base de cotización", aviso)
        self.assertIn("venta", aviso)

    def test_las_acciones_sin_madurar_del_paquete_actual_van_junto_al_bono_de_firma(self):
        actual = paquete(10000, plan_en_dolares(sin_madurar=100, asignaciones_nuevas=True))
        firma = {"nombre": "Bono de firma", "tipo": "temporal", "periodicidad": "unica", "monto": 60000,
                 "duracion": "al firmar", "moneda": "MXN", "fuente": "Dato sintético de prueba"}
        res, resumen = self.resultado(actual, una_oferta(10000, firma))
        # 100 x 25 x 20
        self.assertEqual(res["actual"]["sin_madurar"]["total"], 50000)
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 106000)
        self.assertEqual(res["actual"]["referencia"]["neto_anual"], 146000)
        linea = next(x for x in resumen.splitlines() if "sin madurar que perderías" in x)
        self.assertIn("$50,000.00", linea)
        self.assertIn("«Bono de firma»", linea)

    def test_sin_madurar_solo_de_una_empresa_privada_no_da_un_total_en_cero(self):
        actual = paquete(10000, plan_en_dolares(empresa="privada", sin_madurar=100, asignaciones_nuevas=True))
        res, resumen = self.resultado(actual, una_oferta(10000))
        self.assertIsNone(res["actual"]["sin_madurar"]["total"])
        linea = next(x for x in resumen.splitlines() if "sin madurar que perderías" in x)
        self.assertNotIn("$0.00", linea)
        self.assertIn("empresa privada, $50,000.00", linea)

    def test_sin_las_acciones_sin_madurar_del_paquete_actual_se_preguntan_sin_cambiar_el_resultado(self):
        actual = paquete(10000, plan_en_dolares(asignaciones_nuevas=True))
        res, _ = self.resultado(actual, una_oferta(10000))
        p = [p for p in res["por_decidir"] if "sin madurar" in p["texto"]]
        self.assertEqual(len(p), 1)
        self.assertFalse(p[0]["cambia_resultado"])

    def test_lo_que_no_encaja_en_un_subtipo_queda_revisar_sin_valorarse(self):
        fantasma = {"nombre": "Acciones fantasma", "tipo": "acciones", "subtipo": "revisar",
                    "descripcion": "Pagos ligados al valor de la empresa, sin acciones", "fuente": "Dato sintético"}
        res, resumen = self.resultado(paquete(10000), una_oferta(10000, fantasma))
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["revisar"][0]["nombre"], "Acciones fantasma")
        self.assertTrue(any("«Acciones fantasma»" in a and "revisar" in a for a in res["avisos"]))

    def test_un_dato_pendiente_de_la_oferta_omite_las_acciones_en_la_referencia(self):
        res, _ = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares(numero="pendiente")), codigo=1)
        self.assertEqual(res["oferta"]["referencia"]["neto_anual"], 106000)
        self.assertEqual(res["oferta"]["referencia"]["omite"], ["Plan de acciones"])
        self.assertTrue(any("«Plan de acciones»" in t and "número de acciones" in t
                            for t in textos(res["por_preguntar"])))

    def test_en_un_paquete_objetivo_solo_se_revisa_por_presencia(self):
        objetivo = paquete(0, {"nombre": "Plan de acciones", "tipo": "acciones", "fuente": "PREF-U01 (sintético)"})
        res, _ = self.resultado(paquete(10000), una_oferta(10000, plan_en_dolares()), objetivo=objetivo)
        self.assertEqual(res["objetivo"]["prestaciones"],
                         [{"nombre": "Plan de acciones", "con_monto": False, "en_la_oferta": "trae"}])

    def test_reglas(self):
        sin_cambio = plan_en_dolares()
        del sin_cambio["tipo_de_cambio"]
        casos = {
            "subtipo": accion("fantasma"),
            "tipo_de_cambio": sin_cambio,
            "tipo de cambio": accion("asignacion_numero", numero=1, precio=precio(1), tipo_de_cambio={
                "valor": 20, "fecha": FECHA, "fuente": "Ficticio"}),
            "calendario": plan_en_dolares(calendario=[{"mes": 12, "porcentaje": 90}]),
            "precio": plan_en_dolares(precio={"monto": 25, "fuente": "Sin fecha"}),
            "sin_madurar": plan_en_dolares(sin_madurar=10),
            "cuenta": plan_en_dolares(cuenta={"porcentaje": 50, "motivo": "x", "fuente": "y"}),
            "numero o monto": plan_en_dolares(monto=1000),
            "precio_compra": accion("opciones", numero=1, precio=precio(1), calendario=CADA_AÑO_4),
            "asignaciones": accion("asignacion_numero", numero=1, precio=precio(1), calendario=CADA_AÑO_4),
            "empresa": plan_en_dolares(empresa="filial"),
        }
        for fragmento, c in casos.items():
            with self.subTest(fragmento):
                self.assertNoCalcula(self.correr(paquete(10000), una_oferta(10000, c)), "«Plan de acciones»",
                                     fragmento)


class AñoDeLaTablaFiscal(CopiaFicticia):
    def test_de_otro_año_calcula_igual_y_lo_avisa_en_la_primera_linea(self):
        self.tabla({**TABLA_FISCAL, "año": ESTE_AÑO - 1})
        res, resumen = self.resultado(paquete(10000), una_oferta(12000))
        primera = resumen.splitlines()[0]
        self.assertIn(str(ESTE_AÑO - 1), primera)
        self.assertIn(str(ESTE_AÑO), primera)
        self.assertEqual(res["oferta"]["conservador"]["neto_anual"], 125200)
        self.assertTrue(any(str(ESTE_AÑO - 1) in a for a in res["avisos"]))

    def test_del_año_actual_no_avisa(self):
        res, resumen = self.resultado(un_actual(10000), una_oferta(12000))
        self.assertEqual(res["avisos"], [])
        self.assertNotIn("AVISO", resumen)


class TerminalDeWindows(CopiaFicticia):
    def test_con_la_terminal_en_cp1252_el_resumen_se_escribe_sin_fallar(self):
        actual = paquete(10000, componente("Compensación garantizada ★", 30000, "anual"))
        res, resumen = self.resultado(actual, una_oferta(12000), terminal="cp1252")
        self.assertEqual(res["actual"]["conservador"]["neto_anual"], 130000)
        self.assertIn("$10,833.33", resumen)

    def test_el_resumen_solo_usa_caracteres_de_cp1252(self):
        self.tabla({**TABLA_FISCAL, "año": ESTE_AÑO - 1})
        oferta = una_oferta(12000, componente("Bono anual", "pendiente", "anual"))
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
        for seccion in ("uma", "isr_anual", "subsidio_empleo", "tope_prevision_social"):
            with self.subTest(seccion):
                self.assertTexto(self.tabla[seccion]["fuente"])
                self.assertRegex(self.tabla[seccion]["url"], FUENTES_OFICIALES)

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

    def test_trae_los_conceptos_fiscales_de_la_lista_con_su_regla_y_su_fuente(self):
        conceptos = self.tabla["conceptos"]
        self.assertLessEqual({"sueldo", "aguinaldo", "prima_vacacional", "ptu", "vales_despensa", "fondo_ahorro",
                              "prevision_social", "reembolso_medico"}, set(conceptos))
        for nombre, c in conceptos.items():
            with self.subTest(nombre):
                self.assertEqual(set(c), {"exento_isr", "tope_prevision_social", "sbc", "fuente"})
                self.assertTexto(c["fuente"])
                self.assertIsInstance(c["tope_prevision_social"], bool)

    def test_los_conceptos_de_04_son_los_del_archivo_fiscal(self):
        modulo = (RAIZ / "04_PREFERENCIAS_LABORALES.md").read_text(encoding="utf-8")
        tabla = modulo.split("**Conceptos fiscales:**", 1)[1].split("\n\n", 2)[1]
        documentados = re.findall(r"^\| `(\w+)` \|", tabla, re.M)
        self.assertEqual(documentados, list(self.tabla["conceptos"]))

    def test_el_tope_de_prevision_social_y_las_cuotas_obreras_citan_su_fuente(self):
        tope = self.tabla["tope_prevision_social"]
        self.assertNumero(tope["veces_uma_anual"])
        self.assertNumero(tope["minimo_uma_anual"])
        imss = self.tabla["imss_obrero"]
        self.assertTexto(imss["fuente"])
        self.assertRegex(imss["url"], FUENTES_OFICIALES)
        self.assertNumero(imss["tope_sbc_uma_diarias"])
        self.assertEqual((imss["dias_por_mes"], imss["dias_del_año"]), (30, 365))
        self.assertGreaterEqual(len(imss["cuotas"]), 4)
        for cuota in imss["cuotas"]:
            with self.subTest(cuota.get("rama")):
                self.assertLessEqual(set(cuota), {"rama", "porcentaje", "sobre_excedente_uma_diarias", "fuente"})
                self.assertTexto(cuota["rama"])
                self.assertTexto(cuota["fuente"])
                self.assertNumero(cuota["porcentaje"])
                self.assertLess(cuota["porcentaje"], 5)

    def test_las_prestaciones_de_ley_citan_su_fuente_y_traen_las_vacaciones_por_antiguedad(self):
        ley = self.tabla["prestaciones_ley"]
        self.assertTexto(ley["fuente"])
        self.assertRegex(ley["url"], FUENTES_OFICIALES)
        self.assertEqual(ley["dias_por_mes"], 30)
        self.assertNumero(ley["aguinaldo_dias"])
        self.assertNumero(ley["prima_vacacional_porcentaje"])
        vacaciones = ley["vacaciones"]
        self.assertEqual(vacaciones[0]["desde_año"], 1)
        for anterior, v in zip(vacaciones, vacaciones[1:]):
            with self.subTest(v["desde_año"]):
                self.assertEqual(set(v), {"desde_año", "dias"})
                self.assertGreater(v["desde_año"], anterior["desde_año"])
                self.assertGreater(v["dias"], anterior["dias"])

    def test_las_aportaciones_patronales_citan_su_fuente_y_traen_sus_ramas(self):
        p = self.tabla["aportaciones_patronales"]
        self.assertTexto(p["fuente"])
        self.assertRegex(p["url"], FUENTES_OFICIALES)
        self.assertTexto(p["salario_minimo"]["fuente"])
        self.assertRegex(p["salario_minimo"]["url"], FUENTES_OFICIALES)
        self.assertNumero(p["salario_minimo"]["diario"])
        self.assertEqual([r["rama"] for r in p["ramas"]],
                         ["Retiro", "Cesantía en edad avanzada y vejez", "Vivienda"])
        for r in p["ramas"]:
            with self.subTest(r["rama"]):
                self.assertTexto(r["fuente"])
                if "porcentaje" in r:
                    self.assertEqual(set(r), {"rama", "porcentaje", "fuente"})
                    self.assertNumero(r["porcentaje"])
                    continue
                self.assertEqual(set(r), {"rama", "por_salario", "fuente"})
                filas = r["por_salario"]
                self.assertEqual(set(filas[0]), {"hasta_salarios_minimos", "porcentaje"})
                self.assertEqual(filas[0]["hasta_salarios_minimos"], 1)
                self.assertIsNone(filas[-1]["hasta_uma_diarias"])
                topes = [f["hasta_uma_diarias"] for f in filas[1:-1]]
                self.assertEqual(topes, sorted(topes))
                for anterior, f in zip(filas, filas[1:]):
                    self.assertEqual(set(f), {"hasta_uma_diarias", "porcentaje"})
                    self.assertGreater(f["porcentaje"], anterior["porcentaje"])
                    self.assertLess(f["porcentaje"], 15)

    def test_el_resico_trae_su_tabla_anual_con_su_fuente(self):
        r = self.tabla["resico"]
        self.assertTexto(r["fuente"])
        self.assertRegex(r["url"], FUENTES_OFICIALES)
        tramos = r["tramos_anuales"]
        self.assertGreaterEqual(len(tramos), 3)
        for anterior, t in zip(tramos, tramos[1:]):
            with self.subTest(t["hasta"]):
                self.assertEqual(set(t), {"hasta", "porcentaje"})
                self.assertGreater(t["hasta"], anterior["hasta"])
                self.assertGreater(t["porcentaje"], anterior["porcentaje"])
        for t in tramos:
            self.assertNumero(t["porcentaje"])
            self.assertLess(t["porcentaje"], 10)

    def test_la_residencia_trae_la_moneda_y_las_zonas_horarias_de_mexico(self):
        r = self.tabla["residencia"]
        self.assertTexto(r["fuente"])
        self.assertRegex(r["url"], r"^https://www\.iana\.org/")
        self.assertEqual(r["moneda"], "MXN")
        zonas = r["zonas_horarias"]
        self.assertIn("America/Mexico_City", zonas)
        self.assertEqual(len(zonas), len(set(zonas)))
        for z in zonas:
            self.assertRegex(z, r"^(America|Mexico)/[A-Za-z_]+$")

    def test_el_subsidio_trae_su_porcentaje_y_su_limite(self):
        s = self.tabla["subsidio_empleo"]
        self.assertNumero(s["porcentaje_uma_mensual"])
        self.assertLess(s["porcentaje_uma_mensual"], 100)
        self.assertNumero(s["limite_ingreso_mensual"])


if __name__ == "__main__":
    unittest.main()
