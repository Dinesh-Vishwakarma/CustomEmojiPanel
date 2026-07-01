#!/usr/bin/env python3
import gi
gi.require_version('Gio', '2.0')
gi.require_version('GLib', '2.0')
from gi.repository import Gio, GLib

class DBusClient:
    """
    Client wrapper for the frozen GNOME Shell Extension D-Bus insertion bridge.
    """
    def __init__(self):
        self.proxy = None
        self._init_proxy()

    def _init_proxy(self):
        try:
            self.proxy = Gio.DBusProxy.new_for_bus_sync(
                Gio.BusType.SESSION,
                Gio.DBusProxyFlags.NONE,
                None,  # Gio.DBusInterfaceInfo
                "org.gnome.Shell",
                "/org/gnome/Shell/Extensions/EmojiBridge",
                "org.gnome.Shell.Extensions.EmojiBridge",
                None  # GCancellable
            )
        except Exception as e:
            print(f"[DBusClient] Failed to establish D-Bus proxy to extension: {e}")

    def commit_text(self, text):
        """
        Send the emoji string to the extension to be inserted into the target focused window.
        """
        if not self.proxy:
            self._init_proxy()
            if not self.proxy:
                return False

        try:
            self.proxy.call_sync(
                "CommitText",
                GLib.Variant("(s)", (text,)),
                Gio.DBusCallFlags.NONE,
                -1,  # Default timeout
                None  # GCancellable
            )
            return True
        except Exception as e:
            print(f"[DBusClient] Error calling CommitText: {e}")
            return False

    def get_target_window(self):
        """
        Query the active window title currently tracked by the extension.
        """
        if not self.proxy:
            self._init_proxy()
            if not self.proxy:
                return ""

        try:
            result = self.proxy.call_sync(
                "GetTargetWindow",
                None,
                Gio.DBusCallFlags.NONE,
                -1,
                None
            )
            if result and len(result) > 0:
                return result[0]
            return ""
        except Exception as e:
            print(f"[DBusClient] Error calling GetTargetWindow: {e}")
            return ""
