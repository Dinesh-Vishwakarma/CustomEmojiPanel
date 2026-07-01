#!/usr/bin/env python3
import os
import json
import gi
gi.require_version('GObject', '2.0')
from gi.repository import GObject

class EmojiObject(GObject.Object):
    """
    A GObject wrapper for an Emoji item to be used with Gio.ListStore and Gtk.GridView.
    """
    char = GObject.Property(type=str, default="")
    name = GObject.Property(type=str, default="")
    category = GObject.Property(type=str, default="")
    keywords = GObject.Property(type=str, default="")
    skin_tones = GObject.Property(type=bool, default=False)
    # We can store the raw variants dict/list in a standard Python attribute
    variants = GObject.Property(type=str, default="[]") # JSON string of variants

    def __init__(self, char, name, category, keywords, skin_tones=False, variants=None):
        super().__init__()
        self.set_property("char", char)
        self.set_property("name", name)
        self.set_property("category", category)
        self.set_property("keywords", ", ".join(keywords))
        self.set_property("skin_tones", skin_tones)
        self.set_property("variants", json.dumps(variants or []))

class EmojiLoader:
    def __init__(self):
        self.emojis = []
        self.categories = {}
        self.db_path = os.path.join(os.path.dirname(__file__), "emoji_db.json")
        self.load_database()

    def load_database(self):
        if not os.path.exists(self.db_path):
            print(f"[EmojiLoader] WARNING: {self.db_path} not found. Run generator.py first.")
            return

        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            for item in data.get("emojis", []):
                emoji_obj = EmojiObject(
                    char=item["char"],
                    name=item["name"],
                    category=item["category"],
                    keywords=item.get("keywords", []),
                    skin_tones=item.get("skin_tones", False),
                    variants=item.get("variants", [])
                )
                # Cache lowercase strings as standard Python attributes to bypass slow GObject property lookups
                emoji_obj._name_lower = item["name"].lower()
                emoji_obj._keywords_lower = ", ".join(item.get("keywords", [])).lower()

                self.emojis.append(emoji_obj)
                
                # Index by category
                cat = item["category"]
                if cat not in self.categories:
                    self.categories[cat] = []
                self.categories[cat].append(emoji_obj)
                
            print(f"[EmojiLoader] Loaded {len(self.emojis)} emojis across {len(self.categories)} categories.")
        except Exception as e:
            print(f"[EmojiLoader] Error loading emoji database: {e}")

    def get_all(self):
        return self.emojis

    def get_by_category(self, category_name):
        return self.categories.get(category_name, [])

    def get_categories(self):
        # Return sorted list of category names
        return sorted(list(self.categories.keys()))

    def search(self, query, category_filter=None):
        """
        Fast search implementation matching against name and keywords.
        """
        if not query and not category_filter:
            return self.emojis

        query = query.lower().strip()
        candidates = self.get_by_category(category_filter) if category_filter else self.emojis
        
        if not query:
            return candidates

        results = []
        for emoji in candidates:
            # Check name match
            if query in emoji._name_lower:
                results.append(emoji)
                continue
            # Check keywords match
            if query in emoji._keywords_lower:
                results.append(emoji)
                continue
                
        return results
