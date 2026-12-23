"""Un historial que no se puede leer no se pierde ni se calla: se aparta y se avisa."""

import json

import pytest

from lanradar import __main__ as cli
from lanradar.device import Device
from lanradar.history import History
from lanradar.scan import Result


@pytest.mark.parametrize(
    "contenido",
    ["", '{"networks": {"red:x": {"dev', "[]", '{"networks": []}', '{"networks": {"red:x": 5}}',
     '{"networks": {"red:x": {"label": "", "scans": 3, "devices": []}}}',
     '{"networks": {"red:x": {"label": "", "scans": 3, "devices": {"AA": 7}}}}'],
)  # fmt: skip
def test_se_aparta_y_se_avisa(tmp_path, contenido):
    path = tmp_path / "conocidos.json"
    path.write_text(contenido, encoding="utf-8")
    history = History(path)
    history.record("red:x", "casa", [Device(ip="192.168.1.5", mac="A4:CF:12:9F:00:01")])
    history.save()
    assert (tmp_path / "conocidos.json.roto").read_text(encoding="utf-8") == contenido
    assert "conocidos.json.roto" in history.warning


def test_bytes_que_no_son_texto(tmp_path):
    path = tmp_path / "conocidos.json"
    path.write_bytes(b"\xff\xfe\x00")
    assert History(path).warning
    assert (tmp_path / "conocidos.json.roto").read_bytes() == b"\xff\xfe\x00"


def test_la_primera_vez_no_hay_nada_que_avisar(tmp_path):
    assert History(tmp_path / "conocidos.json").warning == ""


def test_uno_bueno_no_se_toca(tmp_path):
    path = tmp_path / "conocidos.json"
    history = History(path)
    history.record("red:x", "casa", [Device(ip="192.168.1.5", mac="A4:CF:12:9F:00:01")])
    history.save()
    assert History(path).warning == ""
    assert list(tmp_path.iterdir()) == [path]


def test_no_pisa_otro_apartado_antes(tmp_path):
    path = tmp_path / "conocidos.json"
    for i in range(3):
        path.write_text(f"roto {i}", encoding="utf-8")
        History(path)
    assert sorted(p.read_text(encoding="utf-8") for p in tmp_path.iterdir()) == ["roto 0", "roto 1", "roto 2"]


def test_la_orden_lo_dice(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LANRADAR_HOME", str(tmp_path))
    (tmp_path / "conocidos.json").write_text("{", encoding="utf-8")
    history = History()
    result = Result(network="192.168.1.0/24", first_scan=True, warning=history.warning)
    cli.print_result(result, detail=False)
    assert "conocidos.json.roto" in capsys.readouterr().out
    assert json.dumps(result.to_dict())
