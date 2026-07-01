#!/usr/bin/env python3
import os
import sys
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
from gi.repository import Gtk, Adw, Gdk, Gio

# Ensure project root is in python module search path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.emoji_loader import EmojiLoader
from src.backend.dbus_client import DBusClient
from src.ui.window import EmojiPanelWindow
from src.ui.onboarding import Onboarding

class EmojiPanelApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.gnome.EmojiPanel",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.db = None
        self.dbus_client = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        
        # Initialize resources and databases
        self.db = EmojiLoader()
        self.dbus_client = DBusClient()

        # Load global styles
        css_provider = Gtk.CssProvider()
        css_path = os.path.join(os.path.dirname(__file__), "ui", "style.css")
        if os.path.exists(css_path):
            css_provider.load_from_path(css_path)
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        else:
            print(f"[Main] WARNING: CSS file not found at {css_path}")

    def do_activate(self):
        # Create the main window. This registers the window with the Gtk.Application
        # and prevents the GMainLoop from exiting immediately due to an empty window list.
        win = EmojiPanelWindow(self, self.db, self.dbus_client)

        # Determine if we need to show the custom shortcut onboarding dialog
        if not Onboarding.is_shortcut_configured():
            print("[Main] Custom shortcut not configured. Launching onboarding...")
            win.present()
            # Show onboarding dialog. If allowed, do nothing (keep window open); if cancelled, exit cleanly.
            Onboarding.show_dialog(win, on_allow=None, on_cancel=win.close)
        else:
            print("[Main] Presenting Emoji Panel main window.")
            win.present()

if __name__ == "__main__":
    app = EmojiPanelApplication()
    sys.exit(app.run(sys.argv))
