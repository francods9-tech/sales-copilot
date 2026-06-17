from pathlib import Path

from scripts import panel_hoy_datos, panel_metricas_datos


def test_panel_scripts_write_inside_repo_data_dir():
    repo = Path(__file__).resolve().parents[1]
    assert panel_hoy_datos.OUT == repo / "data" / "panel_hoy.json"
    assert panel_metricas_datos.OUT == repo / "data" / "panel_metricas.json"


def test_metricas_sqlite_path_stays_inside_repo_data_dir():
    repo = Path(__file__).resolve().parents[1]
    assert panel_metricas_datos.DB == repo / "data" / "ig_conversations.db"
