#!/usr/bin/env python3
import os
import json
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
from gi.repository import Gtk, Adw, Gdk, GLib, GObject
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

        # No warning banner needed as clipboard copying is environment-agnostic

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.add_css_class("search-bar")
        self.search_entry.set_placeholder_text("Search emojis...")
        self.search_entry.set_hexpand(True)
        self.search_entry.set_margin_start(12)
        self.search_entry.set_margin_end(12)
        header_bar.set_title_widget(self.search_entry)

        # Recently Used Emojis Box
        self.recent_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.recent_box.set_margin_start(16)
        self.recent_box.set_margin_end(16)
        self.recent_box.set_margin_top(8)
        self.recent_box.set_margin_bottom(4)
        
        recent_label = Gtk.Label(label="Recently Used")
        recent_label.set_halign(Gtk.Align.START)
        recent_label.add_css_class("recent-label")
        self.recent_box.append(recent_label)
        
        self.recent_flow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.recent_box.append(self.recent_flow)
        main_box.append(self.recent_box)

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

        # Load recently used emojis
        self._load_recent_emojis()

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
        
        # Update recently used emojis section
        self._update_recent_ui()

    def _on_search_changed(self, entry):
        self._refresh_emoji_list()

    def reset_ui_state(self):
        """
        Resets search entry and category selection to initial state when presented again.
        """
        self.search_entry.set_text("")
        self.category_tabs.clear_selection()
        self._refresh_emoji_list()
        GLib.idle_add(self.focus_default_emoji)

    def focus_default_emoji(self):
        if self.recent_box.get_visible():
            first_btn = self.recent_flow.get_first_child()
            if first_btn:
                print("[UI] Focusing first recently used emoji.")
                first_btn.grab_focus()
                return GLib.SOURCE_REMOVE
        
        print("[UI] Focusing main emoji grid.")
        self.emoji_grid.grid_view.grab_focus()
        return GLib.SOURCE_REMOVE

    def _on_category_changed(self, category_name):
        self._refresh_emoji_list()

    def _on_emoji_clicked(self, char):
        """
        Left-click/variant-click insert callback.
        Triggers D-Bus text commit on target focused application, adds to recent, and hides the panel.
        """
        print(f"[UI] Selecting emoji: {char}")
        self._is_inserting = True
        
        # 1. Add to recently used
        self._add_to_recent(char)
        
        # 2. Commit text via D-Bus
        success = self.dbus_client.commit_text(char)
        if success:
            print("[UI] Commit successful, hiding panel.")
            self.hide()
        else:
            print("[UI] Commit failed, resetting insertion flag.")
        
        self._is_inserting = False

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
                # Genuine click outside window or focus switch -> Hide
                print("[UI] Focus lost. Hiding emoji panel.")
                self.hide()

    def _reset_insertion_flag(self):
        self._is_inserting = False
        return GLib.SOURCE_REMOVE

    def _on_key_pressed(self, controller, keyval, keycode, state):
        """
        Dismisses panel if Escape is pressed.
        """
        if keyval == Gdk.KEY_Escape:
            print("[UI] Escape pressed. Hiding emoji panel.")
            self.hide()
            return True
        return False

    def _load_recent_emojis(self):
        """
        Loads recently used emojis from user config directory.
        """
        config_dir = os.path.join(GLib.get_user_config_dir(), "emoji-panel")
        self.recent_file = os.path.join(config_dir, "recent.json")
        self.recent_emojis = []
        try:
            if os.path.exists(self.recent_file):
                with open(self.recent_file, "r") as f:
                    self.recent_emojis = json.load(f)
        except Exception as e:
            print(f"[UI] Error loading recent emojis: {e}")

    def _save_recent_emojis(self):
        """
        Saves recently used emojis to user config directory.
        """
        config_dir = os.path.join(GLib.get_user_config_dir(), "emoji-panel")
        os.makedirs(config_dir, exist_ok=True)
        try:
            with open(self.recent_file, "w") as f:
                json.dump(self.recent_emojis, f)
        except Exception as e:
            print(f"[UI] Error saving recent emojis: {e}")

    def _add_to_recent(self, char):
        """
        Adds selected emoji character to the front of the recents list.
        """
        if char in self.recent_emojis:
            self.recent_emojis.remove(char)
        self.recent_emojis.insert(0, char)
        self.recent_emojis = self.recent_emojis[:9] # max 9 emojis
        self._save_recent_emojis()
        self._update_recent_ui()

    def _find_emoji_obj(self, char):
        """
        Helper to lookup emoji database metadata for tooltips.
        """
        for emoji in self.db.get_all():
            if emoji.props.char == char:
                return emoji
            if emoji.props.skin_tones:
                try:
                    variants = json.loads(emoji.props.variants)
                    for var in variants:
                        if var["char"] == char:
                            return emoji
                except:
                    pass
        return None

    def _update_recent_ui(self):
        """
        Dynamically rebuilds the recent emojis buttons and toggles visibility.
        """
        # Clear existing children
        while child := self.recent_flow.get_first_child():
            self.recent_flow.remove(child)

        query = self.search_entry.get_text()
        show_recent = (not query) and (len(self.recent_emojis) > 0)
        self.recent_box.set_visible(show_recent)

        if show_recent:
            for char in self.recent_emojis:
                btn = Gtk.Button(label=char)
                btn.add_css_class("emoji-tile")
                btn.set_has_frame(False)
                
                emoji_obj = self._find_emoji_obj(char)
                if emoji_obj:
                    btn.set_tooltip_text(emoji_obj.props.name.capitalize())

                btn.connect("clicked", lambda b, c=char: self._on_emoji_clicked(c))
                self.recent_flow.append(btn)

    # Warning banner handler removed as fcitx check is not needed for clipboard mode.