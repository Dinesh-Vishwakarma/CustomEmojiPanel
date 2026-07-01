#!/usr/bin/env python3
import sys
import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw, Gio, GLib

class PocWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Emoji Panel Proof of Concept")
        self.set_default_size(350, 250)

        # Setup standard Adwaita toolbar view
        toolbar_view = Adw.ToolbarView()
        header_bar = Adw.HeaderBar()
        toolbar_view.add_top_bar(header_bar)

        # Content box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(18)
        box.set_margin_bottom(18)
        box.set_margin_start(18)
        box.set_margin_end(18)

        # Instructions
        label = Gtk.Label(
            label="1. Focus another application (e.g. Text Editor)\n"
                  "2. Click a button below to insert the emoji\n"
                  "3. The emoji should insert into the other application"
        )
        label.set_justify(Gtk.Justification.CENTER)
        box.append(label)

        # Local entry for testing inside the app
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("Type search or test here...")
        box.append(self.entry)

        # Grid of emoji buttons
        grid = Gtk.Grid()
        grid.set_column_spacing(8)
        grid.set_row_spacing(8)
        grid.set_halign(Gtk.Align.CENTER)

        emojis = [
            ("😀", 0, 0),
            ("🔥", 1, 0),
            ("❤️", 2, 0),
            ("🚀", 0, 1),
            ("🎉", 1, 1),
            ("👍", 2, 1),
        ]

        for emoji, col, row in emojis:
            btn = Gtk.Button(label=emoji)
            btn.add_css_class("suggested-action" if emoji == "😀" else "flat")
            btn.set_size_request(50, 50)
            btn.connect("clicked", self.on_emoji_clicked, emoji)
            grid.attach(btn, col, row, 1, 1)

        box.append(grid)
        toolbar_view.set_content(box)
        self.set_content(toolbar_view)

    def on_emoji_clicked(self, button, emoji):
        print(f"[Client] Emoji clicked: {emoji}. Sending D-Bus request...")
        try:
            # Connect to Session Bus
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            
            # Call D-Bus method
            bus.call_sync(
                "org.gnome.Shell",  # Destination
                "/org/gnome/Shell/Extensions/EmojiBridge",  # Object path
                "org.gnome.Shell.Extensions.EmojiBridge",  # Interface name
                "CommitText",  # Method
                GLib.Variant("(s)", (emoji,)),  # Params
                None,  # Expected reply type
                Gio.DBusCallFlags.NONE,
                -1,  # Timeout
                None  # Cancellable
            )
            print(f"[Client] D-Bus call successful for '{emoji}'")
        except Exception as e:
            print(f"[Client] Failed to call D-Bus method: {e}", file=sys.stderr)

class PocApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.gnome.EmojiPanelPoc",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = PocWindow(application=self)
        win.present()

if __name__ == "__main__":
    app = PocApplication()
    sys.exit(app.run(sys.argv))
