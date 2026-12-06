# 08 — Evaluación de vacantes

**Versión:** 1.15 — 2026-12-05 — Vacantes de bolsa sin detalle: el detalle lo lee el agente con su navegador, con el tope de cada pedido, y no el script hasta una señal anti-bot (EVAL-FLUJO).
**Estado:** método de la plantilla. Las condiciones salen de 04 y las familias de 05; queda listo con el paso 5 de `/configurar` (Habilidades y roles).
**Evaluaciones vigentes desde:** 1.0. Sube a la versión nueva solo si el cambio altera la clasificación de requisitos, las categorías, la elección de núcleos, la cobertura o las condiciones. Un cambio en la fórmula del nivel o en los pesos no lo sube, porque la herramienta recalcula las estrellas desde `nucleos` (EVAL-ENCAJE). Un cambio de 04 tampoco: lo cubre la regla de EVAL-REGISTRO.

## EVAL-ALCANCE — Responsabilidad

Comparar los requisitos y condiciones de una vacante con la trayectoria y las preferencias, distinguiendo evidencia, experiencia transferible, brechas e incógnitas. La evaluación sirve para que el titular decida si postula y alimenta la adaptación del CV (09). El titular postula manualmente.

## EVAL-REGLAS — Reglas generales

- **Insumos:** la descripción y la evidencia fechadas de la vacante, el maestro (02), las preferencias (04) y el mapa de habilidades (05).
- **Dimensiones separadas:** vigencia, antigüedad, encaje profesional, condiciones y estado de postulación se evalúan por separado. Ninguna modifica a otra.
- **Habilidad ausente del CV:** no es carencia confirmada. Buscarla en el maestro y preguntar si es determinante (EVAL-PREGUNTAS).
- **Requisitos y contexto:** distinguir requisito obligatorio de deseable, y contexto laboral de académico o introductorio.
- **Nivel:** no inferir seniority, dominio ni credenciales por títulos, antigüedad o empresas.
- **Justificación:** explicar correspondencias y límites con referencias concretas al perfil.
- **Puntuación:** el nivel de encaje no es probabilidad de contratación.
- **Perfil intacto:** no alterar el perfil para que coincida con un anuncio.

## EVAL-ACUERDOS — Valores por defecto y decisiones del titular

**Valores por defecto (ajustables):**

- **Pesos del encaje:** las estrellas que vale un núcleo según su categoría son Directa 5, Transferible 3, Académica/formativa 1.5, Insuficiente 0 (EVAL-ENCAJE). La herramienta de registros lee estos números para calcular el encaje en `leer`, `informe` y la instantánea (11/REG-CAMPOS, `evaluaciones`): si el titular cambia uno, se cambia aquí, en cifras, con punto decimal y entre 0 y 5, y las evaluaciones guardadas toman el nivel nuevo sin reevaluarse. Sin esta línea valen 5, 3, 1.5 y 0, en ese orden.
- **Marca «antigua»:** a partir de 20 días publicada (EVAL-ANTIGUEDAD). Señala las vacantes abiertas hace tiempo para que el titular lo considere al decidir; no excluye. La herramienta de registros lee el número de esta línea para `informe` y la instantánea (11/REG-CAMPOS, `informes`): si el titular lo cambia, se cambia aquí, en cifras, y sin esta línea vale 20.

**Decisiones del titular:** si el titular cambia un valor por defecto, el cambio se anota aquí, con ID `EVAL-U##` y fecha, y se aplica en la sección que lo usa. Sus condiciones no se anotan aquí: su autoridad es 04 (EVAL-CONDICIONES).

| ID | Fecha | Decisión |
| --- | --- | --- |

## EVAL-FLUJO — Secuencia de trabajo

1. **Búsqueda (07):** al terminar, evaluar cada vacante relacionada con alguna familia ROL de 05. Si la relación es dudosa, se evalúa. Las demás se cuentan en una línea y no se evalúan; si el titular pide alguna, se evalúa.
2. **Por vacante, en este orden:** condiciones (EVAL-CONDICIONES). Si 04 excluye tipos de puesto, se empieza por «Tipo de puesto», que se ve en el título o en el anuncio: si no cumple, se registra `Excluida` sin extraer requisitos (07). Si la vacante no quedó excluida, clasificación de requisitos (EVAL-REQUISITOS) y encaje (EVAL-ENCAJE). Reutilizar una evaluación guardada cuando aplique (EVAL-REGISTRO).
3. **Registrar** cada evaluación en la pestaña `evaluaciones` (EVAL-REGISTRO), y la tabla resumen en `informes` (EVAL-INFORME), según 07/BUS-REGISTRO.
4. **Entregar solo la tabla resumen** (EVAL-INFORME): la que da `informe` de la herramienta de 11/REG-LOCAL, con las estrellas y el orden que calcula. Sin preguntas ni detalle.
5. **Cuando el titular pregunta por una vacante:** si hace falta, preguntarle lo que pueda cambiar el resultado (EVAL-PREGUNTAS); después, entregar el detalle.
6. **Si le interesa:** generar el CV (09) a partir del detalle.

No se gastan preguntas ni detalle en vacantes que el titular no pidió.

**Vacantes de bolsa sin detalle:** de una bolsa de empleo, la descripción solo está en el detalle de cada vacante, que el agente lee con su navegador solo para las que el script pone en `por_leer`, hasta un tope por pedido (07/BUS-BOLSAS). Una vacante cuyo detalle sigue pendiente queda registrada sin evaluación: sin descripción no hay requisitos ni encaje. La tabla la muestra como «Falta el detalle» (EVAL-INFORME) hasta que una búsqueda posterior lea su detalle y se evalúe.

- **Exclusión desde la tarjeta:** antes de esperar el detalle, se revisan las condiciones que ya muestra la tarjeta: el tipo de puesto en el título, la ubicación y el sueldo literal (`sueldo_literal`). Si una no cumple, la vacante se registra `Excluida` con la observación del listado, el texto literal de la tarjeta y sin requisitos, y ya no sale como pendiente. Lo que la tarjeta no muestra queda para el detalle.
- **Una dudosa conservada** se evalúa como cualquier otra cuando llega su detalle, aunque resulte poco relacionada: sus núcleos lo reflejan.

**Desde Web:** se evalúa una vacante que el titular nombra o pega, con los pasos 2, 5 y 6. Si la instantánea trae su evaluación y sigue vigente (EVAL-REGISTRO), se usa esa. Si no, se evalúa con la descripción leída en su anuncio oficial (07/BUS-ACCESO-WEB) o con la que pegó el titular, que es la única forma para una vacante de bolsa (07/BUS-PUNTUAL), y el agente calcula el encaje con la línea «Pesos del encaje» de EVAL-ACUERDOS, como indica EVAL-ENCAJE. Web no registra: si el titular quiere conservarla, la observación, los requisitos y la evaluación van en una nota para Code (00, «Cambios a los registros»), que Code aplica según 07/BUS-PUNTUAL. La evaluación de la nota trae los núcleos con su categoría y no trae estrellas: Code las calcula al registrar.

## EVAL-REQUISITOS — Extracción y tipo

Cada requisito se registra en `habilidades_vacante` (11) con su `tipo_requisito`, que anota lo que dice el anuncio. Clasificación:

| Situación en el anuncio | Tipo |
| --- | --- |
| Secciones separadas («Minimum/Required» y «Preferred/Nice to have») | El de su sección |
| Una sola lista con título que expresa necesidad («Qualifications», «Requirements», «What you'll need», «Must have») sin sección de preferidos | Obligatorio |
| Requisito matizado dentro de una lista obligatoria («ideally», «a plus», «preferably», «bonus», «is valued», «is preferred», «highly desirable») | Deseable, solo ese requisito |
| Aparece solo en responsabilidades o en la descripción del puesto | En funciones |
| Alternativas («Python, R or SQL»; «Bachelor's degree in X, Y or a related field») | Una fila por opción, con el tipo de la lista; se cubren si se cubre cualquiera |
| Ejemplos («such as Python or R»; «or similar»; «and other») | Una fila por herramienta nombrada, como alternativas. «Or similar» u «other» admiten evidencia equivalente |
| Requisitos juntos («SQL and Python») | Una fila por requisito; se evalúan aparte |
| Título neutro, que no expresa necesidad («Skills», «About you»), que mezcla requisitos matizados y no matizados, o redacción que no permite decidir | Ambiguo |

**Peso en la evaluación:**

| Tipo | Cuenta en la cobertura | Puede ser núcleo |
| --- | --- | --- |
| Obligatorio | Sí | Sí |
| Ambiguo | Sí, como obligatorio; el detalle lo marca «(amb.)» | Sí |
| En funciones | No | Sí; los núcleos suelen salir de las responsabilidades |
| Deseable | No | No; solo informe y CV |

Las preguntas sobre ambigüedades del anuncio no se le hacen al titular, porque solo la empresa puede aclararlas (EVAL-PREGUNTAS B).

## EVAL-ENCAJE — Categorías y nivel

### Categoría de cada requisito

Son las categorías de 09/CV-FLUJO, cada una con su localizador de 02 y el límite que importe:

| Categoría | Cuándo | Relación de 05 |
| --- | --- | --- |
| **Directa** | Evidencia laboral (EXP y PRY de 02) de lo mismo que se pide | Coincidencia exacta, variante o especialización |
| **Transferible** | Evidencia laboral de una capacidad útil para lo que se pide, ejercida en otra función | Transferencia propuesta |
| **Académica/formativa** | La evidencia viene solo de EDU, ACA o FOR | Cualquiera, en contexto académico |
| **Insuficiente** | 02 no la respalda. Motivo: **límite documentado** (p. ej., un curso introductorio frente a «experiencia profesional en X») o **no documentado** | Interés o aprendizaje |

- **Contexto de la evidencia:** la categoría depende de lo que pide el requisito. Si pide un título, el título de EDU cuenta como evidencia directa; si pide experiencia en X y X solo aparece en la tesis, es académica.
- **Varias evidencias:** se toma la más fuerte (directa > transferible > académica/formativa) y la otra se anota en el límite.
- **Años de experiencia:** se calculan con las fechas de 02 y solo en el contexto que pida el anuncio. Pasar del límite superior de un rango («2–5 years») no es una brecha.

### Núcleos

Son las dos o tres necesidades centrales del puesto, las mismas que identifica 09/CV-SINTESIS paso 1. Se eligen entre requisitos obligatorios, ambiguos y en funciones, nunca entre deseables. Cada núcleo recibe la categoría de su mejor evidencia. El detalle los muestra, para que el titular pueda corregir la elección.

### Nivel y cobertura

Se presentan como **estrellas · cobertura**, p. ej. **★★★☆☆ · 4/4, 1 solo académico**.

**Nivel**, calculado desde los núcleos:

- **Pesos:** cada núcleo vale las estrellas de su categoría en la línea «Pesos del encaje» de EVAL-ACUERDOS.
- **Encaje exacto:** el promedio de las estrellas de los núcleos, cada núcleo con el mismo peso. Vale igual con dos núcleos que con tres.
- **Nivel:** el encaje exacto redondeado al entero, con los empates en .5 hacia abajo (2.5 da ★★☆☆☆).
- **Mínimo:** si algún núcleo no es insuficiente, el nivel es al menos ★☆☆☆☆. ☆☆☆☆☆ queda solo para cuando todos los núcleos son insuficientes.
- **Excluidas:** no tienen encaje.
- **En Code,** la cuenta la hace la herramienta de registros desde `nucleos` (11/REG-CAMPOS); el agente solo decide la categoría de cada núcleo.

Ejemplos con los pesos por defecto, con D directa, T transferible, A académica/formativa e I insuficiente:

| Núcleos | Encaje exacto | Nivel |
| --- | --- | --- |
| D D D | 5 | ★★★★★ |
| D D I | 3.3 | ★★★☆☆ |
| D T A | 3.2 | ★★★☆☆ |
| D I | 2.5 | ★★☆☆☆ |
| T I I | 1.0 | ★☆☆☆☆ |
| A I I | 0.5 | ★☆☆☆☆ |
| I I I | 0 | ☆☆☆☆☆ |

Siempre se muestran las cinco posiciones, con estrellas y no solo con un número, para que no se confunda la dirección de la escala; el detalle agrega el encaje exacto entre paréntesis (EVAL-INFORME). ★★★★★ no exige cubrir todos los obligatorios: la cobertura se reporta aparte, para distinguir «¿tengo lo central?» de «¿cuánto de la lista cubro?».

**Cobertura:** `X/Y`, donde Y es el número de requisitos obligatorios y ambiguos (un grupo de alternativas cuenta como uno) y X, los cubiertos con cualquier categoría salvo insuficiente. Si alguno se cubre solo con evidencia académica o formativa, se agrega `, N solo académico` (o `académicos`).

**Por qué un promedio:** un solo núcleo insuficiente no hunde una vacante con los demás núcleos directos, y la escala separa «me falta un tema puntual» de «tengo poco que ver con el puesto». Los requisitos menores no diluyen el resultado, porque solo entran los núcleos; las alertas de EVAL-INFORME siguen diciendo qué falta. Los pesos son arbitrarios, pero están escritos en EVAL-ACUERDOS y se pueden recalibrar con evaluaciones reales.

## EVAL-CONDICIONES — Condiciones excluyentes

Las condiciones vienen de 04, tal como el titular las declaró: un criterio de 04 que sea preferencia o que siga pendiente no excluye (04/PREF-USO). Cada condición se marca **Cumple**, **No cumple** o **Pendiente**:

| Condición (04) | No cumple si… | Cumple si… | Pendiente si… |
| --- | --- | --- | --- |
| Modalidad (PREF-MODALIDAD), solo si 04 no acepta alguna | Solo ofrece modalidades que 04 no acepta | Ofrece alguna modalidad que 04 acepta | No publica la modalidad |
| Ubicación presencial o híbrida (PREF-UBICACION, PREF-MODALIDAD) | Ninguna sede está en la región de 04, exige más días presenciales que el máximo de 04, o exige reubicarse y 04 no lo acepta | Alguna sede está en la región de 04, con una asistencia dentro del máximo | La ubicación es demasiado general, no se publica o nombra una división de 04 sin nombrar una localidad aceptada |
| Remoto (PREF-UBICACION) | El alcance del remoto de 04 no cubre el país de la vacante, o la vacante se restringe a países o regiones que excluyen trabajar desde la residencia del titular (02 §2) | Está dentro del alcance y permite trabajar desde su residencia | Dice solo «Remote», sin país ni restricción |
| Sueldo (PREF-COMPENSACION) | El máximo publicado, llevado a sueldo base bruto mensual, es menor al sueldo base del paquete mínimo | El mínimo publicado, llevado a esa base, alcanza el sueldo base del paquete mínimo; se anota aparte si supera el del paquete objetivo | No se publica, el rango incluye el sueldo base del mínimo, no se puede llevar a sueldo base bruto mensual sin suponer nada o no está claro qué incluye |
| Duración (PREF-CONTRATACION) | Es una duración que 04 no acepta | Es una duración que 04 acepta | No se aclara; «full-time» describe la jornada, no la duración |
| Relación (PREF-CONTRATACION) | Es una relación o un intermediario que 04 no acepta | Es una relación aceptada, directa o con un intermediario aceptado | No se aclara |
| Horario (PREF-JORNADA) | Exige días, guardias o turnos que 04 no acepta, o en remoto una jornada fuera de su ventana | El horario está dentro de lo que acepta 04 | No se menciona |
| Viajes (PREF-DISPONIBILIDAD), solo si 04 les pone un límite | Exige viajes por encima del límite | No exige viajes o están dentro del límite | Menciona viajes sin frecuencia ni duración |
| Tipo de puesto (PREF-TIPOS), solo si 04 excluye alguno | Es de un tipo excluido, por el título o el anuncio | Ni el título ni el anuncio lo indican | — |

- **Tipo de puesto:** se reconoce con los términos que 04 anota para cada tipo; manda esa lista. Estas señales sirven para llenarla en prácticas y puestos para recién egresados: intern, internship, practicante, becario, pasante, trainee, new grad, new college grad, NCG o recién egresado en el título o el anuncio, y el requisito de estar inscrito como estudiante o de haber egresado hace poco.
- **Viajes sin límite en 04:** no son condición; solo se anotan si el anuncio los menciona.
- **Montos:** se comparan según 04/PREF-COMPENSACION («Cómo comparar»). Solo cuenta el sueldo base de los paquetes objetivo y mínimo: sus prestaciones no excluyen vacantes, porque casi ninguna las publica; se revisan cuando llega una oferta (EVAL-OFERTA).
- **Resultado:**
  - **Excluida:** alguna condición no cumple. La evaluación se detiene: no se eligen núcleos ni se calcula el encaje (EVAL-ENCAJE).
  - **Sin exclusiones:** se continúa y se listan los pendientes. Un pendiente no impide postular: el titular lo aclara en el proceso.

## EVAL-ANTIGUEDAD — Tiempo publicada

Dimensión aparte: no modifica el encaje ni las condiciones. Se calcula al armar la tabla, con la fecha de ese día y la fecha más antigua conocida de la vacante:

| Dato disponible | Se muestra |
| --- | --- |
| `fecha_publicacion` | `N d`, contando desde la más antigua entre `fecha_publicacion` y `primera_deteccion` |
| Solo fecha relativa de la fuente («hace 3 días») | `~N d (relativa)`. No se guarda, porque 11 no admite fechas relativas. Si `primera_deteccion` es más antigua, manda esta |
| Solo `primera_deteccion` anterior al día de hoy | `≥ N d` |
| Nada | `—` |

- **Marca «antigua»:** a partir del umbral de EVAL-ACUERDOS, 20 días por defecto. Es una señal y no excluye la vacante.
- **Republicaciones:** la fecha publicada puede ser de una republicación. Con el tiempo, `primera_deteccion` corrige esto. La fecha confiable de cada empresa se define en su ficha de 06 y en 07.

## EVAL-PREGUNTAS — Preguntas prioritarias

**A. Para el titular.** Solo cuando pregunta por una vacante y antes de entregar el detalle:

- Se pregunta por hechos que no están en 02, solo si la respuesta puede cambiar las estrellas (por la categoría de un núcleo, EVAL-ENCAJE), la cobertura o el conteo de requisitos «solo académicos». Si no cambiaría nada, no se pregunta.
- Todas las preguntas van en un solo bloque, ordenadas por impacto.
- Las respuestas valen para el resto de la sesión y se juntan, con fecha, como **propuestas para 02**. No se recalculan otras vacantes salvo que el titular las pida.

**B. Para aclarar en el proceso:** las hace el titular, nunca el agente. Incluyen las condiciones pendientes y los requisitos ambiguos que sean núcleo o estén marcados como insuficientes. Van en el detalle.

## EVAL-INFORME — Tabla resumen y detalle

### Tabla resumen

Es lo que se entrega tras una búsqueda. Se ordena por estrellas, luego por encaje exacto (EVAL-ENCAJE) y luego la vacante más nueva primero, por la fecha desde la que cuenta su antigüedad. Las excluidas van al final, con su motivo. En Code, este orden lo da `informe`:

| Vacante | Encaje | Antigüedad | Alertas |
| --- | --- | --- | --- |
| [Job ID — título](URL) | ★★★☆☆ · 4/4, 1 solo académico | 18 d | — |
| [Job ID — título](URL) | ★★★☆☆ · 8/10 | 19 d | Pendiente: remoto |
| [Job ID — título](URL) | ★☆☆☆☆ · 10/12, 2 solo académicos | 12 d | Insuficiente: núcleo A · Académica: núcleo B |
| [Job ID — título](URL) | — | 25 d · antigua | **Excluida:** duración «6-month contract» |

La tabla muestra solo las estrellas y la cobertura; el encaje exacto va en el detalle.

**Alertas:** solo lo que puede pesar en la decisión de postular.

- **Sin exclusiones:** los núcleos `Insuficiente` y luego los `Académica/formativa`, con el nombre guardado en `nucleos` y separados por `;`. Después, los pendientes que no sean sueldo, duración, relación ni horario (como modalidad, ubicación, remoto o viajes), porque esos cuatro casi nunca se publican y quedan pendientes en casi todas. Si no hay nada, `—`.
- **Excluida:** el motivo, con la condición y el texto literal.
- Los núcleos directos y transferibles, y los cuatro pendientes habituales, se ven en el detalle.

**Falta el detalle:** una vacante de bolsa observada en la búsqueda que todavía no tiene evaluación (EVAL-FLUJO) sale entre las evaluadas y las excluidas, con `Falta el detalle` en lugar del encaje y, en alertas, lo que dice su tarjeta: sueldo, región y modalidad, cuando se conocen. En la columna de la empresa, una vacante de bolsa muestra la empresa literal, también «Empresa confidencial». `informe` agrega estas filas solo: no se escriben en `informes`.

Debajo de la tabla, una línea: «N sin relación con las familias de 05: no evaluadas».

**Registro en `informes` (11):** al final del registro de la búsqueda (07/BUS-REGISTRO), una fila por vacante de la tabla, en cualquier orden, con `busqueda_id`, `vacante_id` y la `evaluacion_id` que se muestra. Encaje, antigüedad y alertas no se guardan: los calcula la herramienta de 11/REG-LOCAL, con el mismo formato y el mismo orden de esta tabla. La línea de no evaluadas no se guarda.

**Consultarla después,** la tabla no se rehace:

- **En Code:** `informe` de la herramienta de 11/REG-LOCAL da la tabla de una búsqueda ya calculada, y `leer` las filas del detalle de una vacante: la de `vacantes`, la de su `ultima_observacion_id`, la evaluación que muestra la tabla y sus requisitos en `habilidades_vacante`, cuyo conjunto vigente es el de la última observación analizada (11/REG-IDENTIDAD).
- **En Web:** la instantánea (11/REG-INSTANTANEA) trae la tabla de las últimas búsquedas en `informes.md` y el detalle de cada vacante evaluada no cerrada en `vacantes.md`, con su antigüedad a la fecha de exportación.
- **Límite:** el texto del anuncio no se guarda (11/REG-DECISIONES), así que el detalle sale de los requisitos registrados.

### Detalle

Se entrega solo cuando el titular pregunta por una vacante y, si hacía falta, después de resolver las preguntas A:

1. **Encabezado:** empresa, Job ID, título, enlace, ubicación literal (con el lugar de la región de 04 que le corresponde, si aplica), modalidad literal, fecha de publicación, antigüedad y familia de 05.
2. **Encaje** y **condiciones**, en dos líneas: el encaje con su valor exacto entre paréntesis, con un decimal y punto, y la cobertura, `★★★☆☆ (3.3) · 10/15`; las condiciones completas, `Sin exclusiones · pendientes: …` con todos los pendientes, o `Excluida: …`.
3. **Núcleos:** núcleo, categoría, evidencia y límite.
4. **Requisitos:** tabla completa con requisito literal, tipo, categoría, evidencia y límite.
5. **Para el CV (09):** núcleos y evidencias a destacar, y qué presentar solo como formación. Es la entrada de CV-SINTESIS paso 1; la tabla de requisitos sirve como base de CV-TRAZA.
6. **Para aclarar en el proceso** (EVAL-PREGUNTAS B).

Requisitos en el idioma del anuncio; lo demás en español.

## EVAL-REGISTRO — Pestaña `evaluaciones`

El esquema está en 11. Sirve para no volver a evaluar una vacante que reaparece en otra búsqueda.

- **Una fila por evaluación,** incluidas las excluidas. No se registran las vacantes no evaluadas por no tener relación con las familias de 05.
- **Reutilización:** una vacante que reaparece usa su última evaluación si la observación evaluada sigue teniendo el conjunto vigente de habilidades (11/REG-IDENTIDAD) y si `version_perfil` y `version_evaluacion` son iguales o posteriores a «Evaluaciones vigentes desde» de 02 y de 08, respectivamente. Las versiones se comparan número por número (1.10 es posterior a 1.9). Si 04 cambió después de `fecha_evaluacion`, se reevalúan las condiciones. Si algo cambió, se agrega una fila nueva.
- **Aclaraciones:** si las preguntas A cambian el resultado, se actualiza la misma fila; git conserva la versión anterior (11/REG-LOCAL, «Historial y respaldo»).
- **Núcleos:** las estrellas salen siempre de los núcleos guardados en `nucleos` (EVAL-ENCAJE), así que el detalle de una vacante evaluada antes usa esos mismos núcleos.
- **No se guardan** las categorías por requisito (el detalle las regenera con `habilidades_vacante` y 02), la familia ROL, la antigüedad (se calcula) ni notas.

## EVAL-OFERTA — Comparar una oferta

**Cuándo:** el titular pide comparar una oferta, como «compara esta oferta». Una oferta es la compensación completa que una empresa le propone durante el proceso, de palabra en una entrevista o en una carta de oferta. No es una vacante: el sueldo que publica un anuncio se compara en bruto con 04/PREF-COMPENSACION (EVAL-CONDICIONES). La oferta se compara contra el paquete actual del titular (04/PREF-PAQUETE) y contra sus paquetes objetivo y mínimo (04/PREF-COMPENSACION), en neto, con el ISR anual y la cuota obrera del IMSS calculados por la herramienta; es la excepción a «Cómo comparar» de 04 (ADR 0015).

**Paquete actual:** la herramienta lo lee del bloque de 04/PREF-PAQUETE. El paso 4 de `/configurar` ofrece llenarlo; si el titular lo dejó para cuando llegara una oferta, la sección está «pendiente» (un `PREF-P##` en 04/PREF-PENDIENTES). Si el bloque está sin llenar, por eso o porque la copia es anterior, la herramienta se detiene con código 2, así que, la primera vez que el titular pida comparar una oferta, el agente lo llena antes de correrla: le pide su recibo de nómina, porque los montos van en bruto, llena el bloque componente por componente con las reglas de 04/PREF-PAQUETE, como un cambio a 04, y resuelve el `PREF-P##` si lo hay. Si el titular no tiene empleo, el bloque es `{"sin_paquete_actual": true}`.

**Paquetes objetivo y mínimo:** la herramienta los lee de los bloques de 04/PREF-OBJETIVO y 04/PREF-MINIMO. Si alguno está sin llenar, se detiene con código 2: se llena con el paso 4 de `/configurar` (Compensación), con lo que diga el titular.

**Cómo se arma la oferta:** el agente escribe un archivo JSON con la estructura del bloque de 04/PREF-PAQUETE (los mismos campos, con las mismas reglas), con lo que dijo el titular y nada más:

- **Relación,** obligatoria, junto a `"componentes"`: `"relacion": "asalariado"` si es un empleo en nómina, o `"independiente"` si es un contrato por servicios profesionales, con factura. Sin ella, la herramienta no calcula (código 2): si el reclutador no lo aclaró, se le pregunta al titular antes de comparar. No se deduce de la empresa, la modalidad ni la moneda.
- Un componente por cada pago o prestación que nombró, con el sueldo base como `"base": true`, y con el mismo nombre que lleva en el paquete actual si también está ahí.
- Su `tipo`, de la tabla de 04/PREF-PAQUETE («Tipos de componente»):
  - **Variable:** su monto es el que dijo el reclutador; si dio un rango, va como `[bajo, alto]` y cuenta el punto más bajo. Si no dio un monto típico, va `"pendiente"`. La PTU es siempre variable.
  - **Temporal:** un bono de firma o de retención, con su `duracion` y, si es un solo pago, `"periodicidad": "unica"`.
  - **De ley:** si el reclutador dijo «aguinaldo de ley» o «prima vacacional de ley», va `"monto": "ley"`; si dio más días o una cifra, el monto en pesos. Lo que no mencionó no se agrega: la herramienta lo cuenta en su mínimo de ley.
  - **Seguro:** cada seguro que mencionó, como el de gastos médicos mayores o el de vida, con el mismo nombre y el mismo tipo que en el paquete actual, y sus campos de cobertura (04/PREF-PAQUETE, «Seguros»): suma asegurada, deducible, coaseguro y a quiénes cubre. Lo que el reclutador no dijo va `"pendiente"`. Si el reclutador confirmó que la oferta no trae un seguro del paquete actual, su nombre va en `"no_incluye"`. Si el paquete actual no tiene un seguro que la oferta sí trae, el seguro de la oferta lleva la `cotizacion` que dé el titular, con la fecha y la fuente de la cotización.
  - **Acciones:** con su `subtipo` y sus campos (04/PREF-PAQUETE, «Acciones»), solo con lo que dijo el reclutador o la carta de oferta; lo que no dijo va `"pendiente"`:
    - **Asignación:** «te damos 10 mil dólares en acciones» es `asignacion_monto`, con `monto`; «te damos 200 acciones», `asignacion_numero`, con `numero` y `precio`. Sin calendario: maduran en un año. Si maduran en varios años, es un plan con maduración.
    - **Plan con maduración:** `maduracion`, con `numero` y `precio` (o solo `monto` si se asignó en dinero) y su `calendario`, como lo dijo: «cuatro años, la cuarta parte cada año» son cuatro fechas, en los meses 12, 24, 36 y 48, del 25 % cada una; «un año de espera y luego cada mes» es el 25 % en el mes 12 y el resto repartido en los meses 13 a 48. No se completa un calendario que no dio.
    - **Opciones:** `opciones`, con `numero`, `precio`, `precio_compra` (el precio al que se compran) y `calendario`.
    - **Plan de compra con descuento:** `compra_con_descuento`, con `monto` (lo más que deja aportar al año), `descuento_porcentaje` y, solo si el titular lo dice, `cuenta`: qué parte de ese máximo aportaría.
    - **Lo que no encaja:** acciones fantasma, un reparto de utilidades en acciones o un esquema que no se entiende van como `revisar`, con su `descripcion`; no se fuerzan en otro subtipo.
    - **Empresa y precio:** `empresa` es `"en_bolsa"` si sus acciones cotizan en una bolsa, aunque sea en otro país, o `"privada"` si no. En bolsa, el agente consulta el precio de cierre del último día hábil, con su fecha y su fuente; en una privada, va el que dice la empresa, con su fuente. Nunca un precio estimado ni proyectado.
    - **Moneda:** la de los precios, como `"USD"`; si no es la de 04/PREF-UBICACION, el agente consulta el tipo de cambio de la misma fecha, con su fuente, en `tipo_de_cambio`.
    - **Asignaciones nuevas:** `"asignaciones_nuevas"` solo si el reclutador lo dijo; si no, la herramienta lo pregunta.
    - **En el paquete actual:** igual, más `"sin_madurar"`, las acciones que aún no maduran, del estado de cuenta del plan del titular.
  - **Descuento:** cada cobro que mencionó (cuota sindical, comedor, transporte u otro), sin `concepto` ni `cuenta`. Si el reclutador confirmó que no hay ninguno, la oferta lleva junto a `"componentes"` el campo `"sin_descuentos": true`; si no lo aclaró, no lleva nada y la herramienta lo pregunta.
- **Cuánto cuenta:** solo si el titular lo dice, como «del reembolso médico usaría la mitad», con su motivo y, en `fuente`, quién lo dijo y cuándo. Un reembolso no tiene valor por defecto: sin `cuenta`, queda por decidir. Si en el paquete actual el mismo componente cuenta un porcentaje distinto, la herramienta lo avisa; se revisa con el titular si debe contar igual.
- Su `concepto` fiscal, de la lista cerrada de 04/PREF-PAQUETE («Conceptos fiscales»). Un pago en efectivo que no es ninguno de los otros es `sueldo`. Un fondo de ahorro al que el titular no aporta lo mismo que la empresa, o del que retira más de dos veces al año, también es `sueldo`; si la oferta no lo aclara, se le pregunta al titular. La parte exenta no se escribe: la decide la herramienta con el concepto y sus topes.
- El monto en bruto, en el periodo en que lo dijo el reclutador. Si lo dio en neto, o el titular no lo recuerda, va `"pendiente"`: no se toma como 0, no se estima y no se hace la cuenta de neto a bruto.
- En `fuente`, quién lo dijo y cuándo, como «reclutador, entrevista del 2026-11-20» o «carta de oferta del 2026-11-25».
- No se agregan componentes que el titular no mencionó.
- **Prestaciones del objetivo y del mínimo:** la herramienta busca cada una en la oferta por su nombre, así que, si la oferta la trae, lleva el mismo nombre que en 04. Si el reclutador confirmó que la oferta no trae una, su nombre va en la lista `"no_incluye"`, junto a `"componentes"`, como `"no_incluye": ["Seguro de gastos médicos mayores"]`; si no lo aclaró, no va en ningún lado y la herramienta lo pregunta.
- **Si la oferta no cumple la ley:** solo con lo que dijo el reclutador o sabe el titular, sin suponerlo:
  - **Prestación de ley que no da:** si el reclutador dijo que no hay aguinaldo o prima vacacional, su concepto va en la lista `"no_da_de_ley"`, junto a `"componentes"`, como `"no_da_de_ley": ["aguinaldo"]`.
  - **Nómina mixta:** si una parte del sueldo se paga fuera de nómina, como «una parte por nómina y el resto en efectivo», el sueldo base es lo que va en nómina, y la otra parte, otro componente `efectivo` con concepto `sueldo` y `"fuera_de_nomina": true`. Si el titular cobra así hoy, su paquete actual lo anota igual.
  - **Honorarios que en la práctica son un empleo:** si la oferta paga por honorarios un trabajo en el que el titular seguiría las órdenes de la empresa, como un empleado (LFT art. 20), la oferta lleva `"relacion": "asalariado"`, porque en la práctica es un empleo, `"honorarios_como_empleo": true` y ningún componente `de_ley`. Si el titular da lo que le costaría por su cuenta un servicio médico como el del IMSS, va en `"cotizacion_servicio_medico"`, con `monto_anual`, `fecha` y `fuente`; si no, la herramienta lo deja por decidir.
- **Como independiente:** la oferta no lleva componentes `de_ley`, `no_da_de_ley`, `fuera_de_nomina` ni `honorarios_como_empleo`: un independiente no tiene prestaciones de ley. El pago va como un `efectivo` con concepto `sueldo`, sin IVA, y el sueldo base es su pago mensual. Junto a `"componentes"`, solo con lo que dé el titular:
  - **Seguridad social propia:** lo que le costaría por su cuenta, como la incorporación voluntaria al IMSS o un seguro privado, en `"cotizacion_seguridad_social"`, con `monto_anual`, `fecha` y `fuente`. Se resta del neto como un descuento; sin ella, la oferta queda sin total.
  - **Situación fiscal:** en `"situacion_fiscal"`, si el titular la da: `{"regimen": "resico"}` si tributaría en el Régimen Simplificado de Confianza, o `{"regimen": "actividad_profesional", "deducciones_anuales": {...}}` en el de actividad profesional, con las deducciones anuales que estima: `monto_anual`, `palabras` (lo que dijo, con sus palabras, como «renta de oficina y equipo, unos 2 mil al mes») y `fuente` (quién lo dijo y cuándo). Va solo en el archivo de esa oferta y no se anota en 04, porque cambia con cada contrato.

Por ejemplo, con montos ficticios:

```json
{
  "relacion": "asalariado",
  "componentes": [
    {
      "nombre": "Sueldo base",
      "base": true,
      "tipo": "efectivo",
      "concepto": "sueldo",
      "periodicidad": "mensual",
      "monto": 30000,
      "moneda": "MXN",
      "fuente": "Reclutador, entrevista del 2026-11-20"
    },
    {
      "nombre": "Vales de despensa",
      "tipo": "especie",
      "concepto": "vales_despensa",
      "periodicidad": "mensual",
      "monto": 2500,
      "moneda": "MXN",
      "fuente": "Reclutador, entrevista del 2026-11-20"
    },
    {
      "nombre": "Aguinaldo",
      "tipo": "de_ley",
      "concepto": "aguinaldo",
      "periodicidad": "anual",
      "monto": "ley",
      "moneda": "MXN",
      "fuente": "Reclutador, entrevista del 2026-11-20: «aguinaldo de ley»"
    },
    {
      "nombre": "Bono de desempeño",
      "tipo": "variable",
      "concepto": "sueldo",
      "periodicidad": "anual",
      "monto": [20000, 45000],
      "moneda": "MXN",
      "fuente": "Reclutador, entrevista del 2026-11-20: «entre 20 y 45 mil al año»"
    },
    {
      "nombre": "Bono de firma",
      "tipo": "temporal",
      "periodicidad": "unica",
      "monto": "pendiente",
      "duracion": "al firmar",
      "moneda": "MXN",
      "fuente": "Reclutador, entrevista del 2026-11-20: lo mencionó sin monto"
    }
  ]
}
```

**Dónde va:** el archivo de la oferta y la salida van al directorio temporal de la sesión o, si no hay uno, al del sistema; nunca a la copia ni a los registros. Una oferta no se registra.

**Cómo se corre (canal Code, local o en la nube):**

```sh
python3 -I herramientas/comparar_oferta.py <temporal>/oferta.json --salida <temporal>/comparacion.json
```

**Objetivo exacto:** si el titular da un objetivo para esta oferta, como «con esta empresa quiero 45 mil netos al mes», va con `--objetivo` y `--objetivo-base`, en la base que dijo: `base_mensual` (sueldo base mensual bruto), `neto_mensual`, `neto_anual` o `bruto_anual` (todo lo que suma la oferta en el escenario conservador, prestaciones incluidas, antes de impuestos; si el titular dijo solo sueldo, es `base_mensual` por 12). Reemplaza al paquete objetivo de 04 solo en esa comparación, y no se anota en 04:

```sh
python3 -I herramientas/comparar_oferta.py <temporal>/oferta.json --objetivo 45000 --objetivo-base neto_mensual --salida <temporal>/comparacion.json
```

Lo que da:

- **Dos escenarios:** el total neto mensual y anual de cada lado en el **conservador**, con los variables en 0, y en el **de referencia**, con su monto típico. Un variable sin monto típico lo omite el escenario de referencia, y la línea lo dice.
- **Diferencia:** la de la oferta, en porcentaje, en cada escenario.
- **Base equivalente:** el sueldo base mensual bruto que tendría que tener la oferta, con sus demás componentes iguales, para dejarle al titular el mismo neto anual que hoy en el escenario conservador. Lo de ley de la oferta, que depende del sueldo base, se mueve con él.
- **Base para el paquete objetivo:** el sueldo base mensual bruto que tendría que tener la oferta, con lo demás igual, para alcanzar el neto anual del paquete objetivo en el escenario conservador, y si la oferta ya lo alcanza. Con un objetivo exacto, la base que lo alcanza en la base que dijo el titular.
- **Paquete mínimo:** si la oferta lo cumple, queda bajo él o queda sin decidir. Queda bajo él si su neto anual conservador no llega al del mínimo, o si `"no_incluye"` nombra una de sus prestaciones; sin decidir, si falta un neto o una prestación sin confirmar.
- **Prestaciones del objetivo y del mínimo:** cada una con lo que dice la oferta: la trae, no la incluye o está por confirmar. Una prestación sin monto (`"cualquiera"`) solo se revisa así, y un aviso dice que no suma al neto de su paquete. Lo de ley que no mencionan los paquetes cuenta en su mínimo de ley.
- **Sin paquete actual:** el valor total de la oferta en los dos escenarios, con su desglose por componente, y su comparación con los paquetes objetivo y mínimo, sin diferencia ni base equivalente.
- **Seguros:** una línea por seguro, con la suma asegurada, el deducible, el coaseguro y a quiénes cubre de cada lado, uno junto al otro, sin decidir cuál es mejor. Los seguros no suman al neto ni entran en el ISR o el IMSS. Si solo un lado tiene el seguro, el otro resta de su neto, después del ISR, lo que costaría comprarlo por su cuenta según la cotización privada, con su fecha y su fuente; sin cotización, ese lado queda sin total. Un seguro del paquete actual que la oferta no menciona cuenta como ausente y se pregunta. La base equivalente y el paquete mínimo usan el neto de la oferta con ese costo restado.
- **Valor perdido:** si la oferta no cumple la ley, sus totales son lo que el titular de verdad recibiría (la parte fuera de nómina, completa, sin ISR ni IMSS; los honorarios, con el ISR de la tarifa de los sueldos, sin subsidio para el empleo ni IMSS), y una línea junto a ellos da lo que deja de recibir, sin restarlo: las prestaciones de ley que no da (las dos, por honorarios) y las de la parte mensual fuera de nómina, en su mínimo de ley (son el aguinaldo y la prima vacacional; los días de vacaciones no se valoran aparte); las aportaciones de la empresa a sus cuentas de retiro, de cesantía y vejez y de vivienda que faltan, frente a las que pagaría con todo en nómina, en el escenario conservador; y, por honorarios, el servicio médico del IMSS, por la cotización del titular. Esas aportaciones no entran en ningún total, solo aquí. Si el paquete actual tiene una parte fuera de nómina, también da el suyo. Un aviso al principio del resumen dice qué parte de la oferta no cumple la ley y qué deja de contar.
- **Independiente:** el ISR de la oferta depende de la situación fiscal del titular. En RESICO, es la tasa de la tabla anual del art. 113-F de la Ley del ISR sobre todos sus ingresos del año, sin deducciones; si pasan del tope del régimen, la herramienta no calcula (código 2) y la situación es la de actividad profesional. En actividad profesional, es la tarifa anual del art. 152 sobre sus ingresos menos las deducciones que dio el titular (art. 109). En los dos, sin subsidio para el empleo ni cuota obrera del IMSS, y la seguridad social propia se resta como un descuento. Sin situación fiscal, o en actividad profesional sin deducciones, toda la comparación va en bruto: ningún lado, ni el paquete actual, resta ISR ni IMSS, el resumen dice «total en bruto» donde diría «neto», y la situación fiscal queda por decidir. La oferta no trae prestaciones de ley ni valor perdido. El IVA no se calcula; un aviso lo dice.
- **Fuera de México:** si la zona horaria o la moneda de 04/PREF-UBICACION no son de México, toda la comparación va en bruto, sin la parte fiscal: sin ISR, IMSS ni exenciones, sin suponer el aguinaldo y la prima vacacional de ley y sin valor perdido. Los montos van en la moneda de ese bloque. Un aviso al principio lo dice.
- **Acciones:** valen 0 en el escenario conservador y, en el de referencia, lo que madura en un año típico de su calendario (lo asignado entre los años del calendario; una asignación, en un año), al precio y al tipo de cambio que traen, sin proyecciones. Unas opciones valen el precio menos el de compra, por su número, nunca menos de 0; un plan de compra, el descuento por lo que aportaría el titular. La línea del escenario de referencia dice cuánto aportan las acciones a su neto anual (ese neto menos el mismo escenario sin ellas) y qué parte es, y otra línea da el valor de cada plan con su precio y su tipo de cambio, con fecha y fuente. La base equivalente y el paquete mínimo usan el escenario conservador, así que no dependen del precio de un día. Las de una empresa privada van en su propia línea, al precio que dice la empresa, fuera de todo total. Lo que va como `revisar` sale en un aviso y no se valora. Si no hay asignaciones nuevas cada año, o no se sabe, un aviso dice en qué año termina el monto anual, y la pregunta queda por preguntar al reclutador.
- **ISR de las acciones:** el valor al madurar de un plan o una asignación, y el descuento de un plan de compra, se suman al ingreso gravado del año, en el escenario de referencia, y pagan ISR como sueldo, sin integrar el salario base de cotización. No se calcula el ISR de las opciones al ejercerlas ni el de la venta de las acciones; un aviso lo dice.
- **Aparte:** los temporales, en una línea propia, en bruto, con su monto y su duración, fuera de los totales. También el periodo de espera de un plan en bolsa: si la primera vez que madura algo tarda más que el intervalo que sigue, como un año de espera y luego cada mes, lo que madura de golpe al terminar sale aquí, porque antes no se recibe nada.
- **Acciones sin madurar:** si el paquete actual tiene acciones que aún no maduran, una línea da cuánto valen, «acciones sin madurar que perderías», junto a los pagos temporales de la oferta, como el bono de firma, sin restarlas de ningún total.
- **Descuentos:** se restan del neto, después del ISR.
- **De ley:** si la oferta no menciona el aguinaldo o la prima vacacional, los cuenta en su mínimo de ley, marcados «de ley, no confirmado». La prima vacacional de la oferta sale de los días de vacaciones del primer año; la de ley del paquete actual, de los de la antigüedad del titular, así que la antigüedad que deja se ve en los totales. Si el bloque de 04 no trae el aguinaldo o la prima vacacional, la herramienta lo avisa: se le pregunta al titular y se anotan. El ISR es el del año, sobre lo gravado, con la tarifa anual y el subsidio para el empleo de cada mes cuyo ingreso gravado no pasa del límite del decreto; como ni el paquete ni la oferta dicen en qué mes llega un pago anual, la herramienta lo pone en un solo mes. La parte exenta de cada componente sale de su concepto fiscal y sus topes en UMA, incluido el tope general de previsión social. La cuota obrera del IMSS se calcula sobre el salario base de cotización que integran los conceptos, así que puede ser distinta en cada lado. El JSON de `--salida` trae, por escenario y por componente, su parte exenta, su parte gravada y lo que integra al salario base de cotización, y las dos listas de pendientes.

**Cómo se explica el resultado:** en lenguaje sencillo, sin decidir por el titular si acepta.

- **Neto:** lo que le queda después del ISR del año y de la cuota obrera del IMSS. Las cifras del resumen se dan como salen, sin redondearlas.
- **Exentos:** si un lado deja más neto con menos bruto, se explica con su parte exenta: por ejemplo, «los vales no pagan ISR hasta cierto tope, así que te dejan más que el mismo monto en sueldo».
- **Escenarios:** el conservador es el piso, lo que recibe aunque no haya bonos; el de referencia, lo que puede esperar si los bonos pagan su monto típico.
- **Base equivalente:** es la cifra para negociar, por ejemplo: «para quedarte con lo mismo que hoy, la oferta tendría que darte un sueldo base de $X al mes, en bruto».
- **Base para el paquete objetivo:** es la cifra para pedir, por ejemplo: «para llegar a lo que buscas, la oferta tendría que darte un sueldo base de $X al mes, en bruto».
- **Paquete mínimo:** se dice si la oferta queda bajo él y por qué, sin decidir por el titular. Si queda sin decidir, se dice qué falta confirmar.
- **Seguros:** se leen las coberturas lado a lado y se deja que el titular decida cuál le conviene; no se dice que una es mejor. Si un lado no tiene el seguro, se explica que su neto ya descuenta lo que costaría comprarlo por su cuenta.
- **Temporales:** se dicen aparte, como «además, $X el primer año», sin sumarlos a los totales.
- **Acciones:** que el escenario de referencia las cuenta al precio de un día, sin suponer que sube o baja, y que el conservador no las cuenta porque su valor puede cambiar. Se dice qué parte del total son acciones. Las de una empresa privada se explican aparte: no se pueden vender cuando uno quiere y su precio lo pone la empresa. Las acciones sin madurar del paquete actual se explican como lo que dejaría al renunciar, para negociar el bono de firma, sin decirle cuánto pedir.
- **Puntos fiscales poco claros:** el agente los señala, sin resolverlos ni estimar su efecto, y sugiere confirmarlos con quien lleve sus impuestos o con la empresa: por ejemplo, si las acciones las paga una empresa extranjera del grupo y nadie retiene el ISR en México, si el plan se entrega en efectivo y no en acciones, o cómo se paga el ISR de las opciones al ejercerlas y de la venta.
- **Valor perdido:** en lenguaje sencillo y sin juzgar al titular ni a la empresa, que la oferta deja más o menos neto de lo que dice el resumen por una razón concreta, y qué deja de recibir:
  - **Nómina mixta:** que la parte fuera de nómina no paga impuestos ni cuotas, por eso deja más neto hoy, pero que pagar así es ilegal y que esa parte no cuenta para su pensión, para lo que le pagan si se incapacita, para su crédito de vivienda ni para su liquidación si lo despiden.
  - **Honorarios:** que no tendría aguinaldo, prima vacacional ni Seguro Social, con lo que eso le quita.
  - **Aportaciones de la empresa:** que son ahorro para su retiro y su vivienda, no dinero que recibe cada mes; por eso no entran en los totales.
  - **Base equivalente con nómina mixta:** mueve solo el sueldo base en nómina, con la parte fuera de nómina igual, así que puede salir muy baja; se explica así y no se presenta como el sueldo que conviene pedir.

  La decisión es del titular: se le da el dato, sin decirle que rechace la oferta ni que la denuncie.
- **Independiente:** que la oferta no trae aguinaldo, prima vacacional ni Seguro Social, y que su seguridad social propia ya se restó. Si va en bruto, que ningún lado resta impuestos, así que lo que le quedaría de cada uno puede ser muy distinto, y que con su situación fiscal la comparación va en neto. El IVA lo cobra aparte y lo paga al SAT: no es un ingreso suyo.
- **Fuera de México:** que la herramienta solo sabe calcular los impuestos de México, así que compara en bruto, componente por componente, y que los impuestos de su país no se restan.
- **De ley, no confirmado:** se dice que la oferta se calculó con el mínimo que obliga la ley y que conviene confirmar con el reclutador si da más.
- **Aviso del año:** si la primera línea del resumen dice que los datos fiscales son de otro año, se le dice al titular que el cálculo usa los de ese año.
- **Preguntas de seguimiento:** se responden con el JSON de `--salida`, sin volver a calcular.

**Códigos de salida:**

- **0:** nada de las listas de pendientes cambia el resultado; el resultado vale como está. Pueden quedar campos de cobertura de un seguro, si hay asignaciones nuevas de acciones cada año, las acciones sin madurar del paquete actual o un dato de unas acciones de una empresa privada, que no cambian las cifras (`"cambia_resultado": false` en el JSON).
- **1:** algo de las listas de pendientes cambia el resultado: todo lo que listan, salvo los campos de cobertura. Un monto pendiente deja sin total al lado que lo tiene, salvo el de un variable, que solo omite el escenario de referencia, y el de un temporal, que no entra en los totales; la diferencia o la base equivalente pueden quedar pendientes. El agente presenta el resultado como provisional y trata cada lista así:
  - **Por preguntar al reclutador:** lo que la oferta no aclara, como un monto, un monto típico, qué descuentos aplican, si el aguinaldo y la prima vacacional son de ley o mayores, si la oferta trae una prestación del paquete objetivo o del mínimo o un seguro del paquete actual, o un campo de cobertura de un seguro de la oferta, un dato de unas acciones de la oferta o si hay asignaciones nuevas cada año. Se le dan al titular como preguntas para su próxima conversación con el reclutador.
  - **Por decidir:** lo que solo el titular sabe o decide, como cuánto contaría un reembolso, en la oferta o en uno de sus paquetes, un monto o un campo de cobertura de su paquete actual, sus acciones sin madurar, cuánto aportaría a un plan de compra, el precio de cierre de unas acciones, la cotización privada de un seguro que solo tiene un lado, la del servicio médico del IMSS de una oferta por honorarios o, de una oferta como independiente, la de su seguridad social propia y su situación fiscal. Se le pregunta en la conversación; lo del paquete actual va al bloque de 04 con su `PREF-U##`.

  Cuando el titular tenga el dato, se actualiza el archivo de la oferta, o el bloque de 04, y se corre otra vez.
- **2:** no se pudo calcular. El mensaje dice qué falta o qué regla no se cumple, en un bloque de 04 (también el de PREF-UBICACION, de donde salen la zona horaria y la moneda), en la oferta, como su relación, en `--objetivo` o en la tabla fiscal. Se corrige y se corre otra vez; la cuenta no se hace a mano.

**Desde Web:** el canal Web no calcula. El chat arma la oferta con la misma estructura y la deja en una **nota para Code** con el JSON de la oferta, de dónde salió cada dato y la fecha. En Code, el agente la guarda en el directorio temporal, corre la herramienta y explica el resultado. La nota no se convierte en un registro ni en un cambio a un módulo, salvo que traiga datos del paquete actual para 04.

## EVAL-PENDIENTES

Dudas del titular sobre el método, como si la escala distingue bien sus vacantes, con `EVAL-P##` y su tratamiento. Al resolverse, salen de la tabla; si cambian un valor por defecto, se anotan en EVAL-ACUERDOS.

| ID | Pendiente | Tratamiento |
| --- | --- | --- |
