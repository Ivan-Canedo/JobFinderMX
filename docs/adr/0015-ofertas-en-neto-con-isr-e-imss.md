# Las ofertas se comparan en neto, con ISR e IMSS calculados

Una vacante se compara en bruto contra 04/PREF-COMPENSACION, porque casi nunca publica más que el sueldo bruto. Una oferta sí trae el paquete completo, y en un titular con prestaciones superiores a las de ley, el bruto no dice cuál de los dos paquetes le deja más: vales, fondo de ahorro, aguinaldo y prima vacacional pagan menos impuestos que el sueldo. Por eso la calculadora de ofertas compara en neto y calcula, con la ley vigente en México, el ISR anual (tarifa del art. 152, con el subsidio para el empleo) y la cuota obrera del IMSS de cada lado. Lo exento de cada componente lo decide la herramienta según su concepto fiscal, no el titular ni el agente. Esto rompe a propósito dos reglas de 04 («Cómo comparar»): una cifra neta no se convierte a bruta ni al revés, y no se estima el efecto fiscal de vales y fondo de ahorro.

## Considered Options

- **Comparar en la base de 04, con un aviso de que los exentos suelen convenir:** dejaba al titular negociando con una cifra que no refleja el paquete real, que es el problema que la calculadora resuelve.
- **El cálculo fiscal como un tercer resultado aparte:** dos totales por lado y la duda de cuál usar para negociar.
- **Solo ISR, sin IMSS:** el neto quedaba sobrestimado, y la cuota cambia con lo que integra el salario base de cotización, que no es igual en los dos paquetes.
- **El titular escribe lo exento de cada componente:** una oferta no trae recibo de nómina, así que alguien tiene que aplicar los topes en UMA de la ley.
- **Tarifa mensual de retención (art. 96):** aguinaldo, PTU y bonos caen en meses distintos y darían un neto distinto cada mes.

## Consequences

- La plantilla lleva un archivo de datos fiscales de México (tarifas de ISR, subsidio, UMA, topes de exención e integración, cuotas obreras del IMSS) con su año y su fuente. El mantenedor lo actualiza cada año en una versión nueva; una copia con un archivo de otro año calcula igual y lo avisa en la primera línea.
- Los montos se capturan siempre en bruto. Un sueldo que el titular solo conoce en neto queda pendiente hasta tener su recibo de nómina: la herramienta no hace la cuenta de neto a bruto con la entrada.
- Una oferta como asalariado que no menciona las prestaciones de ley las cuenta en su mínimo legal, marcadas «de ley, no confirmado», porque la ley las obliga y las vacantes no las anuncian. Si la oferta no las da, o paga una parte fuera de nómina, el cálculo se hace con lo que el titular de verdad recibiría, y el valor perdido sale aparte. Las aportaciones patronales para el retiro y la vivienda no entran en ningún total; solo cuentan como valor perdido.
- Las acciones de un plan con maduración pagan ISR como sueldo, sobre su valor al madurar, y no integran el salario base de cotización. El descuento de un plan de compra también paga ISR como sueldo, al comprarse. El ISR de las opciones y el de la ganancia en una venta no se calculan, porque dependen de lo que haga después el titular; la salida lo avisa.
- La parte fiscal vale solo para un residente fiscal en México. Fuera de México, la herramienta compara en bruto, sin ella, con un aviso. La herramienta lo sabe por la zona horaria y la moneda de 04/PREF-UBICACION, porque la residencia de 02 §2 es texto libre.
- Una oferta como independiente no tiene prestaciones de ley: con la situación fiscal del titular, su ISR es el del Régimen Simplificado de Confianza o el de actividad profesional con las deducciones que estime, y su seguridad social propia se resta como un descuento; sin ella, toda la comparación va en bruto, porque estimar sus deducciones sería inventarlas. El IVA no se calcula.
- Las reglas de 04 siguen valiendo para las vacantes. La sección «Paquete actual» de 04 dice que la calculadora es la excepción.
