# JobFinderMX

Plantilla de instrucciones, módulos y herramientas para que un agente de IA apoye la búsqueda laboral de una persona: perfil, CV, búsqueda, evaluación de vacantes y tendencias. «MX» dice que está probada con perfiles de México, no que esté limitada a ese país.

## Personas y repositorios

**Titular**:
La persona que busca trabajo y usa su copia de JobFinderMX con sus propios datos.
_Avoid_: usuario, candidato

**Titular principiante**:
Un titular con Windows, sin suscripción de ningún agente ni cuenta de GitHub, que ha usado chats de IA pero nunca un agente, una terminal ni git. Puede necesitar ayuda para descomprimir un archivo, tener una computadora con poca memoria y no tener permisos de administrador.
_Avoid_: usuario novato, usuario básico, no técnico

**Guía de inicio**:
La página web, publicada aparte de la plantilla, que lleva a un titular principiante desde descargar JobFinderMX hasta pedirle al agente que configure su copia, y le explica qué revisar después. No viaja en las copias.
_Avoid_: tutorial, manual, README

**Nivel**:
Una de las dos etapas por las que la guía de inicio lleva al titular principiante: el nivel 1 deja listos su perfil y su CV; el nivel 2, la búsqueda.
_Avoid_: fase, etapa, modo

**Conversación técnica**:
La primera parte de `/configurar` (pasos 1 y 2), que corre mientras ninguna fila de ESTADO diga «Configurado»: revisa la copia y deja instalado todo lo que hace falta, antes de cualquier pregunta sobre el titular. Termina cuando el esqueleto del CV sale bien.
_Avoid_: instalación, revisión del equipo, paso técnico

**Mantenedor**:
Quien desarrolla y publica la plantilla.
_Avoid_: usuario, autor

**Plantilla**:
El repositorio público de JobFinderMX, sin datos de ningún titular.
_Avoid_: template, repo base

**Copia**:
El repositorio privado de un titular, creado desde la plantilla y llenado con sus datos.
_Avoid_: fork, clon

**Titular de prueba**:
Un titular inventado, con datos sintéticos y marcados como tales, que el mantenedor usa para probar las herramientas en portales reales con un perfil siempre igual. Puede haber varios; cada uno se nombra por su perfil, como «el titular de datos».
_Avoid_: usuario de prueba, usuario falso, titular falso

**Copia de prueba**:
Los módulos llenos y el archivo de registros del titular de prueba, guardados fuera de git en el equipo del mantenedor. Tiene la forma de una copia, pero no es un repositorio ni se publica.
_Avoid_: clon de prueba (ese es temporal y nace sin llenar), fixture

**Versión de la plantilla**:
Una publicación numerada de la plantilla (1.0, 1.1…). Cada copia anota de cuál salió o a cuál se actualizó por última vez.
_Avoid_: release, versión del módulo

**Actualización**:
Llevar a una copia los cambios de una versión más nueva de la plantilla, conservando lo que escribió el titular.
_Avoid_: migración, sincronización, merge

## Uso

**Canal**:
Dónde se usa JobFinderMX: Code (un agente con terminal sobre la copia, sea Claude Code, Antigravity u otro, en el equipo del titular o en la nube) o Web (un proyecto de claude.ai). Los separa si se llega a los portales y a los scripts, no qué agente se usa ni dónde corre. Solo Code hace búsquedas y escribe los registros; Web consulta y hace comprobaciones puntuales.
_Avoid_: modo, entorno, Local, canal Nube

**Code local**:
El canal Code en el equipo del titular, sobre su carpeta de la copia.
_Avoid_: modo local

**Code en la nube**:
El canal Code en una sesión de Claude Code en la nube (claude.ai/code o la pestaña Code de la app), sobre un clon nuevo del repositorio privado de la copia. Solo llega a los portales que estén en la lista de dominios del entorno.
_Avoid_: canal Nube, Claude Code web, remoto

**Entorno de la nube**:
La configuración en claude.ai/code con la que arranca cada sesión de Code en la nube: la lista de dominios y el script de instalación. Vive en la cuenta del titular, no en la copia.
_Avoid_: entorno, sandbox, VM

**Agente**:
El asistente de IA que trabaja con el titular. En el canal Code puede ser cualquiera con terminal; en el canal Web, solo Claude.
_Avoid_: Claude, cuando se habla del canal Code

## Registros

**Archivo de registros**:
El archivo de la copia donde viven las búsquedas, vacantes, observaciones, evaluaciones y documentos del titular. Es la única fuente de verdad, y solo lo escribe el canal Code.
_Avoid_: modo local, hoja de registros, base de datos

**Instantánea**:
La copia en texto del archivo de registros que lee el canal Web. Se regenera completa desde el archivo y nunca se edita a mano.
_Avoid_: export, réplica, snapshot, hoja

**Nota para Code**:
Lo que deja un chat del canal Web cuando algo debe cambiar en un módulo o en los registros, para que el canal Code lo aplique en la copia.
_Avoid_: pendiente, parche

## Búsqueda

**Plataforma de reclutamiento**:
El sistema que aloja el portal de empleo de una empresa, como Workday, Eightfold o SmartRecruiters.
_Avoid_: ATS, portal

**Adaptador**:
La parte del script de búsqueda que sabe leer una plataforma de reclutamiento; cada empresa que la usa solo aporta su configuración.
_Avoid_: adaptador por empresa, scraper

**Bolsa de empleo**:
Un sitio donde los empleadores publican sus vacantes y se postula ahí mismo, como OCC Mundial o Computrabajo. Para una vacante publicada en ella, su anuncio en la bolsa es el oficial, aunque la empresa sea confidencial.
_Avoid_: portal de empleo, job board, agregador

**Agregador**:
Un sitio que copia vacantes publicadas en otros lados y redirige a ellos para postular, como Jooble o Talent.com. Nunca es la fuente oficial de una vacante.
_Avoid_: bolsa de empleo, buscador de empleo

**Término de búsqueda**:
Una palabra o frase que se le da a una bolsa de empleo para listar sus vacantes, como «analista de datos» o «power bi». Sale de las familias de roles del titular y de los términos que él agregue; el lugar no es parte del término.
_Avoid_: consulta, keyword, palabra clave

**Lugar de búsqueda**:
Dónde lista una bolsa de empleo con cada término de búsqueda: la división de un grupo de localidades, o todo el país si la región lo acepta completo. Es uno por grupo, aunque el grupo acepte solo algunas de sus localidades: la región decide después cuáles vacantes quedan dentro.
_Avoid_: localidad, ubicación, lugar de la región

**Exploración de términos**:
Una corrida que prueba términos de búsqueda nuevos en una bolsa de empleo y solo reporta cuánto rinden. No registra vacantes ni cuenta para comparar una búsqueda con la anterior.
_Avoid_: búsqueda de prueba

**Búsqueda**:
Recorrer el listado de vacantes de una o varias empresas en sus portales, o de una bolsa de empleo, filtrarlas, evaluarlas y registrarlas. Solo se hace en el canal Code. La hace el script de búsqueda, salvo la búsqueda con navegador.
_Avoid_: comprobación, consulta

**Búsqueda con navegador**:
Una búsqueda en una bolsa de empleo que el agente hace con su navegador, porque la bolsa no deja pasar al script. Solo se hace cuando el titular la pide para esa bolsa, nunca como parte de otra búsqueda, y solo en Code local.
_Avoid_: búsqueda asistida, recorrido manual, scraping

**Navegador del agente**:
El navegador que el agente controla en Code local: uno propio, sin las cuentas del titular, o el Chrome del titular, con sus cuentas abiertas.
_Avoid_: Claude in Chrome (es solo uno de ellos), headless (ese lo correría un script)

**Comprobación puntual**:
Leer el anuncio oficial de una vacante, o de unas pocas que el titular nombra, sin recorrer ningún listado. Se hace en cualquier canal; desde Web, lo que se quiera conservar va en una nota para Code.
_Avoid_: búsqueda, verificación

## Región

**Región**:
Los lugares de `localidades` en el bloque de 04/PREF-UBICACION donde el titular acepta trabajo presencial o híbrido.
_Avoid_: zona (esa es la zona metropolitana de un grupo de localidades), área

**Grupo de localidades**:
Un elemento de `localidades`: de división completa (con `divisiones` y sin `nombres`), con `nombres` (solo esas localidades) o de país completo (sin ninguno de los dos).
_Avoid_: localidad (esa es una sola ciudad, municipio o comuna)

**Zona metropolitana**:
Un conjunto de localidades que el titular nombra como un solo lugar, como «la zona metropolitana de Puebla». En México se desglosa con la delimitación oficial, que incluye también zonas conurbadas y metrópolis municipales.
_Avoid_: metrópoli (es la categoría oficial, no lo que dice el titular), área metropolitana, zona

**Alcance del remoto**:
Desde qué países acepta el titular vacantes remotas: ninguno, los de `remoto.paises` o cualquiera.
_Avoid_: región remota

**Remota en el alcance**:
Una vacante remota cuya ubicación cae en el alcance del remoto. Se acepta como remota: no tiene ubicaciones por revisar ni pide decisión de región, aunque su región sea `Indeterminada`.
_Avoid_: remota aceptada, remota indeterminada

**Ubicación por revisar**:
Una ubicación que puede estar en la región o en el alcance del remoto sin que el script pueda decidirlo. Sale en una línea «revisar» y nunca se descarta.
_Avoid_: ubicación dudosa, indeterminada (ese es un valor de `region_relacionada` en 11)

## Evaluación

**Núcleo**:
Una de las dos o tres necesidades centrales de una vacante, elegida entre sus requisitos obligatorios, ambiguos o en funciones. Recibe la categoría de su mejor evidencia en el perfil del titular.
_Avoid_: requisito clave, requisito principal

**Encaje**:
Qué tanto respalda el perfil del titular los núcleos de una vacante. Se calcula desde la categoría de cada núcleo y se muestra en estrellas; la cobertura de requisitos obligatorios se reporta aparte.
_Avoid_: fit, puntaje, match

## Ofertas

**Oferta**:
La compensación completa que una empresa le propone al titular durante el proceso, de palabra en una entrevista o en una carta de oferta al final. No es el sueldo publicado en una vacante: ese se compara en bruto contra 04/PREF-COMPENSACION.
_Avoid_: propuesta, vacante, paquete ofrecido

**Paquete actual**:
La compensación completa que recibe hoy el titular, componente por componente. Solo hace falta cuando el titular quiere comparar una oferta, normalmente porque sus prestaciones superan las de ley.
_Avoid_: sueldo actual, compensación actual

**Paquete objetivo**:
El paquete que el titular busca, declarado en 04/PREF-COMPENSACION: un sueldo base bruto más las prestaciones que quiere, aunque sean solo las de ley. Su sueldo base bruto es el que se compara con las vacantes; el paquete completo, con una oferta.
_Avoid_: sueldo objetivo, meta, aumento objetivo

**Paquete mínimo**:
El paquete por debajo del cual el titular no acepta, declarado en 04/PREF-COMPENSACION: un sueldo base bruto más las prestaciones sin las que no acepta, todas indispensables. Su sueldo base bruto descarta vacantes; sus prestaciones, solo ofertas.
_Avoid_: sueldo mínimo (es el que fija la ley), piso, mínimo aceptable

**Componente**:
Cada concepto de un paquete actual o de una oferta, como el sueldo base, los vales, el fondo de ahorro, un seguro o un bono, con su monto, su periodicidad y su tipo.
_Avoid_: prestación (es solo una clase de componente), concepto

**Descuento**:
Un componente que el titular paga y que la empresa le descuenta, como la cuota sindical, su parte del comedor o del transporte. Siempre cuenta completo, aunque el titular no use lo que se le cobra.
_Avoid_: deducción (es un término fiscal distinto), aportación del empleado al fondo de ahorro (es su dinero y le regresa)

**Seguro**:
Un componente que se compara por su cobertura (suma asegurada, deducible, coaseguro y a quiénes cubre), no por un monto, y que la herramienta pone lado a lado sin decidir cuál es mejor.
_Avoid_: prima (es lo que paga la empresa, y no se compara), póliza

**Cotización privada**:
Lo que le costaría al titular comprar por su cuenta un seguro que solo tiene un lado de la comparación, con fecha y fuente. Se resta del neto del lado que no tiene el seguro; sin ella, ese lado queda sin total.
_Avoid_: valor del seguro, costo del seguro

**Acciones**:
Un componente que paga en acciones de la empresa o de su grupo: una asignación en monto o en número, un plan con maduración, opciones o un plan de compra con descuento. Solo las de una empresa en bolsa entran en los totales, y solo en el escenario de referencia.
_Avoid_: equity, stock, RSU (es solo una clase de plan con maduración)

**Plan con maduración**:
Acciones asignadas que el titular va ganando según un calendario, si sigue en la empresa, a veces después de un periodo de espera. Las que aún no maduran se pierden al renunciar.
_Avoid_: vesting, plan de retención

**Periodo de espera**:
El tiempo, al inicio de un plan con maduración, en que no madura nada, cuando dura más que el intervalo entre las fechas que siguen, como un año de espera y luego cada mes. Lo que madura de golpe al terminar sale aparte, como un temporal.
_Avoid_: cliff, periodo de prueba (es el de la Ley Federal del Trabajo)

**Acciones sin madurar**:
Las acciones del paquete actual que el titular aún no gana y que perdería al renunciar. Se informan junto al bono de firma de la oferta, sin restarse de ningún total.
_Avoid_: unvested, acciones pendientes

**Cuánto cuenta**:
La parte del monto de un componente, de 0 a 100 %, que el titular de verdad recibe o usa. Cada tipo de componente trae su valor por defecto, salvo el reembolso, que lo decide el titular; un descuento cuenta siempre completo.
_Avoid_: peso, ponderación, valor percibido

**Temporal**:
Un componente que no se repite cada año, como un bono de firma o de retención. Sale aparte, con su monto y su duración, fuera de los totales.
_Avoid_: bono único, pago extraordinario

**Escenario conservador**:
El valor de un paquete actual o de una oferta con los componentes variables en 0.
_Avoid_: escenario mínimo, peor caso

**Escenario de referencia**:
El valor de un paquete actual o de una oferta con los componentes variables en su monto típico.
_Avoid_: escenario esperado, mejor caso

**Valor perdido**:
Lo que el titular deja de recibir porque una oferta no cumple la ley: las prestaciones de ley que no da, las aportaciones patronales a sus cuentas de retiro y vivienda y el servicio médico del IMSS. Pasa con la nómina mixta (una parte del pago fuera de nómina) y con los honorarios que en la práctica son un empleo. Se informa junto a los totales, sin restarse de ellos.
_Avoid_: costo de oportunidad, pérdida, prestaciones faltantes

**Nómina mixta**:
Una oferta o un paquete que paga una parte del sueldo por nómina y otra fuera de ella, sin ISR ni cuotas del IMSS. La parte fuera de nómina llega completa al neto, y lo que no se reporta entra en el valor perdido.
_Avoid_: pago en efectivo, esquema mixto, sueldo por fuera

**Relación**:
Cómo contrataría la oferta al titular: como asalariado, en un empleo (también cuando lo paga por honorarios pero en la práctica es un empleo), o como independiente, por servicios profesionales con factura. Es obligatoria en cada oferta, porque decide el tratamiento fiscal.
_Avoid_: tipo de contrato (es la duración, 04/PREF-CONTRATACION), esquema

**Situación fiscal**:
El régimen en que tributaría el titular como independiente (el Régimen Simplificado de Confianza, o el de actividad profesional con sus deducciones anuales estimadas). Es un dato privado de una sola comparación: va en el archivo de la oferta y no se anota en 04. Sin ella, la comparación va en bruto.
_Avoid_: régimen fiscal del titular, perfil fiscal

**Comparación en bruto**:
Una comparación sin ISR, cuota del IMSS ni exenciones en ningún lado, con los descuentos restados. Se hace cuando el titular vive fuera de México o cuando la oferta es como independiente y el titular no dio su situación fiscal.
_Avoid_: comparación sin impuestos, estimado

**Base equivalente**:
El sueldo base mensual bruto que tendría que tener una oferta, con sus demás componentes iguales, para que su total neto iguale al del paquete actual.
_Avoid_: sueldo equivalente, contraoferta
