"""--vigilar: pasadas repetidas y aviso cuando entra un aparato nuevo."""

import argparse

import pytest

from lanradar import __main__ as cli
from lanradar import notify
from lanradar.device import Device, apple_model
from lanradar.scan import Result


def watch(monkeypatch, results, rounds):
    sent, slept = [], []
    queue = iter(results)

    def fake_scan(*_args, **kwargs):
        assert kwargs["services"] is False
        item = next(queue)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(cli, "scan", fake_scan)
    monkeypatch.setattr(cli, "History", lambda: None)
    monkeypatch.setattr(cli, "pick_network", lambda _red: object())
    monkeypatch.setattr(cli.notify, "send", lambda title, text: sent.append(text))
    args = argparse.Namespace(red=None, vigilar=5)
    assert cli.run_watch(args, sleep=slept.append, rounds=rounds) == 0
    return sent, slept


def result(*devices, first=False):
    return Result(network="192.168.1.0/24", first_scan=first, devices=list(devices))


def test_warns_only_about_new_devices(monkeypatch, capsys):
    known = Device(ip="192.168.1.2", mac="AA:BB:CC:00:00:01")
    new = Device(ip="192.168.1.9", mac="AA:BB:CC:00:00:02", nickname="Intruso\x1b[2J", is_new=True)
    sent, slept = watch(monkeypatch, [result(known, first=True), result(known), result(known, new)], 3)
    assert len(sent) == 1 and "192.168.1.9" in sent[0] and "\x1b" not in sent[0]
    assert slept == [300, 300]
    assert "NUEVO" in capsys.readouterr().out


def test_a_network_error_does_not_stop_it(monkeypatch, capsys):
    watch(monkeypatch, [OSError(101, "La red es inaccesible"), result()], 2)
    assert "no he podido mirar" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["0", "-3", "diez", "99999"])
def test_minutes_have_limits(value):
    with pytest.raises(argparse.ArgumentTypeError):
        cli.minutes(value)


def test_the_name_of_a_device_is_never_code(monkeypatch):
    evil = '" & (do shell script "id") & "<b>'
    monkeypatch.setattr(notify.sys, "platform", "darwin")
    args = notify.command("t", evil)
    assert args[-1] == evil and evil not in args[2]
    monkeypatch.setattr(notify.sys, "platform", "linux")
    monkeypatch.setattr(notify.shutil, "which", lambda _name: "/usr/bin/notify-send")
    args = notify.command("t", evil)
    assert "--" in args and "<b>" not in args[-1]


def test_recent_iphones():
    assert apple_model("iPhone18,1")[0] == "iPhone 17 Pro (iPhone18,1)"
