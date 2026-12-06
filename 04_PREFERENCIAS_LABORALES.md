# 04 — Preferencias laborales

**Versión:** 1.13 — 2026-12-06 — La primera forma de `divisiones` es el nombre oficial de la división: con ella se busca el grupo en una bolsa de empleo (PREF-UBICACION).
**Estado:** plantilla sin llenar. Lo llena el paso 4 de `/configurar` (Preferencias) con las respuestas del titular; los bloques de PREF-UBICACION, PREF-COMPENSACION y PREF-PAQUETE no traen valores.

## PREF-USO — Interpretación

- **Autoridad:** este archivo manda sobre condiciones deseadas; `02_PERFIL_MAESTRO.md`, sobre trayectoria. Aspirar a un puesto no acredita experiencia en él.
- **Fuerza de cada criterio:** distinguir preferencia de condición indispensable. Solo una condición indispensable excluye vacantes (08/EVAL-CONDICIONES). Un criterio pendiente no es aceptación ni filtro de descarte.
- **Situación actual:** la residencia, modalidad y contratación actuales no determinan preferencias futuras.
- **Sin ponderación:** no asignar pesos ni puntuaciones; el método va en `08_EVALUACION_DE_VACANTES.md`.
- **Fuentes y vigencia:** cada decisión cita su declaración (`[PREF-U03]`, ver PREF-FUENTES) y vale desde su fecha. Ningún valor sale de la plantilla ni de una sugerencia del agente.
- **Opiniones sobre el mercado:** lo que el titular piense del mercado (por ejemplo, cuánta competencia hay en una modalidad) se registra como suyo, no como hallazgo. No se convierte en cuota de esfuerzo ni en exclusión salvo que él lo pida.

## PREF-FUNCIONES — Dirección profesional

Rutas que el titular quiere considerar: seguir en su función actual o cambiar de enfoque o de carrera, con el alcance que declare y sus límites frente a 02. Se anota si hay orden entre ellas; si no lo hay, no se fuerza. 05 construye las familias de roles desde estas rutas.

| Ruta | Interés declarado | Alcance y límites |
| --- | --- | --- |
| «pendiente» | | |

**Nivel y transición:** «pendiente»: nivel al que aspira, si es un mínimo o una aspiración, y qué acepta en una transición (otro nivel, otro sueldo). Una aspiración no acredita el nivel actual.

## PREF-TIPOS — Tipos de puesto excluidos

Tipos de puesto que el titular no acepta aunque coincidan con sus rutas, como prácticas, puestos para recién egresados u otros que él nombre. Cada tipo excluido es la condición «Tipo de puesto» de 08, y la búsqueda (07) no gasta trabajo en esas vacantes. Si no excluye ninguno, la tabla dice «Ninguno» y la condición no se aplica.

| Tipo excluido | Cómo se reconoce en un anuncio | Fuente |
| --- | --- | --- |
| «pendiente» | | |

«Cómo se reconoce» lleva los términos del título o del anuncio que lo delatan, en los idiomas de los anuncios, y los requisitos que lo implican (por ejemplo, estar inscrito como estudiante).

## PREF-UBICACION — Región, zona horaria y moneda

Dónde acepta trabajar el titular y desde dónde acepta vacantes remotas. Los lugares de `localidades` son su región. El bloque de abajo es la única autoridad de su región, el alcance del remoto, su zona horaria y su moneda: lo lee el script de búsqueda (07) y lo aplican las condiciones de 08; la calculadora de ofertas (08/EVAL-OFERTA) lee su zona horaria y su moneda. No trae valores: el paso 4 de `/configurar` lo llena con lo que declare el titular. Un script que lo encuentre sin llenar se detiene con un mensaje.

```json
{
  "paises": {},
  "localidades": [],
  "remoto": {
    "alcance": null,
    "paises": []
  },
  "zona_horaria": null,
  "moneda": null
}
```

**Campos del bloque:**

| Campo | Qué lleva |
| --- | --- |
| `paises` | Cada país que nombran `localidades` o `remoto.paises`. La clave es su código ISO 3166-1 alfa-2, en mayúsculas; el valor, la lista de nombres con que lo escriben los anuncios: en español, en inglés, en otro idioma si sus portales lo usan y su código ISO 3166-1 alfa-3 en mayúsculas, porque algunos portales de Workday escriben la ubicación «MEX.Ciudad» |
| `localidades` | Un grupo por cada lugar donde el titular acepta trabajo presencial o híbrido: una ciudad, varias, una zona metropolitana, una división del país o el país completo. Lista vacía si solo busca remoto |
| `localidades[].pais` | Código del país del grupo, clave de `paises` |
| `localidades[].divisiones` | El estado, provincia, departamento u otra división del país que contiene el grupo, con sus abreviaturas usuales y su nombre oficial primero: con él se busca el grupo en una bolsa de empleo, una sola vez, aunque el grupo acepte solo algunas localidades (07/BUS-BOLSAS). Vacía si el grupo es el país completo o si las localidades no necesitan división para reconocerse; un grupo con `nombres` y sin división no se puede buscar en una bolsa |
| `localidades[].zona` | Nombre de la zona metropolitana que nombró el titular, como referencia; `null` si no nombró una. No se usa para comparar: si los anuncios escriben la zona como ubicación, ese nombre va también en `nombres` |
| `localidades[].nombres` | Las localidades aceptadas (ciudad, municipio, comuna, distrito o como se llamen en ese país), cada una con las formas en que la escriben los anuncios, como su nombre corto o en inglés. Vacía si el grupo acepta toda su división o todo el país |
| `localidades[].incluidas` | Opcional, solo en un grupo de división completa (con `divisiones` y sin `nombres`): las localidades de la división que los anuncios escriben sin ella, como «Localidad, País», con las mismas variantes que `nombres`. Si falta, vale `[]` |
| `remoto.alcance` | `"ninguno"` si no acepta remoto; `"paises"` si acepta vacantes remotas de los países de `remoto.paises`; `"cualquiera"` si las acepta de cualquier país |
| `remoto.paises` | Códigos de `paises`, solo con el alcance `"paises"`; vacía con los otros dos |
| `zona_horaria` | La de su residencia (02 §2), con su nombre IANA (`Región/Ciudad`); si la residencia cambia, se revisa. Da las fechas de los registros y la hora de la ventana de jornada (PREF-JORNADA) |
| `moneda` | Código ISO 4217, de tres letras, de la moneda en que declara su sueldo (PREF-COMPENSACION) |

**Cómo se lee un grupo de `localidades`:**

- **Con `nombres`:** acepta solo esas localidades. Una ubicación que nombra una de sus `divisiones`, o solo su país, sin nombrar ninguna localidad aceptada queda por revisar, porque puede estar dentro.
  - **Ciudad homónima de su división:** un nombre que también está en `divisiones` cuenta como la localidad solo cuando es la parte de la localidad, la primera sin contar las que son un país; en otro lugar nombra la división. Con «Estado A» en `nombres` y en `divisiones`, «Estado A, País A» y «XAA.Estado A» están dentro, y «Ciudad X, Estado A, País A» queda por revisar.
- **Sin `nombres`, con `divisiones`:** acepta cualquier localidad de esas divisiones. Una ubicación que solo nombra el país queda por revisar.
  - **Localidad sin su división:** algunos portales no escriben la división. Una ubicación de su país (que lo nombra, lo da como código, «XAA.Localidad», o que la plataforma sitúa en él por su código de país) que no nombra ninguna de sus `divisiones` queda por revisar si no tiene otra parte entre la de la localidad y la del país: «Localidad A3, País A» y «Localidad A3, País A (Edificio 1)» pueden estar dentro. Si tiene otra parte entre las dos, que no sea solo un número como un código postal, esa parte es otra división y queda fuera: «Localidad Z, Estado Z, País A».
  - **Con `incluidas`:** una ubicación que nombra una de esas localidades está dentro aunque no nombre la división. Con «Localidad A3» en `incluidas`, «Localidad A3, País A» está dentro.
- **Sin `nombres` ni `divisiones`:** acepta cualquier localidad del país.

Una ubicación por revisar no se descarta: el script la señala con una línea «revisar» (07). Cada nombre coincide si aparece en la ubicación como palabra o frase completa, sin distinguir mayúsculas ni acentos, así que esas variantes no se repiten; las de idioma o abreviatura, sí.

**Reglas del bloque:**

- `remoto.alcance`, `zona_horaria` y `moneda` no pueden quedar en `null`.
- Con `localidades` vacía, el alcance no puede ser `"ninguno"`: no habría nada que buscar.
- Cada `pais` de `localidades` y cada código de `remoto.paises` es una clave de `paises`.
- `incluidas` va solo en un grupo con `divisiones` no vacía y `nombres` vacía; en los demás, las localidades aceptadas van en `nombres`.
- La primera forma de `divisiones` es el nombre oficial de la división, como «Estado A» antes de «Edo. A».
- Los lugares son los que nombró el titular, con el alcance con que los nombró: si nombró una ciudad, va solo la ciudad; si nombró una zona metropolitana, las localidades que confirmó al desglosarla.
- El bloque cuadra con PREF-MODALIDAD: si el titular acepta presencial o híbrido, `localidades` tiene al menos un grupo; si acepta remoto, el alcance no es `"ninguno"`.

**Fuera del bloque:**

- **Traslados:** «pendiente»: límite de tiempo o distancia dentro de su región, si lo hay. Si no lo hay, no se inventa.
- **Reubicación:** «pendiente»: si la acepta, hacia dónde y en qué condiciones.
- **Remoto:** en cada vacante remota se comprueba que permita trabajar desde la residencia del titular (02 §2); la etiqueta «remoto» no basta.

## PREF-EJEMPLOS — Cómo se llena el bloque de región

Casos con nombres ficticios y los códigos `XA` y `XB`, que la norma ISO reserva y no son países. Muestran solo los campos de región; `zona_horaria` y `moneda` se llenan igual en todos.

**Solo remoto, desde cualquier país:**

```json
{
  "paises": {},
  "localidades": [],
  "remoto": {
    "alcance": "cualquiera",
    "paises": []
  }
}
```

**Varias ciudades en dos países, más remoto desde uno de ellos:**

```json
{
  "paises": {
    "XA": ["País A", "Country A"],
    "XB": ["País B", "Country B"]
  },
  "localidades": [
    {
      "pais": "XA",
      "divisiones": ["Provincia A1"],
      "zona": null,
      "nombres": ["Ciudad A1"]
    },
    {
      "pais": "XA",
      "divisiones": ["Provincia A2"],
      "zona": null,
      "nombres": ["Ciudad A2", "A2 City"]
    },
    {
      "pais": "XB",
      "divisiones": [],
      "zona": null,
      "nombres": ["Ciudad B1"]
    }
  ],
  "remoto": {
    "alcance": "paises",
    "paises": ["XA"]
  }
}
```

**Una zona metropolitana desglosada, sin remoto:**

```json
{
  "paises": {
    "XA": ["País A", "Country A"]
  },
  "localidades": [
    {
      "pais": "XA",
      "divisiones": ["Estado A", "Edo. A"],
      "zona": "Zona metropolitana de Ciudad A",
      "nombres": ["Ciudad A", "Municipio A2", "Municipio A3", "Área metropolitana de Ciudad A"]
    }
  ],
  "remoto": {
    "alcance": "ninguno",
    "paises": []
  }
}
```

**Un país completo y una provincia de otro, más remoto desde ambos:**

```json
{
  "paises": {
    "XA": ["País A", "Country A"],
    "XB": ["País B", "Country B"]
  },
  "localidades": [
    {
      "pais": "XA",
      "divisiones": [],
      "zona": null,
      "nombres": []
    },
    {
      "pais": "XB",
      "divisiones": ["Provincia B1"],
      "zona": null,
      "nombres": []
    }
  ],
  "remoto": {
    "alcance": "paises",
    "paises": ["XA", "XB"]
  }
}
```

**Una división completa cuyos anuncios a veces no la escriben, sin remoto:**

```json
{
  "paises": {
    "XA": ["País A", "Country A", "XAA"]
  },
  "localidades": [
    {
      "pais": "XA",
      "divisiones": ["Estado A", "Edo. A"],
      "zona": null,
      "nombres": [],
      "incluidas": ["Localidad A3", "Localidad A4", "A4 Town"]
    }
  ],
  "remoto": {
    "alcance": "ninguno",
    "paises": []
  }
}
```

## PREF-MODALIDAD — Prioridad de búsqueda

Modalidades que acepta (presencial, híbrido, remoto) y el orden en que las prefiere, si lo hay. Una prioridad no excluye: solo una modalidad que no acepte es condición en 08.

| Prioridad | Modalidad | Aplicación |
| --- | --- | --- |
| «pendiente» | | |

- **Asistencia presencial:** «pendiente»: máximo de días por semana en la oficina que acepta en presencial o híbrido. Es un máximo aceptable, no una preferencia ni una redefinición de híbrido.
- Registrar por separado la modalidad declarada por la vacante y la asistencia efectiva. Si la vacante no publica días o sede, el dato queda pendiente.

## PREF-COMPENSACION — Paquete objetivo y mínimo

El titular declara dos paquetes: el **paquete objetivo**, lo que busca, y el **paquete mínimo**, por debajo del cual no acepta. Cada uno es un sueldo base bruto mensual más las prestaciones que quiere, o sin las que no acepta; con solo el sueldo base, quiere las prestaciones de ley. El sueldo base bruto de cada paquete es el que se compara con las vacantes (08/EVAL-CONDICIONES), porque casi nunca publican más; el paquete completo, con una oferta (08/EVAL-OFERTA).

| Concepto | Registro | Fuerza |
| --- | --- | --- |
| Paquete objetivo | Su bloque (PREF-OBJETIVO) | Deseado |
| Paquete mínimo | Su bloque (PREF-MINIMO) | Indispensable. Una vacante cuyo sueldo, llevado a la base, no llega al sueldo base del mínimo no se acepta; sus prestaciones no descartan vacantes, porque casi ninguna las publica. Una oferta no se acepta si queda bajo el mínimo en neto o si no trae una de sus prestaciones |
| Base | Sueldo base bruto mensual: el componente `"base": true` de cada bloque | Las cifras de las vacantes se llevan a esta base; no se suman bonos ni prestaciones para alcanzar el mínimo |
| Moneda | La del bloque de PREF-UBICACION. «pendiente»: si acepta pagos en otras monedas | |

**Cómo comparar:**

- **Otra moneda:** conservar el monto original y calcular el equivalente en la moneda del bloque con un tipo de cambio consultado en esa evaluación, con fecha y fuente. No fijar equivalentes permanentes ni inventar un margen por fluctuaciones.
- **Otra periodicidad o base:** convertir solo si no hace falta suponer nada. Un monto anual se divide entre los pagos del año que diga el anuncio, o entre 12 si no dice otro número. Una cifra neta no se convierte a bruta ni al revés.
- **Sueldo no publicado:** registrar «compensación pendiente de conocer» y evaluar el resto. La falta del dato no prueba que cumpla ni que incumpla.
- **Datos incompletos:** solo comparar cuando estén claras moneda, periodicidad, bruto o neto y componentes; si no, dejarlo pendiente. No estimar sueldos por empresa, título o nivel.

### PREF-OBJETIVO — Paquete objetivo

El paquete que busca el titular. Su bloque tiene la estructura de PREF-PAQUETE, con los mismos campos y tipos de componente, y lo lee la calculadora de ofertas para dar el sueldo base que necesita una oferta para alcanzarlo. No trae valores: lo llena el paso 4 de `/configurar` con lo que diga el titular. Un script que lo encuentre sin llenar (un monto en `null`) se detiene con un mensaje.

```json
{
  "componentes": [
    {
      "nombre": "Sueldo base",
      "base": true,
      "tipo": "efectivo",
      "concepto": "sueldo",
      "periodicidad": "mensual",
      "monto": null,
      "moneda": "MXN",
      "fuente": null
    }
  ]
}
```

### PREF-MINIMO — Paquete mínimo

El paquete por debajo del cual el titular no acepta. Cada prestación que lleve es indispensable: una oferta sin ella queda bajo el mínimo. Su bloque tiene la estructura de PREF-PAQUETE y no trae valores; lo llena el paso 4 de `/configurar`.

```json
{
  "componentes": [
    {
      "nombre": "Sueldo base",
      "base": true,
      "tipo": "efectivo",
      "concepto": "sueldo",
      "periodicidad": "mensual",
      "monto": null,
      "moneda": "MXN",
      "fuente": null
    }
  ]
}
```

**Reglas de los dos bloques:** las del bloque de PREF-PAQUETE, con estas diferencias:

- **Lo que el titular declara:** los montos son los que dice el titular, así que ninguno va `"pendiente"`. Una prestación que quiere sin decir cuánto («quiero vales») lleva `"monto": "cualquiera"`: la calculadora solo revisa si la oferta la trae y avisa que no suma al neto del paquete. El sueldo base y los componentes de ley siempre llevan su cifra o `"ley"`.
- **Lo de ley:** el aguinaldo y la prima vacacional pueden faltar; la calculadora los cuenta en su mínimo de ley, con las vacaciones del primer año, porque es un empleo nuevo. Si el titular quiere más, van con su cifra.
- **Sin descuentos ni antigüedad:** no llevan descuentos ni `"antiguedad_años"`.
- **Seguros y acciones:** un seguro o unas acciones llevan solo `nombre`, `tipo` y `fuente`: la calculadora revisa si la oferta los trae, pero no compara su cobertura ni las valora.
- **Nombres:** una prestación lleva el nombre con que se buscará en la oferta, como «Vales de despensa» o «Seguro de gastos médicos mayores».

### PREF-PAQUETE — Paquete actual

La compensación completa que recibe hoy el titular, componente por componente. Solo sirve para comparar una oferta (08/EVAL-OFERTA), normalmente porque sus prestaciones superan las de ley; no filtra vacantes. El bloque de abajo es su única autoridad: lo lee la calculadora de ofertas (`herramientas/comparar_oferta.py`). No trae valores: el paso 4 de `/configurar` ofrece llenarlo con lo que diga el titular; si lo deja para después, queda «pendiente» (PREF-PENDIENTES) y el agente lo llena la primera vez que pida comparar una oferta. Un script que lo encuentre sin llenar (un monto en `null`) se detiene con un mensaje. Si el titular no tiene empleo, el bloque es `{"sin_paquete_actual": true}`, y la calculadora da el valor total de la oferta y su comparación con los paquetes objetivo y mínimo.

```json
{
  "componentes": [
    {
      "nombre": "Sueldo base",
      "base": true,
      "tipo": "efectivo",
      "concepto": "sueldo",
      "periodicidad": "mensual",
      "monto": null,
      "moneda": "MXN",
      "fuente": null
    }
  ]
}
```

**Campos de un componente:**

| Campo | Qué lleva |
| --- | --- |
| `nombre` | Cómo lo llama el titular o su recibo de nómina, como «Sueldo base» o «Bono anual garantizado». No se repite en el paquete. El mismo componente lleva el mismo nombre en todos los paquetes y en la oferta: la calculadora los empareja por su nombre, sin distinguir mayúsculas |
| `base` | `true` solo en el sueldo base, que es un efectivo mensual; los demás componentes no llevan el campo. La base equivalente mueve solo este componente de la oferta (08/EVAL-OFERTA) |
| `tipo` | Uno de la tabla de tipos de abajo. Un `seguro` no lleva `concepto`, `periodicidad`, `monto` ni `cuenta`, sino sus campos de cobertura (ver «Seguros», abajo); unas `acciones`, los de su subtipo (ver «Acciones», abajo) |
| `concepto` | Su concepto fiscal, de la lista de abajo, como lo llame el recibo de nómina o la oferta. Decide qué parte paga ISR y qué parte cuenta para la cuota del IMSS; ni el titular ni el agente escriben la parte exenta. Un temporal, un descuento y unas acciones no lo llevan |
| `periodicidad` | `"mensual"` o `"anual"`; un temporal puede ser también `"unica"`, un solo pago, y uno de ley es siempre `"anual"` |
| `monto` | Lo que se paga en cada periodo, en bruto, en cifras con punto decimal, sin comas ni signos. `"pendiente"` si el titular todavía no lo sabe en bruto: un sueldo que solo conoce en neto queda pendiente hasta tener su recibo de nómina. Un variable lleva su monto típico, y uno de ley puede llevar `"ley"` (ver la tabla de tipos). En el paquete objetivo y el mínimo, `"cualquiera"` en lugar de `"pendiente"` (PREF-COMPENSACION) |
| `moneda` | La del bloque de PREF-UBICACION, como `"MXN"`. Si la zona horaria o la moneda de ese bloque no son de México, la calculadora compara en bruto, sin ISR ni IMSS (08/EVAL-OFERTA) |
| `fuente` | La declaración del titular, `PREF-U##` (PREF-FUENTES), con el recibo de nómina si lo dio |
| `duracion` | Solo en un temporal: cuánto dura, con las palabras del titular, como «12 meses» o «al firmar» |
| `fuera_de_nomina` | Opcional, solo en un `efectivo` con concepto `sueldo` que no es el sueldo base: `true` si la empresa lo paga fuera de nómina (nómina mixta). La calculadora lo cuenta completo, sin ISR, sin cuota del IMSS y sin sumarlo al salario base de cotización, y calcula lo que el titular deja de recibir por eso (valor perdido, 08/EVAL-OFERTA). No va en los paquetes objetivo y mínimo |
| `cuenta` | Opcional: cuánto cuenta, si no es su valor por defecto. Un objeto con `porcentaje` (de 0 a 100), `motivo` y `fuente`, que cita la declaración del titular (`PREF-U##`). Un temporal y un descuento no lo llevan; unas acciones, solo en un plan de compra con descuento |

**Tipos de componente:** el tipo decide cuánto cuenta por defecto y en qué escenario entra. El escenario conservador cuenta los variables en 0; el de referencia, en su monto típico (08/EVAL-OFERTA). «Cuánto cuenta» es la parte del monto, de 0 a 100 %, que el titular de verdad recibe o usa, y es la que suma al neto. El ISR y la cuota del IMSS se calculan sobre lo que paga la empresa: en un reembolso, solo la parte que se usa; en los demás tipos, el monto completo, aunque el titular le dé menos valor.

| Tipo | Qué es | Cuánto cuenta por defecto |
| --- | --- | --- |
| `efectivo` | Dinero que se paga siempre, sin depender de metas ni resultados. Uno anual es garantizado, como un bono fijo que se paga cada año | 100 % |
| `especie` | Un bien o servicio que paga la empresa, como el comedor o un automóvil, por lo que costaría comprarlo | 100 % |
| `reembolso` | Lo que la empresa paga solo si el titular gasta, como colegiaturas o gastos médicos | Sin valor por defecto: hasta que el titular diga cuánto usaría, queda por decidir |
| `seguro` | Un seguro que paga la empresa, como el de gastos médicos mayores o el de vida. Se compara por su cobertura, no por un monto, y no entra en el ISR ni en la cuota del IMSS | No aplica: si solo un lado lo tiene, el otro resta lo que diga su cotización privada |
| `variable` | Un pago que depende de metas o resultados, como un bono de desempeño, comisiones o la PTU, que es siempre variable. Su monto es el típico: el promedio que cobró los últimos años, con su fuente, en una sola cifra. Sin él, va `"pendiente"` | 100 % del monto típico |
| `temporal` | Un pago que no se repite cada año, como un bono de firma o de retención. Va aparte, fuera de los totales, con su monto y su duración | No aplica |
| `de_ley` | El aguinaldo o la prima vacacional (su `concepto`). Con `"monto": "ley"`, la calculadora usa el mínimo de ley sobre el sueldo base: 15 días de aguinaldo, o el 25 % de los días de vacaciones que da la antigüedad (`antiguedad_años`). Si es mayor, lleva la cifra | 100 % |
| `descuento` | Lo que la empresa le cobra al titular, como la cuota sindical o su parte del comedor o del transporte. Se resta del neto, después del ISR. La aportación del titular al fondo de ahorro no es un descuento: es su dinero y le regresa | Siempre 100 %, aunque no use lo que se le cobra; no se cambia |
| `acciones` | Acciones de la empresa o de su grupo, con su subtipo (ver «Acciones», abajo). Valen 0 en el escenario conservador y, en el de referencia, lo que madura en un año típico; las de una empresa privada van aparte, fuera de todo total | No aplica, salvo en un plan de compra con descuento, que no tiene valor por defecto: es la parte de la aportación máxima que haría el titular |

**Seguros:** cada seguro lleva, en lugar de `concepto`, `periodicidad`, `monto` y `cuenta`, estos campos fijos, para poner los dos lados uno junto al otro. La calculadora los muestra lado a lado y no decide cuál es mejor. Un campo que el titular no sabe va `"pendiente"`: queda en la lista de pendientes, sin cambiar las cifras.

| Campo | Qué lleva |
| --- | --- |
| `suma_asegurada` | Lo más que paga el seguro, en pesos |
| `deducible` | Lo que paga el asegurado antes de que el seguro pague, en pesos. Un seguro sin deducible, como uno de vida, lleva `0` |
| `coaseguro` | El porcentaje de cada gasto que paga el asegurado, de 0 a 100. Uno sin coaseguro lleva `0` |
| `cubre` | A quiénes cubre: una lista, sin repetir, de `"titular"`, `"pareja"`, `"hijos"` y `"padres"` |
| `cotizacion` | Opcional: lo que le costaría al titular comprar este seguro por su cuenta, con `monto_anual` (en pesos), `fecha` (AAAA-MM-DD) y `fuente`, que aquí cita la declaración del titular (`PREF-U##`); en una oferta, de dónde salió. Se usa solo cuando la oferta no trae el seguro: ese costo se resta del neto de la oferta. Sin cotización, la oferta queda sin total |

Por ejemplo, con montos ficticios:

```json
{
  "nombre": "Seguro de gastos médicos mayores",
  "tipo": "seguro",
  "suma_asegurada": 5000000,
  "deducible": 20000,
  "coaseguro": 10,
  "cubre": ["titular", "pareja", "hijos"],
  "moneda": "MXN",
  "fuente": "PREF-U07, póliza de la empresa",
  "cotizacion": {
    "monto_anual": 18000,
    "fecha": "2026-11-20",
    "fuente": "PREF-U07, cotización de una aseguradora"
  }
}
```

**Acciones:** unas acciones llevan, en lugar de `concepto`, `periodicidad` y `monto`, los campos de su subtipo, para que el agente no improvise cómo valorarlas. Sus precios y montos van en la moneda en que los da la empresa, sin proyectar crecimiento; la calculadora los lleva a la moneda de PREF-UBICACION con el tipo de cambio.

| Subtipo | Qué es | Campos propios |
| --- | --- | --- |
| `asignacion_monto` | Acciones por un monto en dinero, como «10 mil dólares en acciones». Se tratan como un plan que madura en un año | `monto` |
| `asignacion_numero` | Un número de acciones, como «200 acciones». Se tratan como un plan que madura en un año | `numero` y `precio` |
| `maduracion` | Acciones asignadas que se van ganando según un calendario, si el titular sigue en la empresa, a veces después de un periodo de espera | `numero` y `precio`, o solo `monto`, y `calendario` |
| `opciones` | El derecho a comprar un número de acciones a un precio fijo, que se gana según un calendario. Valen solo su valor actual: el precio menos el de compra, por su número, nunca menos de 0 | `numero`, `precio`, `precio_compra` y `calendario` |
| `compra_con_descuento` | Un plan para comprar acciones con descuento con parte del sueldo. Vale el descuento por lo que el titular aportaría | `monto`, `descuento_porcentaje` y `cuenta` |
| `revisar` | Lo que no encaja en ninguno, como acciones fantasma o un reparto de utilidades en acciones. No se valora: la calculadora lo avisa | Solo `descripcion`, sin `empresa` ni `moneda` |

| Campo | Qué lleva |
| --- | --- |
| `subtipo` | Uno de la tabla de arriba |
| `empresa` | `"en_bolsa"` si sus acciones cotizan en una bolsa de valores, o `"privada"` si no. Las de una empresa privada no se pueden vender cuando uno quiere: van aparte, con el precio que dice la empresa, fuera de todo total |
| `moneda` | La de sus precios y montos, como `"USD"` |
| `tipo_de_cambio` | Solo si su `moneda` no es la de PREF-UBICACION: cuántas unidades de esa vale una de la suya, con `valor`, `fecha` (AAAA-MM-DD) y `fuente` |
| `numero` | Cuántas acciones se asignaron, o `"pendiente"` |
| `precio` | El precio por acción, con `monto`, `fecha` y `fuente`: en una empresa en bolsa, el de cierre de un día; en una privada, el que dice la empresa. O `"pendiente"` |
| `monto` | En una asignación o un plan en dinero, lo asignado; en un plan de compra, lo más que deja aportar al año. O `"pendiente"` |
| `precio_compra` | En opciones, el precio al que se compran, o `"pendiente"` |
| `descuento_porcentaje` | En un plan de compra, el descuento sobre el precio, de 0 a 100, o `"pendiente"` |
| `cuenta` | En un plan de compra, qué parte de lo más que deja aportar aportaría el titular, como en los demás componentes. Sin ella, queda por decidir |
| `calendario` | Cada fecha en que madura una parte, en orden: el mes desde el inicio (`mes`, desde 1) y el porcentaje de lo asignado (`porcentaje`); suman 100. O `"pendiente"` |
| `asignaciones_nuevas` | Opcional: `true` si hay asignaciones nuevas cada año, o `false` si no. Sin él, se pregunta |
| `sin_madurar` | Opcional, solo en el paquete actual: las acciones que aún no maduran y que el titular perdería al renunciar, en número o, en un plan en dinero, en dinero. Sin él, se pregunta |
| `descripcion` | Solo en `revisar`: qué son, con las palabras del titular o del reclutador |

Por ejemplo, con montos ficticios, un plan de 400 acciones que madura en cuatro años, la cuarta parte cada año:

```json
{
  "nombre": "Plan de acciones",
  "tipo": "acciones",
  "subtipo": "maduracion",
  "empresa": "en_bolsa",
  "numero": 400,
  "precio": {
    "monto": 25,
    "fecha": "2026-11-27",
    "fuente": "Precio de cierre en la bolsa, consultado el 2026-11-28"
  },
  "moneda": "USD",
  "tipo_de_cambio": {
    "valor": 18.5,
    "fecha": "2026-11-27",
    "fuente": "Tipo de cambio publicado por el Banco de México"
  },
  "calendario": [
    {"mes": 12, "porcentaje": 25},
    {"mes": 24, "porcentaje": 25},
    {"mes": 36, "porcentaje": 25},
    {"mes": 48, "porcentaje": 25}
  ],
  "asignaciones_nuevas": true,
  "sin_madurar": 200,
  "fuente": "PREF-U08, estado de cuenta del plan"
}
```

**Conceptos fiscales:** la lista es cerrada; un concepto que no está aquí detiene la calculadora. Los topes se miden en UMA (Unidad de Medida y Actualización, el valor oficial que usan las leyes para fijar montos) y, con sus fuentes, están en `herramientas/fiscal_mx.json`. La cuota obrera del IMSS es la parte de las cuotas del Seguro Social que se descuenta al trabajador; se calcula sobre el salario base de cotización, que es el sueldo diario más la parte diaria de las prestaciones que la ley suma.

| Concepto | Qué es | ISR | Cuota del IMSS |
| --- | --- | --- | --- |
| `sueldo` | El sueldo base y cualquier pago en efectivo sin otro concepto, como un bono fijo | Paga completo | Cuenta completo |
| `aguinaldo` | El aguinaldo y las demás gratificaciones del año | Exento hasta 30 UMA diarias al año | Cuenta completo |
| `prima_vacacional` | La prima vacacional | Exenta hasta 15 UMA diarias al año | Cuenta completa |
| `ptu` | La participación en las utilidades | Exenta hasta 15 UMA diarias al año | No cuenta |
| `vales_despensa` | Vales o monedero de despensa | Exentos, con el tope de previsión social | Cuenta lo que pasa del 40 % de la UMA diaria por día |
| `fondo_ahorro` | Lo que aporta la empresa a un fondo de ahorro al que el titular aporta lo mismo y del que retira a lo más dos veces al año; si no cumple, el concepto es `sueldo`. La aportación del titular no es un componente | Exento hasta el 13 % de los componentes `sueldo` y 1.3 UMA anuales | No cuenta |
| `prevision_social` | Otra previsión social general, como becas, guardería o ayuda para actividades culturales o deportivas | Exenta, con el tope de previsión social | Cuenta completa |
| `reembolso_medico` | Reembolso de gastos médicos, dentales, hospitalarios o de funeral | Exento | Cuenta completo |

- **Tope de previsión social:** si el resto del ingreso, exento o no, más los vales y la previsión social pasan de 7 UMA anuales, de estos dos solo queda exento lo mayor entre una UMA anual y lo que le falte al resto para llegar a las 7 (LISR art. 93).
- **Un tope por concepto:** dos componentes con el mismo concepto, como dos pagos de prima vacacional, comparten el tope.
- **La cuota del IMSS:** la obrera, sobre el salario base de cotización que suman los conceptos, hasta 25 UMA diarias.

**Reglas del bloque:**

- Un solo componente lleva `"base": true`, es un efectivo mensual y su concepto es `sueldo`.
- Los montos van siempre en bruto: la calculadora no hace la cuenta de neto a bruto.
- Cada componente lleva los campos de su tipo, y solo esos.
- El aguinaldo y la prima vacacional van siempre, aunque sean de ley: la calculadora cuenta los de ley en una oferta que no los menciona, y avisa si faltan aquí.
- Si la prima vacacional es de ley (`"monto": "ley"`), el bloque lleva junto a `"componentes"` el campo `"antiguedad_años"`: los años de servicio cumplidos en el empleo actual, que declare el titular, como un entero. Menos de un año cuenta como el primero.

**Excepción a «Cómo comparar»:** la calculadora compara una oferta contra este paquete y contra los paquetes objetivo y mínimo en neto, con el ISR anual y la cuota obrera del IMSS calculados con la ley vigente en México (ADR 0015). Lleva cada lado de bruto a neto, que «Cómo comparar» no permite. La excepción vale solo para ofertas: las vacantes se comparan como dice arriba.

## PREF-CONTRATACION — Duración y relación

| Condición | Decisión | Aplicación |
| --- | --- | --- |
| Duración | «pendiente»: qué duraciones acepta (indefinida, temporal, por proyecto) | |
| Relación | «pendiente»: qué relaciones acepta (empleo asalariado, contrato como independiente, honorarios o factura) | |
| Intermediarios | «pendiente»: si acepta la contratación a través de una consultora o agencia | |

Si la vacante no aclara duración o relación, cada criterio queda pendiente. No deducir la relación por la modalidad, la moneda o la empresa. «Tiempo completo» no implica «indefinido»: jornada, duración y relación se evalúan por separado.

## PREF-JORNADA — Horario

| Aspecto | Decisión | Aplicación |
| --- | --- | --- |
| Horario | «pendiente» | |
| Fines de semana | «pendiente» | |
| Guardias y turnos rotativos | «pendiente» | |
| Turnos nocturnos | «pendiente» | |
| Remoto con otra zona horaria | «pendiente»: ventana de horas, en la zona horaria del bloque, en que acepta trabajar | Es una ventana para ubicar la jornada, no una jornada de esa duración ni disponibilidad permanente |

En remoto, distinguir la zona horaria del equipo del horario que el titular tendría que cubrir en la suya.

## PREF-DISPONIBILIDAD — Viajes e incorporación

- **Viajes:** «pendiente»: si acepta viajar (dentro de su país o al extranjero) y con qué límite de frecuencia o duración. Aceptarlos sin límite no autoriza viajes ilimitados ni reubicación.
- **Incorporación:** «pendiente»: tiempo que necesita para empezar después de aceptar una oferta. La fecha concreta se acuerda con la oferta.

## PREF-PENDIENTES

Lo que el titular no supo o no quiso decidir todavía, con `PREF-P##` y cuándo conviene resolverlo. Al resolverse, sale de la tabla y pasa a una línea de resueltos, con la sección donde quedó.

| ID | Pendiente | Tratamiento |
| --- | --- | --- |

## PREF-FUENTES — Declaraciones del titular

Cada bloque de respuestas del titular recibe un `PREF-U##` correlativo, con la fecha en la zona horaria del bloque. Las cifras, alcances y denominaciones se anotan con sus palabras.

| ID | Fecha | Contenido |
| --- | --- | --- |
