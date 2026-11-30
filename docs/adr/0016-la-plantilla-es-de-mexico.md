# La plantilla es de México: los datos del país no identifican al mantenedor

JobFinderMX es una plantilla para buscar trabajo en México: su nombre lo dice, la tabla de metrópolis es la delimitación oficial del país (ADR 0014) y la calculadora de ofertas aplica la ley mexicana, con la tarifa del ISR, el subsidio para el empleo y la UMA (ADR 0015). La auditoría de términos, en cambio, seguía tratando como datos del mantenedor los nombres del país, de su región y de su moneda, porque la lista se armó cuando la plantilla salió de su copia. Cada cambio que nombraba a México daba coincidencias que había que revisar a mano, y la auditoría dejó de poder dar cero.

Todo dato público de México es válido en la plantilla: el país, sus estados, municipios, ciudades y colonias, su moneda (`MXN`) y su configuración regional (`es_MX`), sus leyes y sus instituciones públicas, como el SAT, el IMSS, el INFONAVIT, el INEGI o el DOF, y sus tablas oficiales. Esos términos no van en la lista de la auditoría. Lo que identifica al mantenedor por su trayectoria sigue en ella aunque sea de México: sus empleadores, sus escuelas, sus publicaciones, sus montos y sus identificadores.

## Considered Options

- **Solo los nombres de lugares, como decía `CONTRIBUTING.md` desde el ADR 0014:** dejaba fuera la moneda, las leyes y las instituciones, que la calculadora de ofertas necesita nombrar.
- **Agregar una excepción (`!frase`) por cada mención:** la lista crecía con cada cambio y la auditoría seguía fallando en lo que nadie había exceptuado.

## Consequences

- La lista privada de términos pierde su sección de región. Sus excepciones para «México» ya no hacen falta.
- La plantilla puede nombrar a México en cualquier archivo. Los ejemplos de los módulos siguen usando nombres y montos ficticios, porque muestran el formato, no un caso real.
- Sigue valiendo que la plantilla no lleva datos de una persona real (`CONTRIBUTING.md`, «Privacidad»).
