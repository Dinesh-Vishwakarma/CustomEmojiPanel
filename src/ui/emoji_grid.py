import json
import weakref
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio, GObject, GLib

class EmojiGrid(Gtk.Box):
    """
    Virtualized GridView wrapping Gio.ListStore to display emojis with recycled views.
    Handles hover scaling, right-click skin-tone selection popovers, and keyboard navigation.
    """
    def __init__(self, on_emoji_clicked_callback):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.on_emoji_clicked = on_emoji_clicked_callback
        self._active_popover = None
        
        # 1. Setup list store and selection model
        self.list_store = Gio.ListStore(item_type=GObject.Object)
        self.selection_model = Gtk.SingleSelection(model=self.list_store)
        
        # 2. Setup ScrolledWindow container
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.append(scrolled)

        # 3. Setup factory for recycling grid cells
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_setup)
        factory.connect("bind", self._on_bind)

        # 4. Setup GridView
        self.grid_view = Gtk.GridView(model=self.selection_model, factory=factory)
        self.grid_view.set_max_columns(9)
        self.grid_view.set_min_columns(9)
        self.grid_view.set_enable_rubberband(False)
        self.grid_view.set_margin_start(6)
        self.grid_view.set_margin_end(6)
        scrolled.set_child(self.grid_view)

    def _on_setup(self, factory, list_item):
        """
        Creates the cell button, binds a right-click controller for skin tones, and left-click insert callback.
        """
        button = Gtk.Button()
        button.add_css_class("emoji-tile")
        button.set_has_frame(False)

        # Use weakref to break cyclic reference loop: list_item -> button -> closure -> list_item
        weak_list_item = weakref.ref(list_item)
        weak_button = weakref.ref(button)

        # Connect standard left-click button trigger
        def on_left_click(btn):
            li = weak_list_item()
            if not li:
                return
            emoji_obj = li.get_item()
            if not emoji_obj:
                return
            
            # If the emoji has skin tones, right-click offers choices, but left-click inserts the base directly.
            self.on_emoji_clicked(emoji_obj.props.char)

        button.connect("clicked", on_left_click)

        # Connect right-click gesture for skin tone popover selection
        gesture = Gtk.GestureClick()
        gesture.set_button(3)  # Right button

        def on_right_click_released(gesture, n_press, x, y):
            li = weak_list_item()
            btn = weak_button()
            if not li or not btn:
                return
            emoji_obj = li.get_item()
            if emoji_obj and emoji_obj.props.skin_tones:
                self._show_skin_tone_popover(btn, emoji_obj)

        gesture.connect("released", on_right_click_released)
        button.add_controller(gesture)

        list_item.set_child(button)

    def _on_bind(self, factory, list_item):
        """
        Binds current data item properties to recycled cell UI elements.
        """
        button = list_item.get_child()
        emoji_obj = list_item.get_item()
        if emoji_obj:
            button.set_label(emoji_obj.props.char)
            # Custom tooltip matching CLDR TTS name
            button.set_tooltip_text(emoji_obj.props.name.capitalize())

    def _show_skin_tone_popover(self, parent_widget, emoji_obj):
        """
        Generates and displays a popup showing available skin tone variants for the emoji.
        """
        # Cleanup any existing popover instance to avoid parent accumulation leaks
        if self._active_popover:
            self._active_popover.popdown()
            self._active_popover.unparent()
            self._active_popover.destroy()
            self._active_popover = None

        popover = Gtk.Popover()
        popover.set_parent(parent_widget)
        self._active_popover = popover

        # Layout box for variant buttons
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.set_margin_top(4)
        box.set_margin_bottom(4)
        box.set_margin_start(4)
        box.set_margin_end(4)

        # Base default variant
        btn_base = Gtk.Button(label=emoji_obj.props.char)
        btn_base.add_css_class("emoji-tile")
        btn_base.set_has_frame(False)
        btn_base.set_tooltip_text("Default tone")
        btn_base.connect("clicked", lambda b: (self.on_emoji_clicked(emoji_obj.props.char), popover.popdown()))
        box.append(btn_base)

        # Parsed variants list
        try:
            variants = json.loads(emoji_obj.props.variants)
            for var in variants:
                btn_var = Gtk.Button(label=var["char"])
                btn_var.add_css_class("emoji-tile")
                btn_var.set_has_frame(False)
                # E.g. "light skin tone"
                btn_var.set_tooltip_text(var["tone"])
                btn_var.connect("clicked", lambda b, c=var["char"]: (self.on_emoji_clicked(c), popover.popdown()))
                box.append(btn_var)
        except Exception as e:
            print(f"[EmojiGrid] Error parsing variants: {e}")

        popover.set_child(box)

        # Correctly cleanup popover parent/widget lifecycle upon closure
        def on_closed(p):
            GLib.idle_add(self._cleanup_popover, p)

        popover.connect("closed", on_closed)
        popover.popup()

    def _cleanup_popover(self, popover):
        if self._active_popover == popover:
            self._active_popover = None
        if popover.get_parent():
            popover.unparent()
        popover.destroy()
        return GLib.SOURCE_REMOVE

    def update_emojis(self, emoji_list):
        """
        Update the underlying Gio.ListStore model backing the GridView.
        """
        self.list_store.remove_all()
        for emoji in emoji_list:
            self.list_store.append(emoji)
