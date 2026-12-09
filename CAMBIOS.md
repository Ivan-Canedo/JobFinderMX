# Cambios de la plantilla

Qué trae cada versión de la plantilla y qué hace `/actualizar` en la copia al llegar a ella. Lo escribe el mantenedor (`CONTRIBUTING.md`, «Versión de la plantilla»); en la copia no se edita.

## v3.3 — 2026-12-08

### Qué cambió

- Las bolsas de empleo, como OCC Mundial, se buscan ahora con el navegador del agente, que las lee como las leerías tú, y solo cuando lo pides: escribe `/bolsas`, o pide «busca en» y el nombre de la bolsa, en Code local, en tu computadora, una bolsa a la vez. Antes de empezar te dice el tamaño del pedido, porque gasta más de tu plan que buscar en tus empresas. Code en la nube y el canal Web no buscan en bolsas.
- `/bolsas` también da de alta una bolsa (lee sus términos de uso y te avisa antes de usarla), prueba palabras de búsqueda en ella, la vuelve a investigar y la retira. `/configurar` te la ofrece en el paso de empresas.
- La búsqueda normal ya no toca las bolsas: recorre tus empresas y termina con una línea que te recuerda las bolsas que tienes.
- Una bolsa busca cada lugar de tu región una sola vez, en su estado, y no en cada forma en que lo escriben los anuncios («Ciudad de México», «CDMX»…). Por eso, y porque cambió la forma de leerla, la primera búsqueda en una bolsa después de actualizar sale sin una búsqueda anterior con qué compararse.
- Al registrar una bolsa, las vacantes de título dudoso salen en una lista numerada con lo que te propone el agente para cada una, y solo le dices las excepciones. Y una vacante remota de un país donde aceptas trabajo remoto ya no te pide decidir si es de tu región.

### En la copia

1. **Bolsas que el script leía por su cuenta (automática):** corre `.venv/bin/python -I herramientas/registros.py migrar-bolsas` (en Windows, `.venv\Scripts\python.exe`). Pasa a bolsa por navegador la ficha de cada bolsa de 06/CAT-BOLSAS que el script leía, como OCC Mundial, sin tocar el resto de 06 ni el archivo de registros: las vacantes ya registradas conservan su estado. Da las bolsas que cambió; si no hay ninguna, no edita nada. Si cambió alguna, dile al titular en una línea que su bolsa sigue en su catálogo y que la primera vez que la pida con `/bolsas` se completa su alta. No retoma ningún paso: las filas de 06 y 07 conservan su estado y su siguiente paso.
2. **Nombre oficial primero (automática):** si el bloque de 04/PREF-UBICACION tiene grupos en `localidades`, revisa la lista `divisiones` de cada uno. Si su primera forma es una abreviatura, como «CDMX», y el nombre oficial de esa división, como «Ciudad de México», está más abajo en la lista, súbelo al primer lugar sin cambiar nada más: con esa forma se busca el grupo en una bolsa (PREF-UBICACION). Si reordenaste alguno, dile al titular en una línea cuáles. No cambia qué vacantes son de su región, porque cualquier forma de la lista coincide, y no retoma ningún paso.
3. **División de cada grupo (con el titular):** solo si 06/CAT-BOLSAS tiene alguna bolsa. Una bolsa busca cada grupo de `localidades` de su país por el nombre oficial de su división, salvo que la región acepte todo ese país. Revisa en 04/PREF-UBICACION los grupos del país de cada bolsa: el que tiene `nombres` y la lista `divisiones` vacía hace fallar la búsqueda en esa bolsa, y el que solo tiene abreviaturas en `divisiones`, como «CDMX», la busca con la abreviatura. Por cada uno, pregúntale al titular en qué estado o división están esas localidades, o cuál es el nombre oficial de la abreviatura, y agrégalo al primer lugar de `divisiones` con su `PREF-U##` (04/PREF-FUENTES). No lo pongas tú sin preguntarle. Si ningún grupo lo necesita, la acción termina sin editar módulos. Retoma el paso 4 (Preferencias) en la fila de 04 de ESTADO hasta terminar; luego la fila vuelve a su siguiente paso.

## v3.2 — 2026-11-30

### Qué cambió

- Cuando una empresa te haga una oferta, pide «compara esta oferta»: la calculadora de ofertas (`herramientas/comparar_oferta.py`) la compara en neto, con el ISR y la cuota del IMSS calculados, contra lo que recibes hoy y contra tus paquetes objetivo y mínimo. Te dice cuánto ganarías de más o de menos y el sueldo base que necesitaría la oferta para igualar tu paquete actual o alcanzar tu objetivo.
- Cada pago o prestación cuenta según su tipo: vales y fondo de ahorro con su parte exenta, bonos variables en dos escenarios (sin bono y con el bono típico), un bono de firma aparte, reembolsos solo en la parte que de verdad usarías y las prestaciones de ley en su mínimo si la oferta no las menciona.
- Los seguros, como el de gastos médicos mayores, se comparan por su cobertura, uno junto al otro; las acciones, por lo que maduraría en un año típico, sin proyecciones.
- Si la oferta no cumple la ley (sueldo fuera de nómina, honorarios que son un empleo, prestaciones de ley que no da), te dice cuánto dejarías de recibir.
- Una oferta por servicios profesionales, con factura, se compara como trabajo independiente, y si vives fuera de México la comparación se hace en bruto, sin impuestos de México.
- `/configurar` te pide, en lugar de un sueldo objetivo y uno mínimo, tus paquetes: el sueldo base bruto mensual más las prestaciones que quieres o sin las que no aceptas. Y te ofrece anotar lo que recibes hoy, o dejarlo para cuando llegue una oferta.
- Los datos fiscales de México, como la tarifa del ISR, la UMA y las cuotas del IMSS, son los de 2026, en `herramientas/fiscal_mx.json`.

### En la copia

1. **Paquetes objetivo y mínimo (con el titular):** si 04 está «Configurado», sus bloques de PREF-OBJETIVO y PREF-MINIMO llegan sin llenar, y la calculadora no compara hasta que se llenen. Lee el Objetivo, el Mínimo y la Base que tenía la tabla de PREF-COMPENSACION de la copia antes de la fusión (`git show HEAD:04_PREFERENCIAS_LABORALES.md`) y haz con el titular los subpuntos 2 a 4 del punto 5 del paso 4 de `/configurar` («Compensación», `.claude/skills/configurar/paso-4-preferencias.md`), mostrándole lo que había declarado como punto de partida. No conviertas tú esos montos: si eran netos, anuales o con bonos incluidos, pídele el sueldo base bruto mensual, como dice ese punto, y pregúntale qué prestaciones quiere y sin cuáles no acepta. Cada respuesta es un `PREF-U##`. Retoma el paso 4 (Preferencias) en la fila de 04 de ESTADO hasta llenar los dos bloques; luego la fila vuelve a su siguiente paso.
2. **Paquete actual (con el titular, opcional):** en la misma conversación, haz el subpunto 5 de ese punto: en una línea, ofrécele anotar ahora lo que recibe hoy o dejarlo para cuando llegue una oferta. Si lo deja, la sección PREF-PAQUETE queda «pendiente», con su `PREF-P##`, y se llena la primera vez que pida comparar una oferta (08/EVAL-OFERTA).

## v3.1 — 2026-11-26

### Qué cambió

- Tu CV se genera con bibliotecas de Python que se instalan dentro de tu copia, sin LibreOffice ni poppler y sin permisos de administrador. El PDF lleva la fuente Carlito incrustada, y el generador revisa ahora también el texto del Word.
- `/configurar` deja listo todo lo que hay que instalar en una primera conversación, la conversación técnica, y prueba que tu CV se puede generar antes de entrevistarte. Después, la entrevista hasta tu primer CV ya no instala nada.
- En Windows, `/configurar` instala Python y git solo para tu usuario, sin permisos de administrador, y los encuentra en cuanto se instalan, sin pedirte reiniciar. git es opcional, y te pregunta una sola vez si guarda una versión al terminar cada paso.
- Con un agente que no es Claude Code, te recomienda una conversación nueva por paso, sin repetir revisiones, y se detiene al terminar tu primer CV: la búsqueda es el siguiente nivel. Además, te explica cada comando en español antes de que lo apruebes y te avisa antes de algo que gaste mucha cuota.
- Los resúmenes que confirmas ya no muestran claves internas, fuentes ni bloques de configuración: solo hechos, en tus palabras.
- Si nombras una zona metropolitana de México, su lista de municipios sale de la delimitación oficial, «Metrópolis de México 2020», en `herramientas/metropolis.json`.
- En Windows, la herramienta de registros y la búsqueda ya no se caen por un carácter que la terminal no puede escribir. La herramienta de registros escribe cada dato en su columna por nombre y rechaza una fila con columnas que tu archivo no tiene, sin tocarlo.
- Node y markdownlint dejan de ser necesarios en tu copia: el formato de los módulos se revisa solo si los tienes.
- La plantilla se descarga como un ZIP de cada versión, y hay una guía de inicio para Windows en <https://ivan-canedo.github.io/JobFinderMX/>.

### En la copia

1. **Bibliotecas del CV (automática):** sigue «Entorno virtual» y luego «Prueba del CV» del paso 2 de `/configurar` (`.claude/skills/configurar/paso-2-herramientas.md`), con los comandos del sistema de la copia: crea `.venv` si no existe e instala en él las bibliotecas del CV y de los registros. Muéstrale al titular los comandos y pide su permiso antes de correrlos, como dice ese punto. En Code en la nube, el hook ya las instaló: corre solo la comprobación y la prueba. `.venv` no va en el commit. No edita módulos.
2. **Zona metropolitana de México (con el titular):** si 04 está «Configurado» y su bloque de PREF-UBICACION tiene un grupo de `localidades` con `pais` `MX` y una `zona`, busca esa zona en la tabla con la línea del subpaso 4 del punto 3 del paso 4 de `/configurar` («Zona metropolitana»). Si hay coincidencia, compárala con los grupos de esa `zona`, que son uno por estado, y muéstrale al titular, agrupados por estado, los municipios de la tabla que su grupo no tiene, con la fuente, como dice ese subpaso. Pregúntale cuáles agrega; no le pidas confirmar que pertenecen a la zona. Agrega los que acepte, con sus variantes de escritura (subpaso 5) y su `PREF-U##` (04/PREF-FUENTES). Si 04 tiene un `PREF-P##` para verificar esa lista contra la fuente oficial, resuélvelo. Si no hay coincidencia o no falta ningún municipio, dile que su lista ya coincide con la tabla, o que la tabla no tiene su zona, y la acción termina sin editar módulos. Retoma el paso 4 (Preferencias) en la fila de 04 de ESTADO hasta terminar la comparación; luego la fila vuelve a su siguiente paso.
3. **Programas que ya no hacen falta (con el titular):** dile en una línea que LibreOffice, poppler y Node ya no son necesarios para JobFinderMX, así que puede desinstalarlos si no los usa para otra cosa. No edita módulos.

## v3.0 — 2026-11-23

### Qué cambió

- Sale lo que quedaba de la hoja de Google, que se retiró en v2.0 y ya nadie usa: `/conectar-web` solo conecta tu proyecto de claude.ai con tu repositorio, y `herramientas/registros.py migrar` solo pone al día archivos de registros de versiones anteriores. Si tu copia es 1.x, `/actualizar` te propone pasar primero a v2.2 y, después, a esta versión.
- La plantilla se llama JobFinderMX: el nombre anterior sonaba informal, y «MX» dice que está probada con perfiles de México, no que esté limitada a ese país.
- Tu archivo de registros se llama `Registros.xlsx`, sin el nombre de la plantilla, con sus mismos datos e historial.

### En la copia

1. **Renombrar el archivo de registros (automática):** si la copia tiene `ChambaKit_Registros.xlsx`, renómbralo con `git mv ChambaKit_Registros.xlsx Registros.xlsx`, que conserva su historial. Si `Registros.xlsx` ya existe, lo escribió en esta actualización el `migrar` de una acción anterior, como la 1 de v2.4 o la de v2.2, que pone al día el archivo viejo sin cambiarlo y escribe en el nombre nuevo de 11: ese es el bueno, así que en lugar del `git mv` haz `git rm ChambaKit_Registros.xlsx` y `git add Registros.xlsx`; git lo sigue reconociendo como el mismo archivo. Va en el commit del paso 6 de `/actualizar`. Si la copia no tiene `ChambaKit_Registros.xlsx`, porque no llegó al paso 8 de `/configurar`, salta esta acción. No edita módulos.
2. **Canal Web (con el titular):** si tiene proyecto web, después del push del commit del paso 6 de `/actualizar` que pulse «Sync» en él y vuelva a pegar 00 en «Instrucciones», porque 00 nombra el archivo nuevo.

## v2.4 — 2026-11-23

### Qué cambió

- La búsqueda también recorre bolsas de empleo, empezando por OCC Mundial. Busca con los términos de 05 en los lugares de tu región y, si aceptas remoto en el país de la bolsa, en todo ese país. Trae vacantes de empresas que no están en tu catálogo, también las de «Empresa confidencial».
- Cada vacante de una bolsa se clasifica por su título contra tus familias de 05: las que encajan o son dudosas se entregan, y el ruido solo se cuenta. Cada búsqueda dice cuántas vacantes trajo cada término.
- La bolsa tolera pocas lecturas: la búsqueda pide el detalle solo de las candidatas y se detiene en la primera señal anti-bot, sin reintentar, y entrega lo que alcanzó a leer. La siguiente búsqueda retoma solo las que siguen sin detalle. Si dos búsquedas seguidas se bloquean al empezar el detalle, deja de pedirlo y te avisa. Nunca usa tu cuenta en la bolsa.
- Las vacantes de bolsa sin detalle salen en la tabla resumen como «Falta el detalle», con el sueldo, la región y la modalidad de su tarjeta.
- Puedes probar términos nuevos con una exploración que no registra nada.
- En Code en la nube, un bloqueo de la bolsa te dice que la busques en Code local.
- **Aviso:** la búsqueda en OCC no se ha probado de punta a punta en el sitio real; en las pruebas del mantenedor, OCC bloqueó el listado tras unas pocas páginas. Si te pasa, la búsqueda lo dice, entrega lo que alcanzó a leer y sigue con tus empresas.

### En la copia

1. **Columnas nuevas en los registros (automática):** si la copia tiene `ChambaKit_Registros.xlsx`, corre `.venv/bin/python -I herramientas/registros.py migrar ChambaKit_Registros.xlsx` (en Windows, `.venv\Scripts\python.exe`) antes de cualquier otra orden de la herramienta, que rechaza el archivo mientras le falten. Agrega vacías `bolsa_id`, `empresa_literal` y `sueldo_literal` a `vacantes` y regenera la instantánea. Muéstrale al titular los conteos y las columnas agregadas. El archivo y `instantanea/` van en el commit del paso 6 de `/actualizar`.
2. **Bolsas de empleo (con el titular):** si 05 y 06 están «Configurado», haz con el titular el punto 4 del paso 7 de `/configurar` («Bolsas de empleo»): le ofrece buscar en bolsas de empleo y, si las quiere, le pide darlas de alta con `/bolsas` en una conversación nueva, que llena 05/HAB-TERMINOS desde sus familias. Si no las quiere, la acción termina sin editar módulos. Retoma el paso 7 (Empresas) en la fila de 06 de ESTADO hasta terminar ese punto; luego la fila vuelve a su siguiente paso.

## v2.3 — 2026-11-22

### Qué cambió

- La búsqueda ya no descarta en silencio una vacante que puede ser de tu región: si no puede decidirlo, la entrega con una línea «revisar ubicación». Solo deja fuera lo que sabe que está fuera.
- Si aceptas un estado o provincia completo, una vacante escrita «Localidad, País», sin la división, queda por revisar en lugar de salir como fuera. Las localidades que quieras que cuenten siempre como de tu región van en el campo nuevo `incluidas` de 04.
- Una ciudad con el mismo nombre que su estado ya no acepta todo el estado: «Ciudad X, Estado A, País A» queda por revisar aunque hayas nombrado la ciudad «Estado A».
- La búsqueda reconoce los países con una tabla de la plantilla (`herramientas/paises.json`). Si aceptas remotas solo de algunos países, las de otros países que reconoce quedan fuera, en lugar de entrar porque 04 no los nombraba.
- Una vacante cuya ubicación dice «Remote» cuenta como remota si el portal no publica su modalidad. Si la modalidad publicada dice otra cosa, gana esa y sale una línea «revisar».
- Las líneas «revisar» se agrupan: una por ubicación, con las vacantes que la comparten, y una por requisición aunque se publique en varias sedes.

### En la copia

1. **Localidades sin su división (con el titular):** si 04 está «Configurado» y su bloque de PREF-UBICACION tiene un grupo de división completa (con `divisiones` y sin `nombres`), haz con el titular, en cada uno de esos grupos, el subpaso 6 del punto 3 del paso 4 de `/configurar` («Localidades sin su división») y escribe sus respuestas en `incluidas`, con su `PREF-U##` (04/PREF-FUENTES). Si no nombra ninguna, el campo queda vacío. Si no tiene grupos así, salta esta acción. Retoma el paso 4 (Preferencias) en la fila de 04 de ESTADO hasta terminar esos grupos; luego la fila vuelve a su siguiente paso.

## v2.2 — 2026-11-22

### Qué cambió

- El encaje de una vacante ya no lo decide su peor núcleo: es el promedio de las estrellas que vale cada núcleo según su categoría (directa 5, transferible 3, académica/formativa 1.5, insuficiente 0), redondeado. Dos núcleos directos y uno insuficiente dan ★★★☆☆, no ★☆☆☆☆, y ☆☆☆☆☆ queda solo para cuando ningún núcleo tiene respaldo.
- Tus evaluaciones guardadas se recalculan desde sus núcleos, sin reevaluarse: algunas cambian de estrellas, y ninguna vence por esto.
- En Code, la herramienta de registros calcula las estrellas y ordena la tabla resumen: el agente registra la evaluación antes de entregártela. Dentro de un mismo nivel va primero la de mayor encaje exacto, que el detalle de una vacante muestra entre paréntesis: `★★★☆☆ (3.3) · 10/15`.
- Los pesos están en la línea «Pesos del encaje» de 08/EVAL-ACUERDOS. Si para tu perfil una categoría vale más o menos, puedes cambiarlos con una decisión `EVAL-U##`. Lo que ya habías cambiado en EVAL-ACUERDOS, como el umbral de «antigua», se conserva.
- Una vacante excluida ya no recibe encaje, ni a pedido.
- En Web, el agente calcula el encaje con los mismos pesos, y su nota para Code trae los núcleos sin estrellas.

### En la copia

1. **Quitar el encaje guardado (automática):** si la copia tiene `ChambaKit_Registros.xlsx`, corre `.venv/bin/python -I herramientas/registros.py migrar ChambaKit_Registros.xlsx` (en Windows, `.venv\Scripts\python.exe`) antes de cualquier otra orden de la herramienta, que rechaza el archivo mientras tenga la columna. Quita `encaje` de `evaluaciones` y regenera la instantánea con las estrellas calculadas. Muéstrale al titular los conteos y las columnas quitadas. El archivo y `instantanea/` van en el commit del paso 6 de `/actualizar`.
2. **Categorías de los núcleos (con el titular):** solo si `migrar` listó errores en la acción 1. Ahora comprueba también la categoría de cada núcleo, que antes no se comprobaba, y con un solo error no escribió nada. Por cada núcleo con una categoría escrita de otra forma, propónle al titular la de la lista que le corresponde (`Directa`, `Transferible`, `Académica/formativa` o `Insuficiente`), sin inventarla, y repite la orden con `--correcciones` (11/REG-LOCAL, «Migración») hasta que no queden errores. Esta acción no edita módulos.

## v2.1 — 2026-10-29

### Qué cambió

- Tu copia funciona en Code en la nube: el mismo agente, en claude.ai/code o en la pestaña Code de la app de Claude, también desde el teléfono, sobre tu repositorio privado de GitHub. Busca, registra y genera tu CV como en tu equipo. `/conectar-nube`, nueva, te guía para prepararla.
- Cada sesión en la nube se prepara sola al abrirse: instala lo del CV y markdownlint-cli2, y crea `.venv`. En tu equipo, ese paso no hace nada.
- Al cerrar una sesión en la nube, el agente sube tus cambios a `main` con tu permiso, para que lleguen a tu equipo y al canal Web.
- Si un portal no está en la lista de dominios de tu entorno de la nube, la búsqueda te dice cuál falta y dónde agregarlo. Workable no funciona en la nube: la búsqueda te dice que sus empresas se buscan en tu equipo.
- Al dar de alta una empresa, el agente te da en una línea el dominio que va en la lista, por si usas la nube.
- `/actualizar` ya se puede correr también en la nube.
- La búsqueda reconoce el país en las ubicaciones de Workday escritas «MEX.Ciudad». Para eso, 04 lleva también el código de tres letras de cada país.

### En la copia

1. **Code en la nube (con el titular):** si `CLAUDE_CODE_REMOTE` vale `true`, la actualización ya corre en la nube: salta esta acción. Si no, dile en dos frases qué gana: buscar, registrar y generar su CV desde el navegador o el teléfono, sin su equipo. Pregúntale si lo quiere. Si lo quiere, dile que, al terminar la actualización, abra una conversación nueva de su agente en esta carpeta, en Code local, y escriba `/conectar-nube`. Esta acción no edita módulos.
2. **Código alfa-3 en 04 (automática):** si 04 está «Configurado», agrega a la lista de nombres de cada clave de `paises`, en su bloque de PREF-UBICACION, el código ISO 3166-1 alfa-3 de ese país en mayúsculas (`MX` → `MEX`), si no lo tiene. Sale de la clave, así que no hay que preguntarle al titular; muéstraselo en el resumen. La fila de 04 conserva su siguiente paso.

## v2.0 — 2026-10-27

### Qué cambió

- Tus registros viven en un solo lugar: el archivo `ChambaKit_Registros.xlsx` de tu copia, que escribe el canal Code con `herramientas/registros.py`. La hoja de Google sale, y con ella el modo local: ya no hay dos formas de guardar los registros.
- Una búsqueda se registra con `importar`, desde la salida de `buscar.py`, sin que el agente escriba las filas una por una: gasta mucho menos.
- El canal Web ya no busca ni escribe. Lee tus módulos y una instantánea de tus registros (la carpeta `instantanea/`) desde el repositorio privado de GitHub de tu copia, y evalúa o adapta tu CV para una vacante que le pegues. Lo que quieras conservar lo deja en una nota para Code.
- Cualquier agente con terminal trabaja tu copia completa, no solo Claude Code.
- `/conectar-web`, nueva, conecta tu proyecto de claude.ai con tu repositorio, o reconecta el que leía la hoja.

### En la copia

Las acciones dependen de dónde tenía la copia sus registros antes de la fusión: la línea **Registros:** de 00 en el último commit (`git show HEAD:00_INSTRUCCIONES_PROYECTO.md`). Con la URL de una hoja, sigue «Con hoja»; con `modo local`, «En modo local». Si todavía dice «pendiente…», la copia no tiene registros: haz solo la acción 2 de «Con hoja», y `/configurar` crea el archivo en su paso 8.

En los comandos, el Python es `.venv/bin/python` (en Windows, `.venv\Scripts\python.exe`) y `<directorio temporal>` es el de `/actualizar`.

#### Con hoja

1. **Migración (con el titular):** pasa la hoja al archivo de registros sin tocarla (11/REG-LOCAL, «Migración»). Mientras dure, no se registra nada nuevo, ni en la hoja ni en Code.
   1. **Entorno virtual:** si la copia no tiene `.venv/` con `openpyxl`, créalo con su permiso, como dice el punto 2 del paso 8 de `/configurar`.
   2. **Descarga:** dale la URL de la hoja y pídele que la abra y la descargue con Archivo → Descargar → Microsoft Excel (.xlsx), y que te diga dónde quedó el archivo. No lo muevas a la copia.
   3. **Migrar:** `.venv/bin/python -I herramientas/registros.py migrar <archivo descargado>`. Si dice que ya hay un archivo de registros con filas, detente y pregúntale de dónde salió.
   4. **Errores:** si la salida lista errores, no escribió nada. Propónle una corrección por cada uno, sin inventar valores; con las que acepte, arma el JSON de `--correcciones` en `<directorio temporal>` y repite la orden con él. Sigue hasta que no queden errores.
   5. **Conteos:** muéstrale, por pestaña, cuántas filas tenía la hoja y cuántas tiene el archivo, y las columnas quitadas. Si algún conteo no coincide, detente y díselo antes de seguir.
   6. **La hoja:** queda intacta en su Drive. Dile que ya no se usa y que él decide si la borra, de preferencia después del commit de la acción 4.

   Si no puede descargarla ahora, ofrécele deshacer la actualización (paso 6 de `/actualizar`) y repetirla cuando pueda: sin el archivo, la copia 2.0 no tiene dónde registrar.
2. **Módulos que la fusión no ajusta (automática):** en cada uno, sobre el resultado de la fusión.
   - **00:** la línea **Registros:** y su lista toman el texto de la nueva (`git show v2.0:00_INSTRUCCIONES_PROYECTO.md`), sin la URL de la hoja ni `modo local`. Las filas de 00, 10 y 11 de ESTADO, si están «Configurado», retoman los siguientes pasos del cierre del paso 8 de `/configurar`.
   - **06:** quita la columna `Canal` de CAT-EMPRESAS (encabezado, separador y cada fila). En la primera línea de cada ficha, quita `desde <canal>` y `Canal: **<canal>**.`, y renombra su `### Campos y mapeo a la hoja` a `### Campos y mapeo a los registros`. El resto de cada ficha, que escribió el titular, no cambia. Cada ficha editada sube de versión, en su primera línea y en el catálogo, y conserva su fecha de comprobación: no se volvió a comprobar (CAT-REGLAS). La fila de 06 conserva su siguiente paso.
   - **08:** el umbral de «antigua» pasa de 11 a 08. Si la fórmula de `antiguedad` del bloque de 11 en el último commit compara con un número distinto de 20 (`n>=20`), escríbelo en la línea **Marca «antigua»** de 08/EVAL-ACUERDOS. La fila de 08 conserva su siguiente paso.
3. **Primera instantánea (automática):** `.venv/bin/python -I herramientas/registros.py instantanea`, después de la acción 2, para que use el umbral de 08. Debe crear `instantanea/informes.md` e `instantanea/vacantes.md`; si avisa que pasa de 300 KB, díselo al titular.
4. **Un solo commit (automática):** el del paso 6 de `/actualizar` lleva también la migración: `ChambaKit_Registros.xlsx` y `instantanea/` van con `git add`. Después del commit, si la copia tiene remoto privado, ofrécele el push.
5. **Canal Web (con el titular):** pregúntale si tenía un proyecto de claude.ai. Si lo tenía, no le des el recordatorio de «Sync» del paso 6 de `/actualizar`: después del commit y del push, dile que su proyecto sigue leyendo los módulos viejos y la hoja, que ya no recibe registros, y que abra una conversación nueva de su agente en esta carpeta y escriba `/conectar-web`. Esa skill reconecta el mismo proyecto: quita los módulos subidos a mano y el vínculo de Drive, y conecta GitHub, sin perder sus instrucciones ni sus chats. Esta acción no edita módulos.

#### En modo local

1. **Poner al día el archivo (automática):** `.venv/bin/python -I herramientas/registros.py migrar ChambaKit_Registros.xlsx` le quita la columna `canal` a `busquedas` y comprueba cada fila. Muéstrale los conteos al titular. La herramienta 1.x ya comprobaba las filas, así que no espera errores; si lista alguno, no escribió nada, y la acción pasa a ser con el titular: corrígelos con él como en el punto 4 de la acción 1 de «Con hoja».
2. **Módulos (automática):** los de la acción 2 de «Con hoja»: 00, 06 y 08.
3. **Primera instantánea (automática):** la acción 3 de «Con hoja».
4. **Un solo commit (automática):** la acción 4 de «Con hoja».
5. **Canal Web (con el titular):** la acción 5 de «Con hoja». En modo local, su proyecto web, si lo tenía, solo leía los módulos subidos a mano: `/conectar-web` lo reconecta igual.

## v1.1 — 2026-10-18

### Qué cambió

- Tu copia también funciona sin suscripción de Claude, con otro agente con terminal en modo local, como Antigravity con Gemini gratis. Es experimental; ver «Sin suscripción de Claude» en el README.
- Los módulos y las skills hablan de «el agente» en lugar de «Claude», salvo en lo que solo funciona con Claude: el canal Web, la hoja de Google y el proyecto de claude.ai.
- Si tu agente corre los comandos sin internet, `/configurar` y `/actualizar` te lo explican y te dicen cómo darle red.
- `/configurar` ya no te pide instalar markdownlint-cli2 cuando ya lo tienes, y al terminar te lleva a tu primera búsqueda, en una conversación nueva.

### En la copia

Sin acciones.

## v1.0 — 2026-10-17

### Qué cambió

Versión inicial.

### En la copia

Versión inicial, sin acciones.
