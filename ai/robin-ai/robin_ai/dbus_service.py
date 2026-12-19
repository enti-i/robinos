# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""D-Bus adapter for the session bus: org.robin.AI at /org/robin/AI.

PyGObject is imported lazily so the core works without a desktop session.
"""
from __future__ import annotations

import signal

from .service import Service

BUS_NAME = "org.robin.AI"
OBJECT_PATH = "/org/robin/AI"
INTERFACE = "org.robin.AI"

INTROSPECTION_XML = """
<node>
  <interface name="org.robin.AI">
    <method name="Ask">
      <arg name="text" type="s" direction="in"/>
      <arg name="context" type="s" direction="in"/>
      <arg name="request_id" type="s" direction="out"/>
    </method>
    <method name="Cancel">
      <arg name="request_id" type="s" direction="in"/>
    </method>
    <method name="ListModels">
      <arg name="models" type="as" direction="out"/>
    </method>
    <method name="SetModel">
      <arg name="model" type="s" direction="in"/>
    </method>
    <method name="ConfirmAction">
      <arg name="action_id" type="s" direction="in"/>
      <arg name="approved" type="b" direction="in"/>
    </method>
    <signal name="Token">
      <arg name="request_id" type="s"/>
      <arg name="token" type="s"/>
    </signal>
    <signal name="Done">
      <arg name="request_id" type="s"/>
      <arg name="status" type="s"/>
    </signal>
    <signal name="ActionProposed">
      <arg name="request_id" type="s"/>
      <arg name="action_id" type="s"/>
      <arg name="tool" type="s"/>
      <arg name="summary" type="s"/>
      <arg name="arguments_json" type="s"/>
    </signal>
    <signal name="ActionResult">
      <arg name="action_id" type="s"/>
      <arg name="ok" type="b"/>
      <arg name="output" type="s"/>
    </signal>
  </interface>
</node>
"""


def run_dbus() -> None:
    """Serve org.robin.AI on the session bus until SIGTERM/SIGINT."""
    try:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio, GLib
    except (ImportError, ValueError) as error:
        raise RuntimeError(f"PyGObject with Gio is required for the D-Bus service: {error}") from error

    try:
        connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except GLib.Error as error:
        raise RuntimeError(f"no session bus available: {error}") from error

    service = Service()

    def emit(signal: str, signature: str, values: tuple) -> None:
        def send() -> bool:
            connection.emit_signal(None, OBJECT_PATH, INTERFACE, signal,
                                   GLib.Variant(signature, values))
            return False

        GLib.idle_add(send)

    service.on_token = lambda rid, token: emit("Token", "(ss)", (rid, token))
    service.on_done = lambda rid, status: emit("Done", "(ss)", (rid, status))
    service.on_proposed = lambda rid, aid, tool, summary, args: emit(
        "ActionProposed", "(sssss)", (rid, aid, tool, summary, args))
    service.on_result = lambda aid, ok, output: emit("ActionResult", "(sbs)", (aid, ok, output))

    def handle_method(_conn, _sender, _path, _iface, method, params, invocation):
        values = params.unpack()
        if method == "Ask":
            request_id = service.ask(values[0], values[1])
            invocation.return_value(GLib.Variant("(s)", (request_id,)))
        elif method == "Cancel":
            service.cancel(values[0])
            invocation.return_value(None)
        elif method == "ListModels":
            invocation.return_value(GLib.Variant("(as)", (service.list_models(),)))
        elif method == "SetModel":
            service.set_model(values[0])
            invocation.return_value(None)
        elif method == "ConfirmAction":
            service.confirm_action(values[0], values[1])
            invocation.return_value(None)
        else:
            invocation.return_value(None)

    node = Gio.DBusNodeInfo.new_for_xml(INTROSPECTION_XML)
    connection.register_object(OBJECT_PATH, node.interfaces[0], handle_method, None, None)
    Gio.bus_own_name_on_connection(connection, BUS_NAME, Gio.BusNameOwnerFlags.NONE, None, None)

    loop = GLib.MainLoop()

    def stop(*_args) -> bool:
        loop.quit()
        return False

    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, stop)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, stop)
    loop.run()
