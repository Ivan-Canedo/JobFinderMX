#!/usr/bin/env python3
"""JobFinderMX: compara una oferta contra el paquete actual del titular, en neto (canal Code, 08/EVAL-OFERTA).

Uso:
    python3 -I herramientas/comparar_oferta.py OFERTA.json [--salida archivo.json] [--copia CARPETA]

El paquete actual sale del bloque de 04/PREF-PAQUETE; la oferta, del archivo JSON que arma el agente con lo que dice
el titular, con la misma estructura, en el directorio temporal de la sesión. Los datos fiscales (tarifa anual del ISR
del art. 152, subsidio para el empleo, UMA, conceptos fiscales con sus topes y cuotas obreras del IMSS) salen de
fiscal_mx.json, junto al script, también con --copia. Las ofertas se comparan en neto, con el ISR anual y la cuota
obrera del IMSS calculados; es la excepción a «Cómo comparar» de 04 (ADR 0015).

Cada lado suma su efectivo mensual (por 12) y anual garantizado como ingreso del año. El concepto fiscal de cada
componente, una clave de «conceptos» de la tabla fiscal, decide su parte exenta del ISR: nada, todo, hasta un número
de UMA diarias o, en el fondo de ahorro, hasta un porcentaje del sueldo (los componentes con concepto «sueldo») con un
tope en UMA anuales. Cada tope vale para el concepto, y lo exento se reparte entre sus componentes según su monto. La
previsión social sujeta al tope general (LISR art. 93, penúltimo párrafo) queda exenta completa mientras el resto del
ingreso, exento o no, más ella no pase de 7 UMA anuales; si pasa, queda exento lo mayor entre una UMA anual y lo que le falte al resto para llegar a las 7, sin pasar
de su monto. Lo demás es ingreso gravado.

Su ISR es el de la tarifa anual sobre lo gravado menos el subsidio para el empleo de cada mes cuyo ingreso gravado no
pasa del límite del decreto, sin bajar de 0: el excedente del subsidio no se entrega. Los pagos anuales se suponen en
un solo mes. El salario base de cotización diario suma lo que integra cada concepto (el mensual entre 30, el anual
entre 365), sin pasar de su tope en UMA diarias; la cuota obrera anual son 365 días de las cuotas de la tabla, unas
sobre el salario base de cotización y otras sobre lo que pasa de un número de UMA diarias. El neto anual es el
ingreso menos el ISR y la cuota obrera, y el mensual, su doceava parte. La diferencia es la del neto anual de la
oferta frente al del paquete actual, en porcentaje, y la base equivalente, el sueldo base mensual bruto mínimo de la
oferta, con lo demás igual, cuyo neto anual alcanza al del paquete actual.

Si el bloque de 04 falta, está sin llenar o no cumple sus reglas, si la oferta no se puede leer o no las cumple, o si
falta la tabla fiscal o está mal formada, termina con código 2 sin calcular. Un monto «pendiente» no se toma como 0 ni
se estima: el lado que lo tiene queda sin total, la salida lo nombra y termina con código 1. Si todo está completo,
con 0. Si el año de la tabla fiscal no es el actual, calcula igual y lo avisa en la primera línea del resumen.

El resumen va a stdout; el JSON completo, a --salida, que va en el directorio temporal de la sesión, nunca en la copia.
El script no escribe en los registros ni en los módulos. Solo biblioteca estándar.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys

VERSION = "1.1"
TABLA_FISCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fiscal_mx.json")
TIPOS = {"efectivo"}
PERIODICIDADES = {"mensual": 12, "anual": 1}
CAMPOS = {"nombre", "tipo", "concepto", "periodicidad", "monto", "moneda", "fuente", "base"}
PENDIENTE = "pendiente"


def error(mensaje):
    """Lo que impide calcular: termina con código 2."""
    print(mensaje, file=sys.stderr)
    sys.exit(2)


def seccion(md, titulo, nivel):
    """Texto de la sección `<nivel> <titulo>` hasta la siguiente del mismo nivel o mayor."""
    m = re.search(rf"^{nivel} {re.escape(titulo)}(?![\w-]).*?(?=^#{{2,{len(nivel)}}} |\Z)", md, re.M | re.S)
    return m.group(0) if m else None


def bloque_json(texto):
    """Contenido del primer bloque ```json del texto, o None."""
    m = texto and re.search(r"^```json\n(.*?)^```", texto, re.M | re.S)
    return m.group(1) if m else None


def es_monto(x):
    """Un número finito, no negativo, que no sea true ni false."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0


def comprobar_paquete(p, conceptos, mal, sin_llenar):
    """Los componentes de un paquete (el bloque de 04 o la oferta), comprobados con las reglas de 04/PREF-PAQUETE.
    conceptos: los de la tabla fiscal; mal: termina con el mensaje; sin_llenar: el mensaje de un monto en null."""
    if not isinstance(p, dict) or set(p) != {"componentes"} or not isinstance(p["componentes"], list):
        mal('debe ser un objeto con una sola clave, "componentes", con la lista de componentes.')
    componentes = p["componentes"]
    nombres = set()
    for i, c in enumerate(componentes, 1):
        if not isinstance(c, dict):
            mal(f"el componente {i} debe ser un objeto.")
        nombre = c.get("nombre")
        if not (isinstance(nombre, str) and nombre.strip()):
            mal(f"el componente {i} no tiene nombre.")
        if nombre in nombres:
            mal(f"el nombre «{nombre}» se repite; cada componente lleva el suyo.")
        nombres.add(nombre)
        extra = set(c) - CAMPOS
        if extra:
            mal(f"«{nombre}» tiene campos que no existen: {', '.join(sorted(extra))}.")
        faltan = sorted(CAMPOS - {"base"} - set(c))
        if faltan:
            mal(f"«{nombre}» no tiene {', '.join(faltan)}; cada componente lleva todos los campos de la tabla.")
        if c["monto"] is None:
            mal(sin_llenar)
        if c.get("tipo") not in TIPOS:
            mal(f"«{nombre}»: tipo debe ser \"efectivo\"; dice {c.get('tipo')!r}.")
        if c.get("concepto") not in conceptos:
            mal(f"«{nombre}»: concepto {c.get('concepto')!r} no es un concepto fiscal de la lista; debe ser uno de "
                f"{', '.join(conceptos)} (04/PREF-PAQUETE, «Conceptos fiscales»).")
        if c.get("periodicidad") not in PERIODICIDADES:
            mal(f"«{nombre}»: periodicidad debe ser \"mensual\" o \"anual\"; dice {c.get('periodicidad')!r}.")
        if not (es_monto(c["monto"]) or c["monto"] == PENDIENTE):
            mal(f"«{nombre}»: monto debe ser un número en bruto, sin signos ni comas, o \"pendiente\"; dice "
                f"{c['monto']!r}.")
        if c.get("moneda") != "MXN":
            mal(f"«{nombre}»: moneda debe ser \"MXN\"; dice {c.get('moneda')!r}.")
        if not (isinstance(c.get("fuente"), str) and c["fuente"].strip()):
            mal(f"«{nombre}» no tiene fuente.")
        if c.get("base", True) is not True:
            mal(f"«{nombre}»: base va solo en el sueldo base, como true; los demás componentes no llevan el campo.")
    bases = [c for c in componentes if c.get("base")]
    if len(bases) != 1:
        mal(f"debe tener un solo sueldo base (\"base\": true); tiene {len(bases)}.")
    if bases[0]["periodicidad"] != "mensual":
        mal(f"el sueldo base «{bases[0]['nombre']}» debe ser mensual.")
    if bases[0]["concepto"] != "sueldo":
        mal(f"el sueldo base «{bases[0]['nombre']}» debe llevar el concepto \"sueldo\".")
    return componentes


def leer_paquete_actual(raiz, conceptos):
    """Los componentes del bloque de 04/PREF-PAQUETE de la copia en raiz, o código 2 si falta o no sirve."""
    ruta = os.path.join(raiz, "04_PREFERENCIAS_LABORALES.md")
    try:
        with open(ruta, encoding="utf-8") as f:
            md = f.read()
    except OSError as e:
        error(f"{ruta}: no se pudo leer el módulo, de donde sale el paquete actual ({e.strerror}).")
    bloque = bloque_json(seccion(md, "PREF-PAQUETE", "###"))
    if bloque is None:
        error(f"{ruta}: falta el bloque del paquete actual (```json) en la sección PREF-PAQUETE, dentro de "
              "PREF-COMPENSACION.")

    def mal(mensaje):
        error(f"{ruta}, PREF-PAQUETE: {mensaje}")

    try:
        p = json.loads(bloque)
    except ValueError as e:
        mal(f"el bloque no es JSON válido ({e}).")
    return comprobar_paquete(p, conceptos, mal, "el bloque está sin llenar (un monto en null); anota el paquete "
                                                "actual con lo que diga el titular, como dice 08/EVAL-OFERTA.")


def leer_oferta(ruta, conceptos):
    """Los componentes de la oferta, con las reglas del bloque de 04/PREF-PAQUETE, o código 2 si no sirve."""
    try:
        with open(ruta, encoding="utf-8") as f:
            p = json.load(f)
    except OSError as e:
        error(f"{ruta}: no se pudo leer el archivo de la oferta ({e.strerror}).")
    except ValueError as e:
        error(f"{ruta}: la oferta no es JSON válido ({e}).")
    return comprobar_paquete(p, conceptos, lambda m: error(f"{ruta}, oferta: {m}"),
                             "un monto está en null; lo que la oferta no aclara va como \"pendiente\".")


def leer_tabla_fiscal(ruta):
    """La tabla fiscal de la plantilla, con lo que usa el cálculo comprobado."""
    def mal(mensaje):
        error(f"{ruta}: {mensaje}; es un archivo de la plantilla, junto a comparar_oferta.py, que se actualiza con "
              "`/actualizar`.")

    try:
        with open(ruta, encoding="utf-8") as f:
            t = json.load(f)
    except OSError as e:
        mal(f"no se pudo leer la tabla fiscal ({e.strerror})")
    except ValueError as e:
        mal(f"la tabla fiscal no es JSON válido ({e})")
    try:
        s, tramos = t["subsidio_empleo"], t["isr_anual"]["tramos"]
        bien = (isinstance(t["año"], int) and not isinstance(t["año"], bool) and es_monto(t["uma"]["mensual"])
                and es_monto(s["porcentaje_uma_mensual"]) and es_monto(s["limite_ingreso_mensual"])
                and isinstance(tramos, list) and tramos
                and all(es_monto(x[c]) for x in tramos for c in ("limite_inferior", "cuota_fija", "porcentaje"))
                and [x["limite_inferior"] for x in tramos] == sorted(x["limite_inferior"] for x in tramos)
                and es_monto(t["uma"]["diaria"]) and es_monto(t["uma"]["anual"]))
    except (KeyError, TypeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le falta el año, la UMA, el subsidio para el empleo o los tramos de la "
            "tarifa anual del ISR, ordenados")
    try:
        conceptos, tope, imss = t["conceptos"], t["tope_prevision_social"], t["imss_obrero"]
        bien = (isinstance(conceptos, dict) and "sueldo" in conceptos
                and all(regla_bien(c) for c in conceptos.values())
                and es_monto(tope["veces_uma_anual"]) and es_monto(tope["minimo_uma_anual"])
                and all(es_monto(imss[c]) and imss[c] > 0 for c in ("dias_por_mes", "dias_del_año"))
                and es_monto(imss["tope_sbc_uma_diarias"]) and isinstance(imss["cuotas"], list)
                and all(es_monto(q["porcentaje"]) and es_monto(q.get("sobre_excedente_uma_diarias", 0))
                        for q in imss["cuotas"]))
    except (KeyError, TypeError, AttributeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le faltan los conceptos fiscales (con \"sueldo\"), sus reglas de "
            "exención y de integración, el tope de previsión social o las cuotas obreras del IMSS")
    return t


def regla_bien(c):
    """Las reglas de un concepto fiscal de la tabla, con el vocabulario que entiende el cálculo."""
    e, sbc = c["exento_isr"], c["sbc"]
    exento = (e in ("nada", "todo") or (isinstance(e, dict) and (
        (set(e) == {"uma_diarias"} and es_monto(e["uma_diarias"]))
        or (set(e) == {"porcentaje_del_sueldo", "uma_anuales"} and all(map(es_monto, e.values()))))))
    integra = sbc in ("integra", "no_integra") or (
        isinstance(sbc, dict) and set(sbc) == {"porcentaje_uma_diaria"} and es_monto(sbc["porcentaje_uma_diaria"]))
    return exento and integra and isinstance(c["tope_prevision_social"], bool)


def isr_de_tarifa(gravado, tramos):
    """El ISR de la tarifa anual (art. 152): cuota fija más el porcentaje del excedente sobre el límite inferior."""
    tramo = None
    for t in tramos:
        if gravado >= t["limite_inferior"]:
            tramo = t
    if tramo is None:
        return 0.0
    return tramo["cuota_fija"] + (gravado - tramo["limite_inferior"]) * tramo["porcentaje"] / 100


TOTALES = ("bruto_anual", "exento_anual", "gravado_anual", "isr_tarifa", "subsidio_anual", "isr_anual", "sbc_diario",
           "imss_obrero_anual", "neto_anual", "neto_mensual")


def por_concepto(filas, repartir):
    """Aplica repartir(total del concepto, sus filas) a cada concepto, que da cuánto le toca a todo el concepto, y lo
    reparte entre sus filas según la parte de cada una en el total."""
    for concepto in {f["concepto"] for f in filas}:
        suyas = [f for f in filas if f["concepto"] == concepto]
        yield from ((f, repartir(suyas) * f["parte"] / sum(g["parte"] for g in suyas) if f["parte"] else 0.0)
                    for f in suyas)


def exentar(filas, fiscal):
    """La parte exenta del ISR de cada fila, en «exento_anual», con los topes de su concepto y el tope general de
    previsión social (LISR art. 93)."""
    conceptos, uma = fiscal["conceptos"], fiscal["uma"]
    sueldo = sum(f["anual"] for f in filas if f["concepto"] == "sueldo")

    def tope(suyas):
        total, regla = sum(f["anual"] for f in suyas), conceptos[suyas[0]["concepto"]]["exento_isr"]
        if regla == "nada":
            return 0.0
        if regla == "todo":
            return total
        if "uma_diarias" in regla:
            return min(total, regla["uma_diarias"] * uma["diaria"])
        return min(total, regla["porcentaje_del_sueldo"] / 100 * sueldo, regla["uma_anuales"] * uma["anual"])

    for f in filas:
        f["parte"] = f["anual"]
    for f, exento in list(por_concepto(filas, tope)):
        f["exento_anual"] = exento
    for f in filas:
        del f["parte"]
    sujetas = [f for f in filas if conceptos[f["concepto"]]["tope_prevision_social"]]
    prevision = sum(f["exento_anual"] for f in sujetas)
    if prevision:
        t = fiscal["tope_prevision_social"]
        resto = sum(f["anual"] for f in filas) - prevision
        limite = min(prevision, max(t["minimo_uma_anual"] * uma["anual"], t["veces_uma_anual"] * uma["anual"] - resto))
        for f in sujetas:
            f["exento_anual"] *= limite / prevision
    for f in filas:
        f["gravado_anual"] = f["anual"] - f["exento_anual"]


def integrar(filas, fiscal):
    """Lo que integra cada fila al salario base de cotización diario (LSS art. 27), en «sbc_diario», y la cuota
    obrera anual del lado sobre el total, con su tope (LSS art. 28)."""
    conceptos, uma, imss = fiscal["conceptos"], fiscal["uma"], fiscal["imss_obrero"]

    def integra(suyas):
        diario, regla = sum(f["parte"] for f in suyas), conceptos[suyas[0]["concepto"]]["sbc"]
        if regla == "integra":
            return diario
        if regla == "no_integra":
            return 0.0
        return max(0.0, diario - regla["porcentaje_uma_diaria"] / 100 * uma["diaria"])

    for f in filas:
        f["parte"] = f["monto"] / (imss["dias_por_mes"] if f["periodicidad"] == "mensual" else imss["dias_del_año"])
    for f, diario in list(por_concepto(filas, integra)):
        f["sbc_diario"] = diario
    for f in filas:
        del f["parte"]
    sbc = min(sum(f["sbc_diario"] for f in filas), imss["tope_sbc_uma_diarias"] * uma["diaria"])
    cuota = sum(q["porcentaje"] / 100 * max(0.0, sbc - q.get("sobre_excedente_uma_diarias", 0) * uma["diaria"])
                for q in imss["cuotas"])
    return sbc, cuota * imss["dias_del_año"]


def calcular(componentes, fiscal):
    """El lado de una comparación. Sin totales (None) si algún monto está pendiente."""
    filas = [{"nombre": c["nombre"], "tipo": c["tipo"], "concepto": c["concepto"], "periodicidad": c["periodicidad"],
              "monto": c["monto"],
              "anual": (None if c["monto"] == PENDIENTE else c["monto"] * PERIODICIDADES[c["periodicidad"]])}
             for c in componentes]
    pendientes = [f["nombre"] for f in filas if f["anual"] is None]
    lado = {"componentes": filas, "pendientes": pendientes, **dict.fromkeys(TOTALES)}
    if pendientes:
        return lado
    exentar(filas, fiscal)
    sbc, cuota_imss = integrar(filas, fiscal)
    bruto, gravado = sum(f["anual"] for f in filas), sum(f["gravado_anual"] for f in filas)
    meses = meses_con_subsidio(filas, fiscal["subsidio_empleo"]["limite_ingreso_mensual"])
    subsidio = meses * fiscal["uma"]["mensual"] * fiscal["subsidio_empleo"]["porcentaje_uma_mensual"] / 100
    tarifa = isr_de_tarifa(gravado, fiscal["isr_anual"]["tramos"])
    isr = max(0.0, tarifa - subsidio)
    neto = bruto - isr - cuota_imss
    lado.update(bruto_anual=bruto, exento_anual=bruto - gravado, gravado_anual=gravado, isr_tarifa=tarifa,
                meses_con_subsidio=meses, subsidio_anual=subsidio, isr_anual=isr, sbc_diario=sbc,
                imss_obrero_anual=cuota_imss, neto_anual=neto, neto_mensual=neto / 12)
    return lado


def meses_con_subsidio(filas, limite):
    """Los meses del año cuyo ingreso gravado no pasa del límite del decreto. Los pagos anuales se suponen en un
    solo mes, porque ni el paquete ni la oferta dicen cuál: ese mes suma el mensual y los anuales, y los otros 11,
    solo el mensual. Lo gravado de un componente mensual se reparte igual en los 12 meses."""
    mensual = sum(f["gravado_anual"] / 12 for f in filas if f["periodicidad"] == "mensual")
    anual = sum(f["gravado_anual"] for f in filas if f["periodicidad"] == "anual")
    if mensual > limite:
        return 0
    return 12 if mensual + anual <= limite else 11


def con_base(componentes, centavos):
    """Los mismos componentes, con el sueldo base cambiado a esos centavos."""
    return [{**c, "monto": centavos / 100} if c.get("base") else c for c in componentes]


def minimo_que_cumple(cumple, lo, hi):
    """El menor entero de [lo, hi] que cumple, con cumple monótona en ese intervalo (falso y luego verdadero)."""
    while lo < hi:
        medio = (lo + hi) // 2
        if cumple(medio):
            hi = medio
        else:
            lo = medio + 1
    return lo


def base_equivalente(oferta, objetivo, fiscal):
    """El sueldo base mensual bruto mínimo de la oferta, en centavos y con lo demás igual, cuyo neto anual alcanza
    objetivo; None si otro componente de la oferta está pendiente. El neto crece con la base salvo donde un mes
    pierde el subsidio para el empleo al pasar su límite: ahí baja de golpe. Por eso la búsqueda va por zonas en que
    los meses con subsidio no cambian, de la base más baja a la más alta, y da la primera base que alcanza."""
    if any(c["monto"] == PENDIENTE for c in oferta if not c.get("base")):
        return None

    def lado(centavos):
        return calcular(con_base(oferta, centavos), fiscal)

    def alcanza(centavos):
        return lado(centavos)["neto_anual"] >= objetivo - 0.005

    hi = 100
    while not alcanza(hi) or lado(hi)["meses_con_subsidio"]:
        hi *= 2
    inicio = 0
    while True:
        # Los meses con subsidio bajan conforme sube la base; la zona termina antes del primer centavo con menos
        meses = lado(inicio)["meses_con_subsidio"]
        fin = minimo_que_cumple(lambda c: lado(c)["meses_con_subsidio"] < meses, inicio, hi) - 1 if meses else hi
        if alcanza(fin):
            return minimo_que_cumple(alcanza, inicio, fin)
        inicio = fin + 1


def pesos(x):
    """Un monto como «$12,345.67», o «pendiente»."""
    return "pendiente" if x is None else f"${x:,.2f}"


def resumen(res):
    """El resumen en texto: primero los avisos, después los totales de cada lado, la diferencia, la base equivalente
    y los pendientes."""
    lineas = list(res["avisos"])
    lineas.append(f"Comparación en neto: ISR anual (art. 152) con subsidio para el empleo, exenciones por concepto "
                  f"fiscal y cuota obrera del IMSS; datos fiscales de {res['fiscal']['año']}.")
    for clave, titulo in (("actual", "Paquete actual"), ("oferta", "Oferta")):
        lado = res[clave]
        lineas.append(f"{titulo}: neto mensual {pesos(lado['neto_mensual'])} · neto anual {pesos(lado['neto_anual'])}"
                      + ("" if lado["neto_anual"] is None else
                         f" (bruto anual {pesos(lado['bruto_anual'])}, exento {pesos(lado['exento_anual'])}, ISR anual "
                         f"{pesos(lado['isr_anual'])}, IMSS anual {pesos(lado['imss_obrero_anual'])})"))
    d = res["diferencia_porcentaje"]
    if d is not None:
        diferencia = f"{d:+.2f} %"
    elif res["actual"]["neto_anual"] == 0 and res["oferta"]["neto_anual"] is not None:
        diferencia = "no se calcula: el neto del paquete actual es $0.00"
    else:
        diferencia = "pendiente"
    lineas.append("Diferencia de la oferta: " + diferencia)
    lineas.append("Base equivalente (sueldo base mensual bruto de la oferta que iguala el neto anual actual): "
                  + pesos(res["base_equivalente"]))
    if res["pendientes"]:
        lineas.append("Pendientes, que no se tomaron como 0: " + "; ".join(res["pendientes"]) + ".")
    return "\n".join(lineas)


def para_la_salida(lado):
    """El lado como va a la salida: los montos redondeados al centavo."""
    for c in TOTALES:
        if lado[c] is not None:
            lado[c] = round(lado[c], 2)
    for f in lado["componentes"]:
        for c in ("exento_anual", "gravado_anual", "sbc_diario"):
            if c in f:
                f[c] = round(f[c], 2)
    return lado


def salida_en_utf8():
    """Escribe stdout y stderr en UTF-8. La terminal de Windows suele usar cp1252, y con un carácter que no tiene,
    como uno del nombre de un componente, print fallaría."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")


def main():
    salida_en_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("oferta", help="archivo JSON de la oferta, en el directorio temporal de la sesión (08/EVAL-OFERTA)")
    ap.add_argument("--salida", help="archivo JSON con el resultado completo, en el directorio temporal de la sesión")
    ap.add_argument("--copia", metavar="CARPETA", help="leer el 04 de otra copia (por defecto, la del script)")
    a = ap.parse_args()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if a.copia is not None:
        if not os.path.isdir(a.copia):
            ap.error(f"--copia: {a.copia!r} no existe o no es una carpeta")
        raiz = os.path.abspath(a.copia)
    fiscal = leer_tabla_fiscal(TABLA_FISCAL)
    actual = leer_paquete_actual(raiz, fiscal["conceptos"])
    oferta = leer_oferta(a.oferta, fiscal["conceptos"])

    avisos = []
    año = dt.date.today().year
    if fiscal["año"] != año:
        avisos.append(f"AVISO: los datos fiscales son de {fiscal['año']} y estamos en {año}; el cálculo usa los de "
                      f"{fiscal['año']}. Actualiza la copia con `/actualizar` cuando haya una versión con los de {año}.")
    lado_actual, lado_oferta = calcular(actual, fiscal), calcular(oferta, fiscal)
    diferencia = None
    # Con el neto actual en 0 no hay porcentaje: el resumen lo dice sin llamarlo pendiente
    if lado_actual["neto_anual"] and lado_oferta["neto_anual"] is not None:
        diferencia = round((lado_oferta["neto_anual"] - lado_actual["neto_anual"]) / lado_actual["neto_anual"] * 100,
                           2)
    base = None
    if lado_actual["neto_anual"] is not None:
        centavos = base_equivalente(oferta, lado_actual["neto_anual"], fiscal)
        base = None if centavos is None else centavos / 100
    pendientes = ([f"Paquete actual: {n}" for n in lado_actual["pendientes"]]
                  + [f"Oferta: {n}" for n in lado_oferta["pendientes"]])
    res = {"script": f"herramientas/comparar_oferta.py v{VERSION}",
           "fiscal": {"año": fiscal["año"], "fuente": fiscal.get("fuente")},
           "avisos": avisos, "actual": para_la_salida(lado_actual), "oferta": para_la_salida(lado_oferta),
           "diferencia_porcentaje": diferencia, "base_equivalente": base, "pendientes": pendientes}
    if a.salida:
        try:
            with open(a.salida, "w", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        except OSError as e:
            error(f"{a.salida}: no se pudo escribir la salida ({e.strerror}); usa un archivo del directorio temporal.")
    print(resumen(res))
    sys.exit(1 if pendientes else 0)


if __name__ == "__main__":
    main()
