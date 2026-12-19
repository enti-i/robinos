# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import xml.etree.ElementTree as ET

import pytest

from robin_ai.dbus_service import BUS_NAME, INTERFACE, INTROSPECTION_XML, OBJECT_PATH
from robin_ai.service import Service


def test_introspection_matches_contract():
    assert BUS_NAME == "org.robin.AI"
    assert OBJECT_PATH == "/org/robin/AI"
    assert INTERFACE == "org.robin.AI"
    node = ET.fromstring(INTROSPECTION_XML)
    interface = node.find("interface")
    assert interface is not None and interface.get("name") == "org.robin.AI"
    methods = {m.get("name"): [(a.get("name"), a.get("type"), a.get("direction", "in"))
                               for a in m.findall("arg")]
               for m in interface.findall("method")}
    assert methods == {
        "Ask": [("text", "s", "in"), ("context", "s", "in"), ("request_id", "s", "out")],
        "Cancel": [("request_id", "s", "in")],
        "ListModels": [("models", "as", "out")],
        "SetModel": [("model", "s", "in")],
        "ConfirmAction": [("action_id", "s", "in"), ("approved", "b", "in")],
    }
    signals = {s.get("name"): [(a.get("name"), a.get("type")) for a in s.findall("arg")]
               for s in interface.findall("signal")}
    assert signals == {
        "Token": [("request_id", "s"), ("token", "s")],
        "Done": [("request_id", "s"), ("status", "s")],
        "ActionProposed": [("request_id", "s"), ("action_id", "s"), ("tool", "s"),
                           ("summary", "s"), ("arguments_json", "s")],
        "ActionResult": [("action_id", "s"), ("ok", "b"), ("output", "s")],
    }


def test_service_exposes_adapter_callbacks():
    service = Service()
    for name in ("on_token", "on_done", "on_proposed", "on_result", "ask", "cancel",
                 "list_models", "set_model", "confirm_action"):
        assert hasattr(service, name), name


@pytest.mark.skipif(importlib.util.find_spec("gi") is not None, reason="PyGObject installed")
def test_run_dbus_without_pygobject_raises_runtime_error():
    from robin_ai.dbus_service import run_dbus

    with pytest.raises(RuntimeError):
        run_dbus()
