---
layout: page
title: Guía de inicio de JobFinderMX
---

Esta guía te lleva paso a paso, desde descargar JobFinderMX hasta tener tu perfil y tu CV listos. Está pensada para Windows y para alguien que nunca ha usado un agente de IA. No necesitas pagar ninguna suscripción.

Tiene dos niveles. El **nivel 1** (pasos 1 a 8) deja listos tu perfil y tu CV, lo más útil para empezar. El **nivel 2** (paso 9) te lleva a buscar vacantes, cuando ya domines lo básico.

## 1. Qué es y qué no hace

JobFinderMX es una carpeta con instrucciones para un **agente de IA**: un asistente como los chats que ya conoces, pero que además puede trabajar con los archivos de tu computadora. Con esas instrucciones, el agente:

- Te entrevista y arma tu **perfil**: tu experiencia, tus estudios y tus habilidades, sin inventar nada.
- Escribe tu **CV** en español e inglés, en PDF y en Word.
- Cuando estés listo, **busca vacantes** en las empresas que elijas y te dice cuáles encajan contigo.

Lo que **no** hace:

- No postula a ninguna vacante ni contacta a nadie por ti. Eso lo decides y lo haces tú.
- No es una aplicación ni una página web: todo pasa en una carpeta de tu computadora.

Tus archivos se guardan en tu computadora. El agente trabaja con un servicio de Google, así que lo que lee de tu carpeta pasa por ese servicio. Lo explica el aviso de uso de datos que aceptas en el paso 4.

## 2. Qué necesitas

- Una computadora con **Windows 10 u 11**.
- Una **cuenta de Google**, como la de Gmail.
- **Tener 18 años o más.**
- **Tu CV actual**, en PDF o Word, si lo tienes. Sin CV también se puede: el agente te entrevista.
- Conexión a internet.

No necesitas pagar ninguna suscripción: el agente se usa con el plan gratuito de Google. Tampoco necesitas permisos de administrador.

## 3. Descargar y descomprimir

Pulsa el botón. Baja un solo archivo, `JobFinderMX.zip`, siempre con la versión más reciente.

[Descargar JobFinderMX](https://github.com/Ivan-Canedo/JobFinderMX/releases/latest/download/JobFinderMX.zip){: .boton}

Un archivo `.zip` es una carpeta comprimida: antes de usarla hay que **descomprimirla**, es decir, sacar su contenido.

1. Abre tu carpeta **Descargas**. Ahí está `JobFinderMX.zip`.
2. Haz clic derecho sobre el archivo y elige **«Extraer todo…»**.

   ![El menú del clic derecho sobre JobFinderMX.zip, con «Extraer todo…»](capturas/03-extraer-todo.png)

3. Windows te propone una carpeta. **No la cambies:** pulsa **«Extraer»**.

   ![La ventana «Extraer carpetas comprimidas» con la carpeta propuesta y el botón «Extraer»](capturas/03-carpeta-propuesta.png)

4. Se abre una carpeta `JobFinderMX`, y dentro hay otra `JobFinderMX`. **Tu copia es la de adentro**: la que tiene muchos archivos, como `README.md` y `01_MAPA_DEL_PROYECTO.md`. Queda en **Descargas › JobFinderMX › JobFinderMX**. Recuerda dónde quedó: la vas a abrir en el paso 5.

   ![El Explorador dentro de la segunda carpeta JobFinderMX, con sus archivos](capturas/03-carpeta-de-adentro.png)

**No borres esta carpeta cuando limpies Descargas:** ahí se guarda todo tu trabajo, como tu perfil, tu CV y tus vacantes.

No abras el `.zip` con doble clic para trabajar desde ahí: así solo ves su contenido, sin sacarlo, y el agente no puede trabajar con él.

## 4. Instalar Antigravity e iniciar sesión

**Antigravity** es el programa de Google donde vive el agente. Casi todo está en inglés: en cada paso te decimos qué significa lo que ves en pantalla y qué pulsar.

1. Entra a <https://antigravity.google/download>. La página sale en español: en la pestaña «Windows», pulsa **«Descargar para x64»** (la versión para casi todas las computadoras con Windows). Solo si tu computadora tiene un procesador Snapdragon, pulsa **«Descargar para ARM64»**.

   ![La página de descarga de Antigravity con el botón «Descargar para x64»](capturas/04-descarga.png)

2. Abre el archivo que bajó, `Antigravity-x64`, desde tu carpeta Descargas. El instalador muestra una sola pantalla, en español, «Instalando, espera un momento…», y termina solo: no tienes que pulsar nada.

   ![La ventana «Instalación de Antigravity» con su barra de progreso](capturas/04-instalador.png)

3. Al abrirse Antigravity, aparece **«Welcome to Antigravity!»** (¡bienvenido a Antigravity!). Pulsa **«Continue with Google»** (continuar con Google). Se abre tu navegador: entra con tu cuenta de Google y acepta. Luego vuelve a Antigravity.

   ![La pantalla «Welcome to Antigravity!» con el botón «Continue with Google»](capturas/04-iniciar-sesion.png)

4. Antigravity pregunta **«What best describes your work?»** (¿qué describe mejor tu trabajo?). Elige **«Knowledge Work»** (trabajo de oficina o de conocimiento) y pulsa **«Continue»** (continuar). Esta elección solo cambia cómo se ve el programa, y se puede cambiar después.

   ![La pantalla «What best describes your work?» con sus seis opciones](capturas/04-rol.png)

   > **Por confirmar en la prueba:** qué rol conviene y si se puede cambiar después. Las opciones son Software Engineering, Knowledge Work, Data & Analytics, Science, Design y Other, más «Skip» (saltar); «Knowledge Work» es una propuesta.

5. Si Antigravity te muestra sus **términos de uso**, léelos y acéptalos para seguir. Dicen cómo usa Google lo que escribes y lo que lee el agente.
6. En el cuadro donde le escribes al agente, abajo, aparece el nombre del modelo seguido del nivel de razonamiento, que empieza en **«High»** (alto). Púlsalo y cambia el nivel a **«Medium»** (medio): gasta menos de tu cuota y alcanza para JobFinderMX. Se ve desde que abres Antigravity, antes de abrir tu carpeta.

## 5. Abrir tu carpeta y escribir «configura mi copia»

1. En la barra de la izquierda de Antigravity, junto a **«Projects»** (proyectos; así llama Antigravity a una carpeta en la que trabaja el agente), pulsa el ícono de una carpeta con un signo de más: **«Create New Project»** (crear proyecto nuevo).
2. Se abre una ventana de Windows, **«Open workspace»** (abrir espacio de trabajo). Entra a tu copia (la carpeta `JobFinderMX` de adentro, del paso 3) y pulsa **«Seleccionar carpeta»**. Tu proyecto `JobFinderMX` aparece bajo «Projects».

   ![La ventana «Open workspace» dentro de la carpeta de adentro, con el botón «Seleccionar carpeta»](capturas/05-abrir-carpeta.png)

3. En el cuadro de mensaje, escribe **configura mi copia** y pulsa Enter.

   ![El cuadro de mensaje dentro del proyecto JobFinderMX, con el pedido escrito](capturas/05-configura-mi-copia.png)

Después, el agente te guía y te explica cada paso en español sencillo. Primero, en una conversación, deja listo lo que hace falta instalar y prueba que tu CV se puede generar. Luego te entrevista para tu perfil y escribe tu CV, en pasos cortos.

Si tu copia está en Descargas, el agente te lo recuerda: no la borres al limpiar esa carpeta.

En el camino te ofrece **git**, un programa que guarda versiones de tus archivos: si algo sale mal, puedes volver atrás, y además te deja recibir las mejoras de JobFinderMX. Es opcional, pero te conviene aceptarlo. Si lo aceptas, te pregunta una sola vez si guarda una versión al terminar cada paso.

## 6. Aprobar comandos

Para hacer su trabajo, el agente usa **comandos**: órdenes que le da a tu computadora, como instalar un programa o crear un archivo. Antigravity te puede pedir permiso antes de cada uno.

**La regla:** antes de pedirte permiso, el agente te explica en español qué va a hacer. Si eso coincide con lo que están haciendo, aprueba. Si no lo explicó, no entiendes para qué es o no tiene que ver con tu búsqueda de trabajo, no lo apruebes y pregúntale.

![El agente explica un comando en español y, debajo, Antigravity pide aprobarlo](capturas/06-aprobar-comando.png)

Palabras en inglés que vas a ver:

| En pantalla | Qué significa |
| --- | --- |
| Yes, allow this time | Sí, permitir esta vez. Es la que te conviene. |
| Yes, and always allow in this conversation | Sí, y permitirlo siempre en esta conversación. |
| Yes, and always allow | Sí, y permitirlo siempre. **No la uses**: ya no te preguntaría. |
| No (tell the agent what to do instead) | No; dile al agente qué hacer en su lugar. |
| Submit | Enviar tu respuesta. |
| Request Review | Pedir revisión: te pregunta antes de cada comando. |
| Default | Predeterminado: te pregunta solo en algunos casos. |
| Auto | Automático: el agente decide qué comandos corre sin preguntarte. |
| Turbo | Turbo: corre todo sin preguntarte. **No lo uses.** |

«Request Review», «Default», «Auto» y «Turbo» son los **modos de permisos** de Antigravity. Usa «Default» o «Request Review». No uses «Turbo» ni «Auto»: en ellos el agente corre comandos sin preguntarte, y la regla deja de servir. Antigravity puede empezar en «Auto», así que revisa cuál tiene antes de escribir «configura mi copia».

Según tu Windows:

- **Windows 10, o Windows 11 anterior a la versión 24H2 o sin las actualizaciones de agosto de 2026:** vas a aprobar cada comando, uno por uno. Es normal; no está fallando nada.
- **Windows 11 24H2 o posterior, con las actualizaciones de agosto de 2026 o posteriores:** con «Default», Antigravity corre los comandos en un espacio aislado, sin internet. Cuando un comando necesite internet, como al instalar algo o buscar vacantes, el agente te pide cambiar a «Request Review» y te dice cómo.

![El menú de los modos de permisos: Request Review, Default, Auto y Turbo](capturas/06-modo-de-permisos.png)

## 7. Cuando se acaba la cuota

El plan gratuito tiene una **cuota semanal**: un límite de uso que se renueva cada semana. Cuánto rinde depende de lo que le pidas; buscar en muchas empresas, por ejemplo, gasta más. **El nivel 1 puede usar casi toda la cuota de una semana**, así que es normal que se acabe antes de terminar.

Para aprovecharla, el agente te propone una conversación nueva por cada paso de la configuración y se detiene al terminar tu primer CV. También te avisa antes de algo que gaste mucha cuota.

Si se acaba, no se descompuso nada y no pierdes tu trabajo: tu carpeta guarda lo que ya hiciste. Espera a que se renueve, abre una conversación nueva y escribe otra vez **configura mi copia**: la configuración sigue donde se quedó. Si estabas pidiendo otra cosa, como una búsqueda, vuelve a pedirla.

> **Por confirmar en la prueba:** qué dice ese mensaje y si indica cuándo se renueva.

## 8. Qué revisar siempre

El agente tiene la regla de no inventar datos, pero puede equivocarse. Tú eres quien conoce tu historia: **revisa todo lo que escribe** antes de usarlo.

En tu perfil y en tu CV, busca:

- Puestos, empresas, fechas o estudios que no sean exactamente los tuyos.
- Cifras que tú no diste, como «aumenté las ventas un 30 %».
- Habilidades, programas o idiomas que no tienes, o con un nivel más alto que el real.
- Frases que exageran lo que hiciste.

Si encuentras algo así, díselo con tus palabras. Por ejemplo:

- «En mi CV dice que aumenté las ventas un 30 %. Yo no di esa cifra; quítala.»
- «Trabajé en esa empresa de 2019 a 2022, no hasta 2023. Corrígelo en mi perfil y en mi CV.»

El agente corrige el archivo y vuelve a generar el CV si hace falta. Tú no tienes que editar nada a mano.

## 9. Nivel 2: buscar vacantes

Cuando tu perfil y tu CV estén listos, puedes seguir con la búsqueda. Haz este nivel cuando ya te sientas cómodo con lo anterior.

1. Escribe **configura mi copia**. El agente sigue con los pasos que faltan: te pregunta en qué empresas quieres buscar (si no sabes, te ofrece buscarlas contigo) y crea tu archivo de registros, donde anota cada búsqueda y cada vacante.
2. Cuando termine, pídele: **busca vacantes en mis empresas**. Si son muchas empresas, te avisa antes, por la cuota.
3. El agente te muestra una tabla con las vacantes y qué tanto encaja cada una contigo.

Antes de confiar en una evaluación, revisa:

- **Tus condiciones:** que la ciudad, la modalidad (presencial, híbrida o remota) y el sueldo de la vacante sean los que dice el agente.
- **Los requisitos:** si dice que cumples uno, que de verdad lo cumplas.
- **La vacante original:** ábrela con su enlace y léela tú. El agente puede leer mal un anuncio.

Si una te interesa, pídele que adapte tu CV a esa vacante y revísalo como en el paso 8. Postular lo haces tú, en la página de la empresa.

## 10. Si algo falla

Si te atoras o algo no funciona como dice esta guía, avísanos en GitHub Issues: <https://github.com/Ivan-Canedo/JobFinderMX/issues>. GitHub es el sitio donde se publica JobFinderMX, e Issues es su lista de reportes. Necesitas una cuenta gratuita de GitHub.

Pulsa **«New issue»** (reporte nuevo) y cuenta:

- En qué paso de esta guía ibas.
- Qué escribiste y qué te contestó el agente. Una captura de pantalla ayuda mucho.
- Tu versión de Windows.

**Lo que escribes ahí es público.** No pongas tu nombre completo, tu teléfono, tu correo ni datos de tu CV, y tápalos en las capturas.

---

Probada hasta el primer CV (nivel 1) con Antigravity y el modelo Gemini 4 Hydrogen en «Medium», en Windows **11 26H2**, el **29 de noviembre de 2026**. La búsqueda (nivel 2) está pendiente de probar.
