# SVG LAB — lecciones del piloto de Papa Johns

## Objetivo

Convertir la referencia completa en un SVG fiel y reutilizable. Sol dirige una ruta de menor a mayor costo. Baidu es el punto de partida habitual. Sol puede elegir otra vía si la referencia ofrece una alternativa más fiel o económica, como un vector oficial verificable, contornos geométricos, fuentes o trazado. La app conserva los resultados útiles y detiene la búsqueda cuando el candidato cumple los criterios visuales y técnicos.

## Evidencia del piloto

| Intento | Hallazgo | Decisión |
| --- | --- | --- |
| Baidu en una pasada | Alteró la separación de letras y la relación del ® con la marca. | Comparar su render antes de aceptarlo. |
| Baidu por franjas | El rojo quedó cerca de la referencia. El eslogan dependía de una fuente y se veía recortado al renderizar. | Revisar texto y límites antes de exportar. |
| Trazado cromático con Potrace y VTracer | La similitud global llegó a 97/100 en variantes distintas, pese a las deformaciones del verde visibles al ampliar. | Medir los detalles críticos de manera independiente. |
| Reconstrucción tipográfica | Montserrat Bold fue la aproximación más cercana entre las fuentes probadas tras ajustar los glifos. Los contornos respetan posición, ancho, alto, espaciado y puntuación de la referencia. | Usar el SVG aprobado por el usuario como caso de regresión de este logo. |

El piloto no identifica la fuente oficial. El eslogan aprobado se reconstruyó con contornos tipográficos ajustados. La marca roja y el ® se conservaron de la versión de mayor resolución.

- [SVG con el registro corregido](outputs/papa-johns/papa-johns-registro-corregido.svg)
- [Comparación ampliada del registro](outputs/papa-johns/comparativa-registro.png)
- [Comparación del eslogan](outputs/papa-johns/comparativa-eslogan-tipografico.png)
- [Render transparente de 3840 × 1175 px](outputs/papa-johns/papa-johns-eslogan-tipografico.png)

## Flujo a implementar

1. **Sol analiza la referencia completa.** Registra dimensiones, fondo, colores, jerarquía y detalles imprescindibles. Describe qué se debe verificar, por ejemplo eslogan, ®, huecos de letras o relación de tamaños.
2. **Sol elige la primera técnica.** Prioriza Baidu cuando convenga y considera cualquier método capaz de producir un SVG fiel. La app procesa la composición completa y registra variante, tiempo y errores. Sol puede orientar el primer intento con las características de la entrada.
3. **La app renderiza y mide.** Alinea original y candidato en un lienzo común. Muestra composición completa y ampliaciones sincronizadas de los detalles. Mide geometría, color y cobertura local. Si una zona esencial falla, el promedio global queda como dato informativo.
4. **Sol decide el siguiente intento según el fallo.** Prioriza una corrección barata y específica. Para una geometría plana, prueba un trazador local. Si el texto tiene contornos deformados, identifica fuentes instaladas candidatas, compara glifos con la referencia y convierte el resultado a curvas. Conserva la relación espacial de la composición completa.
5. **Escala solo si aporta valor.** Los generadores de mayor costo entran después de comprobar las opciones locales pertinentes y con el permiso de envío correspondiente. Si un recurso entrega píxeles, debe pasar por vectorización y validación antes de ofrecerse como SVG.
6. **Entrega una composición completa.** Muestra qué motor o técnica produjo el resultado y por qué ganó. Si persisten defectos críticos, muestra el mejor candidato como «Requiere revisión». Permite descargar el SVG y distingue la vista previa PNG con una etiqueta de formato y dimensiones.

## Criterios de aceptación

- **Papa Johns.** Mantener la geometría y el espaciado de la marca roja, la posición del ® y el eslogan íntegro. Verificar a tamaño de uso y ampliado, con atención a las «t», los huecos interiores, la línea base y ambos puntos. Verificar en el registro tanto el círculo como la forma interna de la R, su hueco y su pierna diagonal.
- **Composición.** Validar que el contenido completo tenga margen exterior y que ninguna forma quede recortada. Medir los límites del SVG renderizado. Volver a abrir el archivo exportado.
- **Vector auténtico.** Entregar formas y trazados. Convertir la tipografía reconstruida a contornos para evitar sustituciones de fuente. Comprobar que el SVG no incrusta imágenes rasterizadas.
- **Comparación legible.** Mostrar referencia y candidato a la misma escala. La tarjeta de resultados debe funcionar en móvil y escritorio. Los controles deben ajustar línea en pantallas estrechas.
- **Costo efectivo.** Conservar el historial de intentos y detener la escalada en la primera salida que supere las comprobaciones visuales y técnicas. Medir tiempo y motores usados para comprobar que el flujo cumple esta regla.

## Orden de implementación

1. Comparador con ampliación sincronizada y validación regional, más el caso aprobado de Papa Johns como regresión.
2. Dirección de Sol con Baidu inicial, decisiones por defecto observado y parada verificable.
3. Coincidencia tipográfica local y salida por contornos, primero con eslóganes de una sola línea.
4. Pruebas con otros casos difíciles ya observados, como BCR y Zulay Kitchen, antes de confiar en la selección automática de forma general.
