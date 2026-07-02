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
        self.main_window = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        
        # Keep application resident/alive indefinitely
        self.hold()
        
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
        if not self.main_window:
            self.main_window = EmojiPanelWindow(self, self.db, self.dbus_client)

        if not Onboarding.is_shortcut_configured():
            print("[Main] Custom shortcut not configured. Launching onboarding...")
            self.main_window.reset_ui_state()
            self.main_window.present()
            Onboarding.show_dialog(self.main_window, on_allow=None, on_cancel=self.main_window.hide)
        else:
            print("[Main] Presenting Emoji Panel main window.")
            self.main_window.reset_ui_state()
            self.main_window.present()

if __name__ == "__main__":
    app = EmojiPanelApplication()
    sys.exit(app.run(sys.argv))
