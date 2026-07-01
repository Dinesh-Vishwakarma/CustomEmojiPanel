#!/usr/bin/env python3
import sys
import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')

from gi.repository import Gtk, Adw

class TargetWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Target Text Editor")
        self.set_default_size(400, 300)

        # Setup standard toolbar view
        toolbar_view = Adw.ToolbarView()
        header_bar = Adw.HeaderBar()
        toolbar_view.add_top_bar(header_bar)

        # Content box
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)

        # Label
        label = Gtk.Label(label="Target Window: Click inside the text area below so the cursor blinks.")
        box.append(label)

        # Text View for editing
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        self.text_view = Gtk.TextView()
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        scrolled.set_child(self.text_view)
        box.append(scrolled)

        toolbar_view.set_content(box)
        self.set_content(toolbar_view)

        # Connect to the buffer changed signal to print updates
        buffer = self.text_view.get_buffer()
        buffer.connect("changed", self.on_buffer_changed)

        # Monitor window active state and text view focus
        self.connect("notify::is-active", self.on_window_active_changed)
        self.text_view.connect("notify::has-focus", self.on_textview_focus_changed)

        # Grab focus on load
        self.text_view.grab_focus()

    def on_window_active_changed(self, window, pspec):
        print(f"[Target] Window '{self.get_title()}' is-active: {self.is_active()}")

    def on_textview_focus_changed(self, widget, pspec):
        print(f"[Target] TextView has-focus: {widget.has_focus()}")

    def on_buffer_changed(self, buffer):
        text = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), True)
        print(f"[Target] Buffer changed to: '{text}'")

class TargetApplication(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.gnome.TargetApp",
                         flags=gi.repository.Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        win = TargetWindow(application=self)
        win.present()

if __name__ == "__main__":
    app = TargetApplication()
    sys.exit(app.run(sys.argv))
