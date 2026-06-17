# Sales Copilot Operating Memory

Este repo despliega el dashboard interno de Sales Copilot en Railway.

## Arquitectura

- Flask sirve paneles HTML protegidos con Basic Auth.
- Airtable es la fuente de verdad comercial.
- Los scripts en `scripts/` regeneran JSON en `data/`.
- Railway ejecuta la app web y un scheduler interno para refresh periodico.
- No versionar secretos, `.env`, bases SQLite locales ni exports grandes.

## Rutas

- `/` redirige a `/panel-hoy`.
- `/panel-hoy` sirve el panel operativo.
- `/metricas` sirve el dashboard de metricas.
- `/data/<archivo>.json` sirve JSON generado.
- `/health` es publico para Railway.
- `/refresh` requiere POST + Basic Auth y regenera ambos JSON.

## Variables De Entorno

- `AIRTABLE_API_KEY`: token de Airtable.
- `BASIC_AUTH_USER`: usuario compartido.
- `BASIC_AUTH_PASSWORD`: password compartido.
- `REFRESH_INTERVAL_HOURS`: default `4`.
- `PORT`: seteado por Railway.

## Comandos Utiles

```powershell
python -m pytest
python app.py
```

## Reglas

- Mantener cambios chicos y testeados.
- No copiar `.env` ni datos sensibles desde otros workspaces.
- Si se agregan webhooks de Instagram, registrar decisiones y riesgos en `status.md`.
