import os

import pytest

from ttfluid import cli


def _probe_result(monkeypatch, calls):
    def run(argv, **kwargs):
        selected = kwargs["env"]["TT_VISIBLE_DEVICES"]
        calls.append(selected)
        if selected == "0,1":
            return cli.subprocess.CompletedProcess(argv, 1, "", "requested_size <= system_size")
        return cli.subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(cli.subprocess, "run", run)


def test_default_pair_uses_first_connected_candidate(monkeypatch):
    calls = []
    monkeypatch.delenv("TT_VISIBLE_DEVICES", raising=False)
    monkeypatch.setattr(cli, "_tenstorrent_nodes", lambda: [0, 1, 2, 3])
    _probe_result(monkeypatch, calls)
    cli._select_default_visible_devices(2)
    assert os.environ["TT_VISIBLE_DEVICES"] == "0,2"
    assert calls == ["0,1", "0,2"]


def test_explicit_pair_is_not_changed(monkeypatch):
    monkeypatch.setenv("TT_VISIBLE_DEVICES", "0,3")
    cli._select_default_visible_devices(2)
    assert os.environ["TT_VISIBLE_DEVICES"] == "0,3"


def test_non_topology_failure_is_not_hidden(monkeypatch):
    monkeypatch.delenv("TT_VISIBLE_DEVICES", raising=False)
    monkeypatch.setattr(cli, "_tenstorrent_nodes", lambda: [0, 1, 2])

    def run(argv, **kwargs):
        return cli.subprocess.CompletedProcess(argv, 1, "", "driver unavailable")

    monkeypatch.setattr(cli.subprocess, "run", run)
    with pytest.raises(RuntimeError, match="driver unavailable"):
        cli._select_default_visible_devices(2)
