# Status

Fecha: 2026-06-17

## Estado Vigente

- Repo inicial para Railway creado localmente desde `francods9-tech/sales-copilot`.
- App Flask + Railway bootstrap implementada en rama `bootstrap-railway-dashboard`.
- Rutas: `/`, `/health`, `/panel-hoy`, `/metricas`, `/data/<archivo>`, `/refresh`.
- Paneles y scripts copiados/adaptados desde workspace Traqeer.

## Pendientes

- Pushear rama y abrir PR.
- Conectar Railway al repo.
- Configurar variables Railway y ejecutar primer `POST /refresh`.

## Riesgos

- `panel_metricas_datos.py` puede usar `data/ig_conversations.db` si existe; en Railway no existira inicialmente, por lo que la tasa de respuesta dependera de Airtable/SQLite ausente hasta Sprint de ingesta.
- Variables Railway deben cargarse manualmente; no hay secretos en repo.

## Siguiente Paso

Pushear `bootstrap-railway-dashboard` y abrir PR hacia `main`.
