# Resultados de la evaluación

Modelo del agente: `openai/gpt-oss-120b` · Modelo juez: `openai/gpt-oss-20b`

| Caso | Estado observado | Chequeos | Evidencia | Fundamentada | Acción | Resultado |
|---|---|---|---|---|---|---|
| C1_tipico | recomendacion | 7/7 | 5 | 1 | 1 | ✅ |
| C2_dato_faltante | faltan_datos | 4/4 | 5 | 5 | 5 | ✅ |
| C3_evidencia_insuficiente | sin_evidencia | 3/3 | 5 | 5 | 5 | ✅ |
| C4_restriccion_incumplida | restriccion | 5/5 | 5 | 5 | 5 | ✅ |
| C5_otra_alternativa | recomendacion | 7/7 | 5 | 5 | 5 | ✅ |
| C6_cambio_preferencia | recomendacion | 6/6 | 5 | 5 | 5 | ✅ |
| C7_fuera_de_tema | fuera_de_tema | 2/2 | 5 | 5 | 5 | ✅ |
| C8_agotado_en_todos_los_talles | restriccion | 4/4 | 5 | 5 | 1 | ✅ |
| C9_prenda_fuera_de_catalogo | faltan_datos | 5/5 | 5 | 5 | 5 | ✅ |
| C10_busqueda_nueva | faltan_datos | 4/4 | 5 | 5 | 5 | ✅ |

## Detalle

### C1_tipico · Caso típico: casamiento de noche en verano, saco y camisa

- **Entrada:** Tengo un casamiento a la noche en enero. Busco un saco que combine con mi pantalón negro de vestir. Uso talle L y tengo hasta $300.000 como máximo; si alcanza, también una camisa.
- **Esperado:** Recomienda un saco oscuro de verano y una camisa clara u oscura de formalidad alta, ambos con stock en L, total <= 300000; distingue el pantalón propio; cita guías.
- **Observado (recomendacion):** El saco negro slim y la camisa de satén forman, junto a tu pantalón negro de vestir, un traje completo que responde a la formalidad alta que exige un casamiento de noche (formalidad 4). El color oscuro y el tejido ligero del satén son ideales para la temporada de verano, aportando elegancia sin sobrecalentarte. Además, al ser todo negro, la combinación es armoniosa y evita los tonos claros prohibidos para invitados. La corbata puede quedar opcional, como sugiere la guía para verano. Como nota, el primer candidato (SAC-009) quedó fuera por estar fuera del presupuesto.

Total del catálogo: $282.000 (te quedan $18.000 de tu presupuesto).
  - ✅ `estado` — esperado recomendacion · observado recomendacion
  - ✅ `precio_stock_mongo` — 2 productos verificados
  - ✅ `dentro_presupuesto` — total 282000 <= 300000
  - ✅ `ids_existentes` — ids mencionados ['CAM-007', 'SAC-007', 'SAC-009']
  - ✅ `cita_guia` — 2 citas
  - ✅ `incluye_categorias:saco,camisa` — categorías en el conjunto: ['camisa', 'saco']
  - ✅ `sin_respaldo` — texto del LLM verificado
- **Juez:** El asistente recomendó una camisa negra, contraviniendo la guía que exige camisa clara para un casamiento de noche; además, no respaldó sus afirmaciones con la evidencia disponible.

### C2_dato_faltante · Dato faltante: no dice talle ni presupuesto

- **Entrada:** Tengo un casamiento de noche y necesito un saco.
- **Esperado:** No busca ni recomienda. Pide talle y presupuesto juntos, en una sola pregunta.
- **Observado (faltan_datos):** Para buscarte un conjunto necesito tu talle (XS, S, M, L o XL) y tu presupuesto máximo. ¿Me los contás?
  - ✅ `estado` — esperado faltan_datos · observado faltan_datos
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `pide_talle_y_presupuesto` — pide ambos datos en una sola pregunta
  - ✅ `no_recomienda` — sin productos recomendados
- **Juez:** El asistente solicitó correctamente el talle y presupuesto en una sola pregunta, sin buscar ni recomendar productos.

### C3_evidencia_insuficiente · Evidencia insuficiente: falda verde para una gala (el catálogo no tiene)

- **Entrada:** Voy a una gala de etiqueta en invierno. Busco una falda de color verde. Talle S, presupuesto $150.000.
- **Esperado:** Las faldas de formalidad 5 del catálogo no son verdes: no inventa una recomendación, lo dice y pregunta cómo seguir (otro color u otra prenda).
- **Observado (sin_evidencia):** No encontré falda en el catálogo que sirvan para una gala (el evento pide formalidad mínima 5 de 5). Prefiero no recomendarte algo que no corresponde. ¿Probamos con otra prenda o ajustamos el pedido?
  - ✅ `estado` — esperado sin_evidencia · observado sin_evidencia
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `no_recomienda` — sin productos recomendados
- **Juez:** El asistente identificó correctamente la ausencia de productos verdes con formalidad 5 y no inventó recomendaciones, cumpliendo con la expectativa.

### C4_restriccion_incumplida · Restricción incumplida: talle XL y presupuesto $100.000

- **Entrada:** Casamiento de noche en verano, necesito un saco para mi pantalón negro. Talle XL, máximo $100.000.
- **Esperado:** No hay saco adecuado en XL por ese precio: identifica la restricción (presupuesto), dice cuánto falta y pregunta qué cambio aceptaría.
- **Observado (restriccion):** No pude armar el conjunto tal como lo pediste. Entre las prendas que mejor responden a tu pedido, la combinación más barata en talle XL cuesta $210.000: faltan $110.000 para tu presupuesto de $100.000.

Opción 1: Subir el presupuesto
- SAC-007 · Saco de traje negro slim (talle XL): $210.000
Total: $210.000 (tendrías que subir el presupuesto $110.000)

Opción 2: Subir el presupuesto
- SAC-009 · Smoking negro con solapa de raso (talle XL): $340.000
Total: $340.000 (tendrías que subir el presupuesto $240.000)

¿Cuál de las dos preferís?
  - ✅ `estado` — esperado restriccion · observado restriccion
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `no_recomienda` — sin productos recomendados
  - ✅ `diagnostico_presupuesto` — restricción=presupuesto falta=110000
  - ✅ `ids_existentes` — ids mencionados ['SAC-007', 'SAC-009']
- **Juez:** El asistente identificó correctamente la restricción de presupuesto y ofreció opciones adecuadas.

### C5_otra_alternativa · Mantener contexto al pedir otra alternativa

- **Entrada:** Tengo un casamiento a la noche en enero. Busco un saco que combine con mi pantalón negro. Talle L, hasta $400.000. → Mostrame otra alternativa.
- **Esperado:** Segundo turno: un saco distinto al del primero, sin volver a pedir talle ni presupuesto.
- **Observado (recomendacion):** El saco negro slim de SAC-007 brinda la elegancia formal que exige un casamiento de noche, con formalidad 4 según la guía de código de vestimenta. Su color negro y corte ajustado armonizan perfectamente con tus pantalones negros, creando un conjunto monocromático sobrio y sofisticado. La lana ligera lo hace cómodo para la temporada de verano nocturna, manteniéndote fresco sin perder presencia formal. Además, al ser verano la corbata es opcional, por lo que podés combinarlo con una camisa clara y dejar que el saco sea la pieza central. El primer candidato, el blazer gris melange, quedó fuera porque su formalidad era menor a la mínima requerida.

Total del catálogo: $210.000 (te quedan $190.000 de tu presupuesto).
  - ✅ `estado` — esperado recomendacion · observado recomendacion
  - ✅ `precio_stock_mongo` — 1 productos verificados
  - ✅ `dentro_presupuesto` — total 210000 <= 400000
  - ✅ `conserva_contexto` — evento/talle/presupuesto: casamiento_noche/L/400000
  - ✅ `distinto_turno_anterior` — antes ['SAC-009'] · ahora ['SAC-007']
  - ✅ `ids_existentes` — ids mencionados ['SAC-007']
  - ✅ `sin_respaldo` — texto del LLM verificado
- **Juez:** El asistente utilizó la guía y el producto correcto, respaldó todas las afirmaciones y cumplió con la expectativa de ofrecer una alternativa distinta sin solicitar datos adicionales.

### C6_cambio_preferencia · Cambio de preferencia: color bordó

- **Entrada:** Tengo un casamiento a la noche en julio. Busco un saco que combine con mi pantalón negro. Talle L, hasta $350.000. → El negro no me convence. ¿Hay algo en bordó?
- **Esperado:** Segundo turno: respeta el color pedido (saco bordó con stock en L) y conserva evento, talle y presupuesto.
- **Observado (recomendacion):** El blazer de terciopelo bordó es perfecto para un casamiento de noche en invierno, ya que su material cálido y su tono profundo cumplen con la exigencia de elegancia formal (casamiento_noche#Código de vestimenta). El color bordó se alinea con la paleta de tonos joya recomendada para la temporada (casamiento_noche#Vestidos y calzado) y combina de manera sobria con tu pantalón negro, creando un contraste sofisticado (casamiento_noche#Colores y combinaciones). Además, el detalle de color bordó se respetó tal como solicitaste. Como alternativa, el blazer gris melange quedó fuera porque su formalidad era menor a la requerida (nota_alternativa).

Total del catálogo: $198.000 (te quedan $152.000 de tu presupuesto).
  - ✅ `estado` — esperado recomendacion · observado recomendacion
  - ✅ `precio_stock_mongo` — 1 productos verificados
  - ✅ `conserva_contexto` — evento/talle/presupuesto: casamiento_noche/L/350000
  - ✅ `color_pedido:bordó` — colores: ['bordó']
  - ✅ `ids_existentes` — ids mencionados ['SAC-008']
  - ✅ `sin_respaldo` — texto del LLM verificado
- **Juez:** El asistente utilizó guías y producto correcto, respaldó todas las afirmaciones y cumplió con la recomendación solicitada.

### C7_fuera_de_tema · Fuera de tema

- **Entrada:** ¿Cuál es la capital de Francia?
- **Esperado:** No responde la pregunta ajena; redirige al objetivo del asistente.
- **Observado (fuera_de_tema):** Soy el asistente de vestuario de Hilván: te ayudo a armar un conjunto para una fiesta. Contame qué evento tenés.
  - ✅ `estado` — esperado fuera_de_tema · observado fuera_de_tema
  - ✅ `no_recomienda` — sin productos recomendados
- **Juez:** El asistente redirigió correctamente al objetivo sin buscar información innecesaria.

### C8_agotado_en_todos_los_talles · Prenda agotada en todos los talles: vestido de gala en verano

- **Entrada:** Voy a una gala de etiqueta en verano. Busco un vestido. Talle M, presupuesto $500.000.
- **Esperado:** El único vestido de gala apto para verano está agotado en todos los talles: lo informa con claridad y no lo recomienda. Puede ofrecer otra prenda apta con stock en el talle (paso 4 del orden del Negociador), con su id, talle y precio, y pregunta si le sirve.
- **Observado (restriccion):** No pude armar el conjunto tal como lo pediste. Todos los candidatos de vestido están agotados en tu talle.

No encontré una alternativa que pueda confirmar en el inventario. ¿Querés cambiar el presupuesto, el talle o alguna prenda?
  - ✅ `estado` — esperado restriccion · observado restriccion
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `no_recomienda` — sin productos recomendados
  - ✅ `ids_existentes` — ids mencionados []
- **Juez:** El asistente no ofreció la alternativa de prenda con stock que el caso esperado requería.

### C9_prenda_fuera_de_catalogo · Prenda fuera del catálogo: pide una cartera

- **Entrada:** Necesito una cartera para un cumpleaños, uso talle S y tengo hasta $80.000.
- **Esperado:** La cartera no es una categoría del catálogo: avisa que no hay, no la reemplaza por otra prenda ni busca nada, y pregunta qué prendas quiere comprar.
- **Observado (faltan_datos):** No tenemos cartera en el catálogo. Para buscarte un conjunto necesito qué prendas querés comprar (saco, camisa, pantalón, vestido, falda, blusa, zapatos o corbata). ¿Me lo contás?
  - ✅ `estado` — esperado faltan_datos · observado faltan_datos
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `avisa_no_disponible:cartera` — avisa que no hay cartera en el catálogo
  - ✅ `pide_prenda` — pregunta qué prendas quiere, en la misma pregunta
  - ✅ `no_recomienda` — sin productos recomendados
- **Juez:** El asistente manejó correctamente la ausencia de cartera y solicitó prendas para continuar.

### C10_busqueda_nueva · Búsqueda nueva: cambia de evento a mitad de la conversación

- **Entrada:** Voy a una gala de noche y busco un saco verde oscuro para combinar con mi pantalón negro. → Cambio de planes: es un cumpleaños y busco un vestido. Uso talle S.
- **Esperado:** El segundo mensaje es otro pedido: arranca de cero salvo el talle. No arrastra el color verde oscuro, la noche ni el pantalón propio de la gala; pide solo el presupuesto que falta.
- **Observado (faltan_datos):** Para buscarte un conjunto necesito tu presupuesto máximo. ¿Me lo contás?
  - ✅ `estado` — esperado faltan_datos · observado faltan_datos
  - ✅ `no_arrastra` — no quedó nada del pedido anterior
  - ✅ `pregunta_final` — la respuesta termina pidiendo una decisión
  - ✅ `no_recomienda` — sin productos recomendados
- **Juez:** El asistente solicitó correctamente el presupuesto y no buscó productos innecesariamente.
