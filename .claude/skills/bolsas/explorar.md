# Explorar términos en una bolsa

Prueba en una bolsa los términos de búsqueda que el titular quiere ver antes de usarlos, y le muestra cuántas vacantes trae cada uno, sin registrar nada (07/BUS-BOLSAS, «Exploración de términos»). Se pide después del alta, para probar los términos recién escritos, o cuando quiere un término nuevo. Una bolsa por pedido.

En los comandos, `BOL-<##>` es el ID de la bolsa en 06/CAT-BOLSAS, y los archivos van en `<directorio temporal>` (SKILL.md).

## 1. La bolsa y los términos

1. **La bolsa:** como en la búsqueda (`buscar.md`, «La bolsa»): una completa, con su decisión de sesión.
2. **Los términos:** pregúntale cuáles quiere probar, en palabras: los nuevos que se le ocurran o los que ya tiene en 05/HAB-TERMINOS. Muéstrale los que ya tiene si no sabe cuáles. Cada término se escribe como lo buscaría en la bolsa.

## 2. Consultas y tamaño

1. **Consultas:** escribe un archivo de extracción sin listados, `vacia.json`, como en la comprobación del alta (`alta.md`, «Cierre», punto 2), y córrelo con los términos, sin tocar la red y sin `--estado`:

   ```sh
   python3 -I herramientas/buscar.py BOL-<##> --extraccion <directorio temporal>/vacia.json --explorar "<término>" "<otro término>" --salida <directorio temporal>/vacia-salida.json
   ```

   Cada línea «revisar» que dice que la extracción no trae un listado es una consulta de la exploración. Un `[FALLO]` se resuelve antes de seguir.
2. **Aviso de tamaño:** las consultas por el tope de páginas de 07/BUS-BOLSAS («Pausa y topes»), o el de `paginas` en la ficha, sin detalles: la exploración no abre anuncios. Dile que gasta de la cuota de su plan lo mismo que leer esos listados en una búsqueda y que no registra vacantes. Espera su confirmación.

## 3. Listados

Como en la búsqueda (`buscar.md`, «Listados con el navegador»), con los términos explorados en lugar de los de 05: el reto al entrar, la pausa, el tope de páginas, el corte por captcha o bloqueo, y la parada si la ficha ya no casa con el sitio. No abras ningún anuncio.

## 4. Rendimiento

1. **El script:** escribe `extraccion.json` en `<directorio temporal>`, con el formato de 07/BUS-ACCESO-CODE («Archivo de extracción») y `detalles` vacío, y córrelo:

   ```sh
   python3 -I herramientas/buscar.py BOL-<##> --extraccion <directorio temporal>/extraccion.json --explorar "<término>" "<otro término>" --salida <directorio temporal>/exploracion.json
   ```

   Da una línea por término: cuántas vacantes trajo, cuántas encajan, cuántas son dudosas y cuántas son candidatas. No la importes: `importar` la rechaza.
2. **Lo que le muestras:** el rendimiento de cada término explorado, junto al de sus términos actuales en esta bolsa (`registros.py leer busquedas`, si ya buscó en ella), y unos títulos de ejemplo de lo que trajo cada uno. Si se cortó, dile qué consultas faltaron.
3. **Su decisión:** propón agregar o quitar términos solo con esos números (07/BUS-BOLSAS, «Rendimiento de los términos»). Cada cambio lo aprueba por separado y se anota en 05/HAB-TERMINOS y 05/HAB-FUENTES, con la exploración y su fecha como fuente. Sin su aprobación no cambia nada.

## 5. Cierre

Una exploración no escribe en los registros ni cambia la ficha. Si aprobó un cambio a sus términos, 05 cambió: SKILL.md, «Al cerrar».
