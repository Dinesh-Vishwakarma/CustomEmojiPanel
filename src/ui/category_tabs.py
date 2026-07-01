#!/usr/bin/env python3
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw

class CategoryTabs(Gtk.Box):
    """
    Horizontal tab bar displaying category selectors utilizing standard GNOME symbolic icons.
    Allows filtering the GridView by specific emoji groups.
    """
    # Mapping of official CLDR categories to Adwaita symbolic icon names
    CATEGORY_ICONS = {
        "Smileys & Emotion": "emoji-people-symbolic",
        "People & Body": "emoji-body-symbolic",
        "Animals & Nature": "emoji-nature-symbolic",
        "Food & Drink": "emoji-food-symbolic",
        "Travel & Places": "emoji-travel-symbolic",
        "Activities": "emoji-activities-symbolic",
        "Objects": "emoji-objects-symbolic",
        "Symbols": "emoji-symbols-symbolic",
        "Flags": "emoji-flags-symbolic"
    }

    def __init__(self, categories, on_category_changed_callback):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.set_halign(Gtk.Align.CENTER)
        self.set_margin_top(6)
        self.set_margin_bottom(8)
        
        self.on_category_changed = on_category_changed_callback
        self.active_category = None
        self.buttons = {}

        # Build tabs
        for cat in categories:
            # We filter out helper categories like "Component"
            if cat not in self.CATEGORY_ICONS:
                continue

            icon_name = self.CATEGORY_ICONS[cat]
            btn = Gtk.Button()
            btn.add_css_class("category-btn")
            btn.set_has_frame(False)
            btn.set_tooltip_text(cat)
            
            # Setup symbolic icon image
            image = Gtk.Image.new_from_icon_name(icon_name)
            btn.set_child(image)

            # Connect clicked handler
            btn.connect("clicked", lambda b, c=cat: self._on_btn_clicked(c))
            self.append(btn)
            self.buttons[cat] = btn

    def _on_btn_clicked(self, category_name):
        """
        Click handler. Toggles category active status and triggers callback.
        """
        if self.active_category == category_name:
            # Toggle off: click active category to return to "All"
            self.active_category = None
        else:
            self.active_category = category_name

        self.update_active_states()
        self.on_category_changed(self.active_category)

    def update_active_states(self):
        """
        Sync CSS styling states for category buttons.
        """
        for cat, btn in self.buttons.items():
            if cat == self.active_category:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
                
    def clear_selection(self):
        """
        Reset active category filter state.
        """
        self.active_category = None
        self.update_active_states()
