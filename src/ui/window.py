#!/usr/bin/env python3
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
from gi.repository import Gtk, Adw, Gdk, GLib
from src.ui.emoji_grid import EmojiGrid
from src.ui.category_tabs import CategoryTabs
from src.ui.onboarding import Onboarding

class EmojiPanelWindow(Adw.ApplicationWindow):
    """
    Main Libadwaita Window representing the Emoji Panel.
    Handles search input, category layout routing, focus management, and smart auto-close logic.
    """
    def __init__(self, app, db, dbus_client):
        super().__init__(application=app)
        self.db = db
        self.dbus_client = dbus_client
        self._is_inserting = False

        self.set_title("Emoji Panel")
        self.set_default_size(360, 440)
        self.set_resizable(False)

        # Style the window using custom class
        self.add_css_class("glass-panel")

        # Container structure
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_content(main_box)

        # 1. HeaderBar with integrated SearchEntry
        header_bar = Adw.HeaderBar()
        header_bar.set_show_start_title_buttons(False)
        header_bar.set_show_end_title_buttons(False)
        main_box.append(header_bar)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.add_css_class("search-bar")
        self.search_entry.set_placeholder_text("Search emojis...")
        self.search_entry.set_hexpand(True)
        self.search_entry.set_margin_start(12)
        self.search_entry.set_margin_end(12)
        header_bar.set_title_widget(self.search_entry)

        # 2. Virtualized grid view
        self.emoji_grid = EmojiGrid(self._on_emoji_clicked)
        main_box.append(self.emoji_grid)

        # 3. Category selectors tab bar
        categories = self.db.get_categories()
        self.category_tabs = CategoryTabs(categories, self._on_category_changed)
        main_box.append(self.category_tabs)

        # Connect search text changes
        self.search_entry.connect("search-changed", self._on_search_changed)

        # Smart focus tracking (Window focus loss)
        self.connect("notify::is-active", self._on_active_changed)

        # Escape key controller
        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_controller)

        # Initially populate grid with all emojis
        self._refresh_emoji_list()

    def _refresh_emoji_list(self):
        """
        Poll active search parameters and reload the grid view store.
        """
        query = self.search_entry.get_text()
        active_cat = self.category_tabs.active_category
        filtered = self.db.search(query, active_cat)
        self.emoji_grid.update_emojis(filtered)

    def _on_search_changed(self, entry):
        self._refresh_emoji_list()

    def _on_category_changed(self, category_name):
        self._refresh_emoji_list()

    def _on_emoji_clicked(self, char):
        """
        Left-click/variant-click insert callback.
        Triggers D-Bus text commit on target focused application.
        """
        print(f"[UI] Inserting emoji: {char}")
        # Close the window immediately to return focus to the target window
        self.close()

        # Call D-Bus CommitText
        def _commit():
            success = self.dbus_client.commit_text(char)
            if not success:
                print("[UI] Commit failed.")
            return False

        GLib.idle_add(_commit)

    def _on_active_changed(self, window, pspec):
        """
        Monitors active status of window. Auto-closes if focus is lost and no insertion is active.
        """
        is_active = self.is_active()
        if not is_active:
            if self._is_inserting:
                # Stay open. The focus loss was triggered by window activation for text insertion
                print("[UI] Focus loss due to emoji commit. Staying open.")
                # Reset insertion flag after a short delay to allow focus transition to settle
                GLib.timeout_add(GLib.PRIORITY_DEFAULT, 400, self._reset_insertion_flag)
            else:
                # Genuine click outside window or focus switch
                print("[UI] Focus lost. Closing emoji panel.")
                self.close()

    def _reset_insertion_flag(self):
        self._is_inserting = False
        return GLib.SOURCE_REMOVE

    def _on_key_pressed(self, controller, keyval, keycode, state):
        """
        Dismisses panel if Escape is pressed.
        """
        if keyval == Gdk.KEY_Escape:
            print("[UI] Escape pressed. Closing emoji panel.")
            self.close()
            return True
        return False
