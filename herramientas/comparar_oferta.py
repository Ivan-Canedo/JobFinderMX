#!/usr/bin/env python3
"""JobFinderMX: compara una oferta contra el paquete actual del titular y sus paquetes objetivo y mínimo, en neto
(canal Code, 08/EVAL-OFERTA).

Uso:
    python3 -I herramientas/comparar_oferta.py OFERTA.json [--salida archivo.json] [--copia CARPETA]
        [--objetivo MONTO --objetivo-base {base_mensual,neto_mensual,neto_anual,bruto_anual}]

El paquete actual sale del bloque de 04/PREF-PAQUETE, y los paquetes objetivo y mínimo, de los de 04/PREF-OBJETIVO y
04/PREF-MINIMO; la oferta, del archivo JSON que arma el agente con lo que dice el titular, con la misma estructura, en
el directorio temporal de la sesión. Los datos fiscales (tarifa anual del ISR del art. 152, subsidio para el empleo,
UMA, conceptos fiscales con sus topes, cuotas obreras del IMSS, prestaciones de ley, aportaciones patronales, tabla
anual del RESICO y la moneda y las zonas horarias de México) salen de fiscal_mx.json, junto al script, también con
--copia; la zona horaria y la moneda del titular, del bloque de 04/PREF-UBICACION. Las ofertas se comparan en neto,
con el ISR anual y la cuota obrera del IMSS calculados; es la excepción a «Cómo comparar» de 04 (ADR 0015).

Cada componente tiene un tipo (efectivo, especie, reembolso, seguro, variable, temporal, de ley, descuento o acciones)
y, salvo un seguro o unas acciones, suma al neto la parte de su monto que diga «cuánto cuenta» (0-100 %): por defecto
todo, salvo un reembolso, que no tiene valor por defecto y queda por decidir. El ISR y el IMSS van sobre lo que paga
la empresa: de un reembolso, la parte que se usa; de los demás, el monto completo. Un variable cuenta 0 en el escenario conservador
y su monto típico en el de referencia; de un rango, el punto más bajo. Un temporal va aparte, fuera de los totales.
Un componente de ley con monto "ley" vale el mínimo de la Ley Federal del Trabajo sobre el sueldo base: 15 días de
aguinaldo, o el 25 % de los días de vacaciones de su antigüedad (la que declara el bloque de 04; en la oferta, el
primer año). Una oferta que no menciona el aguinaldo o la prima vacacional los cuenta así, marcados «de ley, no
confirmado». Un descuento cuenta siempre completo y se resta del neto, después del ISR.

Un seguro no suma al neto ni entra en el ISR o el IMSS: se compara por su cobertura (suma asegurada, deducible,
coaseguro y a quiénes cubre), con los dos lados uno junto al otro, emparejados por su nombre, sin decidir cuál es
mejor. Un campo de cobertura "pendiente" queda en una de las listas sin cambiar el resultado. Si solo un lado tiene el
seguro, el otro resta de su neto, después del ISR, lo que diga la cotización privada del seguro (monto anual, fecha y
fuente); sin cotización, ese lado queda sin total. Un seguro del paquete actual que la oferta no menciona ni está en
«no_incluye» cuenta como ausente y se pregunta. En un paquete objetivo o mínimo, un seguro o unas acciones solo se
revisan por presencia.

Unas acciones tienen un subtipo: asignación en monto o en número (un plan con maduración de un año), plan con
maduración, opciones o plan de compra con descuento; lo que no encaja en ninguno va como "revisar", con un aviso, y no
se valora. Valen 0 en el escenario conservador y, en el de referencia, lo que madura en un año típico de su
calendario (lo asignado entre los años del calendario), al precio que traen, con fecha y fuente (en bolsa, el de
cierre), por el tipo de cambio, con fecha y fuente, sin proyecciones; unas opciones, el precio menos el de compra, sin
bajar de 0, por su número; un plan de compra, su descuento por la parte de la aportación máxima que diga «cuánto
cuenta», que no tiene valor por defecto. El valor al madurar de un plan o una asignación, y el descuento de un plan
de compra, pagan ISR como sueldo, sin integrar el salario base de cotización; el ISR de las opciones y de la venta no
se calcula. Un aviso lo dice, y otro, si no hay asignaciones nuevas cada año, el año en que termina el monto. Las de una
empresa privada van aparte, al precio que dice la empresa, fuera de todo total, como el periodo de espera de un plan
(lo que madura de golpe la primera vez, si tarda más que el intervalo que sigue) y las acciones sin madurar del
paquete actual, que se dan junto al bono de firma de la oferta.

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

Los paquetes objetivo y mínimo se calculan con las mismas reglas, con lo de ley que no mencionan en su mínimo y las
vacaciones del primer año. Una prestación suya con monto "cualquiera" no suma a su neto, con un aviso; cada una (lo
que no es el sueldo base ni de ley) se busca en la oferta por su nombre: la trae, no la incluye (su nombre está en
«no_incluye» de la oferta) o queda por preguntar. La base para el objetivo es la de la oferta cuyo neto anual
conservador alcanza al del paquete objetivo; un objetivo exacto (--objetivo y --objetivo-base) lo reemplaza en esa
comparación, en la base que dé el titular. La oferta queda bajo el mínimo si su neto anual conservador no llega al del
mínimo o si no incluye una de sus prestaciones, todas indispensables. Un paquete actual {"sin_paquete_actual": true}
da el valor total de la oferta, sin diferencia ni base equivalente.

Una oferta que no cumple la ley se calcula con lo que el titular de verdad recibiría, y el valor perdido sale junto a
los totales, sin restarse de ellos. La oferta puede decir en «no_da_de_ley» qué prestaciones de ley no da, que no se
cuentan; un efectivo con concepto «sueldo» puede ir «fuera_de_nomina» (en la oferta o en el paquete actual): llega
completo, sin ISR, sin cuota del IMSS y sin integrar el salario base de cotización; y «honorarios_como_empleo» calcula
el ISR con la tarifa de los sueldos, sin subsidio para el empleo, IMSS ni prestaciones de ley. El valor perdido suma las
prestaciones de ley que no da (todas, por honorarios) y las de la parte mensual fuera de nómina, en su mínimo de ley;
las aportaciones patronales de retiro, cesantía y vejez y vivienda que faltan, la diferencia entre las que tocarían con
todo en nómina y las que se pagan, en el escenario conservador (aportaciones_patronales de la tabla fiscal; la de
cesantía y vejez aplica a todo el salario base de cotización el porcentaje de su fila); y, por honorarios, el servicio
médico del IMSS por la cotización privada que dé el titular, que sin ella queda por decidir. Las aportaciones patronales
no entran en ningún total.

La oferta dice su relación: "asalariado" (un empleo; los honorarios que en la práctica son un empleo también) o
"independiente". Una oferta como independiente no trae prestaciones de ley ni valor perdido; su seguridad social
propia se resta del neto, después del ISR, por la cotización que dé el titular (monto anual, fecha y fuente), y sin
ella la oferta queda sin total. Con la situación fiscal del titular, que va solo en el archivo de la oferta, el ISR de
la oferta es el del Régimen Simplificado de Confianza (la tasa de la tabla anual del art. 113-F sobre todos sus
ingresos, sin deducciones) o el de la actividad profesional (la tarifa anual del art. 152 sobre los ingresos menos las
deducciones anuales estimadas que dé el titular), sin subsidio para el empleo ni cuota obrera del IMSS. Sin situación
fiscal, o en actividad profesional sin deducciones, toda la comparación va en bruto: ningún lado resta ISR ni IMSS.
El IVA no se calcula. Si la zona horaria o la moneda de 04/PREF-UBICACION no son de México («residencia» de la tabla
fiscal), toda la comparación va en bruto, sin la parte fiscal, sin suponer prestaciones de ley y sin valor perdido.

Si un bloque de 04 falta, está sin llenar o no cumple sus reglas, si --objetivo no es válido, si la oferta no se
puede leer o no las cumple, o si falta la tabla fiscal o está mal formada, termina con código 2 sin calcular. Un monto
«pendiente» no se toma como 0 ni se estima: el lado que lo tiene queda sin total, salvo un variable, que el escenario
de referencia omite, como unas acciones, y un temporal, que no entra en los totales. Lo que falta sale en dos listas:
«por preguntar al reclutador» (lo de la oferta, si trae las prestaciones del objetivo y del mínimo o los seguros del
paquete actual y si hay asignaciones nuevas de acciones cada año) y «por decidir» (lo del paquete actual, con sus
acciones sin madurar, cuánto cuenta un reembolso o un plan de compra, el precio de cierre de unas acciones, la
cotización de un seguro y, de un independiente, la de su seguridad social propia y su situación fiscal). Si alguna
cambia el resultado, termina con código 1; si no, con 0. Si el año de la tabla fiscal no es el actual, calcula igual y
lo avisa en la primera línea del resumen.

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

VERSION = "1.7"
TABLA_FISCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fiscal_mx.json")
TIPOS = ("efectivo", "especie", "reembolso", "seguro", "variable", "temporal", "de_ley", "descuento", "acciones")
# Los subtipos de unas acciones. Lo que no encaja en ninguno va como "revisar" y no se valora
SUBTIPOS = ("asignacion_monto", "asignacion_numero", "maduracion", "opciones", "compra_con_descuento", "revisar")
# Los que maduran según un calendario; las asignaciones, en un año
PLANES = ("asignacion_monto", "asignacion_numero", "maduracion", "opciones")
# Las que maduran en un año, sin calendario
ASIGNACIONES = ("asignacion_monto", "asignacion_numero")
# Las que pagan ISR como sueldo: al madurar, o al comprarse con descuento
CON_ISR = (*ASIGNACIONES, "maduracion", "compra_con_descuento")
UN_AÑO = [{"mes": 12, "porcentaje": 100}]
EMPRESAS = ("en_bolsa", "privada")
# El valor al madurar de un plan con maduración o de una asignación paga ISR como sueldo y no integra el salario
# base de cotización (ADR 0015). No es un concepto fiscal de la tabla: el titular no lo escribe
REGLA_ACCIONES = {"exento_isr": "nada", "tope_prevision_social": False, "sbc": "no_integra"}
# Los componentes de un paquete objetivo o mínimo que solo se revisan por presencia
SOLO_PRESENCIA = ("seguro", "acciones")
# Cuánto cuenta cada tipo por defecto; None: sin valor por defecto. Los que no están no llevan el campo
CUENTA_POR_DEFECTO = {"efectivo": 100, "especie": 100, "reembolso": None, "variable": 100, "de_ley": 100}
# El costo de no tener un seguro que el otro lado tiene: no lo escribe nadie, lo agrega la herramienta con su
# cotización y se resta del neto como un descuento
COSTO_SEGURO = "costo_seguro"
# La seguridad social propia de un independiente: también la agrega la herramienta, con su cotización
SEGURIDAD_SOCIAL = "seguridad_social_propia"
# Los tipos sin concepto fiscal, que no entran en el ISR ni en el IMSS
SIN_CONCEPTO = {"temporal", "descuento", "seguro", COSTO_SEGURO, SEGURIDAD_SOCIAL}
# Los costos que agrega la herramienta: no son pendientes de un componente, sino de su cotización
AGREGADOS = {COSTO_SEGURO, SEGURIDAD_SOCIAL}
RELACIONES = ("asalariado", "independiente")
REGIMENES = ("resico", "actividad_profesional")
# Cómo se calcula el ISR de un lado: como sueldo (con el IMSS), en bruto (sin impuestos), en RESICO o en actividad
# profesional con las deducciones del titular
ASALARIADO, BRUTO = {"calculo": "asalariado"}, {"calculo": "bruto"}
# Los campos de cobertura de un seguro, como se nombran en el resumen, y a quiénes puede cubrir
COBERTURA = {"suma_asegurada": "suma asegurada", "deducible": "deducible", "coaseguro": "coaseguro",
             "cubre": "a quiénes cubre"}
QUIENES = ("titular", "pareja", "hijos", "padres")
DE_LEY = {"aguinaldo": "Aguinaldo", "prima_vacacional": "Prima vacacional"}
PERIODICIDADES = {"mensual": 12, "anual": 1}
PAGO_UNICO = "unica"
COMUNES = {"nombre", "tipo", "periodicidad", "monto", "moneda", "fuente"}
PENDIENTE, LEY, CUALQUIERA = "pendiente", "ley", "cualquiera"
# Los paquetes que declara el titular en 04/PREF-COMPENSACION
DECLARADOS = ("objetivo", "minimo")
# Los campos que cada clase de paquete puede llevar junto a "componentes"
CLAVES = {"actual": {"antiguedad_años"},
          "oferta": {"relacion", "sin_descuentos", "no_incluye", "no_da_de_ley", "honorarios_como_empleo",
                     "cotizacion_servicio_medico", "situacion_fiscal", "cotizacion_seguridad_social"},
          "objetivo": set(), "minimo": set()}
# Un efectivo que se paga fuera de nómina: sin ISR, sin cuota del IMSS y sin integrar el salario base de cotización
FUERA = "fuera_de_nomina"
# Cada bloque de 04: (sección, nombre en los mensajes, cómo se llena)
BLOQUES = {
    "actual": ("PREF-PAQUETE", "paquete actual", "anota el paquete actual con lo que diga el titular, como dice "
               "08/EVAL-OFERTA, o, si no tiene empleo, escribe {\"sin_paquete_actual\": true}"),
    "objetivo": ("PREF-OBJETIVO", "paquete objetivo", "anota el paquete objetivo con lo que diga el titular "
                 "(`/configurar`, paso 4), o da un objetivo exacto con --objetivo y --objetivo-base"),
    "minimo": ("PREF-MINIMO", "paquete mínimo", "anota el paquete mínimo con lo que diga el titular (`/configurar`, "
               "paso 4)"),
}
BASES_OBJETIVO = ("base_mensual", "neto_mensual", "neto_anual", "bruto_anual")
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


def campos_del_tipo(tipo, clase):
    """Los campos obligatorios y los opcionales de un componente de ese tipo. Un seguro no lleva monto ni
    periodicidad: se compara por su cobertura. En un paquete objetivo o mínimo, un seguro o unas acciones solo se
    revisan por presencia; unas acciones del paquete actual o de la oferta llevan los campos de su subtipo
    (campos_de_acciones)."""
    if tipo in SOLO_PRESENCIA and clase in DECLARADOS:
        return {"nombre", "tipo", "fuente"}, set()
    if tipo == "seguro":
        return {"nombre", "tipo", "moneda", "fuente", *COBERTURA}, {"cotizacion"}
    obligatorios = set(COMUNES)
    if tipo not in SIN_CONCEPTO:
        obligatorios.add("concepto")
    if tipo == "temporal":
        obligatorios.add("duracion")
    opcionales = ({"base"} if tipo == "efectivo" else set()) | ({"cuenta"} if tipo in CUENTA_POR_DEFECTO else set())
    if tipo == "efectivo" and clase not in DECLARADOS:
        opcionales.add(FUERA)
    return obligatorios, opcionales


def comprobar_componente(c, i, conceptos, mal, sin_llenar, clase, moneda):
    """Un componente, con las reglas de 04/PREF-PAQUETE y las de su tipo. clase: "actual", "oferta", "objetivo" o
    "minimo"; moneda: la de 04/PREF-UBICACION."""
    if not isinstance(c, dict):
        mal(f"el componente {i} debe ser un objeto.")
    nombre = c.get("nombre")
    if not es_texto(nombre):
        mal(f"el componente {i} no tiene nombre.")
    tipo = c.get("tipo")
    if tipo not in TIPOS:
        mal(f"«{nombre}»: tipo debe ser uno de {', '.join(TIPOS)}; dice {tipo!r}.")
    declarado = clase in DECLARADOS
    if declarado and tipo == "descuento":
        mal(f"«{nombre}»: un paquete objetivo o mínimo dice lo que el titular quiere recibir; no lleva descuentos.")
    if tipo == "descuento" and "cuenta" in c:
        mal(f"«{nombre}»: un descuento cuenta siempre completo, aunque no se use lo que se cobra; no lleva cuenta.")
    if declarado and FUERA in c:
        mal(f"«{nombre}»: un paquete objetivo o mínimo dice lo que el titular quiere recibir, en nómina; no lleva "
            f"{FUERA}.")
    if tipo == "acciones" and not declarado:
        comprobar_acciones(c, nombre, mal, sin_llenar, clase, moneda)
        return
    obligatorios, opcionales = campos_del_tipo(tipo, clase)
    extra = set(c) - obligatorios - opcionales
    if extra and tipo in SOLO_PRESENCIA and declarado:
        mal(f"«{nombre}»: en un paquete objetivo o mínimo, un componente {tipo} lleva solo nombre, tipo y fuente: "
            f"la herramienta revisa si la oferta lo trae, sin valorarlo ni decidir cuál es mejor; tiene "
            f"{', '.join(sorted(extra))}.")
    elif extra:
        mal(f"«{nombre}» tiene campos que no lleva un componente {tipo}: {', '.join(sorted(extra))}.")
    faltan = sorted(obligatorios - set(c))
    if faltan:
        mal(f"«{nombre}» no tiene {', '.join(faltan)}; cada componente lleva todos los campos de su tipo.")
    if tipo in SOLO_PRESENCIA:
        if not es_texto(c["fuente"]):
            mal(f"«{nombre}» no tiene fuente.")
        if tipo == "seguro" and not declarado:
            comprobar_seguro(c, nombre, mal, sin_llenar, clase, moneda)
        return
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
    rango = tipo == "variable" and clase == "oferta"
    # En un paquete objetivo o mínimo, una prestación que el titular quiere sin decir cuánto solo se revisa por
    # presencia; el sueldo base y lo de ley siempre tienen monto
    cualquiera = declarado and not c.get("base") and tipo != "de_ley"
    if declarado and m == PENDIENTE:
        mal(f"«{nombre}»: un paquete objetivo o mínimo lo declara el titular, así que no lleva montos \"pendiente\": "
            "lleva la cifra que diga o, si solo le importa que la oferta lo traiga, \"cualquiera\".")
    if not (es_monto(m) or (m == PENDIENTE and not declarado) or (tipo == "de_ley" and m == LEY)
            or (rango and es_rango(m)) or (cualquiera and m == CUALQUIERA)):
        otro = {"de_ley": ", \"ley\" para el mínimo de ley"}.get(tipo, ", un rango [bajo, alto]" if rango else "")
        otro += (", o \"cualquiera\" si solo importa que la oferta lo traiga" if cualquiera
                 else "" if declarado else " o \"pendiente\"")
        mal(f"«{nombre}»: monto debe ser un número en bruto, sin signos ni comas{otro}; dice {m!r}.")
    if c["moneda"] != moneda:
        mal(f"«{nombre}»: moneda debe ser {json.dumps(moneda)}, la de 04/PREF-UBICACION; dice {c['moneda']!r}.")
    if not es_texto(c["fuente"]):
        mal(f"«{nombre}» no tiene fuente.")
    if tipo == "temporal" and not es_texto(c["duracion"]):
        mal(f"«{nombre}»: duracion dice cuánto dura el temporal, como \"12 meses\" o \"al firmar\".")
    if c.get("base", True) is not True:
        mal(f"«{nombre}»: base va solo en el sueldo base, como true; los demás componentes no llevan el campo.")
    if FUERA in c and not (c[FUERA] is True and not c.get("base") and concepto == "sueldo"):
        mal(f"«{nombre}»: {FUERA} va como true en un efectivo con concepto \"sueldo\" que la empresa paga fuera de "
            "nómina; el sueldo base es lo que paga en nómina, y la parte fuera de nómina va en otro componente.")
    comprobar_cuenta(c, nombre, mal, clase)


def comprobar_cuenta(c, nombre, mal, clase):
    """Cuánto cuenta un componente, si lo lleva: porcentaje, motivo y fuente, que fuera de la oferta cita al
    titular."""
    if "cuenta" in c:
        q = c["cuenta"]
        if not (isinstance(q, dict) and set(q) == {"porcentaje", "motivo", "fuente"} and es_monto(q["porcentaje"])
                and q["porcentaje"] <= 100 and es_texto(q["motivo"]) and es_texto(q["fuente"])):
            mal(f"«{nombre}»: cuenta debe ser un objeto con porcentaje (de 0 a 100), motivo y fuente.")
        if clase != "oferta" and not re.search(r"\bPREF-U\d{2,}\b", q["fuente"]):
            mal(f"«{nombre}»: la fuente de cuánto cuenta debe citar la declaración del titular, PREF-U## "
                "(PREF-FUENTES).")


def campos_de_acciones(c, clase):
    """Los campos obligatorios y los opcionales de unas acciones de ese subtipo, en el paquete actual o la oferta."""
    sub = c["subtipo"]
    if sub == "revisar":
        return {"nombre", "tipo", "subtipo", "descripcion", "fuente"}, set()
    obligatorios = {"nombre", "tipo", "subtipo", "empresa", "moneda", "fuente"} | {
        "asignacion_monto": {"monto"}, "asignacion_numero": {"numero", "precio"}, "maduracion": {"calendario"},
        "opciones": {"numero", "precio", "precio_compra", "calendario"},
        "compra_con_descuento": {"monto", "descuento_porcentaje"}}[sub]
    opcionales = {"tipo_de_cambio"} | ({"numero", "precio", "monto"} if sub == "maduracion" else set())
    if sub == "compra_con_descuento":
        opcionales.add("cuenta")
    else:
        opcionales |= {"asignaciones_nuevas", *({"sin_madurar"} if clase == "actual" else set())}
    return obligatorios, opcionales


def comprobar_acciones(c, nombre, mal, sin_llenar, clase, moneda):
    """Unas acciones del paquete actual o de la oferta, con las reglas de su subtipo (04/PREF-PAQUETE, «Acciones»):
    sus montos y precios van en su moneda, con el tipo de cambio si no es la de 04/PREF-UBICACION."""
    sub = c.get("subtipo")
    if sub not in SUBTIPOS:
        mal(f"«{nombre}»: subtipo de unas acciones debe ser uno de {', '.join(SUBTIPOS)}; lo que no encaje en "
            f"ninguno va como \"revisar\", con su descripcion, y no se valora; dice {sub!r}.")
    if sub in ASIGNACIONES and "calendario" in c:
        mal(f"«{nombre}»: las asignaciones en monto o en número maduran en un año; no llevan calendario. Si maduran "
            "en varios años, son un plan con maduración (\"maduracion\").")
    if "sin_madurar" in c and clase != "actual":
        mal(f"«{nombre}»: sin_madurar va solo en el paquete actual: las acciones que el titular perdería al "
            "renunciar.")
    obligatorios, opcionales = campos_de_acciones(c, clase)
    extra = set(c) - obligatorios - opcionales
    if extra:
        mal(f"«{nombre}» tiene campos que no llevan unas acciones {sub}: {', '.join(sorted(extra))}.")
    faltan = sorted(obligatorios - set(c))
    if faltan:
        mal(f"«{nombre}» no tiene {', '.join(faltan)}; cada componente lleva todos los campos de su tipo.")
    if None in c.values():
        mal(sin_llenar)
    if not es_texto(c["fuente"]):
        mal(f"«{nombre}» no tiene fuente.")
    if sub == "revisar":
        if not es_texto(c["descripcion"]):
            mal(f"«{nombre}»: descripcion dice, con las palabras del titular o del reclutador, qué son estas acciones.")
        return
    if c["empresa"] not in EMPRESAS:
        mal(f"«{nombre}»: empresa es \"en_bolsa\" si sus acciones cotizan en una bolsa de valores, o \"privada\" si "
            f"no; dice {c['empresa']!r}.")
    m = c["moneda"]
    if not (isinstance(m, str) and re.fullmatch(r"[A-Z]{3}", m)):
        mal(f"«{nombre}»: moneda es la de sus precios y montos, en ISO 4217, de tres letras; dice {m!r}.")
    if m != moneda and "tipo_de_cambio" not in c:
        mal(f"«{nombre}»: sus precios van en {m}, que no es {moneda}, la de 04/PREF-UBICACION; lleva tipo_de_cambio: "
            f"cuántos {moneda} vale un {m}, con valor, fecha (AAAA-MM-DD) y fuente.")
    if m == moneda and "tipo_de_cambio" in c:
        mal(f"«{nombre}»: sus precios ya van en {moneda}, la de 04/PREF-UBICACION; no lleva tipo de cambio.")
    t = c.get("tipo_de_cambio")
    if t is not None and not (isinstance(t, dict) and set(t) == {"valor", "fecha", "fuente"} and es_monto(t["valor"])
                              and t["valor"] > 0 and es_fecha(t["fecha"]) and es_texto(t["fuente"])):
        mal(f"«{nombre}»: tipo_de_cambio es un objeto con valor (cuántos {moneda} vale un {m}), fecha (AAAA-MM-DD) y "
            "fuente.")
    if sub == "maduracion" and (("monto" in c) == ("numero" in c) or ("numero" in c) != ("precio" in c)):
        mal(f"«{nombre}»: un plan con maduración lleva \"numero\" y \"precio\" si se asignó en acciones, o solo "
            "\"monto\" si se asignó en dinero: numero o monto, no los dos.")
    for campo in ("numero", "monto", "precio_compra"):
        if campo in c and not (es_monto(c[campo]) or c[campo] == PENDIENTE):
            mal(f"«{nombre}»: {campo} debe ser un número, sin signos ni comas, o \"pendiente\"; dice {c[campo]!r}.")
    if "precio" in c and not (c["precio"] == PENDIENTE or (
            isinstance(c["precio"], dict) and set(c["precio"]) == {"monto", "fecha", "fuente"}
            and es_monto(c["precio"]["monto"]) and es_fecha(c["precio"]["fecha"]) and es_texto(c["precio"]["fuente"]))):
        cual = "el de cierre de la bolsa" if c["empresa"] == "en_bolsa" else "el que dice la empresa"
        mal(f"«{nombre}»: precio es el precio por acción en {m}, {cual}: un objeto con monto, fecha (AAAA-MM-DD) y "
            "fuente, sin proyecciones, o \"pendiente\".")
    d = c.get("descuento_porcentaje", 0)
    if not ((es_monto(d) and d <= 100) or d == PENDIENTE):
        mal(f"«{nombre}»: descuento_porcentaje es el descuento sobre el precio, de 0 a 100, o \"pendiente\"; dice "
            f"{d!r}.")
    cal = c.get("calendario", PENDIENTE)
    if not (cal == PENDIENTE or (
            isinstance(cal, list) and cal
            and all(isinstance(x, dict) and set(x) == {"mes", "porcentaje"} and es_entero(x["mes"]) and x["mes"] >= 1
                    and es_monto(x["porcentaje"]) and x["porcentaje"] > 0 for x in cal)
            and all(a["mes"] < b["mes"] for a, b in zip(cal, cal[1:]))
            and abs(sum(x["porcentaje"] for x in cal) - 100) < 0.01)):
        mal(f"«{nombre}»: calendario es la lista, en orden, de cada fecha en que madura una parte: el mes desde el "
            "inicio (\"mes\", desde 1) y el porcentaje de la asignación que madura (\"porcentaje\"), que suman 100; o "
            "\"pendiente\".")
    if "asignaciones_nuevas" in c and not isinstance(c["asignaciones_nuevas"], bool):
        mal(f"«{nombre}»: asignaciones_nuevas es true si hay asignaciones nuevas cada año, o false si no.")
    if "sin_madurar" in c and not es_monto(c["sin_madurar"]):
        mal(f"«{nombre}»: sin_madurar son las acciones que aún no maduran (en número; en un plan en monto, en dinero), "
            "una cifra sin signos ni comas.")
    comprobar_cuenta(c, nombre, mal, clase)


def comprobar_seguro(c, nombre, mal, sin_llenar, clase, moneda):
    """Un seguro del paquete actual o de la oferta: sus campos de cobertura y su cotización privada, si la tiene."""
    if None in (c["suma_asegurada"], c["deducible"], c["coaseguro"], c["cubre"]):
        mal(sin_llenar)
    for campo in ("suma_asegurada", "deducible"):
        if not (es_monto(c[campo]) or c[campo] == PENDIENTE):
            mal(f"«{nombre}»: {campo} debe ser un número en pesos, sin signos ni comas, o \"pendiente\"; dice "
                f"{c[campo]!r}.")
    q = c["coaseguro"]
    if not ((es_monto(q) and q <= 100) or q == PENDIENTE):
        mal(f"«{nombre}»: coaseguro es el porcentaje que paga el asegurado, de 0 a 100, o \"pendiente\"; dice {q!r}.")
    cubre = c["cubre"]
    if not (cubre == PENDIENTE or (isinstance(cubre, list) and cubre and all(x in QUIENES for x in cubre)
                                   and len(set(cubre)) == len(cubre))):
        mal(f"«{nombre}»: cubre es la lista de a quiénes cubre, sin repetir, de {', '.join(QUIENES)}, o "
            f"\"pendiente\"; dice {cubre!r}.")
    if c["moneda"] != moneda:
        mal(f"«{nombre}»: moneda debe ser {json.dumps(moneda)}, la de 04/PREF-UBICACION; dice {c['moneda']!r}.")
    if "cotizacion" in c:
        k = c["cotizacion"]
        if not es_cotizacion(k):
            mal(f"«{nombre}»: cotizacion es lo que costaría el seguro por cuenta del titular: un objeto con "
                "monto_anual (en pesos, desde 0), fecha (AAAA-MM-DD) y fuente.")
        if clase == "actual" and not re.search(r"\bPREF-U\d{2,}\b", k["fuente"]):
            mal(f"«{nombre}»: la fuente de la cotización debe citar la declaración del titular, PREF-U## "
                "(PREF-FUENTES).")


def es_cotizacion(k):
    """Una cotización privada: monto_anual (en pesos, desde 0), fecha (AAAA-MM-DD) y fuente."""
    return (isinstance(k, dict) and set(k) == {"monto_anual", "fecha", "fuente"} and es_monto(k["monto_anual"])
            and es_fecha(k["fecha"]) and es_texto(k["fuente"]))


def es_fecha(x):
    """Una fecha AAAA-MM-DD que existe."""
    if not (isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x)):
        return False
    try:
        dt.date.fromisoformat(x)
    except ValueError:
        return False
    return True


def llega(tiene, meta):
    """Si un monto llega a la meta, con medio centavo de tolerancia por el redondeo; None si falta alguno."""
    return None if None in (tiene, meta) else tiene >= meta - 0.005


def clave_de(nombre):
    """El nombre de un componente como se compara entre paquetes: sin mayúsculas ni espacios de sobra."""
    return nombre.strip().casefold()


def comprobar_paquete(p, conceptos, mal, sin_llenar, clase, moneda):
    """Un paquete, comprobado con las reglas de 04/PREF-PAQUETE. clase: "actual", "oferta", "objetivo" o "minimo";
    conceptos: los de la tabla fiscal; mal: termina con el mensaje; sin_llenar: el mensaje de un monto en null. Junto a
    "componentes", el paquete actual puede llevar «antiguedad_años», y la oferta, su «relacion», obligatoria, y los
    campos de CLAVES["oferta"]. El
    paquete actual de un titular sin empleo es {"sin_paquete_actual": true}, y da None."""
    if clase == "actual" and isinstance(p, dict) and "sin_paquete_actual" in p:
        if p != {"sin_paquete_actual": True}:
            mal("sin_paquete_actual va solo, como true, cuando el titular no tiene empleo; si lo tiene, el bloque "
                "lleva sus componentes.")
        return None
    claves = CLAVES[clase]
    if not (isinstance(p, dict) and "componentes" in p and set(p) <= {"componentes", *claves}
            and isinstance(p["componentes"], list)):
        mal('debe ser un objeto con la lista de componentes en "componentes"'
            + (" y, si hace falta, " + " o ".join(f'"{c}"' for c in sorted(claves)) if claves else "") + ".")
    componentes = p["componentes"]
    nombres = set()
    for i, c in enumerate(componentes, 1):
        comprobar_componente(c, i, conceptos, mal, sin_llenar, clase, moneda)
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
    if clase == "actual":
        if "antiguedad_años" in p and not es_entero(p["antiguedad_años"]):
            mal("antiguedad_años son los años de servicio cumplidos en el empleo actual, un entero desde 0.")
        prima = any(c["tipo"] == "de_ley" and c["concepto"] == "prima_vacacional" and c["monto"] == LEY
                    for c in componentes)
        if prima and "antiguedad_años" not in p:
            mal("la prima vacacional de ley sigue los días de vacaciones de la antigüedad; anota en "
                "\"antiguedad_años\" los años de servicio cumplidos que declare el titular.")
    if "sin_descuentos" in p:
        if p["sin_descuentos"] is not True:
            mal("sin_descuentos va solo cuando el reclutador confirmó que no hay descuentos, como true.")
        if any(c["tipo"] == "descuento" for c in componentes):
            mal("dice sin_descuentos y trae descuentos; quita uno de los dos.")
    if "no_incluye" in p:
        n = p["no_incluye"]
        if not (isinstance(n, list) and n and all(map(es_texto, n))):
            mal("no_incluye es la lista de los nombres de las prestaciones que el reclutador confirmó que la oferta no "
                "trae, como los lleva el paquete objetivo o el mínimo.")
        if {clave_de(x) for x in n} & {clave_de(c["nombre"]) for c in componentes}:
            mal("no_incluye nombra un componente que la oferta sí trae; quita uno de los dos.")
    comprobar_ley_no_cumplida(p, componentes, mal)
    if clase == "oferta":
        comprobar_relacion(p, componentes, mal)
    return p


def comprobar_relacion(p, componentes, mal):
    """La relación de la oferta, obligatoria, y lo que solo lleva una oferta como independiente: la situación fiscal
    del titular y la cotización de su seguridad social propia."""
    r = p.get("relacion")
    if r is None:
        mal("falta la relación: \"relacion\" es \"asalariado\" (un empleo en nómina, o por honorarios que en la "
            "práctica son un empleo) o \"independiente\" (un contrato por servicios profesionales, con factura); si el "
            "reclutador no lo aclaró, se le pregunta antes de comparar.")
    if r not in RELACIONES:
        mal(f"relacion debe ser {' o '.join(json.dumps(x) for x in RELACIONES)}; dice {r!r}.")
    if r != "independiente":
        for k in ("situacion_fiscal", "cotizacion_seguridad_social"):
            if k in p:
                mal(f"{k} va solo en una oferta como independiente: como asalariado, el ISR y el IMSS los calcula la "
                    "herramienta.")
        return
    if "no_da_de_ley" in p or "honorarios_como_empleo" in p or any(
            c["tipo"] == "de_ley" or FUERA in c for c in componentes):
        mal("una oferta como independiente no lleva componentes de_ley, no_da_de_ley, fuera_de_nomina ni "
            "honorarios_como_empleo: un independiente no tiene prestaciones de ley. Si en la práctica es un empleo "
            "pagado por honorarios, la relación es \"asalariado\", con honorarios_como_empleo.")
    if "situacion_fiscal" in p:
        s = p["situacion_fiscal"]
        if not (isinstance(s, dict) and s.get("regimen") in REGIMENES and set(s) <= {"regimen", "deducciones_anuales"}):
            mal("situacion_fiscal es un objeto con regimen, \"resico\" o \"actividad_profesional\", y, solo en "
                "actividad profesional, deducciones_anuales.")
        d = s.get("deducciones_anuales")
        if d is not None and not (s["regimen"] == "actividad_profesional" and isinstance(d, dict)
                                  and set(d) == {"monto_anual", "palabras", "fuente"} and es_monto(d["monto_anual"])
                                  and es_texto(d["palabras"]) and es_texto(d["fuente"])):
            mal("deducciones_anuales va solo en actividad profesional: las deducciones anuales estimadas que da el "
                "titular, un objeto con monto_anual (desde 0), palabras (lo que dijo, con sus palabras) y fuente.")
    if "cotizacion_seguridad_social" in p and not es_cotizacion(p["cotizacion_seguridad_social"]):
        mal("cotizacion_seguridad_social es lo que le costaría al titular su seguridad social por su cuenta: un objeto "
            "con monto_anual (desde 0), fecha (AAAA-MM-DD) y fuente.")


def comprobar_ley_no_cumplida(p, componentes, mal):
    """Lo que dice una oferta que no cumple la ley: las prestaciones de ley que no da y si paga por honorarios lo que
    en la práctica es un empleo, con la cotización del servicio médico del IMSS que pierde."""
    if "no_da_de_ley" in p:
        n = p["no_da_de_ley"]
        if not (isinstance(n, list) and n and all(x in DE_LEY for x in n) and len(set(n)) == len(n)):
            mal("no_da_de_ley es la lista, sin repetir, de las prestaciones de ley que el reclutador confirmó que la "
                f"oferta no da, por su concepto: {' o '.join(json.dumps(k) for k in DE_LEY)}.")
        if any(c.get("concepto") in n for c in componentes):
            mal("no_da_de_ley nombra una prestación de ley que la oferta sí trae; quita uno de los dos.")
    honorarios = "honorarios_como_empleo" in p
    if honorarios:
        if p["honorarios_como_empleo"] is not True:
            mal("honorarios_como_empleo va solo cuando la oferta paga por honorarios lo que en la práctica es un "
                "empleo, como true.")
        if "no_da_de_ley" in p or any(c["tipo"] == "de_ley" or FUERA in c for c in componentes):
            mal("una oferta por honorarios no lleva componentes de_ley, no_da_de_ley ni fuera_de_nomina: la "
                "herramienta cuenta todas las prestaciones de ley y la seguridad social en su valor perdido.")
    if "cotizacion_servicio_medico" in p:
        if not honorarios:
            mal("cotizacion_servicio_medico va solo con honorarios_como_empleo: con nómina, el titular conserva el "
                "servicio médico del IMSS.")
        if not es_cotizacion(p["cotizacion_servicio_medico"]):
            mal("cotizacion_servicio_medico es lo que le costaría al titular un servicio médico como el del IMSS por "
                "su cuenta: un objeto con monto_anual (en pesos, desde 0), fecha (AAAA-MM-DD) y fuente.")


def leer_modulo_04(raiz):
    """La ruta y el texto del 04 de la copia en raiz, o código 2 si no se puede leer."""
    ruta = os.path.join(raiz, "04_PREFERENCIAS_LABORALES.md")
    try:
        with open(ruta, encoding="utf-8") as f:
            return ruta, f.read()
    except OSError as e:
        error(f"{ruta}: no se pudo leer el módulo, de donde salen los paquetes actual, objetivo y mínimo "
              f"({e.strerror}).")


def leer_ubicacion(ruta, md):
    """La zona horaria y la moneda del bloque de 04/PREF-UBICACION: la zona es la de la residencia del titular
    (02 §2), y la moneda, la de los montos de los paquetes y la oferta. Código 2 si falta el bloque o está sin
    llenar."""
    def mal(mensaje):
        error(f"{ruta}, PREF-UBICACION: {mensaje}")

    bloque = bloque_json(seccion(md, "PREF-UBICACION", "##"))
    if bloque is None:
        mal("falta el bloque (```json) de región, zona horaria y moneda.")
    try:
        u = json.loads(bloque)
    except ValueError as e:
        mal(f"el bloque no es JSON válido ({e}).")
    if not (isinstance(u, dict) and es_texto(u.get("zona_horaria")) and isinstance(u.get("moneda"), str)
            and re.fullmatch(r"[A-Z]{3}", u["moneda"])):
        mal("el bloque está sin llenar: le falta la zona_horaria o la moneda (ISO 4217, de tres letras), que dicen si "
            "el titular reside en México y en qué moneda van los montos; llénalo con `/configurar`, paso 4.")
    return u["zona_horaria"], u["moneda"]


def leer_bloque(ruta, md, clase, conceptos, moneda):
    """El bloque de 04 de esa clase («actual», «objetivo» o «minimo»; ver BLOQUES), o código 2 si falta o no
    sirve."""
    nombre_seccion, que, como_llenar = BLOQUES[clase]
    bloque = bloque_json(seccion(md, nombre_seccion, "###"))
    if bloque is None:
        error(f"{ruta}: falta el bloque del {que} (```json) en la sección {nombre_seccion}, dentro de "
              "PREF-COMPENSACION.")

    def mal(mensaje):
        error(f"{ruta}, {nombre_seccion}: {mensaje}")

    try:
        p = json.loads(bloque)
    except ValueError as e:
        mal(f"el bloque no es JSON válido ({e}).")
    return comprobar_paquete(p, conceptos, mal, f"el bloque está sin llenar (un monto en null); {como_llenar}.",
                             clase, moneda)


def leer_oferta(ruta, conceptos, moneda):
    """La oferta, con las reglas del bloque de 04/PREF-PAQUETE, o código 2 si no sirve."""
    try:
        with open(ruta, encoding="utf-8") as f:
            p = json.load(f)
    except OSError as e:
        error(f"{ruta}: no se pudo leer el archivo de la oferta ({e.strerror}).")
    except ValueError as e:
        error(f"{ruta}: la oferta no es JSON válido ({e}).")
    return comprobar_paquete(p, conceptos, lambda m: error(f"{ruta}, oferta: {m}"),
                             "un monto está en null; lo que la oferta no aclara va como \"pendiente\".", "oferta",
                             moneda)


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
    try:
        patronales = t["aportaciones_patronales"]
        bien = (es_monto(patronales["salario_minimo"]["diario"]) and isinstance(patronales["ramas"], list)
                and patronales["ramas"] and all(rama_bien(r) for r in patronales["ramas"]))
    except (KeyError, TypeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le faltan las aportaciones patronales (salario mínimo diario y cada "
            "rama con su porcentaje o su tabla por salario, desde un salario mínimo)")
    try:
        residencia, resico = t["residencia"], t["resico"]["tramos_anuales"]
        bien = (isinstance(residencia["moneda"], str) and isinstance(residencia["zonas_horarias"], list)
                and residencia["zonas_horarias"] and all(map(es_texto, residencia["zonas_horarias"]))
                and isinstance(resico, list) and resico
                and all(es_monto(x["hasta"]) and es_monto(x["porcentaje"]) for x in resico)
                and all(a["hasta"] < b["hasta"] for a, b in zip(resico, resico[1:])))
    except (KeyError, TypeError):
        bien = False
    if not bien:
        mal("la tabla fiscal está mal formada: le faltan la residencia (la moneda y las zonas horarias de México) o la "
            "tabla anual del RESICO, con sus tramos en orden")
    return t


def rama_bien(r):
    """Una rama de las aportaciones patronales: un porcentaje del salario base de cotización, o una tabla por salario
    que empieza en un salario mínimo, sigue con topes en UMA diarias, en orden, y termina sin tope."""
    if not es_texto(r["rama"]):
        return False
    if "porcentaje" in r:
        return es_monto(r["porcentaje"])
    filas = r["por_salario"]
    if not (isinstance(filas, list) and len(filas) >= 2):
        return False
    topes = [f["hasta_uma_diarias"] for f in filas[1:]]
    return (es_monto(filas[0]["hasta_salarios_minimos"]) and all(es_monto(f["porcentaje"]) for f in filas)
            and topes[-1] is None and all(map(es_monto, topes[:-1])) and topes[:-1] == sorted(topes[:-1]))


def regla_bien(c):
    """Las reglas de un concepto fiscal de la tabla, con el vocabulario que entiende el cálculo."""
    e, sbc = c["exento_isr"], c["sbc"]
    exento = (e in ("nada", "todo") or (isinstance(e, dict) and (
        (set(e) == {"uma_diarias"} and es_monto(e["uma_diarias"]))
        or (set(e) == {"porcentaje_del_sueldo", "uma_anuales"} and all(map(es_monto, e.values()))))))
    integra = sbc in ("integra", "no_integra") or (
        isinstance(sbc, dict) and set(sbc) == {"porcentaje_uma_diaria"} and es_monto(sbc["porcentaje_uma_diaria"]))
    return exento and integra and isinstance(c["tope_prevision_social"], bool)


def completar_de_ley(paquete, es_oferta=True):
    """Agrega al paquete el aguinaldo y la prima vacacional que no menciona, en su mínimo de ley; en una oferta,
    marcados «de ley, no confirmado». Un paquete objetivo o mínimo los cuenta igual, porque la ley los da: con solo el
    sueldo base, el titular quiere las prestaciones de ley. Da los conceptos agregados."""
    componentes = paquete["componentes"]
    nombres = {c["nombre"] for c in componentes}
    faltan = [k for k in DE_LEY if not any(c.get("concepto") == k for c in componentes)
              and k not in paquete.get("no_da_de_ley", [])]
    for concepto in faltan:
        nombre = f"{DE_LEY[concepto]} de ley"
        while nombre in nombres:
            nombre += " (no confirmado)" if es_oferta else " (mínimo)"
        componentes.append({"nombre": nombre, "tipo": "de_ley", "concepto": concepto, "periodicidad": "anual",
                            "monto": LEY, "moneda": "MXN",
                            **({"fuente": "La oferta no lo menciona: mínimo de ley", "no_confirmado": True} if es_oferta
                               else {"fuente": "El paquete no lo menciona: mínimo de ley"})})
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
    # Un seguro se compara por su cobertura (comparar_seguros), fuera del neto
    for c in (c for c in componentes if c["tipo"] != "seguro"):
        if c["tipo"] == "acciones":
            if c["subtipo"] != "revisar":
                filas.append(fila_de_acciones(c))
            continue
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
                      **({"seguro": c["seguro"]} if "seguro" in c else {}),
                      **({"no_confirmado": True} if c.get("no_confirmado") else {}),
                      **({FUERA: True} if c.get(FUERA) else {}),
                      **({"honorarios": True} if c.get("honorarios") else {})})
    return filas


def valorar_acciones(c):
    """El valor de unas acciones en la moneda de 04, sin proyecciones: al precio que trae (en bolsa, el de cierre),
    por el tipo de cambio. Un plan vale en un año típico lo que madura en total entre los años de su calendario; una
    asignación madura en un año. Unas opciones valen el precio menos el de compra, sin bajar de 0, por su número; un
    plan de compra con descuento, el descuento por la parte de la aportación máxima que dice «cuánto cuenta». En
    «faltan», los datos "pendiente" (y "cuenta" si el plan de compra no la lleva); con alguno, el valor es None. El
    periodo de espera es el primer mes en que madura algo cuando pasa del intervalo entre las dos primeras fechas, y
    su monto, lo que madura ese mes."""
    sub, faltan = c["subtipo"], []
    tc = c.get("tipo_de_cambio", {}).get("valor", 1)

    def dato(campo):
        if c.get(campo) == PENDIENTE:
            faltan.append(campo)
            return None
        return c.get(campo)

    if sub == "compra_con_descuento":
        monto, descuento = dato("monto"), dato("descuento_porcentaje")
        if "cuenta" not in c:
            faltan.append("cuenta")
        anual = None if faltan else monto * tc * c["cuenta"]["porcentaje"] / 100 * descuento / 100
        return {"faltan": faltan, "valor_total": anual, "valor_anual": anual, "años": None, "espera": None,
                "sin_madurar": None}
    calendario = UN_AÑO if sub in ASIGNACIONES else dato("calendario")
    if "monto" in c:
        monto = dato("monto")
        unidad, total = None, None if monto is None else monto * tc
    else:
        numero, p = dato("numero"), dato("precio")
        p = None if p is None else p["monto"]
        if sub == "opciones":
            compra = dato("precio_compra")
            unidad = None if None in (p, compra) else max(0.0, p - compra) * tc
        else:
            unidad = None if p is None else p * tc
        total = None if None in (numero, unidad) else numero * unidad
    años = None if calendario is None else math.ceil(calendario[-1]["mes"] / 12)
    espera = None
    if calendario and len(calendario) >= 2 and calendario[0]["mes"] > calendario[1]["mes"] - calendario[0]["mes"]:
        espera = {"meses": calendario[0]["mes"],
                  "monto": None if total is None else total * calendario[0]["porcentaje"] / 100}
    sin_madurar = None
    if "sin_madurar" in c:
        # En un plan en monto, lo que no ha madurado va en dinero; en los demás, en número de acciones
        por = tc if "monto" in c else unidad
        sin_madurar = None if por is None else c["sin_madurar"] * por
    return {"faltan": faltan, "valor_total": total, "valor_anual": None if None in (total, años) else total / años,
            "años": años, "espera": espera, "sin_madurar": sin_madurar}


def fila_de_acciones(c):
    """La fila de preparar de unas acciones: anual, por su valor en un año típico. Las de un plan con maduración o
    una asignación, y el descuento de un plan de compra, llevan el concepto interno «acciones» (ISR como sueldo, sin
    integrar el salario base de cotización); las opciones, ninguno: no se calcula su ISR al ejercerlas."""
    v = valorar_acciones(c)
    cuenta = c["cuenta"]["porcentaje"] if "cuenta" in c else (None if c["subtipo"] == "compra_con_descuento" else 100)
    valor = None if v["faltan"] else v["valor_anual"]
    return {"nombre": c["nombre"], "tipo": "acciones", "subtipo": c["subtipo"], "empresa": c["empresa"],
            "concepto": "acciones" if c["subtipo"] in CON_ISR else None,
            "periodicidad": "anual", "monto": c.get("monto"), "monto_usado": v["valor_anual"], "cuenta": cuenta,
            "periodo": valor, "pagado": valor, "faltan": v["faltan"], "valoracion": v, "componente": c}


def isr_de_tarifa(gravado, tramos):
    """El ISR de la tarifa anual (art. 152): cuota fija más el porcentaje del excedente sobre el límite inferior."""
    tramo = None
    for t in tramos:
        if gravado >= t["limite_inferior"]:
            tramo = t
    if tramo is None:
        return 0.0
    return tramo["cuota_fija"] + (gravado - tramo["limite_inferior"]) * tramo["porcentaje"] / 100


TOTALES = ("bruto_anual", "fuera_de_nomina_anual", "exento_anual", "gravado_anual", "isr_tarifa", "subsidio_anual",
           "isr_anual", "sbc_diario", "imss_obrero_anual", "descuentos_anual", "costo_seguros_anual",
           "seguridad_social_anual", "no_cuenta_anual", "acciones_anual", "neto_anual", "neto_mensual")


def isr_resico(ingreso, tramos):
    """El ISR anual del RESICO de personas físicas (LISR art. 113-F): la tasa de la fila de los ingresos del año se
    aplica a todos ellos, sin deducciones. Da el ISR y la tasa; pasado el último tramo, que la ley no admite en el
    régimen, usa su tasa."""
    tasa = next((t["porcentaje"] for t in tramos if ingreso <= t["hasta"]), tramos[-1]["porcentaje"])
    return tasa / 100 * ingreso, tasa


def por_concepto(filas, repartir):
    """Aplica repartir(total del concepto, sus filas) a cada concepto, que da cuánto le toca a todo el concepto, y lo
    reparte entre sus filas según la parte de cada una en el total."""
    for concepto in {f["concepto"] for f in filas}:
        suyas = [f for f in filas if f["concepto"] == concepto]
        yield from ((f, repartir(suyas) * f["parte"] / sum(g["parte"] for g in suyas) if f["parte"] else 0.0)
                    for f in suyas)


def conceptos_con_acciones(fiscal):
    """Los conceptos fiscales de la tabla, más la regla interna de las acciones (REGLA_ACCIONES)."""
    return {**fiscal["conceptos"], "acciones": REGLA_ACCIONES}


def exentar(filas, fiscal):
    """La parte exenta del ISR de cada fila, en «exento_anual», con los topes de su concepto y el tope general de
    previsión social (LISR art. 93)."""
    conceptos, uma = conceptos_con_acciones(fiscal), fiscal["uma"]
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
    conceptos, uma, imss = conceptos_con_acciones(fiscal), fiscal["uma"], fiscal["imss_obrero"]

    def integra(suyas):
        diario, regla = sum(f["parte"] for f in suyas), conceptos[suyas[0]["concepto"]]["sbc"]
        if regla == "integra":
            return diario
        if regla == "no_integra":
            return 0.0
        return max(0.0, diario - regla["porcentaje_uma_diaria"] / 100 * uma["diaria"])

    for f in filas:
        # Lo que se paga sin alta en el IMSS, como unos honorarios, no integra
        f["parte"] = 0.0 if f.get("honorarios") else f["periodo"] / (
            imss["dias_por_mes"] if f["periodicidad"] == "mensual" else imss["dias_del_año"])
    for f, diario in list(por_concepto(filas, integra)):
        f["sbc_diario"] = diario
    for f in filas:
        del f["parte"]
    sbc = min(sum(f["sbc_diario"] for f in filas), imss["tope_sbc_uma_diarias"] * uma["diaria"])
    cuota = sum(q["porcentaje"] / 100 * max(0.0, sbc - q.get("sobre_excedente_uma_diarias", 0) * uma["diaria"])
                for q in imss["cuotas"])
    return sbc, cuota * imss["dias_del_año"]


def escenario(filas, cual, fiscal, regimen=ASALARIADO):
    """El neto de un lado en el escenario conservador (variables en 0) o de referencia (con su monto típico). Sin
    totales (None) si falta algo que no sea el monto típico de un variable o un temporal; el variable sin monto
    típico se omite en la referencia y queda en «omite». regimen: ASALARIADO (ISR como sueldo, con exenciones,
    subsidio y cuota obrera), BRUTO (sin impuestos), RESICO o actividad profesional con sus deducciones (sin
    exenciones, subsidio ni IMSS)."""
    vacio = {**dict.fromkeys(TOTALES), "componentes": [], "omite": []}
    if any(f["faltan"] and f["tipo"] not in ("variable", "temporal", "acciones") for f in filas):
        return vacio
    calculo, omite, fuera, sin_isr = [], [], [], []
    for f in filas:
        # Las acciones de una empresa privada van aparte, fuera de todo total
        if f["tipo"] in SIN_CONCEPTO or f.get("empresa") == "privada":
            continue
        periodo, valor = f["pagado"], f["periodo"]
        if f["tipo"] in ("variable", "acciones") and cual == "conservador":
            periodo = valor = 0.0
        elif periodo is None:
            omite.append(f["nombre"])
            continue
        veces = PERIODICIDADES[f["periodicidad"]]
        fila = {"nombre": f["nombre"], "concepto": f["concepto"], "periodicidad": f["periodicidad"],
                "periodo": periodo, "anual": periodo * veces, "cuenta_anual": valor * veces,
                **({"honorarios": True} if f.get("honorarios") else {}),
                **({"acciones": True} if f["tipo"] == "acciones" else {})}
        # Lo que se paga fuera de nómina llega completo: no entra en el ISR ni en el IMSS. Tampoco el valor de unas
        # opciones, cuyo ISR al ejercerlas no se calcula
        (fuera if f.get(FUERA) else sin_isr if f["tipo"] == "acciones" and f["concepto"] is None
         else calculo).append(fila)
    calc = regimen["calculo"]
    if calc == "asalariado":
        exentar(calculo, fiscal)
        sbc, cuota_imss = integrar(calculo, fiscal)
    else:
        # Sin exenciones de los sueldos ni cuota obrera; en bruto, nada paga ISR
        for f in calculo:
            f.update({"exento_anual": 0.0, "gravado_anual": 0.0 if calc == "bruto" else f["anual"], "sbc_diario": 0.0})
        sbc, cuota_imss = 0.0, 0.0
    bruto, gravado = sum(f["anual"] for f in calculo), sum(f["gravado_anual"] for f in calculo)
    exento = sum(f["exento_anual"] for f in calculo)
    meses, tasa_resico, tramos = 0, None, fiscal["isr_anual"]["tramos"]
    if calc == "asalariado":
        tarifa = isr_de_tarifa(gravado, tramos)
        # El subsidio para el empleo es de los sueldos (LISR art. 94, primer párrafo y fr. I), no de unos honorarios
        if not any(f.get("honorarios") for f in filas):
            meses = meses_con_subsidio(calculo, fiscal["subsidio_empleo"]["limite_ingreso_mensual"])
    elif calc == "resico":
        tarifa, tasa_resico = isr_resico(gravado, fiscal["resico"]["tramos_anuales"])
    elif calc == "actividad_profesional":
        # La utilidad: los ingresos menos las deducciones autorizadas (LISR art. 109), con la tarifa del art. 152
        tarifa = isr_de_tarifa(max(0.0, gravado - regimen["deducciones"]), tramos)
    else:
        tarifa = 0.0
    subsidio = meses * fiscal["uma"]["mensual"] * fiscal["subsidio_empleo"]["porcentaje_uma_mensual"] / 100
    isr = max(0.0, tarifa - subsidio)
    def restar(tipo):
        return sum(f["periodo"] * PERIODICIDADES[f["periodicidad"]] for f in filas if f["tipo"] == tipo)

    descuentos, seguros, seguridad = restar("descuento"), restar(COSTO_SEGURO), restar(SEGURIDAD_SOCIAL)
    fuera_anual = sum(f["anual"] for f in fuera)
    for f in fuera:
        f[FUERA] = True
    for f in fuera + sin_isr:
        f.update({"exento_anual": 0.0, "gravado_anual": 0.0, "sbc_diario": 0.0})
    bruto += fuera_anual + sum(f["anual"] for f in sin_isr)
    calculo += fuera + sin_isr
    acciones = sum(f["anual"] for f in calculo if f.get("acciones"))
    no_cuenta = bruto - sum(f["cuenta_anual"] for f in calculo)
    neto = bruto - isr - cuota_imss - descuentos - seguros - seguridad - no_cuenta
    for f in calculo:
        del f["periodo"]
        f.pop("honorarios", None)
    return {"bruto_anual": bruto, "fuera_de_nomina_anual": fuera_anual, "exento_anual": exento,
            "gravado_anual": gravado, "isr_tarifa": tarifa, "tasa_resico": tasa_resico,
            "meses_con_subsidio": meses, "subsidio_anual": subsidio, "isr_anual": isr, "sbc_diario": sbc,
            "imss_obrero_anual": cuota_imss, "descuentos_anual": descuentos, "costo_seguros_anual": seguros,
            "seguridad_social_anual": seguridad, "no_cuenta_anual": no_cuenta, "acciones_anual": acciones,
            "neto_anual": neto,
            "neto_mensual": neto / 12, "componentes": calculo, "omite": omite}


def calcular(componentes, fiscal, antiguedad, regimen=ASALARIADO):
    """Un lado de la comparación: sus componentes, sus dos escenarios y los temporales, que van aparte."""
    filas = preparar(componentes, fiscal, antiguedad)
    lado = {e: escenario(filas, e, fiscal, regimen) for e in ESCENARIOS}
    # Lo que aportan las acciones al neto de referencia: ese neto menos el mismo escenario sin ellas
    ref = lado["referencia"]
    sin = escenario([f for f in filas if f["tipo"] != "acciones"], "referencia", fiscal, regimen)["neto_anual"]
    ref["acciones_neto_anual"] = None if None in (ref["neto_anual"], sin) else ref["neto_anual"] - sin
    ref["acciones_parte_porcentaje"] = (round(ref["acciones_neto_anual"] / ref["neto_anual"] * 100, 2)
                                        if ref["acciones_anual"] and ref["neto_anual"] else None)
    lado["aparte"] = [{"nombre": f["nombre"], "monto": f["monto_usado"], "periodicidad": f["periodicidad"],
                       "duracion": f["duracion"]} for f in filas if f["tipo"] == "temporal"]
    acciones = [f for f in filas if f["tipo"] == "acciones"]
    # El periodo de espera de un plan en bolsa va aparte, como un temporal; el de una empresa privada, en su línea
    lado["aparte"] += [{"nombre": f"{f['nombre']}, periodo de espera", "monto": redondo(e["monto"]),
                        "periodicidad": PAGO_UNICO, "espera_meses": e["meses"],
                        "duracion": f"periodo de espera de {e['meses']} meses: no madura nada hasta que termine, y "
                                    "entonces madura esto de golpe (escenario de referencia)"}
                       for f in acciones if f["empresa"] == "en_bolsa" and (e := f["valoracion"]["espera"])]
    lado["acciones"] = [detalle_de_acciones(f) for f in acciones if f["empresa"] == "en_bolsa"]
    lado["acciones_privadas"] = [detalle_de_acciones(f) for f in acciones if f["empresa"] == "privada"]
    lado["revisar"] = [{"nombre": c["nombre"], "descripcion": c["descripcion"]} for c in componentes
                       if c["tipo"] == "acciones" and c["subtipo"] == "revisar"]
    lado["sin_madurar"] = sin_madurar(acciones)
    lado["componentes"] = [{k: v for k, v in f.items()
                            if k not in ("periodo", "pagado", "faltan", "honorarios", "valoracion", "componente")}
                           for f in filas]
    lado["filas"] = filas
    return lado


def redondo(x):
    return None if x is None else round(x, 2)


def detalle_de_acciones(f):
    """Unas acciones como van a la salida: su valor, de dónde sale y lo que les falta."""
    c, v = f["componente"], f["valoracion"]
    return {"nombre": c["nombre"], "subtipo": c["subtipo"], "empresa": c["empresa"], "moneda": c["moneda"],
            **{k: c[k] for k in ("numero", "monto", "precio", "precio_compra", "descuento_porcentaje", "calendario",
                                 "tipo_de_cambio", "asignaciones_nuevas") if k in c},
            "valor_total": redondo(v["valor_total"]), "valor_anual": redondo(v["valor_anual"]), "años": v["años"],
            "espera_meses": v["espera"] and v["espera"]["meses"], "faltan": v["faltan"]}


def sin_madurar(acciones):
    """Las acciones sin madurar de un paquete, que el titular perdería al renunciar, o None si ninguna lo dice. El
    total suma las de empresas en bolsa; las de una empresa privada van en la lista, fuera de él."""
    con = [f for f in acciones if "sin_madurar" in f["componente"]]
    if not con:
        return None
    lista = [{"nombre": f["nombre"], "empresa": f["empresa"], "monto": redondo(f["valoracion"]["sin_madurar"])}
             for f in con]
    en_bolsa = [x["monto"] for x in lista if x["empresa"] == "en_bolsa"]
    return {"total": None if not en_bolsa or None in en_bolsa else round(sum(en_bolsa), 2), "acciones": lista}


def aportaciones_patronales(sbc, fiscal):
    """Las aportaciones patronales del año de cada rama (retiro, cesantía y vejez y vivienda) sobre un salario base
    de cotización diario, ya con su tope. Una rama con tabla por salario aplica a todo el salario el porcentaje de su
    fila: la del salario mínimo si no pasa de él y, si pasa, la primera cuyo tope en UMA diarias alcanza."""
    p, uma = fiscal["aportaciones_patronales"], fiscal["uma"]["diaria"]

    def porcentaje(rama):
        if "porcentaje" in rama:
            return rama["porcentaje"]
        for fila in rama["por_salario"]:
            if "hasta_salarios_minimos" in fila:
                if llega(fila["hasta_salarios_minimos"] * p["salario_minimo"]["diario"], sbc):
                    return fila["porcentaje"]
            elif fila["hasta_uma_diarias"] is None or llega(fila["hasta_uma_diarias"] * uma, sbc):
                return fila["porcentaje"]

    return {r["rama"]: porcentaje(r) / 100 * sbc * fiscal["imss_obrero"]["dias_del_año"] for r in p["ramas"]}


def valor_perdido(paquete, fiscal, antiguedad):
    """Lo que el titular deja de recibir porque el paquete no cumple la ley, o None si la cumple: las prestaciones de
    ley que no da (todas, si paga por honorarios lo que es un empleo) y las de la parte fuera de nómina; las
    aportaciones patronales de retiro, cesantía y vejez y vivienda que faltan frente a lo que integraría el salario base
    de cotización con todo en nómina, en el escenario conservador; y, por honorarios, el servicio médico del IMSS, por
    su cotización privada. Nada de esto entra en los totales."""
    componentes = [c for c in paquete["componentes"] if c["tipo"] not in AGREGADOS]
    no_da, honorarios = paquete.get("no_da_de_ley", []), paquete.get("honorarios_como_empleo", False)
    fuera = [c for c in componentes if c.get(FUERA)]
    if not (no_da or honorarios or fuera):
        return None
    base = next(c["monto"] for c in componentes if c.get("base"))
    fuera_mensual = (None if any(c["monto"] == PENDIENTE for c in fuera)
                     else sum(c["monto"] for c in fuera if c["periodicidad"] == "mensual"))
    prestaciones = []
    for k in DE_LEY:
        if honorarios or k in no_da:
            motivo = "no_la_da"
            salario = None if base == PENDIENTE or fuera_mensual is None else base + fuera_mensual
        elif fuera_mensual != 0:
            motivo, salario = "fuera_de_nomina", fuera_mensual
        else:
            continue
        prestaciones.append({"concepto": k, "nombre": f"{DE_LEY[k]} de ley", "motivo": motivo,
                             "monto_anual": None if salario is None
                             else monto_de_ley(k, salario, fiscal["prestaciones_ley"], antiguedad)})
    # Lo legal: todo en nómina, con alta en el IMSS y con las prestaciones de ley que faltan
    legal = [{k: v for k, v in c.items() if k not in (FUERA, "honorarios")} for c in componentes] + [
        {"nombre": f"{p['nombre']} (valor perdido)", "tipo": "de_ley", "concepto": p["concepto"],
         "periodicidad": "anual", "monto": p["monto_anual"], "moneda": "MXN"}
        for p in prestaciones if p["monto_anual"] is not None]
    sbc = [escenario(preparar(c, fiscal, antiguedad), "conservador", fiscal)["sbc_diario"]
           for c in (componentes, legal)]
    if None in sbc or any(p["monto_anual"] is None for p in prestaciones):
        aportaciones = [{"rama": r["rama"], "monto_anual": None} for r in fiscal["aportaciones_patronales"]["ramas"]]
    else:
        pagadas, debidas = (aportaciones_patronales(x, fiscal) for x in sbc)
        aportaciones = [{"rama": r, "monto_anual": max(0.0, debidas[r] - pagadas[r])} for r in debidas]
    cot = paquete.get("cotizacion_servicio_medico")
    medico = {"monto_anual": cot and cot["monto_anual"], "cotizacion": cot} if honorarios else None
    montos = [x["monto_anual"] for x in prestaciones + aportaciones + ([medico] if medico else [])]
    for x in prestaciones + aportaciones:
        if x["monto_anual"] is not None:
            x["monto_anual"] = round(x["monto_anual"], 2)
    return {"prestaciones_de_ley": prestaciones, "aportaciones_patronales": aportaciones, "servicio_medico": medico,
            "total_anual": None if None in montos else round(sum(montos), 2)}


def avisos_de_la_ley(paquete, quien):
    """Los avisos, en lenguaje sencillo, de un paquete que paga una parte fuera de nómina o por honorarios lo que es un
    empleo; quien: "la oferta" o "el paquete actual"."""
    avisos = []
    consecuencias = ("no cuenta para la pensión, el pago de incapacidades, el crédito de vivienda ni la liquidación. "
                     "Lo que se deja de recibir sale en el valor perdido, sin restarse de los totales.")
    if any(c.get(FUERA) for c in paquete["componentes"]):
        avisos.append(f"AVISO: {quien} paga una parte fuera de nómina (nómina mixta). Esa parte no paga ISR ni cuota "
                      "del IMSS, por eso deja más neto, pero pagar así es ilegal, y lo que no se reporta "
                      + consecuencias)
    if paquete.get("honorarios_como_empleo"):
        avisos.append(f"AVISO: {quien} paga por honorarios lo que en la práctica es un empleo, sin prestaciones de ley "
                      "ni alta en el IMSS. El ISR se calcula con la tarifa de los sueldos, sin subsidio para el empleo "
                      "ni cuota del IMSS; lo que se paga sin alta "
                      + consecuencias)
    return avisos


def avisos_del_calculo(en_bruto, independiente, situacion, zona, moneda, en_mexico):
    """Los avisos, en lenguaje sencillo, de una comparación que va en bruto (fuera de México o con un independiente
    sin su situación fiscal) y de una oferta como independiente."""
    avisos = []
    if en_bruto == "fuera_de_mexico":
        avisos.append(f"AVISO: la zona horaria ({zona}) o la moneda ({moneda}) de 04/PREF-UBICACION no son de México, "
                      "así que la comparación va en bruto, sin la parte fiscal: la herramienta solo calcula el ISR y "
                      "las cuotas del IMSS de México, y no supone sus prestaciones de ley ni el valor perdido. Los "
                      "impuestos de tu país no se restan; compara componente por componente.")
    elif en_bruto:
        sin = ("en el régimen de actividad profesional, sin tus deducciones anuales estimadas" if situacion
               else "sin tu situación fiscal (RESICO, o actividad profesional con tus deducciones anuales estimadas)")
        avisos.append(f"AVISO: la oferta es como independiente, {sin}, así que la comparación va en bruto: ningún lado "
                      "resta ISR ni cuota del IMSS, y lo que te quedaría de cada uno puede ser muy distinto.")
    if independiente and not en_mexico:
        avisos.append("AVISO: como independiente, la oferta no trae prestaciones de ley; tu seguridad social propia se "
                      "resta como un descuento, por la cotización que des. Los impuestos sobre las ventas, como el "
                      "IVA, no se calculan: los montos de la oferta van sin ellos.")
    elif independiente:
        avisos.append("AVISO: como independiente, la oferta no trae aguinaldo, prima vacacional ni Seguro Social por "
                      "ley; tu seguridad social propia se resta como un descuento, por la cotización que des. El IVA "
                      "no se calcula: lo cobras aparte, sobre tus honorarios, y lo pagas al SAT, así que no es un "
                      "ingreso tuyo; los montos de la oferta van sin IVA.")
    return avisos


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


def base_equivalente(oferta, objetivo, fiscal, medida="neto_anual", regimen=ASALARIADO):
    """El sueldo base mensual bruto mínimo de la oferta, en centavos y con lo demás igual (lo de ley, que depende de
    la base, se mueve con ella), cuyo neto anual conservador (o, con medida, su bruto anual) alcanza objetivo; None si
    otro componente de la oferta deja ese escenario sin total. El neto crece con la base salvo donde un mes pierde el
    subsidio para el empleo al pasar su límite, o donde los ingresos pasan a un tramo del RESICO de tasa mayor: ahí
    baja de golpe. Por eso la búsqueda va por zonas en que los meses con subsidio y la tasa del RESICO no cambian, de
    la base más baja a la más alta, y da la primera base que alcanza."""
    ultima_tasa = fiscal["resico"]["tramos_anuales"][-1]["porcentaje"]

    def lado(centavos):
        return escenario(preparar(con_base(oferta, centavos), fiscal, 1), "conservador", fiscal, regimen)

    def zona(e):
        # Crece con la base: los meses con subsidio bajan y la tasa del RESICO sube
        return -e["meses_con_subsidio"], e["tasa_resico"] or 0

    def final(e):
        return not e["meses_con_subsidio"] and e["tasa_resico"] in (None, ultima_tasa)

    if lado(0)[medida] is None:
        return None

    def alcanza(centavos):
        return llega(lado(centavos)[medida], objetivo)

    hi = 100
    while not alcanza(hi) or not final(lado(hi)):
        hi *= 2
    inicio = 0
    while True:
        # La zona termina antes del primer centavo de la siguiente
        e = lado(inicio)
        fin = hi if final(e) else minimo_que_cumple(lambda c: zona(lado(c)) > zona(e), inicio, hi) - 1
        if alcanza(fin):
            return minimo_que_cumple(alcanza, inicio, fin)
        inicio = fin + 1


def pendientes(lado, titulo, del_titular):
    """Lo que le falta a un lado, en las dos listas: (por preguntar, por decidir). Lo de un paquete del titular (el
    actual, el objetivo o el mínimo) lo decide o lo averigua él, así que su lista por preguntar queda vacía; lo de la
    oferta lo pregunta al reclutador, salvo cuánto cuenta un reembolso."""
    preguntar, decidir = [], []
    for f in (f for f in lado["filas"] if f["tipo"] not in AGREGADOS):
        for falta in f["faltan"]:
            if falta == "base":
                continue
            if f["tipo"] == "acciones":
                # El precio de una empresa en bolsa no se le pregunta al reclutador: es el de cierre
                cierre = falta == "precio" and f["empresa"] == "en_bolsa"
                lista = decidir if del_titular or falta == "cuenta" or cierre else preguntar
                fuera = " (empresa privada, fuera de los totales)" if f["empresa"] == "privada" else ""
                lista.append({"texto": f"{titulo}, «{f['nombre']}»: {FALTA_EN_ACCIONES[falta]}{fuera}",
                              "cambia_resultado": f["empresa"] == "en_bolsa"})
                continue
            if falta == "cuenta":
                texto = "cuánto cuenta, de 0 a 100 % (qué parte usarías)"
            elif f["tipo"] == "variable":
                texto = "su monto típico (sin él, el escenario de referencia lo omite)"
            elif f["tipo"] == "temporal":
                texto = "su monto en bruto (va aparte, fuera de los totales)"
            else:
                texto = "su monto en bruto"
            lista = decidir if del_titular or falta == "cuenta" else preguntar
            lista.append({"texto": f"{titulo}, «{f['nombre']}»: {texto}", "cambia_resultado": True})
    return preguntar, decidir


FALTA_EN_ACCIONES = {
    "numero": "el número de acciones (sin él, el escenario de referencia las omite)",
    "monto": "su monto (sin él, el escenario de referencia las omite)",
    "precio": "su precio por acción, con fecha y fuente: en bolsa, el de cierre; en una empresa privada, el que dice "
              "la empresa",
    "precio_compra": "el precio de compra de las opciones (sin él, el escenario de referencia las omite)",
    "calendario": "su calendario de maduración: en qué meses madura qué parte (sin él, el escenario de referencia "
                  "las omite)",
    "descuento_porcentaje": "su porcentaje de descuento sobre el precio (sin él, el escenario de referencia lo omite)",
    "cuenta": "cuánto cuenta: qué parte de la aportación máxima aportarías, de 0 a 100 %",
}


def preguntas_de_acciones(paquete, titulo, del_titular):
    """De los planes de un paquete: si hay asignaciones nuevas cada año, si no lo dice, y, en el paquete actual,
    cuántas acciones no han madurado. No cambian las cifras. Da (por preguntar, por decidir)."""
    preguntar, decidir = [], []
    for c in (c for c in paquete["componentes"] if c["tipo"] == "acciones" and c.get("subtipo") in PLANES):
        if "asignaciones_nuevas" not in c:
            (decidir if del_titular else preguntar).append({
                "texto": f"{titulo}, «{c['nombre']}»: ¿hay asignaciones nuevas cada año? (no se supone: sin ellas, su "
                         "monto anual termina cuando madura lo asignado)", "cambia_resultado": False})
        if del_titular and "sin_madurar" not in c:
            decidir.append({"texto": f"{titulo}, «{c['nombre']}»: ¿cuántas acciones sin madurar tienes hoy? (las que "
                                     "perderías al renunciar; si el plan es en monto, en dinero)",
                            "cambia_resultado": False})
    return preguntar, decidir


def avisos_de_acciones(lado, quien, en_neto):
    """Los avisos, en lenguaje sencillo, de las acciones de un lado: lo que no encaja en un subtipo, cuándo termina
    un plan sin asignaciones nuevas y, en neto, qué ISR se calcula y cuál no. quien: «la oferta» o «el paquete
    actual»."""
    avisos = [f"AVISO: {quien}, «{x['nombre']}»: son acciones que no encajan en ningún subtipo ({x['descripcion']}); "
              "quedan para revisar con el titular y no se valoran." for x in lado["revisar"]]
    for x in lado["acciones"] + lado["acciones_privadas"]:
        if x["subtipo"] in PLANES and x.get("asignaciones_nuevas") is not True and x["años"]:
            avisos.append(f"AVISO: {quien}, «{x['nombre']}»: lo asignado madura en {x['años']} "
                          f"año{'s' if x['años'] > 1 else ''}; sin asignaciones nuevas, su monto anual en acciones "
                          f"termina en el año {x['años']}.")
    if en_neto and lado["acciones"] + lado["acciones_privadas"]:
        avisos.append(f"AVISO: {quien} trae acciones. El valor al madurar de un plan con maduración o de una "
                      "asignación, y el descuento de un plan de compra, se suman al ingreso gravado del año, en el "
                      "escenario de referencia: pagan ISR como sueldo y no integran el salario base de cotización, así "
                      "que no cambian la cuota del IMSS. No se calcula el ISR de las opciones al ejercerlas ni el de la "
                      "venta de las acciones: dependen de lo que hagas después.")
    return avisos


def pregunta_de_ley(conceptos):
    if len(conceptos) == 2:
        return "¿El aguinaldo y la prima vacacional son de ley o mayores?"
    return "¿El aguinaldo es de ley o mayor?" if conceptos == ["aguinaldo"] else "¿La prima vacacional es de ley o mayor?"


def asimetrias(actual, oferta):
    """Avisos de los componentes que, con el mismo nombre, cuentan un porcentaje distinto en cada lado."""
    def porcentajes(lado):
        return {clave_de(c["nombre"]): c for c in lado["componentes"] if c["cuenta"] is not None}

    a, o = porcentajes(actual), porcentajes(oferta)
    return [f"AVISO: «{a[n]['nombre']}» cuenta {a[n]['cuenta']:g} % en el paquete actual y {o[n]['cuenta']:g} % en la "
            "oferta; la comparación no es simétrica. Revisa con el titular si el mismo componente debe contar igual."
            for n in a if n in o and a[n]["cuenta"] != o[n]["cuenta"]]


def diferencia(actual, oferta):
    """La diferencia de la oferta en porcentaje, o None si falta un neto o el actual es 0."""
    if actual and oferta is not None:
        return round((oferta - actual) / actual * 100, 2)
    return None


def presencia(declarado, oferta):
    """Las prestaciones de un paquete objetivo o mínimo (lo que no es el sueldo base ni de ley, que la ley da), con lo
    que dice la oferta de cada una, por su nombre: "trae", "no_incluye" (el reclutador confirmó que no) o
    "sin_confirmar"."""
    trae = {clave_de(c["nombre"]) for c in oferta["componentes"]}
    no = {clave_de(n) for n in oferta.get("no_incluye", [])}
    return [{"nombre": c["nombre"], "con_monto": c["tipo"] not in SOLO_PRESENCIA and c["monto"] != CUALQUIERA,
             "en_la_oferta": "trae" if clave_de(c["nombre"]) in trae
             else "no_incluye" if clave_de(c["nombre"]) in no else "sin_confirmar"}
            for c in declarado["componentes"] if not c.get("base") and c["tipo"] != "de_ley"]


def lado_declarado(declarado, oferta, fiscal, modo):
    """Un paquete objetivo o mínimo calculado como un lado: sus prestaciones sin monto no suman al neto, solo se
    revisan por presencia; lo de ley que no menciona cuenta en su mínimo, salvo fuera de México; las vacaciones son
    las del primer año, porque es un empleo nuevo. modo: el de main, con el régimen de los paquetes del titular
    («lados»), el de la oferta y si aplica la ley mexicana («ley_mx»)."""
    prestaciones = presencia(declarado, oferta)
    con_monto = {"componentes": [c for c in declarado["componentes"]
                                 if c["tipo"] not in SOLO_PRESENCIA and c["monto"] != CUALQUIERA]}
    if modo["ley_mx"]:
        completar_de_ley(con_monto, es_oferta=False)
    lado = calcular(con_monto["componentes"], fiscal, 1, modo["lados"])
    lado["prestaciones"] = prestaciones
    return lado


def objetivo_de_04(objetivo, oferta, lado_oferta, fiscal, modo):
    """El paquete objetivo de 04 frente a la oferta: su neto, la base de la oferta que lo alcanza en el escenario
    conservador y si la oferta ya lo alcanza."""
    lado = lado_declarado(objetivo, oferta, fiscal, modo)
    meta, tiene = lado["conservador"]["neto_anual"], lado_oferta["conservador"]["neto_anual"]
    centavos = None if meta is None else base_equivalente(oferta["componentes"], meta, fiscal,
                                                          regimen=modo["oferta"])
    return {"origen": "04/PREF-OBJETIVO", **lado, "base_para_objetivo": None if centavos is None else centavos / 100,
            "alcanza": llega(tiene, meta)}


def objetivo_exacto(monto, en, oferta, lado_oferta, fiscal, modo):
    """Un objetivo dado al comparar, que reemplaza al de 04 en esa comparación, en la base que dice el titular: el
    sueldo base mensual bruto, el neto mensual o anual o el bruto anual, los tres últimos en el escenario
    conservador."""
    if en == "base_mensual":
        base = next(c["monto"] for c in oferta["componentes"] if c.get("base"))
        para, alcanza = monto, None if base == PENDIENTE else base >= monto
    else:
        medida = "bruto_anual" if en == "bruto_anual" else "neto_anual"
        meta, tiene = monto * 12 if en == "neto_mensual" else monto, lado_oferta["conservador"][medida]
        centavos = base_equivalente(oferta["componentes"], meta, fiscal, medida, modo["oferta"])
        para = None if centavos is None else centavos / 100
        alcanza = llega(tiene, meta)
    return {"origen": "comparación", "monto": monto, "en": en, "base_para_objetivo": para, "alcanza": alcanza}


def contra_el_minimo(minimo, oferta, lado_oferta, fiscal, modo):
    """El paquete mínimo frente a la oferta. La oferta queda bajo el mínimo si su neto anual conservador no llega al
    del mínimo o si el reclutador confirmó que no trae una de sus prestaciones, que son todas indispensables; queda
    sin decidir (None) si falta un neto o una prestación sin confirmar."""
    lado = lado_declarado(minimo, oferta, fiscal, modo)
    meta, tiene = lado["conservador"]["neto_anual"], lado_oferta["conservador"]["neto_anual"]
    cumple_neto = llega(tiene, meta)
    faltan = [x["nombre"] for x in lado["prestaciones"] if x["en_la_oferta"] == "no_incluye"]
    sin_confirmar = any(x["en_la_oferta"] == "sin_confirmar" for x in lado["prestaciones"])
    cumple = (False if cumple_neto is False or faltan else None if cumple_neto is None or sin_confirmar else True)
    return {**lado, "cumple_neto": cumple_neto, "cumple": cumple, "faltan": faltan}


def preguntas_de_presencia(minimo, objetivo, seguros):
    """Lo que hay que preguntarle al reclutador de las prestaciones del mínimo y del objetivo y de los seguros del
    paquete actual que la oferta no menciona, una vez por nombre, en ese orden."""
    vistas, preguntas = set(), []
    for lado, donde in ((minimo, "indispensable en el paquete mínimo"), (objetivo, "en el paquete objetivo"),
                        ({"prestaciones": seguros}, "lo tiene el paquete actual")):
        for x in (lado or {}).get("prestaciones", []):
            if x.get("en_la_oferta") == "sin_confirmar" and clave_de(x["nombre"]) not in vistas:
                vistas.add(clave_de(x["nombre"]))
                preguntas.append({"texto": f"¿La oferta incluye «{x['nombre']}»? ({donde})", "cambia_resultado": True})
    return preguntas


def cobertura(s):
    """Los campos de cobertura de un seguro, o None si ese lado no lo tiene."""
    return None if s is None else {k: s[k] for k in COBERTURA}


def comparar_seguros(actual, oferta):
    """Los seguros del paquete actual y de la oferta, emparejados por su nombre, con sus coberturas lado a lado y sin
    decidir cuál es mejor. Un seguro que solo tiene un lado cuesta, en el otro, lo que diga su cotización privada: lo
    agrega a los componentes de ese lado como un costo que se resta del neto, después del ISR, o como "pendiente" si
    no hay cotización. Un seguro del actual que la oferta no menciona ni está en «no_incluye» cuenta como ausente y
    queda por confirmar. Sin paquete actual (None), solo la cobertura de la oferta. Da (seguros, por preguntar, por
    decidir)."""
    def de(p):
        return {clave_de(c["nombre"]): c for c in p["componentes"] if c["tipo"] == "seguro"} if p else {}

    a, o = de(actual), de(oferta)
    for p, otro, donde in ((actual, o, "la oferta"), (oferta, a, "el paquete actual")):
        for c in (p or {"componentes": []})["componentes"]:
            if c["tipo"] != "seguro" and clave_de(c["nombre"]) in otro:
                error(f"«{c['nombre']}» es un seguro en {donde} y un componente {c['tipo']} en el otro lado; el mismo "
                      "componente lleva el mismo tipo en los dos para que la herramienta los empareje.")
    no = {clave_de(n) for n in oferta.get("no_incluye", [])}
    seguros, preguntar, decidir = [], [], []
    for k in [*a, *(k for k in o if k not in a)]:
        sa, so = a.get(k), o.get(k)
        nombre = (sa or so)["nombre"]
        fila = {"nombre": nombre, "actual": cobertura(sa), "oferta": cobertura(so)}
        for s, titulo, lista in ((sa, "Paquete actual", decidir), (so, "Oferta", preguntar)):
            lista += [{"texto": f"{titulo}, «{nombre}»: {que} (cobertura)", "cambia_resultado": False}
                      for campo, que in COBERTURA.items() if s and s[campo] == PENDIENTE]
        if actual is not None and not (sa and so):
            sin, tiene = ("oferta", sa) if sa else ("actual", so)
            cot = tiene.get("cotizacion")
            if sa:
                fila["en_la_oferta"] = "no_incluye" if k in no else "sin_confirmar"
            fila.update({"sin_el_seguro": sin, "cotizacion": cot, "costo_anual": cot and cot["monto_anual"]})
            if cot is None:
                decidir.append({"texto": f"«{nombre}»: solo lo tiene {'el paquete actual' if sa else 'la oferta'}; da "
                                "una cotización privada de lo que te costaría por tu cuenta (monto anual, fecha y "
                                "fuente)", "cambia_resultado": True})
            (actual if sin == "actual" else oferta)["componentes"].append({
                "nombre": f"Sin «{nombre}»", "tipo": COSTO_SEGURO, "seguro": nombre, "periodicidad": "anual",
                "monto": PENDIENTE if cot is None else cot["monto_anual"], "moneda": "MXN",
                "fuente": ("Sin cotización privada" if cot is None
                           else f"Cotización del {cot['fecha']}: {cot['fuente']}")})
        seguros.append(fila)
    return seguros, preguntar, decidir


def avisos_sin_monto(objetivo, minimo):
    """Avisos de las prestaciones sin monto del objetivo y del mínimo, que no suman a su neto."""
    return [f"AVISO: «{x['nombre']}» del {que} no tiene monto: solo se revisa si la oferta lo trae, y no suma al neto "
            f"del {que}." for lado, que in ((objetivo, "paquete objetivo"), (minimo, "paquete mínimo"))
            for x in (lado or {}).get("prestaciones", []) if not x["con_monto"]]


def pesos(x):
    """Un monto como «$12,345.67», o «pendiente»."""
    return "pendiente" if x is None else f"${x:,.2f}"


PERIODOS = {"mensual": "al mes", "anual": "al año", PAGO_UNICO: "en un solo pago"}


def palabra_del_total(en_bruto):
    """Cómo llama el resumen al total de un lado: en una comparación en bruto, el «neto» es el total en bruto menos lo
    que se resta después del ISR."""
    return "total en bruto" if en_bruto else "neto"


def linea_de_escenario(titulo, nombre, e, en_bruto=False):
    """Los totales de un lado en un escenario, en una línea; en_bruto: la comparación va sin impuestos."""
    total = palabra_del_total(en_bruto)
    linea = f"{titulo}, {nombre}: {total} mensual {pesos(e['neto_mensual'])} · {total} anual {pesos(e['neto_anual'])}"
    if e["neto_anual"] is not None:
        linea += (f" (bruto anual {pesos(e['bruto_anual'])}"
                  + (f", fuera de nómina {pesos(e['fuera_de_nomina_anual'])}" if e["fuera_de_nomina_anual"] else "")
                  + (f", acciones {pesos(e['acciones_anual'])}" if e["acciones_anual"] else "")
                  + ("" if en_bruto else f", exento {pesos(e['exento_anual'])}, ISR anual "
                     f"{pesos(e['isr_anual'])}" + (f" (RESICO, tasa {e['tasa_resico']:g} %)"
                                                   if e["tasa_resico"] is not None else "")
                     + f", IMSS anual {pesos(e['imss_obrero_anual'])}")
                  + (f", descuentos {pesos(e['descuentos_anual'])}" if e["descuentos_anual"] else "")
                  + (f", costo de los seguros que no trae {pesos(e['costo_seguros_anual'])}"
                     if e["costo_seguros_anual"] else "")
                  + (f", seguridad social propia {pesos(e['seguridad_social_anual'])}"
                     if e["seguridad_social_anual"] else "")
                  + (f", sin contar por cuánto cuenta {pesos(e['no_cuenta_anual'])}" if e["no_cuenta_anual"]
                     else "") + ")")
    if e.get("acciones_parte_porcentaje") is not None:
        linea += (f"; las acciones aportan {pesos(e['acciones_neto_anual'])} de su {total} anual, el "
                  f"{e['acciones_parte_porcentaje']:.2f} %")
    if e["omite"]:
        linea += "; omite " + ", ".join(f"«{n}»" for n in e["omite"]) + ", sin monto típico"
    return linea


EN_LA_OFERTA = {"trae": "la oferta lo trae", "no_incluye": "la oferta no lo incluye",
                "sin_confirmar": "por confirmar con el reclutador"}
EN_PALABRAS = {"base_mensual": "de sueldo base mensual bruto", "neto_mensual": "neto al mes",
               "neto_anual": "neto al año", "bruto_anual": "en bruto al año"}


def lineas_de_paquetes(res):
    """Las líneas del paquete objetivo (o del objetivo exacto) y del mínimo frente a la oferta."""
    lineas, o, m = [], res["objetivo"], res["minimo"]
    en_bruto = res["comparacion"] == "en_bruto"
    neto = palabra_del_total(en_bruto)
    if o["origen"] == "comparación":
        lineas.append(f"Objetivo de esta comparación: {pesos(o['monto'])} {EN_PALABRAS[o['en']]}; reemplaza al de "
                      "04/PREF-OBJETIVO.")
    else:
        lineas.append(linea_de_escenario("Paquete objetivo", "conservador", o["conservador"], en_bruto))
    alcanza = {True: "la oferta ya alcanza el paquete objetivo", False: "la oferta no alcanza el paquete objetivo",
               None: "sin decidir si la oferta alcanza el paquete objetivo"}[o["alcanza"]]
    lineas.append("Base para el paquete objetivo (sueldo base mensual bruto de la oferta que lo alcanza, en el "
                  f"escenario conservador): {pesos(o['base_para_objetivo'])}; {alcanza}.")
    for lado, titulo in ((o, "Paquete objetivo"), (m, "Paquete mínimo")):
        if lado.get("prestaciones"):
            lineas.append(f"{titulo}, prestaciones: " + "; ".join(
                f"«{x['nombre']}» {EN_LA_OFERTA[x['en_la_oferta']]}" for x in lado["prestaciones"]) + ".")
    netos = (f"{neto} anual conservador de la oferta {pesos(res['oferta']['conservador']['neto_anual'])} frente a "
             f"{pesos(m['conservador']['neto_anual'])} del mínimo")
    faltan = ", ".join(f"«{n}»" for n in m["faltan"])
    if m["cumple"]:
        lineas.append(f"La oferta cumple el paquete mínimo ({netos}).")
    elif m["cumple"] is False:
        motivos = ([f"en {neto} ({netos})"] if m["cumple_neto"] is False else []) + (
            [f"no incluye {faltan}, indispensable"] if m["faltan"] else [])
        lineas.append("La oferta queda bajo el paquete mínimo: " + "; ".join(motivos) + ".")
    else:
        motivos = ([f"falta un {neto}"] if m["cumple_neto"] is None else []) + (
            ["falta confirmar sus prestaciones indispensables"]
            if any(x["en_la_oferta"] == "sin_confirmar" for x in m["prestaciones"]) else [])
        lineas.append(f"Sin decidir si la oferta cumple el paquete mínimo ({netos}; "
                      + "; ".join(motivos) + ").")
    return lineas


def lineas_de_seguros(res):
    """Una línea por seguro, con las coberturas de cada lado una junto a la otra, y, si solo un lado lo tiene, lo que
    cuesta su ausencia en el otro."""
    if not res["seguros"]:
        return []
    lineas = ["Seguros, coberturas lado a lado (la herramienta no decide cuál es mejor):"]
    ausente = {"actual": "no lo tiene", "no_incluye": "no lo incluye", "sin_confirmar": "no lo menciona"}
    for s in res["seguros"]:
        partes = []
        for lado, titulo in (("actual", "paquete actual"), ("oferta", "oferta")):
            c = s[lado]
            if c is not None:
                partes.append(f"{titulo}: suma asegurada {o_pendiente(c['suma_asegurada'], pesos)}, deducible "
                              f"{o_pendiente(c['deducible'], pesos)}, coaseguro "
                              f"{o_pendiente(c['coaseguro'], lambda x: f'{x:g} %')}, cubre "
                              f"{o_pendiente(c['cubre'], ', '.join)}")
            elif res["actual"] is not None:
                partes.append(f"{titulo}: " + ausente[s.get("en_la_oferta", "actual")])
        linea = f"«{s['nombre']}»: " + " · ".join(partes)
        if "sin_el_seguro" in s:
            quien = "del paquete actual" if s["sin_el_seguro"] == "actual" else "de la oferta"
            cot = s["cotizacion"]
            linea += (f"; sin cotización privada de lo que costaría por tu cuenta, el neto {quien} queda pendiente"
                      if cot is None else f"; sin él, se restan del neto {quien} {pesos(cot['monto_anual'])} al año, "
                      f"lo que costaría por tu cuenta según la cotización privada del {cot['fecha']} "
                      f"({cot['fuente']})")
        lineas.append(linea + ".")
    return lineas


def linea_de_valor_perdido(titulo, vp):
    """El valor perdido de un lado, en una línea, junto a sus totales."""
    partes = [f"«{p['nombre']}» " + ("que no da " if p["motivo"] == "no_la_da" else "sobre la parte fuera de nómina ")
              + pesos(p["monto_anual"]) for p in vp["prestaciones_de_ley"]]
    partes.append("aportaciones patronales que faltan: " + ", ".join(
        f"{a['rama'].lower()} {pesos(a['monto_anual'])}" for a in vp["aportaciones_patronales"]))
    m = vp["servicio_medico"]
    if m:
        cot = m["cotizacion"]
        partes.append("servicio médico del IMSS " + (
            "pendiente (falta la cotización privada de lo que costaría por tu cuenta)" if cot is None
            else f"{pesos(cot['monto_anual'])}, según la cotización privada del {cot['fecha']} ({cot['fuente']})"))
    total = ("pendiente, porque le falta un monto" if vp["total_anual"] is None
             else f"{pesos(vp['total_anual'])} al año")
    return (f"{titulo}, valor perdido (lo que deja de recibir porque no cumple la ley; no se resta de los totales): "
            f"{total}: " + "; ".join(partes) + ".")


def lineas_de_acciones(titulo, lado):
    """Las acciones de un lado: las de empresas en bolsa, con su valor en el escenario de referencia y de dónde sale
    (precio de cierre y tipo de cambio, con fecha y fuente), y las de empresas privadas, aparte."""
    def una(x):
        partes = [f"{pesos(x['valor_anual'])} al año"]
        if x["años"]:
            partes.append(f"madura en {x['años']} año{'s' if x['años'] > 1 else ''}, {pesos(x['valor_total'])} en "
                          "total")
        if x["espera_meses"] and x["empresa"] == "privada":
            partes.append(f"periodo de espera de {x['espera_meses']} meses")
        p = x.get("precio")
        if isinstance(p, dict):
            numero = f"{x['numero']:g} acciones a " if isinstance(x.get("numero"), (int, float)) else ""
            partes.append(f"{numero}{pesos(p['monto'])} {x['moneda']} por acción, precio del {p['fecha']} "
                          f"({p['fuente']})" + (f", menos el precio de compra de {pesos(x['precio_compra'])}"
                                                if isinstance(x.get("precio_compra"), (int, float)) else ""))
        t = x.get("tipo_de_cambio")
        if t:
            partes.append(f"tipo de cambio {t['valor']:g} del {t['fecha']} ({t['fuente']})")
        return f"«{x['nombre']}» " + "; ".join(partes)

    lineas = []
    if lado["acciones"]:
        lineas.append(f"{titulo}, acciones de empresas en bolsa (solo en el escenario de referencia, sin proyecciones): "
                      + " · ".join(map(una, lado["acciones"])) + ".")
    if lado["acciones_privadas"]:
        lineas.append(f"{titulo}, acciones de empresa privada (aparte, fuera de todo total, al precio que dice la "
                      "empresa): " + " · ".join(map(una, lado["acciones_privadas"])) + ".")
    return lineas


def linea_sin_madurar(res):
    """Las acciones sin madurar del paquete actual, junto al bono de firma de la oferta, sin restarse de nada."""
    s = res["actual"] and res["actual"]["sin_madurar"]
    if not s:
        return []
    partes = ([pesos(s["total"])] if any(x["empresa"] == "en_bolsa" for x in s["acciones"]) else []) + [
        f"«{x['nombre']}», de empresa privada, {pesos(x['monto'])} al precio que dice la empresa"
        for x in s["acciones"] if x["empresa"] == "privada"]
    temporales = [t for t in res["oferta"]["aparte"] if not t.get("espera_meses")]
    return ["Acciones sin madurar que perderías al dejar el paquete actual: " + "; ".join(partes)
            + " (no se restan de ningún total). "
            + ("Compáralas con los pagos temporales de la oferta, como un bono de firma: "
               + "; ".join(f"«{t['nombre']}» {pesos(t['monto'])}" for t in temporales)
               if temporales else "La oferta no trae bono de firma") + "."]


def o_pendiente(x, como):
    """Un campo de cobertura como lo muestra el resumen: «pendiente», o su valor escrito con como."""
    return PENDIENTE if x == PENDIENTE else como(x)


def resumen(res):
    """El resumen en texto: primero los avisos, después los totales de cada lado en cada escenario, la diferencia, la
    base equivalente, el paquete objetivo y el mínimo, lo que va aparte, lo de ley no confirmado y las dos listas de
    pendientes. Sin paquete actual, la oferta sale con su desglose y sin diferencia ni base equivalente."""
    lineas = list(res["avisos"])
    en_bruto = res["comparacion"] == "en_bruto"
    neto = palabra_del_total(en_bruto)
    escenarios = "Escenario conservador: los variables en 0; de referencia: con su monto típico."
    if en_bruto:
        lineas.append("Comparación en bruto, sin ISR, cuota del IMSS ni exenciones en ningún lado: el total es lo que "
                      f"suma cada lado en bruto, menos los descuentos y los costos que se le restan. {escenarios}")
    else:
        lineas.append(f"Comparación en neto: ISR anual (art. 152) con subsidio para el empleo, exenciones por concepto "
                      f"fiscal, cuota obrera del IMSS y descuentos; datos fiscales de {res['fiscal']['año']}. "
                      + escenarios)
    regimen = (res["situacion_fiscal"] or {}).get("regimen")
    if not en_bruto and regimen == "resico":
        lineas.append("La oferta, como independiente en el Régimen Simplificado de Confianza (RESICO): ISR con la "
                      "tasa de la tabla anual (LISR art. 113-F) sobre todos sus ingresos, sin deducciones, sin "
                      "subsidio para el empleo ni cuota obrera del IMSS.")
    elif not en_bruto and regimen == "actividad_profesional":
        d = res["situacion_fiscal"]["deducciones_anuales"]
        lineas.append("La oferta, como independiente en el régimen de actividad profesional: ISR con la tarifa anual "
                      f"(art. 152) sobre sus ingresos menos las deducciones anuales estimadas del titular, "
                      f"{pesos(d['monto_anual'])} («{d['palabras']}», {d['fuente']}), sin subsidio para el empleo ni "
                      "cuota obrera del IMSS.")
    lados = (("actual", "Paquete actual"), ("oferta", "Oferta")) if res["actual"] else (("oferta", "Oferta"),)
    if not res["actual"]:
        lineas.append("Sin paquete actual (04/PREF-PAQUETE): valor total de la oferta, sin diferencia ni base "
                      "equivalente.")
    for clave, titulo in lados:
        for nombre in ESCENARIOS:
            lineas.append(linea_de_escenario(titulo, nombre, res[clave][nombre], en_bruto))
        lineas += lineas_de_acciones(titulo, res[clave])
        if res["valor_perdido"][clave]:
            lineas.append(linea_de_valor_perdido(titulo, res["valor_perdido"][clave]))
    if res["actual"]:
        partes = []
        for nombre in ESCENARIOS:
            d = res["diferencia_porcentaje"][nombre]
            if d is not None:
                partes.append(f"{nombre} {d:+.2f} %")
            elif res["actual"][nombre]["neto_anual"] == 0 and res["oferta"][nombre]["neto_anual"] is not None:
                partes.append(f"{nombre}: no se calcula, el {neto} del paquete actual es $0.00")
            else:
                partes.append(f"{nombre} pendiente")
        lineas.append("Diferencia de la oferta: " + " · ".join(partes))
        lineas.append(f"Base equivalente (sueldo base mensual bruto de la oferta que iguala el {neto} anual actual, en "
                      "el escenario conservador): " + pesos(res["base_equivalente"]))
    else:
        for nombre in ESCENARIOS:
            e = res["oferta"][nombre]
            if e["neto_anual"] is not None:
                lineas.append(f"Desglose de la oferta, {nombre}, en bruto al año: "
                              + "; ".join(f"«{c['nombre']}» {pesos(c['anual'])}" for c in e["componentes"]) + ".")
        if res["oferta"]["conservador"]["neto_anual"] is None:
            lineas.append("Desglose de la oferta, en bruto por periodo: " + "; ".join(
                f"«{c['nombre']}» {pesos(c['monto_usado'])} {PERIODOS[c['periodicidad']]}"
                for c in res["oferta"]["componentes"]) + ".")
    lineas += lineas_de_paquetes(res)
    lineas += lineas_de_seguros(res)
    aparte = [f"{titulo}, «{t['nombre']}»: {pesos(t['monto'])} {PERIODOS[t['periodicidad']]}, duración: {t['duracion']}"
              for clave, titulo in lados for t in res[clave]["aparte"]]
    if aparte:
        lineas.append("Aparte, fuera de los totales (en bruto): " + "; ".join(aparte) + ".")
    lineas += linea_sin_madurar(res)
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
        if e.get("acciones_neto_anual") is not None:
            e["acciones_neto_anual"] = round(e["acciones_neto_anual"], 2)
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


def monto_objetivo(texto):
    """El monto de --objetivo: una cifra en bruto o en neto, sin signos ni comas, desde 0."""
    try:
        x = float(texto)
    except ValueError:
        x = None
    if x is None or not es_monto(x):
        raise argparse.ArgumentTypeError(f"debe ser una cifra desde 0, sin signos ni comas; dice {texto!r}")
    return x


def main():
    salida_en_utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("oferta", help="archivo JSON de la oferta, en el directorio temporal de la sesión (08/EVAL-OFERTA)")
    ap.add_argument("--salida", help="archivo JSON con el resultado completo, en el directorio temporal de la sesión")
    ap.add_argument("--copia", metavar="CARPETA", help="leer el 04 de otra copia (por defecto, la del script)")
    ap.add_argument("--objetivo", metavar="MONTO", type=monto_objetivo,
                    help="un objetivo exacto para esta comparación, que reemplaza al paquete objetivo de 04; va con "
                         "--objetivo-base")
    ap.add_argument("--objetivo-base", choices=BASES_OBJETIVO,
                    help="en qué base dio el titular el objetivo exacto: sueldo base mensual bruto, neto al mes, neto "
                         "al año o bruto al año")
    a = ap.parse_args()
    if (a.objetivo is None) != (a.objetivo_base is None):
        ap.error("--objetivo y --objetivo-base van juntos: el monto y la base en que lo dio el titular")
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if a.copia is not None:
        if not os.path.isdir(a.copia):
            ap.error(f"--copia: {a.copia!r} no existe o no es una carpeta")
        raiz = os.path.abspath(a.copia)
    fiscal = leer_tabla_fiscal(TABLA_FISCAL)
    ruta_04, md = leer_modulo_04(raiz)
    zona, moneda = leer_ubicacion(ruta_04, md)
    conceptos = fiscal["conceptos"]
    actual = leer_bloque(ruta_04, md, "actual", conceptos, moneda)
    # Un objetivo exacto reemplaza al de 04, que entonces no hace falta
    objetivo = None if a.objetivo is not None else leer_bloque(ruta_04, md, "objetivo", conceptos, moneda)
    minimo = leer_bloque(ruta_04, md, "minimo", conceptos, moneda)
    oferta = leer_oferta(a.oferta, conceptos, moneda)
    residencia = fiscal["residencia"]
    en_mexico = zona in residencia["zonas_horarias"] and moneda == residencia["moneda"]
    if not en_mexico:
        for p, donde in ((actual, "PREF-PAQUETE"), (objetivo, "PREF-OBJETIVO"), (minimo, "PREF-MINIMO"),
                         (oferta, "oferta")):
            c = next((c for c in (p or {}).get("componentes", []) if c.get("monto") == LEY), None)
            if c:
                error(f"{a.oferta if donde == 'oferta' else ruta_04}, {donde}: «{c['nombre']}» lleva \"monto\": "
                      "\"ley\", el mínimo de la ley mexicana, pero la zona horaria o la moneda de 04/PREF-UBICACION "
                      "no son de México; anota su monto, en la moneda de ese bloque.")
    independiente = oferta["relacion"] == "independiente"
    situacion = oferta.get("situacion_fiscal")
    deducciones = (situacion or {}).get("deducciones_anuales")
    # Sin la parte fiscal de México, o sin la situación fiscal de un independiente, toda la comparación va en bruto
    en_bruto = (None if en_mexico and not independiente
                else "fuera_de_mexico" if not en_mexico
                else "independiente_sin_situacion_fiscal" if situacion is None or (
                    situacion["regimen"] == "actividad_profesional" and deducciones is None)
                else None)
    regimen_oferta = (BRUTO if en_bruto else ASALARIADO if not independiente else {"calculo": "resico"}
                      if situacion["regimen"] == "resico"
                      else {"calculo": "actividad_profesional", "deducciones": deducciones["monto_anual"]})
    modo = {"lados": BRUTO if en_bruto else ASALARIADO, "oferta": regimen_oferta, "ley_mx": en_mexico}
    honorarios = oferta.get("honorarios_como_empleo", False)
    for c in oferta["componentes"] if honorarios else []:
        # Unos honorarios se pagan sin alta en el IMSS, sin integrar el salario base de cotización ni subsidio
        c["honorarios"] = True
    # Por honorarios no hay prestaciones de ley que suponer: van completas al valor perdido. Un independiente no las
    # tiene, y fuera de México no se suponen las de la ley mexicana
    no_confirmados = [] if honorarios or independiente or not en_mexico else completar_de_ley(oferta)
    cot_seguridad = oferta.get("cotizacion_seguridad_social")
    if independiente:
        # La seguridad social propia de un independiente se resta del neto, después del ISR, como un descuento
        oferta["componentes"].append({
            "nombre": "Seguridad social propia", "tipo": SEGURIDAD_SOCIAL, "periodicidad": "anual",
            "monto": PENDIENTE if cot_seguridad is None else cot_seguridad["monto_anual"], "moneda": moneda,
            "fuente": ("Sin cotización" if cot_seguridad is None
                       else f"Cotización del {cot_seguridad['fecha']}: {cot_seguridad['fuente']}")})
    # Antes de calcular: agrega a cada lado el costo de los seguros que solo tiene el otro
    seguros, preguntar_seguros, decidir_seguros = comparar_seguros(actual, oferta)

    avisos = []
    año = dt.date.today().year
    if fiscal["año"] != año and not en_bruto:
        avisos.append(f"AVISO: los datos fiscales son de {fiscal['año']} y estamos en {año}; el cálculo usa los de "
                      f"{fiscal['año']}. Actualiza la copia con `/actualizar` cuando haya una versión con los de {año}.")
    avisos += avisos_del_calculo(en_bruto, independiente, situacion, zona, moneda, en_mexico)
    lado_oferta = calcular(oferta["componentes"], fiscal, 1, regimen_oferta)
    tope_resico = fiscal["resico"]["tramos_anuales"][-1]["hasta"]
    if regimen_oferta["calculo"] == "resico" and any(
            (lado_oferta[e]["gravado_anual"] or 0) > tope_resico for e in ESCENARIOS):
        error(f"{a.oferta}, oferta: sus ingresos pasan de los {pesos(tope_resico)} al año del Régimen Simplificado de "
              "Confianza (RESICO, LISR art. 113-E), que entonces no se puede usar; la situación fiscal del titular es "
              "\"actividad_profesional\", con sus deducciones anuales estimadas.")
    lado_actual, base = None, None
    if actual is not None:
        # Las vacaciones del paquete actual siguen la antigüedad del titular; las de la oferta, el primer año
        lado_actual = calcular(actual["componentes"], fiscal, actual.get("antiguedad_años", 1), modo["lados"])
        avisos += asimetrias(lado_actual, lado_oferta)
        sin_ley = [DE_LEY[k].lower() for k in DE_LEY
                   if not any(c.get("concepto") == k for c in actual["componentes"])
                   and any(c.get("concepto") == k for c in oferta["componentes"])]
        if sin_ley and en_mexico:
            avisos.append(f"AVISO: el paquete actual no trae {' ni '.join(sin_ley)}, y la oferta sí los cuenta, al "
                          "menos en su mínimo de ley; si el titular los recibe, anótalos en el bloque de 04, con "
                          "\"monto\": \"ley\" si son de ley.")
        neto_actual = lado_actual["conservador"]["neto_anual"]
        if neto_actual is not None:
            centavos = base_equivalente(oferta["componentes"], neto_actual, fiscal, regimen=regimen_oferta)
            base = None if centavos is None else centavos / 100
    if objetivo is None:
        lado_objetivo = objetivo_exacto(a.objetivo, a.objetivo_base, oferta, lado_oferta, fiscal, modo)
    else:
        lado_objetivo = objetivo_de_04(objetivo, oferta, lado_oferta, fiscal, modo)
    lado_minimo = contra_el_minimo(minimo, oferta, lado_oferta, fiscal, modo)
    avisos += avisos_sin_monto(lado_objetivo, lado_minimo)
    # El valor perdido es lo que da la ley mexicana; fuera de México no se calcula
    perdido = {"actual": None if actual is None or not en_mexico
               else valor_perdido(actual, fiscal, actual.get("antiguedad_años", 1)),
               "oferta": valor_perdido(oferta, fiscal, 1) if en_mexico else None}
    if en_mexico:
        avisos += avisos_de_la_ley(oferta, "la oferta") + ([] if actual is None
                                                           else avisos_de_la_ley(actual, "el paquete actual"))
    avisos += avisos_de_acciones(lado_oferta, "la oferta", not en_bruto) + (
        [] if lado_actual is None else avisos_de_acciones(lado_actual, "el paquete actual", not en_bruto))

    decidir_actual = [] if lado_actual is None else pendientes(lado_actual, "Paquete actual", True)[1]
    if actual is not None:
        decidir_actual += preguntas_de_acciones(actual, "Paquete actual", True)[1]
    por_preguntar, decidir_oferta = pendientes(lado_oferta, "Oferta", False)
    por_preguntar += preguntas_de_acciones(oferta, "Oferta", False)[0]
    if not oferta.get("sin_descuentos") and not any(c["tipo"] == "descuento" for c in oferta["componentes"]):
        por_preguntar.append({"texto": PREGUNTA_DESCUENTOS, "cambia_resultado": True})
    if no_confirmados:
        por_preguntar.append({"texto": pregunta_de_ley(no_confirmados), "cambia_resultado": True})
    por_preguntar += preguntas_de_presencia(lado_minimo, lado_objetivo, seguros) + preguntar_seguros
    # Lo que le falta al objetivo o al mínimo lo decide el titular, como lo de su paquete actual
    por_decidir = decidir_actual + decidir_oferta + decidir_seguros + [
        p for lado, titulo in ((lado_objetivo, "Paquete objetivo"), (lado_minimo, "Paquete mínimo")) if "filas" in lado
        for p in pendientes(lado, titulo, True)[1]]
    if honorarios and "cotizacion_servicio_medico" not in oferta:
        por_decidir.append({"texto": "Oferta, valor perdido: el servicio médico del IMSS; da una cotización privada de "
                                     "lo que te costaría por tu cuenta un servicio médico como el del IMSS (monto "
                                     "anual, fecha y fuente)", "cambia_resultado": True})
    if independiente and cot_seguridad is None:
        por_decidir.append({"texto": "Oferta, seguridad social propia: como independiente, da una cotización de lo que "
                                     "te costaría por tu cuenta, como la incorporación voluntaria al IMSS o un seguro "
                                     "privado (monto anual, fecha y fuente); sin ella, la oferta queda sin total",
                            "cambia_resultado": True})
    if en_bruto == "independiente_sin_situacion_fiscal":
        por_decidir.append({"texto": "Oferta, situación fiscal: como independiente, ¿tributarías en RESICO o en "
                                     "actividad profesional? En actividad profesional, ¿cuánto estimas deducir al "
                                     "año, y de qué? Con ella, la comparación va en neto", "cambia_resultado": True})
    res = {"script": f"herramientas/comparar_oferta.py v{VERSION}",
           "fiscal": {"año": fiscal["año"], "fuente": fiscal.get("fuente")},
           "comparacion": "en_bruto" if en_bruto else "en_neto", "motivo_en_bruto": en_bruto,
           "residencia": {"zona_horaria": zona, "moneda": moneda, "en_mexico": en_mexico},
           "relacion": oferta["relacion"], "situacion_fiscal": situacion,
           "avisos": avisos,
           "diferencia_porcentaje": {e: None if lado_actual is None
                                     else diferencia(lado_actual[e]["neto_anual"], lado_oferta[e]["neto_anual"])
                                     for e in ESCENARIOS},
           "actual": None if lado_actual is None else para_la_salida(lado_actual),
           "oferta": para_la_salida(lado_oferta), "base_equivalente": base,
           "base_para_objetivo": lado_objetivo["base_para_objetivo"],
           "objetivo": para_la_salida(lado_objetivo) if "filas" in lado_objetivo else lado_objetivo,
           "minimo": para_la_salida(lado_minimo), "seguros": seguros, "valor_perdido": perdido,
           "por_preguntar": por_preguntar,
           "por_decidir": por_decidir}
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
