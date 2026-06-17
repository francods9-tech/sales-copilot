"""Extrae datos del panel "qué hacer hoy" desde la base Airtable del copiloto.

Lee la tabla Prospectos, segmenta en secciones priorizadas (HOT, ghost
recuperables, interés, fríos a despertar) y guarda data/panel_hoy.json para
que el artifact HTML lo consuma.
"""
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from pyairtable import Api

BASE_ID = os.environ.get("AIRTABLE_BASE_ID", "appPSTKHWdPwSmDeP")
TABLE_ID = os.environ.get("AIRTABLE_TABLE_ID", "tbl9zcPHctFzqEgqy")
OUT = Path(__file__).resolve().parents[1] / "data" / "panel_hoy.json"

ETAPA_ACCION = "🟩 Acción"
ETAPA_DESEO = "🟧 Deseo"
ETAPA_INTERES = "🟨 Interés"
ETAPA_ATENCION = "🟦 Atención"
OBJ_GHOSTING = "👻 Ghosting / Dejó de responder"

TODAY = date.today()


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s[:10]).date()
    except ValueError:
        return None


def dias_desde(d):
    if not d:
        return None
    return (TODAY - d).days


def normalize(rec):
    f = rec["fields"]
    last = parse_date(f.get("Último mensaje"))
    return {
        "id": rec["id"],
        "username": f.get("Username IG") or "(sin username)",
        "cuenta": f.get("Cuenta de origen"),
        "etapa": f.get("Etapa"),
        "objecion": f.get("Objeción"),
        "score": f.get("Score"),
        "resumen": f.get("Resumen IA") or "",
        "proxima_accion": f.get("Próxima acción") or "",
        "ultimo_mensaje": f.get("Último mensaje"),
        "dias_sin_contacto": dias_desde(last),
        "conv_url": f.get("Conversación IG"),
        "estado": f.get("Estado") or "Nuevo",
        "msgs": f.get("Cantidad de mensajes") or 0,
    }


def main():
    token = os.environ.get("AIRTABLE_API_KEY")
    if not token:
        print("ERROR: falta AIRTABLE_API_KEY", file=sys.stderr)
        sys.exit(1)

    api = Api(token)
    table = api.table(BASE_ID, TABLE_ID)
    records = [normalize(r) for r in table.all()]
    print(f"Leídos {len(records)} prospectos de Airtable")

    activos = [r for r in records if r["estado"] in ("Nuevo", "En seguimiento")]

    # HOT: Acción o Deseo con score >= 60
    hot = sorted(
        [
            r for r in activos
            if r["etapa"] in (ETAPA_ACCION, ETAPA_DESEO)
            and (r["score"] or 0) >= 60
        ],
        key=lambda r: -(r["score"] or 0),
    )

    # Ghost recuperables: objeción Ghosting + score >= 40
    ghost = sorted(
        [r for r in activos if r["objecion"] == OBJ_GHOSTING and (r["score"] or 0) >= 40],
        key=lambda r: -(r["score"] or 0),
    )
    # Sacar del ghost los que ya estén en hot (priorizamos hot)
    hot_ids = {r["id"] for r in hot}
    ghost = [r for r in ghost if r["id"] not in hot_ids]

    # Interés: etapa Interés, ordenado por score
    interes = sorted(
        [r for r in activos if r["etapa"] == ETAPA_INTERES and r["id"] not in hot_ids],
        key=lambda r: -(r["score"] or 0),
    )

    # Fríos a despertar: etapa Atención + 14-60 días sin contacto
    frios = sorted(
        [
            r for r in activos
            if r["etapa"] == ETAPA_ATENCION
            and r["dias_sin_contacto"] is not None
            and 14 <= r["dias_sin_contacto"] <= 60
        ],
        key=lambda r: (r["dias_sin_contacto"], -(r["score"] or 0)),
    )

    secciones = [
        {
            "id": "hot",
            "titulo": "🔥 Hot — acción ahora",
            "descripcion": f"Etapa Acción o Deseo con score ≥ 60. {len(hot)} prospectos.",
            "color": "danger",
            "prospectos": hot,
        },
        {
            "id": "ghost",
            "titulo": "👻 Ghost recuperables",
            "descripcion": f"Dejaron de responder pero el score sigue alto (≥ 40). {len(ghost)} prospectos.",
            "color": "warning",
            "prospectos": ghost,
        },
        {
            "id": "interes",
            "titulo": "🟨 En Interés",
            "descripcion": f"Mostraron interés inicial. Empujarlos hacia Deseo. {len(interes)} prospectos.",
            "color": "primary",
            "prospectos": interes,
        },
        {
            "id": "frios",
            "titulo": "🟦 Fríos a despertar",
            "descripcion": f"En Atención hace 2-8 semanas sin respuesta. Segundo intento. {len(frios)} prospectos.",
            "color": "muted",
            "prospectos": frios[:30],  # limitar para no abrumar
        },
    ]

    payload = {
        "generado": TODAY.isoformat(),
        "resumen": {
            "total_pipeline": len(activos),
            "hot": len(hot),
            "ghost_recuperables": len(ghost),
            "interes": len(interes),
            "frios_a_despertar": len(frios),
        },
        "secciones": secciones,
    }

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK — escrito a {OUT.name}")
    print(f"  Total pipeline activo: {len(activos)}")
    for s in secciones:
        print(f"  - {s['titulo']}: {len(s['prospectos'])}")


if __name__ == "__main__":
    main()
