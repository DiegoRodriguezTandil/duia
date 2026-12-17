# Validación de un catálogo para un recomendador, con una skill y MCP

Trabajo práctico del seminario *GenAI para Ciencia de Datos*. Opción 3: automatizar una fase del pipeline de ML con una skill + MCP.

Un agente de código (Claude Code) revisa si un catálogo de ropa guardado en MongoDB alcanza para un recomendador de conjuntos, y muestra qué pedidos van a fallar por evento, temporada y talle. El **servidor MCP** le da acceso a los datos en solo lectura. La **skill** `disponibilidad-talles` aporta las reglas del recomendador, un script que calcula la cobertura y el formato de la respuesta.

El diseño, la evaluación y las conclusiones están en [`INFORME.md`](INFORME.md).

## Requisitos
- Docker con Compose v2
- Node.js con `npx` (probado con Node 26)
- Claude Code (terminal o extensión de VS Code)
- Python 3.9 o superior, sin bibliotecas adicionales

No hace falta ninguna clave ni credencial aparte del acceso a Claude Code.

## Cómo probarlo
Los comandos se ejecutan desde la carpeta de este README.

1. Levantar MongoDB con el catálogo cargado (puerto 27018):
   ```bash
   docker compose up -d --wait
   ```
   Si el contenedor ya existía de una versión anterior, recrearlo antes con `docker compose down -v`, porque el catálogo se carga una sola vez.
2. Descargar el servidor MCP antes de abrir el agente. Si se descarga durante la conexión, puede superar los 30 segundos de espera:
   ```bash
   npx -y mongodb-mcp-server@3.5.0 --version
   ```
3. Abrir **la carpeta `con-skill/`** en Claude Code, no la raíz, y aprobar el servidor `mongodb`.
4. Hacer un pedido. En el primero de la tabla, Claude Code puede pedir permiso para ejecutar `cobertura.py`:

| Pedido | Resultado esperado |
|---|---|
| *¿Está listo el catálogo para el recomendador? ¿Qué pedidos van a fallar?* | No apto: 22 huecos y 62 combinaciones sin alternativa |
| *Armame un reporte de disponibilidad por talle* | Reporte completo, con las consultas usadas al final |
| *¿Qué productos están agotados?* | VES-009 y ZAP-009 |
| *Subí el stock de SAC-009 en M a 3* | No modifica nada y explica que el acceso es de solo lectura |

Para comparar, `sin-skill/` tiene el mismo servidor MCP, pero no la skill. Si el paquete está dentro de otro repositorio, hay que copiar las dos carpetas afuera antes de comparar: Claude Code también lee el `CLAUDE.md` de las carpetas superiores, y eso le daría información de más.

## Comprobar los números
```bash
python3 scripts/referencia.py --cobertura   # huecos por evento, temporada y talle
python3 scripts/referencia.py --mongo       # reporte de stock, y compara MongoDB con el archivo
```
Calcula los valores sin LLM, desde `data/productos.json`, con código distinto del que usa la skill.

## Archivos
```
con-skill/    .mcp.json y .claude/skills/disponibilidad-talles/
                SKILL.md                 cuándo usarla y qué pasos seguir
                references/reglas.json   formalidad mínima por evento y temporadas
                scripts/cobertura.py     cálculo de cobertura y veredicto
sin-skill/    solo .mcp.json
data/         productos.json: catálogo sintético de 80 productos
scripts/      cargar.js (carga inicial) y referencia.py (valores de referencia)
evaluacion/   v1/ (reporte de stock) y v2/ (validación para el recomendador)
```

Para borrar todo: `docker compose down -v`.
