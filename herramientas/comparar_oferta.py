#!/usr/bin/env python3
"""JobFinderMX: compara una oferta contra el paquete actual del titular, en neto (canal Code, 08/EVAL-OFERTA).

Uso:
    python3 -I herramientas/comparar_oferta.py OFERTA.json [--salida archivo.json] [--copia CARPETA]

El paquete actual sale del bloque de 04/PREF-PAQUETE; la oferta, del archivo JSON que arma el agente con lo que dice
el titular, con la misma estructura, en el directorio temporal de la sesión. Los datos fiscales (tarifa anual del ISR
del art. 152, subsidio para el empleo, UMA, conceptos fiscales con sus topes, cuotas obreras del IMSS y prestaciones
de ley) salen de fiscal_mx.json, junto al script, también con --copia. Las ofertas se comparan en neto, con el ISR
anual y la cuota obrera del IMSS calculados; es la excepción a «Cómo comparar» de 04 (ADR 0015).

Cada componente tiene un tipo (efectivo, especie, reembolso, variable, temporal, de ley o descuento) y suma al neto
la parte de su monto que diga «cuánto cuenta» (0-100 %): por defecto todo, salvo un reembolso, que no tiene valor por
defecto y queda por decidir. El ISR y el IMSS van sobre lo que paga la empresa: de un reembolso, la parte que se usa;
de los demás, el monto completo. Un variable cuenta 0 en el escenario conservador y su monto típico en el de
referencia; de un rango, el punto más bajo. Un temporal va aparte, fuera de los totales. Un componente de ley con monto
"ley" vale el mínimo de la Ley Federal del Trabajo sobre el sueldo base: 15 días de aguinaldo, o el 25 % de los días de
vacaciones de su antigüedad (la que declara el bloque de 04; en la oferta, el primer año). Una oferta que no menciona
el aguinaldo o la prima vacacional los cuenta así, marcados «de ley, no confirmado». Un descuento cuenta siempre
completo y se resta del neto, después del ISR.

En cada escenario, el ingreso del año suma lo mensual (por 12) y lo anual. El concepto fiscal de cada componente, una
clave de «conceptos» de la tabla fiscal, decide su parte exenta del ISR: nada, todo, hasta un número de UMA diarias
o, en el fondo de ahorro, hasta un porcentaje del sueldo (los componentes con concepto «sueldo») con un tope en UMA
anuales. Cada tope vale para el concepto, y lo exento se reparte entre sus componentes según su monto. La previsión
social sujeta al tope general (LISR art. 93, penúltimo párrafo) queda exenta completa mientras el resto del ingreso,
exento o no, más ella no pase de 7 UMA anuales; si pasa, queda exento lo mayor entre una UMA anual y lo que le falte
al resto para llegar a las 7, sin pasar de su monto. Lo demás es ingreso gravado.

Su ISR es el de la tarifa anual sobre lo gravado menos el subsidio para el empleo de cada mes cuyo ingreso gravado no
pasa del límite del decreto, sin bajar de 0: el excedente del subsidio no se entrega. Los pagos anuales se suponen en
un solo mes. El salario base de cotización diario suma lo que integra cada concepto (el mensual entre 30, el anual
entre 365), sin pasar de su tope en UMA diarias; la cuota obrera anual son 365 días de las cuotas de la tabla, unas
sobre el salario base de cotización y otras sobre lo que pasa de un número de UMA diarias. El neto anual es el
ingreso menos el ISR, la cuota obrera y los descuentos, y el mensual, su doceava parte. La diferencia es la del neto
anual de la oferta frente al del paquete actual, en porcentaje, en cada escenario, y la base equivalente, el sueldo
base mensual bruto mínimo de la oferta, con lo demás igual, cuyo neto anual conservador alcanza al del paquete actual.

Si el bloque de 04 falta, está sin llenar o no cumple sus reglas, si la oferta no se puede leer o no las cumple, o si
falta la tabla fiscal o está mal formada, termina con código 2 sin calcular. Un monto «pendiente» no se toma como 0 ni
se estima: el lado que lo tiene queda sin total, salvo un variable, que el escenario de referencia omite, y un
temporal, que no entra en los totales. Lo que falta sale en dos listas: «por preguntar al reclutador» (lo de la
oferta) y «por decidir» (lo del paquete actual y cuánto cuenta un reembolso). Si alguna cambia el resultado, termina
con código 1; si no, con 0. Si el año de la tabla fiscal no es el actual, calcula igual y lo avisa en la primera línea
del resumen.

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

VERSION = "1.2"
TABLA_FISCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fiscal_mx.json")
TIPOS = ("efectivo", "especie", "reembolso", "variable", "temporal", "de_ley", "descuento")
# Cuánto cuenta cada tipo por defecto; None: sin valor por defecto. Los que no están no llevan el campo
CUENTA_POR_DEFECTO = {"efectivo": 100, "especie": 100, "reembolso": None, "variable": 100, "de_ley": 100}
# Los tipos sin concepto fiscal, que no entran en el ISR ni en el IMSS
SIN_CONCEPTO = {"temporal", "descuento"}
DE_LEY = {"aguinaldo": "Aguinaldo", "prima_vacacional": "Prima vacacional"}
PERIODICIDADES = {"mensual": 12, "anual": 1}
PAGO_UNICO = "unica"
COMUNES = {"nombre", "tipo", "periodicidad", "monto", "moneda", "fuente"}
PENDIENTE, LEY = "pendiente", "ley"
ESCENARIOS = ("conservador", "referencia")
NO_CONFIRMADO = "de ley, no confirmado"
PREGUNTA_DESCUENTOS = "¿Qué descuentos aplican (sindicato, comedor, transporte, otros)?"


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


def es_entero(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def es_texto(x):
    return isinstance(x, str) and bool(x.strip())


def es_rango(x):
    """Un rango [bajo, alto] de montos."""
    return isinstance(x, list) and len(x) == 2 and all(map(es_monto, x)) and x[0] <= x[1]


def campos_del_tipo(tipo):
    """Los campos obligatorios y los opcionales de un componente de ese tipo."""
    obligatorios = set(COMUNES)
    if tipo not in SIN_CONCEPTO:
        obligatorios.add("concepto")
    if tipo == "temporal":
        obligatorios.add("duracion")
    opcionales = ({"base"} if tipo == "efectivo" else set()) | ({"cuenta"} if tipo in CUENTA_POR_DEFECTO else set())
    return obligatorios, opcionales


def comprobar_componente(c, i, conceptos, mal, sin_llenar, es_actual):
    """Un componente, con las reglas de 04/PREF-PAQUETE y las de su tipo."""
    if not isinstance(c, dict):
        mal(f"el componente {i} debe ser un objeto.")
    nombre = c.get("nombre")
    if not es_texto(nombre):
        mal(f"el componente {i} no tiene nombre.")
    tipo = c.get("tipo")
    if tipo not in TIPOS:
        mal(f"«{nombre}»: tipo debe ser uno de {', '.join(TIPOS)}; dice {tipo!r}.")
    if tipo == "descuento" and "cuenta" in c:
        mal(f"«{nombre}»: un descuento cuenta siempre completo, aunque no se use lo que se cobra; no lleva cuenta.")
    obligatorios, opcionales = campos_del_tipo(tipo)
    extra = set(c) - obligatorios - opcionales
    if extra:
        mal(f"«{nombre}» tiene campos que no lleva un componente {tipo}: {', '.join(sorted(extra))}.")
    faltan = sorted(obligatorios - set(c))
    if faltan:
        mal(f"«{nombre}» no tiene {', '.join(faltan)}; cada componente lleva todos los campos de su tipo.")
    if c["monto"] is None:
        mal(sin_llenar)
    concepto = c.get("concepto")
    if tipo not in SIN_CONCEPTO and concepto not in conceptos:
        mal(f"«{nombre}»: concepto {concepto!r} no es un concepto fiscal de la lista; debe ser uno de "
            f"{', '.join(conceptos)} (04/PREF-PAQUETE, «Conceptos fiscales»).")
    if tipo == "de_ley" and concepto not in DE_LEY:
        mal(f"«{nombre}»: un componente de_ley es el aguinaldo o la prima vacacional; su concepto debe ser "
            f"\"aguinaldo\" o \"prima_vacacional\", y dice {concepto!r}.")
    if concepto == "ptu" and tipo != "variable":
        mal(f"«{nombre}»: la PTU depende de las utilidades de cada año; su tipo debe ser \"variable\".")
    periodicidades = ["anual"] if tipo == "de_ley" else [*PERIODICIDADES, *([PAGO_UNICO] if tipo == "temporal" else [])]
    if c["periodicidad"] not in periodicidades:
        mal(f"«{nombre}»: periodicidad de un componente {tipo} debe ser "
            f"{' o '.join(json.dumps(p) for p in periodicidades)}; dice {c['periodicidad']!r}.")
    m = c["monto"]
    rango = tipo == "variable" and not es_actual
    if not (es_monto(m) or m == PENDIENTE or (tipo == "de_ley" and m == LEY) or (rango and es_rango(m))):
        otro = {"de_ley": ", \"ley\" para el mínimo de ley"}.get(tipo, ", un rango [bajo, alto]" if rango else "")
        mal(f"«{nombre}»: monto debe ser un número en bruto, sin signos ni comas{otro} o \"pendiente\"; dice {m!r}.")
    if c["moneda"] != "MXN":
        mal(f"«{nombre}»: moneda debe ser \"MXN\"; dice {c['moneda']!r}.")
    if not es_texto(c["fuente"]):
        mal(f"«{nombre}» no tiene fuente.")
    if tipo == "temporal" and not es_texto(c["duracion"]):
        mal(f"«{nombre}»: duracion dice cuánto dura el temporal, como \"12 meses\" o \"al firmar\".")
    if c.get("base", True) is not True:
        mal(f"«{nombre}»: base va solo en el sueldo base, como true; los demás componentes no llevan el campo.")
    if "cuenta" in c:
        q = c["cuenta"]
        if not (isinstance(q, dict) and set(q) == {"porcentaje", "motivo", "fuente"} and es_monto(q["porcentaje"])
                and q["porcentaje"] <= 100 and es_texto(q["motivo"]) and es_texto(q["fuente"])):
            mal(f"«{nombre}»: cuenta debe ser un objeto con porcentaje (de 0 a 100), motivo y fuente.")
        if es_actual and not re.search(r"\bPREF-U\d{2,}\b", q["fuente"]):
            mal(f"«{nombre}»: la fuente de cuánto cuenta debe citar la declaración del titular, PREF-U## "
                "(PREF-FUENTES).")


def comprobar_paquete(p, conceptos, mal, sin_llenar, es_actual):
    """Un paquete (el bloque de 04 o la oferta), comprobado con las reglas de 04/PREF-PAQUETE. conceptos: los de la
    tabla fiscal; mal: termina con el mensaje; sin_llenar: el mensaje de un monto en null. El bloque de 04 puede
    llevar «antiguedad_años»; la oferta, «sin_descuentos»."""
    clave = "antiguedad_años" if es_actual else "sin_descuentos"
    if not (isinstance(p, dict) and "componentes" in p and set(p) <= {"componentes", clave}
            and isinstance(p["componentes"], list)):
        mal(f'debe ser un objeto con la lista de componentes en "componentes" y, si hace falta, "{clave}".')
    componentes = p["componentes"]
    nombres = set()
    for i, c in enumerate(componentes, 1):
        comprobar_componente(c, i, conceptos, mal, sin_llenar, es_actual)
        if c["nombre"] in nombres:
            mal(f"el nombre «{c['nombre']}» se repite; cada componente lleva el suyo.")
        nombres.add(c["nombre"])
    bases = [c for c in componentes if c.get("base")]
    if len(bases) != 1:
        mal(f"debe tener un solo sueldo base (\"base\": true); tiene {len(bases)}.")
    if bases[0]["periodicidad"] != "mensual":
        mal(f"el sueldo base «{bases[0]['nombre']}» debe ser mensual.")
    if bases[0]["concepto"] != "sueldo":
        mal(f"el sueldo base «{bases[0]['nombre']}» debe llevar el concepto \"sueldo\".")
    if es_actual:
        if "antiguedad_años" in p and not es_entero(p["antiguedad_años"]):
            mal("antiguedad_años son los años de servicio cumplidos en el empleo actual, un entero desde 0.")
        prima = any(c["tipo"] == "de_ley" and c["concepto"] == "prima_vacacional" and c["monto"] == LEY
                    for c in componentes)
        if prima and "antiguedad_años" not in p:
            mal("la prima vacacional de ley sigue los días de vacaciones de la antigüedad; anota en "
                "\"antiguedad_años\" los años de servicio cumplidos que declare el titular.")
    elif "sin_descuentos" in p:
        if p["sin_descuentos"] is not True:
            mal("sin_descuentos va solo cuando el reclutador confirmó que no hay descuentos, como true.")
        if any(c["tipo"] == "descuento" for c in componentes):
            mal("dice sin_descuentos y trae descuentos; quita uno de los dos.")
    return p


def leer_paquete_actual(raiz, conceptos):
    """El bloque de 04/PREF-PAQUETE de la copia en raiz, o código 2 si falta o no sirve."""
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
                                                "actual con lo que diga el titular, como dice 08/EVAL-OFERTA.", True)


def leer_oferta(ruta, conceptos):
    """La oferta, con las reglas del bloque de 04/PREF-PAQUETE, o código 2 si no sirve."""
    try:
        with open(ruta, encoding="utf-8") as f:
            p = json.load(f)
    except OSError as e:
        error(f"{ruta}: no se pudo leer el archivo de la oferta ({e.strerror}).")
    except ValueError as e:
        error(f"{ruta}: la oferta no es JSON válido ({e}).")
    return comprobar_paquete(p, conceptos, lambda m: error(f"{ruta}, oferta: {m}"),
                             "un monto está en null; lo que la oferta no aclara va como \"pendiente\".", False)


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
        bien = (isinstance(conceptos, dict) and "sueldo" in conceptos and set(DE_LEY) <= set(conceptos)
                and all(regla_bien(c) for c in conceptos.values())
                and es_monto(tope["veces_uma_anual"]) and es_monto(tope["minimo_uma_anual"])
                and all(es_monto(imss[c]) and imss[c] > 0 for c in ("dias_por_mes", "dias_del_año"))
                and es_monto(imss["tope_sbc_uma_diarias"]) and isinstance(imss["cuotas"], list)
                and all(es_monto(q["porcentaje"]) and es_monto(q.get("sobre_excedente_uma_diarias", 0))
                        for q in imss["cuotas"]))
    except (KeyError, TypeError, AttributeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le faltan los conceptos fiscales (con \"sueldo\", \"aguinaldo\" y "
            "\"prima_vacacional\"), sus reglas de exención y de integración, el tope de previsión social o las cuotas "
            "obreras del IMSS")
    try:
        ley = t["prestaciones_ley"]
        vacaciones = ley["vacaciones"]
        bien = (es_monto(ley["dias_por_mes"]) and ley["dias_por_mes"] > 0 and es_monto(ley["aguinaldo_dias"])
                and es_monto(ley["prima_vacacional_porcentaje"]) and isinstance(vacaciones, list) and vacaciones
                and vacaciones[0]["desde_año"] == 1
                and all(es_entero(v["desde_año"]) and es_monto(v["dias"]) for v in vacaciones)
                and all(a["desde_año"] < b["desde_año"] for a, b in zip(vacaciones, vacaciones[1:])))
    except (KeyError, TypeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le faltan las prestaciones de ley (días de aguinaldo, porcentaje de la "
            "prima vacacional y días de vacaciones por antigüedad, desde el primer año)")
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


def completar_de_ley(oferta):
    """Agrega a la oferta el aguinaldo y la prima vacacional que no menciona, en su mínimo de ley, marcados «de ley,
    no confirmado». Da los conceptos agregados."""
    componentes = oferta["componentes"]
    nombres = {c["nombre"] for c in componentes}
    faltan = [k for k in DE_LEY if not any(c.get("concepto") == k for c in componentes)]
    for concepto in faltan:
        nombre = f"{DE_LEY[concepto]} de ley"
        while nombre in nombres:
            nombre += " (no confirmado)"
        componentes.append({"nombre": nombre, "tipo": "de_ley", "concepto": concepto, "periodicidad": "anual",
                            "monto": LEY, "moneda": "MXN", "fuente": "La oferta no lo menciona: mínimo de ley",
                            "no_confirmado": True})
    return faltan


def monto_de_ley(concepto, base, ley, antiguedad):
    """El mínimo de ley de un aguinaldo o una prima vacacional, sobre el sueldo base mensual (LFT arts. 76, 80, 87 y
    89). antiguedad: los años de servicio cumplidos; menos de uno cuenta como el primer año."""
    diario = base / ley["dias_por_mes"]
    if concepto == "aguinaldo":
        return ley["aguinaldo_dias"] * diario
    dias = [v["dias"] for v in ley["vacaciones"] if v["desde_año"] <= max(antiguedad, 1)][-1]
    return ley["prima_vacacional_porcentaje"] / 100 * dias * diario


def preparar(componentes, fiscal, antiguedad):
    """Cada componente con su monto por periodo resuelto (el mínimo de ley, el punto bajo de un rango): en «periodo»,
    lo que cuenta (por cuánto cuenta); en «pagado», lo que paga la empresa, sobre lo que se calculan el ISR y el IMSS.
    En «faltan», lo que le falta para calcularlo: "monto", "cuenta" o "base" (de ley con el sueldo base
    pendiente)."""
    base = next(c["monto"] for c in componentes if c.get("base"))
    filas = []
    for c in componentes:
        m, faltan = c["monto"], []
        if m == PENDIENTE:
            m, faltan = None, ["monto"]
        elif m == LEY:
            m = None if base == PENDIENTE else monto_de_ley(c["concepto"], base, fiscal["prestaciones_ley"],
                                                            antiguedad)
            faltan = ["base"] if m is None else []
        elif isinstance(m, list):
            m = m[0]
        cuenta = c["cuenta"]["porcentaje"] if "cuenta" in c else CUENTA_POR_DEFECTO.get(c["tipo"], 100)
        if cuenta is None:
            faltan.append("cuenta")
        # Un reembolso solo se paga en la parte que se usa; lo demás se paga completo y paga ISR completo, aunque
        # el titular le dé menos valor
        valor = None if faltan else m * cuenta / 100
        filas.append({"nombre": c["nombre"], "tipo": c["tipo"], "concepto": c.get("concepto"),
                      "periodicidad": c["periodicidad"], "monto": c["monto"], "monto_usado": m, "cuenta": cuenta,
                      "periodo": valor, "pagado": valor if c["tipo"] == "reembolso" or valor is None else m,
                      "faltan": faltan,
                      **({"duracion": c["duracion"]} if "duracion" in c else {}),
                      **({"no_confirmado": True} if c.get("no_confirmado") else {})})
    return filas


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
           "imss_obrero_anual", "descuentos_anual", "no_cuenta_anual", "neto_anual", "neto_mensual")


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
        f["parte"] = f["periodo"] / (imss["dias_por_mes"] if f["periodicidad"] == "mensual" else imss["dias_del_año"])
    for f, diario in list(por_concepto(filas, integra)):
        f["sbc_diario"] = diario
    for f in filas:
        del f["parte"]
    sbc = min(sum(f["sbc_diario"] for f in filas), imss["tope_sbc_uma_diarias"] * uma["diaria"])
    cuota = sum(q["porcentaje"] / 100 * max(0.0, sbc - q.get("sobre_excedente_uma_diarias", 0) * uma["diaria"])
                for q in imss["cuotas"])
    return sbc, cuota * imss["dias_del_año"]


def escenario(filas, cual, fiscal):
    """El neto de un lado en el escenario conservador (variables en 0) o de referencia (con su monto típico). Sin
    totales (None) si falta algo que no sea el monto típico de un variable o un temporal; el variable sin monto
    típico se omite en la referencia y queda en «omite»."""
    vacio = {**dict.fromkeys(TOTALES), "componentes": [], "omite": []}
    if any(f["faltan"] and f["tipo"] not in ("variable", "temporal") for f in filas):
        return vacio
    calculo, omite = [], []
    for f in filas:
        if f["tipo"] in SIN_CONCEPTO:
            continue
        periodo, valor = f["pagado"], f["periodo"]
        if f["tipo"] == "variable" and cual == "conservador":
            periodo = valor = 0.0
        elif periodo is None:
            omite.append(f["nombre"])
            continue
        veces = PERIODICIDADES[f["periodicidad"]]
        calculo.append({"nombre": f["nombre"], "concepto": f["concepto"], "periodicidad": f["periodicidad"],
                        "periodo": periodo, "anual": periodo * veces, "cuenta_anual": valor * veces})
    exentar(calculo, fiscal)
    sbc, cuota_imss = integrar(calculo, fiscal)
    bruto, gravado = sum(f["anual"] for f in calculo), sum(f["gravado_anual"] for f in calculo)
    meses = meses_con_subsidio(calculo, fiscal["subsidio_empleo"]["limite_ingreso_mensual"])
    subsidio = meses * fiscal["uma"]["mensual"] * fiscal["subsidio_empleo"]["porcentaje_uma_mensual"] / 100
    tarifa = isr_de_tarifa(gravado, fiscal["isr_anual"]["tramos"])
    isr = max(0.0, tarifa - subsidio)
    descuentos = sum(f["periodo"] * PERIODICIDADES[f["periodicidad"]] for f in filas if f["tipo"] == "descuento")
    no_cuenta = bruto - sum(f["cuenta_anual"] for f in calculo)
    neto = bruto - isr - cuota_imss - descuentos - no_cuenta
    for f in calculo:
        del f["periodo"]
    return {"bruto_anual": bruto, "exento_anual": bruto - gravado, "gravado_anual": gravado, "isr_tarifa": tarifa,
            "meses_con_subsidio": meses, "subsidio_anual": subsidio, "isr_anual": isr, "sbc_diario": sbc,
            "imss_obrero_anual": cuota_imss, "descuentos_anual": descuentos, "no_cuenta_anual": no_cuenta,
            "neto_anual": neto,
            "neto_mensual": neto / 12, "componentes": calculo, "omite": omite}


def calcular(componentes, fiscal, antiguedad):
    """Un lado de la comparación: sus componentes, sus dos escenarios y los temporales, que van aparte."""
    filas = preparar(componentes, fiscal, antiguedad)
    lado = {e: escenario(filas, e, fiscal) for e in ESCENARIOS}
    lado["aparte"] = [{"nombre": f["nombre"], "monto": f["monto_usado"], "periodicidad": f["periodicidad"],
                       "duracion": f["duracion"]} for f in filas if f["tipo"] == "temporal"]
    lado["componentes"] = [{k: v for k, v in f.items() if k not in ("periodo", "pagado", "faltan")} for f in filas]
    lado["filas"] = filas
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
    """El sueldo base mensual bruto mínimo de la oferta, en centavos y con lo demás igual (lo de ley, que depende de
    la base, se mueve con ella), cuyo neto anual conservador alcanza objetivo; None si otro componente de la oferta
    deja ese escenario sin total. El neto crece con la base salvo donde un mes pierde el subsidio para el empleo al
    pasar su límite: ahí baja de golpe. Por eso la búsqueda va por zonas en que los meses con subsidio no cambian, de
    la base más baja a la más alta, y da la primera base que alcanza."""
    def lado(centavos):
        return escenario(preparar(con_base(oferta, centavos), fiscal, 1), "conservador", fiscal)

    if lado(0)["neto_anual"] is None:
        return None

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


def pendientes(lado, titulo, es_actual):
    """Lo que le falta a un lado, en las dos listas: (por preguntar, por decidir). Lo del paquete actual lo decide o lo
    averigua el titular, así que su lista por preguntar queda vacía; lo de la oferta lo pregunta al reclutador, salvo
    cuánto cuenta un reembolso."""
    preguntar, decidir = [], []
    for f in lado["filas"]:
        for falta in f["faltan"]:
            if falta == "base":
                continue
            if falta == "cuenta":
                texto = "cuánto cuenta, de 0 a 100 % (qué parte usarías)"
            elif f["tipo"] == "variable":
                texto = "su monto típico (sin él, el escenario de referencia lo omite)"
            elif f["tipo"] == "temporal":
                texto = "su monto en bruto (va aparte, fuera de los totales)"
            else:
                texto = "su monto en bruto"
            lista = decidir if es_actual or falta == "cuenta" else preguntar
            lista.append({"texto": f"{titulo}, «{f['nombre']}»: {texto}", "cambia_resultado": True})
    return preguntar, decidir


def pregunta_de_ley(conceptos):
    if len(conceptos) == 2:
        return "¿El aguinaldo y la prima vacacional son de ley o mayores?"
    return "¿El aguinaldo es de ley o mayor?" if conceptos == ["aguinaldo"] else "¿La prima vacacional es de ley o mayor?"


def asimetrias(actual, oferta):
    """Avisos de los componentes que, con el mismo nombre, cuentan un porcentaje distinto en cada lado."""
    def porcentajes(lado):
        return {c["nombre"].strip().casefold(): c for c in lado["componentes"] if c["cuenta"] is not None}

    a, o = porcentajes(actual), porcentajes(oferta)
    return [f"AVISO: «{a[n]['nombre']}» cuenta {a[n]['cuenta']:g} % en el paquete actual y {o[n]['cuenta']:g} % en la "
            "oferta; la comparación no es simétrica. Revisa con el titular si el mismo componente debe contar igual."
            for n in a if n in o and a[n]["cuenta"] != o[n]["cuenta"]]


def diferencia(actual, oferta):
    """La diferencia de la oferta en porcentaje, o None si falta un neto o el actual es 0."""
    if actual and oferta is not None:
        return round((oferta - actual) / actual * 100, 2)
    return None


def pesos(x):
    """Un monto como «$12,345.67», o «pendiente»."""
    return "pendiente" if x is None else f"${x:,.2f}"


PERIODOS = {"mensual": "al mes", "anual": "al año", PAGO_UNICO: "en un solo pago"}


def resumen(res):
    """El resumen en texto: primero los avisos, después los totales de cada lado en cada escenario, la diferencia, la
    base equivalente, lo que va aparte, lo de ley no confirmado y las dos listas de pendientes."""
    lineas = list(res["avisos"])
    lineas.append(f"Comparación en neto: ISR anual (art. 152) con subsidio para el empleo, exenciones por concepto "
                  f"fiscal, cuota obrera del IMSS y descuentos; datos fiscales de {res['fiscal']['año']}. Escenario "
                  "conservador: los variables en 0; de referencia: con su monto típico.")
    for clave, titulo in (("actual", "Paquete actual"), ("oferta", "Oferta")):
        for nombre in ESCENARIOS:
            e = res[clave][nombre]
            linea = f"{titulo}, {nombre}: neto mensual {pesos(e['neto_mensual'])} · neto anual {pesos(e['neto_anual'])}"
            if e["neto_anual"] is not None:
                linea += (f" (bruto anual {pesos(e['bruto_anual'])}, exento {pesos(e['exento_anual'])}, ISR anual "
                          f"{pesos(e['isr_anual'])}, IMSS anual {pesos(e['imss_obrero_anual'])}"
                          + (f", descuentos {pesos(e['descuentos_anual'])}" if e["descuentos_anual"] else "")
                          + (f", sin contar por cuánto cuenta {pesos(e['no_cuenta_anual'])}" if e["no_cuenta_anual"]
                             else "") + ")")
            if e["omite"]:
                linea += "; omite " + ", ".join(f"«{n}»" for n in e["omite"]) + ", sin monto típico"
            lineas.append(linea)
    partes = []
    for nombre in ESCENARIOS:
        d = res["diferencia_porcentaje"][nombre]
        if d is not None:
            partes.append(f"{nombre} {d:+.2f} %")
        elif res["actual"][nombre]["neto_anual"] == 0 and res["oferta"][nombre]["neto_anual"] is not None:
            partes.append(f"{nombre}: no se calcula, el neto del paquete actual es $0.00")
        else:
            partes.append(f"{nombre} pendiente")
    lineas.append("Diferencia de la oferta: " + " · ".join(partes))
    lineas.append("Base equivalente (sueldo base mensual bruto de la oferta que iguala el neto anual actual, en el "
                  "escenario conservador): " + pesos(res["base_equivalente"]))
    aparte = [f"{titulo}, «{t['nombre']}»: {pesos(t['monto'])} {PERIODOS[t['periodicidad']]}, duración: {t['duracion']}"
              for clave, titulo in (("actual", "Paquete actual"), ("oferta", "Oferta")) for t in res[clave]["aparte"]]
    if aparte:
        lineas.append("Aparte, fuera de los totales (en bruto): " + "; ".join(aparte) + ".")
    de_ley = [c for c in res["oferta"]["componentes"] if c.get("no_confirmado")]
    if de_ley:
        lineas.append(f"Oferta, {NO_CONFIRMADO} (no los menciona; cuentan su mínimo de ley): "
                      + "; ".join(f"«{c['nombre']}» {pesos(c['monto_usado'])} al año" for c in de_ley) + ".")
    if res["por_preguntar"]:
        lineas.append("Por preguntar al reclutador: " + "; ".join(p["texto"] for p in res["por_preguntar"]))
    if res["por_decidir"]:
        lineas.append("Por decidir: " + "; ".join(p["texto"] for p in res["por_decidir"]))
    return "\n".join(lineas)


def para_la_salida(lado):
    """El lado como va a la salida: sin las filas de trabajo y con los montos redondeados al centavo."""
    del lado["filas"]
    for nombre in ESCENARIOS:
        e = lado[nombre]
        for c in TOTALES:
            if e[c] is not None:
                e[c] = round(e[c], 2)
        for f in e["componentes"]:
            for c in ("anual", "cuenta_anual", "exento_anual", "gravado_anual", "sbc_diario"):
                f[c] = round(f[c], 2)
    for c in lado["componentes"]:
        if c["monto_usado"] is not None:
            c["monto_usado"] = round(c["monto_usado"], 2)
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
    no_confirmados = completar_de_ley(oferta)

    avisos = []
    año = dt.date.today().year
    if fiscal["año"] != año:
        avisos.append(f"AVISO: los datos fiscales son de {fiscal['año']} y estamos en {año}; el cálculo usa los de "
                      f"{fiscal['año']}. Actualiza la copia con `/actualizar` cuando haya una versión con los de {año}.")
    # Las vacaciones del paquete actual siguen la antigüedad del titular; las de la oferta, el primer año
    lado_actual = calcular(actual["componentes"], fiscal, actual.get("antiguedad_años", 1))
    lado_oferta = calcular(oferta["componentes"], fiscal, 1)
    avisos += asimetrias(lado_actual, lado_oferta)
    sin_ley = [DE_LEY[k].lower() for k in DE_LEY if not any(c.get("concepto") == k for c in actual["componentes"])]
    if sin_ley:
        avisos.append(f"AVISO: el paquete actual no trae {' ni '.join(sin_ley)}, y la oferta sí los cuenta, al menos en "
                      "su mínimo de ley; si el titular los recibe, anótalos en el bloque de 04, con \"monto\": \"ley\" "
                      "si son de ley.")
    base = None
    neto_actual = lado_actual["conservador"]["neto_anual"]
    if neto_actual is not None:
        centavos = base_equivalente(oferta["componentes"], neto_actual, fiscal)
        base = None if centavos is None else centavos / 100
    _, decidir_actual = pendientes(lado_actual, "Paquete actual", True)
    por_preguntar, decidir_oferta = pendientes(lado_oferta, "Oferta", False)
    if not oferta.get("sin_descuentos") and not any(c["tipo"] == "descuento" for c in oferta["componentes"]):
        por_preguntar.append({"texto": PREGUNTA_DESCUENTOS, "cambia_resultado": True})
    if no_confirmados:
        por_preguntar.append({"texto": pregunta_de_ley(no_confirmados), "cambia_resultado": True})
    por_decidir = decidir_actual + decidir_oferta
    res = {"script": f"herramientas/comparar_oferta.py v{VERSION}",
           "fiscal": {"año": fiscal["año"], "fuente": fiscal.get("fuente")},
           "avisos": avisos,
           "diferencia_porcentaje": {e: diferencia(lado_actual[e]["neto_anual"], lado_oferta[e]["neto_anual"])
                                     for e in ESCENARIOS},
           "actual": para_la_salida(lado_actual), "oferta": para_la_salida(lado_oferta),
           "base_equivalente": base, "por_preguntar": por_preguntar, "por_decidir": por_decidir}
    if a.salida:
        try:
            with open(a.salida, "w", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        except OSError as e:
            error(f"{a.salida}: no se pudo escribir la salida ({e.strerror}); usa un archivo del directorio temporal.")
    print(resumen(res))
    sys.exit(1 if any(p["cambia_resultado"] for p in por_preguntar + por_decidir) else 0)


if __name__ == "__main__":
    main()
