# Buscar en una bolsa

Recorre una bolsa con el navegador, con todos sus términos de búsqueda y lugares, y registra lo que leyó como una búsqueda más (07/BUS-BOLSAS). Una bolsa por pedido: si el titular pide varias, haz una y dile que pida la siguiente en otra conversación con `/bolsas`. La búsqueda normal nunca recorre una bolsa: solo este pedido.

En los comandos, `BOL-<##>` es el ID de la bolsa en 06/CAT-BOLSAS, y los archivos van en `<directorio temporal>` (SKILL.md).

## 1. La bolsa

1. **Cuál:** la que nombra el titular. Si no nombra ninguna y tiene más de una en su catálogo, pregúntale cuál, por su nombre. Si no tiene ninguna, ofrécele darla de alta (`alta.md`).
2. **Ficha completa:** revísala contra 06/CAT-BOLSAS («Ficha incompleta»). Si está incompleta, como la de un alta que no terminó o la de una bolsa que la copia buscaba con el script antes de la v3.3, díselo y completa primero lo que falta con el alta (`alta.md`), con sus avisos; después sigue aquí, desde «Estado y tamaño». Si no la completa, no se busca.
3. **Sesión:** la decisión de la ficha vale para todo el pedido (SKILL.md, «El navegador»).

## 2. Estado y tamaño

1. **Estado de la bolsa:** lo que ya tiene detalle o evaluación y lo que quedó pendiente en pedidos anteriores (07/BUS-BOLSAS, «Reanudación»):

   ```sh
   .venv/bin/python -I herramientas/registros.py estado-bolsas > <directorio temporal>/estado.json
   ```

2. **Consultas:** escribe un archivo de extracción sin listados, `vacia.json`, como en la comprobación del alta (`alta.md`, «Cierre», punto 2), y córrelo sin tocar la red:

   ```sh
   python3 -I herramientas/buscar.py BOL-<##> --extraccion <directorio temporal>/vacia.json --estado <directorio temporal>/estado.json --salida <directorio temporal>/vacia-salida.json
   ```

   Cada línea «revisar» que dice que la extracción no trae un listado es una consulta de esta búsqueda, en el orden en que se leen: su término, su lugar y si es remota. Un `[FALLO]` se resuelve antes de seguir: si su mensaje pide migrar la ficha, es de una copia anterior a la v3.3 y la ficha está incompleta (punto 2 de «La bolsa»).
3. **Aviso de tamaño:** dile cuántas páginas abrirías como máximo: las consultas por el tope de páginas de cada listado, más el tope de detalles, los de 07/BUS-BOLSAS («Pausa y topes») o los de `paginas` y `detalles` en la ficha. Por ejemplo: «Son 4 búsquedas en la bolsa: hasta 12 páginas de resultados y 10 anuncios, unos 22 en total, con una pausa entre cada una». Agrega que gasta más de la cuota de su plan que una búsqueda normal. Espera su confirmación; si prefiere menos, puede quitar términos de búsqueda antes (07/BUS-BOLSAS, «Rendimiento de los términos»), y sin su confirmación no abres nada.

## 3. Listados con el navegador

Con las reglas de SKILL.md: una página a la vez, con la pausa fija entre una y otra, como texto. Cada consulta, con la búsqueda de la ficha (`### Búsqueda`): su término y su lugar en la URL, y en las remotas el filtro remoto.

1. **Al entrar:** si aparece un reto antes de la primera página, pídele al titular que lo resuelva en tu navegador y sigue después.
2. **Cada consulta,** en el orden de la comprobación: lee cada tarjeta como dice la ficha (`### Listado`) y anótala en su listado del archivo de extracción, con los campos de 07/BUS-ACCESO-CODE («Archivo de extracción»): sus textos literales, y la fecha en `AAAA-MM-DD` solo si la pudiste fijar. Pasa de página hasta que no haya más o hasta el tope de páginas: si llegaste al tope y quedaban páginas, su `corte` es `tope`.
3. **Captcha o bloqueo a media búsqueda:** detente sin resolverlo ni recargar. El listado donde apareció lleva `corte` `captcha` o `bloqueo`, con las tarjetas que alcanzaste a leer; los que no empezaste no van en el archivo. No abres más páginas de esta bolsa en la sesión: sigue en «Primera vuelta» con lo leído, que se registra igual.
4. **La ficha ya no casa con el sitio:** si la URL de la ficha ya no lista vacantes o las tarjetas no se reconocen como dice la ficha, detente. Lo leído hasta ahí se registra igual, sin el listado que falló, y en las decisiones va en `no_revisado_pendientes` qué parte de la ficha falló. Ofrécele volver a investigar esa parte como un pedido aparte, en otra conversación (`reinvestigar.md`).

## 4. Primera vuelta

1. **El archivo:** guarda lo que anotaste en los listados como `extraccion.json` en `<directorio temporal>`, nunca en esta carpeta, con el formato de 07/BUS-ACCESO-CODE («Archivo de extracción»), la ruta absoluta de esta copia en `copia`, la fecha y hora de inicio, los listados y `detalles` vacío.
2. **El script:**

   ```sh
   python3 -I herramientas/buscar.py BOL-<##> --extraccion <directorio temporal>/extraccion.json --estado <directorio temporal>/estado.json --salida <directorio temporal>/salida.json
   ```

   Un código 2 dice qué corregir en el archivo: corrígelo y córrelo otra vez. Sus líneas «por leer» son los anuncios que abres ahora, en ese orden; si no hay ninguna, sigue en «Registro».

## 5. Detalles

1. **Cada «por leer»,** uno a la vez y con la pausa: abre su URL y comprueba que es la vacante de la tarjeta, por su ID, como dice la ficha (`### Detalle`). Si es otra, no la agregues: queda pendiente para el siguiente pedido.
2. **Lo que agregas** a `detalles` del archivo, por su ID: la URL, la hora de lectura, el texto del anuncio y, si el anuncio los trae, su fecha, su lugar y su sueldo literales.
3. **Captcha o bloqueo:** deja de abrir anuncios y anota `corte_detalle` `captcha` o `bloqueo`; lo leído se queda.
4. **Segunda vuelta:** corre el mismo comando de la primera vuelta. Las vacantes que leíste salen como leídas, con su anuncio, y sus líneas «por leer» se van. No vuelvas a abrir lo que todavía diga «por leer»: queda pendiente para el siguiente pedido.

## 6. Registro

Desde aquí, como una búsqueda normal: los pasos 4 a 10 de 07/BUS-PASOS, con la salida de la última vuelta, y en `recursos_versiones` las versiones de su paso 2, con la de la ficha de la bolsa.

1. **Decisiones:** el archivo de decisiones de 07/BUS-REGISTRO. Las de ubicación y vigencia, como en una búsqueda normal. Si la bolsa se cortó, el corte ya va en su cobertura; si la ficha dejó de casar, lo que faltó va en `no_revisado_pendientes`. Cada línea «revisar título» es una dudosa, y todas se le presentan juntas, sean pocas o muchas:
   - **Una lista numerada en tu mensaje,** no preguntas de opciones agrupadas en bloques: cada dudosa en una línea, con su título y su empresa, tu propuesta (conservarla o descartarla) y su razón en pocas palabras. Por ejemplo: «3. Analista de bases de datos (Empresa X): conservar, es de bases de datos».
   - **Decisión anterior:** si su ID ya está en `estado.json`, en cualquiera de sus dos listas, la conservó en una búsqueda anterior de esta bolsa: propón conservarla otra vez y dilo, como «la conservaste la vez pasada». Las que descartó antes no quedan registradas, así que no digas que ya las descartó.
   - **Su respuesta:** le pides solo las excepciones a tu propuesta, como «conserva la 3 y la 7» o «descarta la 5»; si no cambia ninguna, vale la propuesta.
   - **Antes de registrar,** le muestras la lista final de las que se conservan y las que se descartan, y esperas a que la confirme.
2. **Importar** (07/BUS-REGISTRO). Las vacantes sin detalle se registran con su tarjeta y quedan pendientes.
3. **Encaje:** evalúa con 08 las relacionadas cuyo anuncio leíste en este pedido. Las que siguen sin detalle no se evalúan, salvo la exclusión desde la tarjeta (08/EVAL-FLUJO, «Vacantes de bolsa sin detalle»).
4. **Tabla resumen:** la de `informe` (07/BUS-REGISTRO), donde las pendientes salen como «Falta el detalle», más la cobertura (si se cortó, por qué) y la comparación.
5. **Rendimiento:** muéstrale el de cada término y propone cambios a sus términos solo con las razones de 07/BUS-BOLSAS («Rendimiento de los términos»). Si quiere probar un término nuevo, ofrécele explorarlo como un pedido aparte (`explorar.md`).
6. **Pendientes:** si quedaron vacantes sin detalle, dile cuántas y que el siguiente pedido en esta bolsa las lee primero.

## 7. Cierre

Una búsqueda no cambia la ficha ni los módulos; sus resultados quedan en los registros (07/BUS-REGISTRO, «Los módulos no se editan por una búsqueda»). Si aprobó un cambio a sus términos, 05 cambió. SKILL.md, «Al cerrar».
