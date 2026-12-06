# El agente recorre una bolsa con su navegador cuando el titular lo pide, y el titular decide si acepta los términos de cada bolsa

OCC bloqueó el listado del script en tres ejecuciones, en dos fechas: dos veces en la petición 1, el `robots.txt`, y una en la 3. Un cliente sin navegador no la alcanza de forma fiable, y las bolsas más usadas en México (Indeed, Computrabajo, LinkedIn) son peores para un script. Por eso el agente puede recorrer el listado de una bolsa con un navegador, el de Claude in Chrome o uno integrado, pero solo cuando el titular lo pide para esa bolsa: nunca entra en la búsqueda normal. El script sigue sin usar navegador.

El mecanismo vale para cualquier bolsa, y la plantilla no decide cuáles se permiten ni trae ninguna. Al dar de alta una bolsa, el agente la investiga una sola vez y guarda en su ficha de 06, en la copia, todo lo que la búsqueda necesita. En ese alta, el agente le dice al titular en dos frases qué dicen sus términos de uso sobre agentes y bots, con la cita, y le ofrece las alertas por correo de la bolsa como la vía sin ese riesgo. El titular decide y su decisión queda en la ficha de la bolsa en 06, con la fecha. Incumplir unos términos de uso es un asunto del contrato entre el titular y la bolsa, y el riesgo (el bloqueo de su cuenta o de su IP) cae sobre él. Ninguna regla de esta decisión, que protegen su cuenta y su IP, se relaja por haber aceptado.

Lo mismo vale para la sesión del titular en la bolsa. El agente usa un navegador sin sus cuentas cuando lo tiene; si solo tiene el Chrome del titular, le pide un perfil aparte. Si el titular prefiere su perfil con la sesión abierta, el agente le explica que arriesga la cuenta con la que se postula, que sus datos entran en las capturas y que un anuncio malicioso podría dar órdenes a un agente con acceso a esa cuenta, y su decisión queda en la misma ficha.

El agente abre una página a la vez, con pausas y con un tope de páginas por pedido. El reto que aparece al entrar, antes de que el agente lea nada, lo resuelve el titular, como cualquier visitante. Un captcha o un aviso de bloqueo a media búsqueda es la respuesta de la bolsa a lo que hace el agente: termina esa bolsa en la sesión, sin que nadie lo resuelva para seguir.

## Considered Options

- **Mantener el ADR 0010 y sacar OCC del alcance:** dejaba al titular sin ninguna bolsa de empleo, cuando las bolsas son donde más se publica en México.
- **Solo las bolsas cuyos términos no prohíben a un agente** (OCC), con alertas por correo para las demás: la plantilla juzgaba por el titular un riesgo que es suyo. Las alertas quedan como la alternativa que el agente ofrece al darla de alta.
- **Una sección por bolsa conocida en la plantilla** (OCC, Indeed, Computrabajo, LinkedIn), con la investigación de noviembre: abarataba el alta, pero cada copia habría cargado secciones de bolsas que su titular no aprobó, y el mantenedor tendría que mantener al día los términos de uso y las URL de sitios que no puede probar sin incumplirlos. Se prefirió que cada copia investigue una vez y guarde solo las bolsas aprobadas.
- **Que el titular resuelva cualquier captcha para que el agente siga:** a media búsqueda, el captcha protege justo contra lo que el agente está haciendo.

## Consequences

- Reemplaza en parte al ADR 0010 y a la Q5b de `.scratch/bolsas-de-empleo/preguntas-pendientes.md`: el agente ya puede recorrer listados con su navegador, y el reto al entrar ya no es evasión. El ADR 0010 sigue rigiendo al script.
- Solo en Code local: ni Code en la nube ni los chats de claude.ai tienen un navegador documentado (2026-12-05).
- El adaptador de OCC sale del script, con el detalle hasta la señal y el freno, que solo le servían a él. Lo común a las bolsas (términos, rendimiento, registro y pendientes) se queda.
- La ficha de una bolsa en 06 guarda qué dicen sus términos y la decisión del titular, no un veredicto del mantenedor. Si la ficha no tiene esa decisión, por un alta incompleta o por venir de una copia que buscaba OCC con el script, el aviso va antes de su primera búsqueda con navegador.
- La pausa entre páginas es fija: variarla para parecer una persona sería camuflaje.
- Una bolsa se vuelve a investigar solo cuando su ficha deja de funcionar o el titular lo pide; los términos de uso no se revisan por sí solos.
- El alta se hace en su propia conversación, con su propia skill, no dentro de `/configurar`: el paso 7 solo la ofrece.
- La exploración de términos de una bolsa nueva es un paso aparte del alta, opcional, con su propio pedido, porque con el navegador cuesta lo mismo que una búsqueda.
- El mantenedor prueba de punta a punta solo en OCC, cuyos términos no prohíben al agente.
