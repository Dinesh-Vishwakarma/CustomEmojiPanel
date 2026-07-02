#!/usr/bin/env python3
import os
import sys
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio, GLib

class Onboarding:
    """
    Onboarding class to detect and configure custom Super + . shortcut via GSettings with user consent.
    """
    SCHEMA_PARENT = "org.gnome.settings-daemon.plugins.media-keys"
    SCHEMA_CHILD = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding"

    @classmethod
    def _has_schemas(cls):
        source = Gio.SettingsSchemaSource.get_default()
        if not source:
            return False
        return (source.lookup(cls.SCHEMA_PARENT, True) is not None and
                source.lookup(cls.SCHEMA_CHILD, True) is not None)

    @classmethod
    def is_shortcut_configured(cls):
        """
        Check GSettings to determine if the Super + . shortcut is already registered to this app.
        """
        if os.environ.get("EMOJI_PANEL_TEST") == "1":
            print("[Onboarding] Test mode active. Bypassing GSettings shortcut check.")
            return True

        if not cls._has_schemas():
            print("[Onboarding] GSettings shortcut schemas not available. Skipping onboarding shortcut configuration.")
            return True

        try:
            parent_settings = Gio.Settings.new(cls.SCHEMA_PARENT)
            bindings = parent_settings.get_value("custom-keybindings").unpack()
            
            custom_configured = False
            for path in bindings:
                child = Gio.Settings.new_with_path(cls.SCHEMA_CHILD, path)
                binding = child.get_string("binding")
                command = child.get_string("command")
                # Shortcut is configured only if it is Super + . AND launches this app
                if binding == "<Super>period" and "src/main.py" in command:
                    custom_configured = True
                    break
            
            if not custom_configured:
                return False

            # Also check for conflicting IBus shortcut
            source = Gio.SettingsSchemaSource.get_default()
            if source.lookup("org.freedesktop.ibus.panel.emoji", True) is not None:
                ibus_settings = Gio.Settings.new("org.freedesktop.ibus.panel.emoji")
                hotkeys = ibus_settings.get_value("hotkey").unpack()
                if "<Super>period" in hotkeys:
                    print("[Onboarding] Custom shortcut configured, but conflicting IBus hotkey is active.")
                    return False

            return True
        except Exception as e:
            print(f"[Onboarding] Error checking shortcut configuration: {e}")
            return False

    @classmethod
    def configure_shortcut(cls):
        """
        Set GSettings parameters to bind Super + . to the emoji panel launcher.
        """
        if not cls._has_schemas():
            print("[Onboarding] GSettings schemas not available. Cannot configure shortcut.")
            return False

        try:
            parent_settings = Gio.Settings.new(cls.SCHEMA_PARENT)
            bindings = parent_settings.get_value("custom-keybindings").unpack()

            # Formulate the absolute launcher execution command with proper quoting
            app_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            launcher_command = f'python3 "{os.path.join(app_dir, "src", "main.py")}"'

            # Update existing shortcut path if it already exists for this app
            existing_path = None
            for path in bindings:
                child = Gio.Settings.new_with_path(cls.SCHEMA_CHILD, path)
                command = child.get_string("command")
                if "src/main.py" in command:
                    existing_path = path
                    break

            if existing_path:
                child = Gio.Settings.new_with_path(cls.SCHEMA_CHILD, existing_path)
                child.set_string("name", "Emoji Panel")
                child.set_string("command", launcher_command)
                child.set_string("binding", "<Super>period")
                print(f"[Onboarding] Updated existing custom keybinding path {existing_path} to Super + .")
            else:
                # Find a free custom keybinding path slot
                new_path = None
                for i in range(100):
                    test_path = f"/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom{i}/"
                    if test_path not in bindings:
                        new_path = test_path
                        break

                if not new_path:
                    new_path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom99/"

                # Configure the new path details
                child = Gio.Settings.new_with_path(cls.SCHEMA_CHILD, new_path)
                child.set_string("name", "Emoji Panel")
                child.set_string("command", launcher_command)
                child.set_string("binding", "<Super>period")

                # Add path to parent settings list
                bindings.append(new_path)
                parent_settings.set_value("custom-keybindings", GLib.Variant("as", bindings))

            # De-conflict with IBus emoji shortcut if active
            source = Gio.SettingsSchemaSource.get_default()
            if source.lookup("org.freedesktop.ibus.panel.emoji", True) is not None:
                try:
                    ibus_settings = Gio.Settings.new("org.freedesktop.ibus.panel.emoji")
                    hotkeys = ibus_settings.get_value("hotkey").unpack()
                    if "<Super>period" in hotkeys:
                        new_hotkeys = [hk for hk in hotkeys if hk != "<Super>period"]
                        ibus_settings.set_value("hotkey", GLib.Variant("as", new_hotkeys))
                        print(f"[Onboarding] Removed conflicting <Super>period shortcut from IBus: {new_hotkeys}")
                        # Restart IBus to apply the change
                        GLib.spawn_command_line_async("ibus restart")
                except Exception as ex:
                    print(f"[Onboarding] Error clearing conflicting IBus hotkey: {ex}")

            Gio.Settings.sync()
            print(f"[Onboarding] Shortcut successfully bound: Super + . -> '{launcher_command}'")
            return True
        except Exception as e:
            print(f"[Onboarding] Error configuring shortcut: {e}")
            return False

    @classmethod
    def show_dialog(cls, parent_window, on_allow=None, on_cancel=None):
        """
        Show a Libadwaita onboarding MessageDialog requesting shortcut binding permission.
        """
        dialog = Adw.MessageDialog(
            transient_for=parent_window,
            heading="Emoji Panel Shortcut",
            body="Would you like to bind the Super + . keyboard shortcut to open the Emoji Panel?\n\nThis will configure a custom GNOME keybinding to launch this panel instantly.",
            modal=True
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("bind", "Allow")
        dialog.set_response_appearance("bind", Adw.ResponseAppearance.SUGGESTED)

        def on_response(d, response_id):
            if response_id == "bind":
                cls.configure_shortcut()
                d.destroy()
                if on_allow:
                    on_allow()
            else:
                d.destroy()
                if on_cancel:
                    on_cancel()

        dialog.connect("response", on_response)
        dialog.present()
