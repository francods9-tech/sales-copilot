# Sales Copilot

Dashboard interno de Sales Copilot para Railway.

## Rutas

- `/panel-hoy`: panel operativo de prioridades.
- `/metricas`: dashboard de metricas.
- `/health`: healthcheck publico.
- `/refresh`: `POST` protegido que regenera `data/panel_hoy.json` y `data/panel_metricas.json`.

Todas las rutas de panel, datos y refresh requieren Basic Auth. `/health` queda publico para Railway.

## Variables Railway

```text
AIRTABLE_API_KEY=...
AIRTABLE_BASE_ID=appPSTKHWdPwSmDeP
AIRTABLE_TABLE_ID=tbl9zcPHctFzqEgqy
BASIC_AUTH_USER=team
BASIC_AUTH_PASSWORD=...
REFRESH_INTERVAL_HOURS=4
```

`AIRTABLE_BASE_ID` y `AIRTABLE_TABLE_ID` tienen defaults para la base actual, pero conviene setearlos en Railway para que quede explicito.

## Local

```powershell
python -m pip install -r requirements.txt
$env:BASIC_AUTH_USER="team"
$env:BASIC_AUTH_PASSWORD="secret"
$env:DISABLE_SCHEDULER="1"
python app.py
```

Abrir:

- `http://localhost:5000/panel-hoy`
- `http://localhost:5000/metricas`

Para refrescar datos:

```powershell
curl.exe -u team:secret -X POST http://localhost:5000/refresh
```

## Deploy Railway

1. Conectar Railway al repo `francods9-tech/sales-copilot`.
2. Configurar variables de entorno.
3. Deployar `main`.
4. Verificar `https://<railway-domain>/health`.
5. Ejecutar una vez `POST /refresh` con Basic Auth.
6. Abrir `/panel-hoy` y `/metricas`.

## Notas

- Airtable sigue siendo la fuente de verdad comercial.
- `data/*.json` no se versiona; se genera en runtime.
- `data/ig_conversations.db` es opcional. Si no existe en Railway, `panel_metricas_datos.py` no rompe y la tasa de respuesta queda limitada por los datos disponibles.
- El webhook de Instagram se agregara en un sprint posterior sobre esta misma app.
