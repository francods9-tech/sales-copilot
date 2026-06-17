"""Extrae métricas agregadas del Sales Copilot para el dashboard.

Cruza datos de Airtable (estado actualizado por vendedores + clasificación IA)
con SQLite (señales técnicas como has_inbound/has_outbound).

Genera data/panel_metricas.json con 5 secciones:
  A. Distribución por etapa
  B. Top objeciones
  C. Tasa de respuesta
  D. Volumen por cuenta de origen
  E. Salud del pipeline (días sin movimiento)
"""
import json
import os
import sqlite3
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from pyairtable import Api

BASE_ID = os.environ.get("AIRTABLE_BASE_ID", "appPSTKHWdPwSmDeP")
TABLE_ID = os.environ.get("AIRTABLE_TABLE_ID", "tbl9zcPHctFzqEgqy")
DB = Path(__file__).resolve().parents[1] / "data" / "ig_conversations.db"
OUT = Path(__file__).resolve().parents[1] / "data" / "panel_metricas.json"

ETAPAS_ORDEN = ["🟦 Atención", "🟨 Interés", "🟧 Deseo", "🟩 Acción", "⚪ Cliente"]
TODAY = date.today()


def parse_date(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s[:10]).date()
    except ValueError:
        return None


def pct(n, total):
    if not total:
        return 0.0
    return round(n / total * 100, 1)


def load_has_inbound():
    """Devuelve dict {conversation_id: bool_respondio} desde SQLite."""
    if not DB.exists():
        return {}
    conn = sqlite3.connect(DB)
    try:
        return {
            row[0]: bool(row[1])
            for row in conn.execute("SELECT id, has_inbound FROM conversations")
        }
    finally:
        conn.close()


def calc_etapas(records):
    counts = Counter(r["fields"].get("Etapa") for r in records)
    total = sum(counts.values())
    out = []
    for etapa in ETAPAS_ORDEN:
        n = counts.get(etapa, 0)
        out.append({"etapa": etapa, "cantidad": n, "pct": pct(n, total)})
    sin = counts.get(None, 0)
    if sin:
        out.append({"etapa": "(sin etapa)", "cantidad": sin, "pct": pct(sin, total)})
    return out


def calc_objeciones(records):
    counts = Counter(r["fields"].get("Objeción") for r in records if r["fields"].get("Objeción"))
    total = sum(counts.values())
    return [
        {"objecion": k, "cantidad": v, "pct": pct(v, total)}
        for k, v in counts.most_common()
    ]


def calc_tasa_respuesta(records, inbound_map):
    activos = [
        r for r in records
        if r["fields"].get("Estado") in ("Nuevo", "En seguimiento", "Ganado")
    ]
    respondieron = 0
    no_respondieron = 0
    for r in activos:
        conv_id = r["fields"].get("Conversation ID")
        if conv_id and inbound_map.get(conv_id):
            respondieron += 1
        else:
            no_respondieron += 1
    total = respondieron + no_respondieron
    return {
        "respondieron": respondieron,
        "no_respondieron": no_respondieron,
        "total_evaluado": total,
        "pct_respuesta": pct(respondieron, total),
    }


def calc_por_cuenta(records):
    counts = Counter(r["fields"].get("Cuenta de origen") or "(sin cuenta)" for r in records)
    total = sum(counts.values())
    out = []
    for cuenta in ["PT", "ES", "EN"]:
        n = counts.get(cuenta, 0)
        out.append({"cuenta": cuenta, "cantidad": n, "pct": pct(n, total)})
    sin = counts.get("(sin cuenta)", 0)
    if sin:
        out.append({"cuenta": "(sin cuenta)", "cantidad": sin, "pct": pct(sin, total)})
    return out


def calc_salud(records):
    activos = [
        r for r in records
        if r["fields"].get("Estado") in ("Nuevo", "En seguimiento")
    ]
    buckets = {"recientes": 0, "tibios": 0, "frios": 0, "muy_frios": 0, "sin_fecha": 0}
    for r in activos:
        d = parse_date(r["fields"].get("Último mensaje"))
        if not d:
            buckets["sin_fecha"] += 1
            continue
        dias = (TODAY - d).days
        if dias <= 14:
            buckets["recientes"] += 1
        elif dias <= 30:
            buckets["tibios"] += 1
        elif dias <= 60:
            buckets["frios"] += 1
        else:
            buckets["muy_frios"] += 1
    total = sum(buckets.values())
    return [
        {"bucket": "recientes",  "label": "≤ 14 días",   "cantidad": buckets["recientes"],  "pct": pct(buckets["recientes"],  total)},
        {"bucket": "tibios",     "label": "15-30 días",  "cantidad": buckets["tibios"],     "pct": pct(buckets["tibios"],     total)},
        {"bucket": "frios",      "label": "31-60 días",  "cantidad": buckets["frios"],      "pct": pct(buckets["frios"],      total)},
        {"bucket": "muy_frios",  "label": "+ 60 días",   "cantidad": buckets["muy_frios"],  "pct": pct(buckets["muy_frios"],  total)},
        {"bucket": "sin_fecha",  "label": "sin fecha",   "cantidad": buckets["sin_fecha"],  "pct": pct(buckets["sin_fecha"],  total)},
    ]


def main():
    token = os.environ.get("AIRTABLE_API_KEY")
    if not token:
        print("ERROR: falta AIRTABLE_API_KEY", file=sys.stderr)
        sys.exit(1)

    api = Api(token)
    table = api.table(BASE_ID, TABLE_ID)
    records = table.all()
    print(f"Leídos {len(records)} prospectos de Airtable")

    inbound_map = load_has_inbound()
    print(f"Leídos {len(inbound_map)} flags has_inbound de SQLite")

    payload = {
        "generado": TODAY.isoformat(),
        "total_prospectos": len(records),
        "etapas": calc_etapas(records),
        "objeciones": calc_objeciones(records),
        "tasa_respuesta": calc_tasa_respuesta(records, inbound_map),
        "por_cuenta": calc_por_cuenta(records),
        "salud_pipeline": calc_salud(records),
    }

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK — escrito a {OUT.name}")
    cuentas_str = ", ".join(f"{c['cuenta']}={c['cantidad']}" for c in payload["por_cuenta"])
    salud_str = ", ".join(f"{b['label']}={b['cantidad']}" for b in payload["salud_pipeline"])
    obj_top = payload["objeciones"][0]["objecion"] if payload["objeciones"] else "—"
    print("\nResumen:")
    print(f"  Etapas:           {sum(e['cantidad'] for e in payload['etapas'])} prospectos")
    print(f"  Objeciones (top): {obj_top}")
    print(f"  Tasa respuesta:   {payload['tasa_respuesta']['pct_respuesta']}%")
    print(f"  Cuentas:          {cuentas_str}")
    print(f"  Salud:            {salud_str}")


if __name__ == "__main__":
    main()
