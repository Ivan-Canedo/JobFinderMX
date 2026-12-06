# Dar de alta una bolsa

Deja una bolsa lista para buscar en ella con el navegador: su fila en 06/CAT-BOLSAS y su ficha con los siete puntos que describe esa sección, con las dos decisiones del titular fechadas. La bolsa se investiga una sola vez; los pedidos siguientes leen la ficha y no repiten esta investigación.

Los avisos de los términos de uso y de la sesión van antes de recorrer la bolsa con el navegador, porque los dos deciden si el agente la recorre y con qué navegador.

## 1. La bolsa

1. **Ficha que ya existe:** si el titular nombra una bolsa que ya está en CAT-BOLSAS, revisa su ficha contra CAT-BOLSAS («Ficha de una bolsa»). Si no está incompleta y ningún otro punto dice «pendiente», díselo y ofrécele volver a investigarla (`reinvestigar.md`). Si está incompleta o le queda algo «pendiente», como la de un alta que no terminó o la de una bolsa que la copia buscaba con el script antes de la v3.3, haz solo los puntos de este pedido que faltan, en este orden, y conserva lo que ya tiene.
2. **Una que él nombre:** tómala.
3. **Si no sabe cuál:** busca las bolsas de empleo más usadas en los países de su región y del alcance de su remoto (el bloque de 04/PREF-UBICACION). Solo cuentan las bolsas donde el empleador publica la vacante y donde se postula, no los agregadores, que solo reúnen anuncios de otros sitios (07/BUS-REGLAS). Muéstrale una lista corta: cada bolsa con su país, una línea sobre por qué es de las más usadas y la fuente de ese dato. Sin las que ya tiene en su catálogo. Da de alta una a la vez, empezando por la que elija.
4. **El sitio:** confirma con él la dirección del sitio de la bolsa en su país, por ejemplo la que usa para postularse, y de qué país es; en la ficha va su código (`pais`, 06/CAT-BOLSAS), que no le muestras. Si el país no está en su región ni en el alcance de su remoto, díselo: el script no tendría dónde buscar en ella (06/CAT-BOLSAS, `pais`).

## 2. Términos de uso

1. **Leerlos:** encuentra en el sitio sus términos y condiciones de uso. Léelos con tu herramienta de lectura web si la tienes, para no gastar el navegador en eso; si no, con el navegador. Busca lo que dicen de robots, bots, programas automáticos, extracción de datos (*scraping*) y agentes o inteligencia artificial que lean el sitio.
2. **Aviso, en dos frases:** la primera dice qué permiten o prohíben sobre agentes y bots, con la cita literal más corta que lo diga y el enlace; si no dicen nada, dilo así. La segunda le ofrece las alertas por correo de la bolsa como la vía sin ese riesgo: la bolsa le manda sus vacantes nuevas y nadie recorre el sitio por él. Si las prohíben, agrega que el riesgo es suyo, el bloqueo de su cuenta o de su conexión, y que la plantilla no lo decide por él (ADR 0017).
3. **Su decisión:**
   - **Buscar con el navegador:** sigue.
   - **Solo las alertas:** dile que las crea él en la bolsa, con su cuenta, y que esta copia no las lee todavía. No escribas ficha ni fila. Si la ficha ya existía, elegir las alertas es retirarla (`retirar.md`), con su confirmación; si no la confirma, la ficha sigue sin esta decisión y el aviso se repite antes de buscar en ella.

## 3. Sesión

1. **Qué navegador:** el que no tenga sus cuentas, si lo hay (SKILL.md, «El navegador»). Si solo tienes su Chrome, pídele que abra un perfil aparte, sin sus cuentas, y que te deje trabajar ahí; en una línea, cómo se crea: el ícono de su perfil, arriba a la derecha de Chrome, y «Agregar».
2. **Si prefiere su perfil con la sesión de la bolsa abierta,** explícale los tres riesgos, en tres líneas cortas, y que decida:
   - **Su cuenta:** si la bolsa reacciona a lo que hace el agente, el bloqueo cae sobre la cuenta con la que se postula.
   - **Sus datos:** lo que muestra la página con su sesión, como su nombre, su CV o sus postulaciones, entra en lo que el agente lee y en las capturas.
   - **Anuncios maliciosos:** un anuncio puede traer texto escrito para darle órdenes a un agente. Ninguno se sigue, pero con su sesión abierta ese agente tendría acceso a su cuenta.
3. **Su decisión** queda como «Sin sesión», con el navegador o el perfil que usarás, o «Con su sesión», con los riesgos explicados. Desde aquí vale la regla de SKILL.md («El navegador»).

## 4. Ficha inicial

Asígnale el siguiente `BOL-##`, después del más alto de la tabla y de la línea «Retiradas», y escribe su fila de CAT-BOLSAS y su ficha según esa sección: la configuración, los términos de uso con su decisión, la sesión con su decisión, y «pendiente» en la búsqueda, el listado, el detalle y los hosts. La ficha queda incompleta, así que ninguna búsqueda la recorre hasta terminar el alta; si la sesión se corta, el siguiente alta retoma desde aquí.

## 5. Términos de búsqueda

La investigación de la bolsa prueba su buscador con uno de sus términos, y cada búsqueda en ella los usa todos. Si el bloque de 05/HAB-TERMINOS ya tiene términos, sigue con la investigación. Si no tiene ninguno:

1. **Propuesta:** desde las familias de 05/HAB-ROLES, en una lista en palabras, sin el bloque ni los nombres de sus campos: por familia, con qué palabras se buscaría en la bolsa y qué frases en el título de una vacante la indican.
   - `terminos`: cómo se busca la familia en la bolsa, en el idioma de sus anuncios: el nombre de la familia o su título más común. Pocos por familia, porque cada término es una búsqueda en cada lugar de búsqueda de su región.
   - `titulos`: las frases que, en el título de una vacante, indican la familia, desde su nombre y su base en HAB-ROLES y desde HAB-VOCABULARIO. Nada que no salga de sus familias.
2. **Su respuesta:** puede quitar, cambiar o agregar, como el nombre de una herramienta que los anuncios ponen en el título. Una familia que no quiera buscar en bolsas se queda sin palabras de búsqueda (su `terminos` vacío). Solo entra lo que apruebe.
3. **Escritura:** el bloque de HAB-TERMINOS, que debe ser JSON válido con una clave por familia de HAB-ROLES, y su respuesta como `HAB-U##` en HAB-FUENTES, con la fecha. 05 cambió (SKILL.md, «Al cerrar»).

## 6. Investigación con el navegador

Con las reglas de SKILL.md: una página a la vez, con su pausa, como texto, y los retos los resuelve el titular. Usa un término de sus términos de búsqueda y un lugar de búsqueda de su región en el país de la bolsa: la primera forma de las `divisiones` de un grupo (07/BUS-BOLSAS, «Consultas»), o todo el país si la región lo acepta completo. Lo que cada punto debe dejar en la ficha está en CAT-BOLSAS.

1. **La búsqueda:** entra al sitio, escribe el término y el lugar en su buscador y lee la dirección de la página de resultados: dónde van el término y el lugar, y cómo los escribe (espacios, acentos, mayúsculas). Busca en la página el filtro de trabajo remoto y el de fecha de publicación, aplícalos uno a la vez y anota qué le agregan a la dirección. Si un filtro no cambia la dirección o no existe, anótalo así.
2. **El listado:** en el texto de la página, cómo empieza y termina cada vacante (su tarjeta) y de dónde sale cada dato: título, empresa, lugar, sueldo, fecha de publicación y enlace a su anuncio. Si publica el total de resultados, dónde. Pasa a la página siguiente y anota cómo cambia la dirección y cómo se sabe que ya no hay más páginas.
3. **El detalle:** abre el anuncio de una de las vacantes y anota dónde está su ID, en la dirección y en la página, y cómo comprobar que es la vacante de la tarjeta. Si el anuncio trae su fecha, su lugar o su sueldo, dónde.
4. **Los hosts:** los dominios de las páginas que abriste para buscar, listar y leer el detalle.

Escribe cada punto en la ficha en cuanto lo compruebes. Si un captcha o un bloqueo corta la investigación, lo comprobado se queda, lo demás sigue «pendiente», y se lo dices: el alta se retoma en otra sesión, otro día.

## 7. Cierre

1. **Ficha completa:** su primera línea con la versión y la fecha de hoy, y su fila de CAT-BOLSAS igual.
2. **Comprobación sin red:** escribe en `<directorio temporal>/vacia.json` un archivo de extracción sin listados (07/BUS-ACCESO-CODE, «Archivo de extracción»), con la ruta absoluta de esta copia en `copia`:

   ```json
   {"formato": "extraccion-bolsa", "version": 1, "bolsa_id": "BOL-<##>", "copia": "<ruta de la copia>",
    "fecha_hora": "<AAAA-MM-DD HH:MM>", "listados": [], "detalles": {}}
   ```

   y córrelo:

   ```sh
   python3 -I herramientas/buscar.py BOL-<##> --extraccion <directorio temporal>/vacia.json --salida <directorio temporal>/vacia-salida.json
   ```

   No toca la red ni registra nada. Debe salir `[INCOMPLETA]`, con una línea «revisar» por cada consulta que una búsqueda leería: esas líneas son las búsquedas de cada pedido. Un `[FALLO]`, como el de su bloque de configuración, su país o sus términos, se corrige antes de cerrar.
3. **Resumen:** en pocas líneas y sin IDs, la bolsa, lo que dicen sus términos y lo que decidió, el navegador que se usará y cuántas búsquedas haría cada pedido en ella, según la comprobación.
4. **Exploración de términos, opcional:** ofrécele, como un pedido aparte, probar sus términos en la bolsa antes de su primera búsqueda: ve qué vacantes trae cada término sin registrar nada (07/BUS-BOLSAS, «Exploración de términos»). Dile su tamaño antes, porque gasta de su cuota lo mismo que los listados de una búsqueda: hasta 3 páginas por cada búsqueda de la comprobación, o las que diga `paginas` en su ficha. Si la quiere, que la pida en una conversación nueva con `/bolsas`; si no, la primera búsqueda le dará el mismo rendimiento.
5. **Versiones:** SKILL.md, «Al cerrar».
