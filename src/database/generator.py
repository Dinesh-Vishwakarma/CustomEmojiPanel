#!/usr/bin/env python3
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
import json

CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "emoji_db.json")

EMOJI_TEST_URL = "https://unicode.org/Public/emoji/15.0/emoji-test.txt"
CLDR_ANNOTATIONS_URL = "https://raw.githubusercontent.com/unicode-org/cldr/main/common/annotations/en.xml"

def download_file(url, filename):
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(CACHE_DIR, filename)
    if not os.path.exists(cache_path) or os.path.getsize(cache_path) == 0:
        print(f"[Generator] Downloading {url}...")
        # Use urlopen with explicit timeout to prevent indefinite build blocks
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Linux Emoji Panel Compiler)'}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                with open(cache_path, "wb") as out_file:
                    out_file.write(response.read())
        except Exception as e:
            if os.path.exists(cache_path):
                try:
                    os.remove(cache_path)
                except Exception:
                    pass
            raise e
    return cache_path

def parse_emoji_test(file_path):
    print("[Generator] Parsing emoji-test.txt...")
    emojis = {}
    current_category = "Other"

    # Match group name
    group_re = re.compile(r"^#\s+group:\s+(.+)$")
    # Match fully-qualified emoji line
    # Format: Code points ; status # Emoji UnicodeVersion Name
    # Example: 1F600 ; fully-qualified # 😀 E1.0 grinning face
    emoji_re = re.compile(r"^([0-9A-F ]+)\s+;\s+fully-qualified\s+#\s+(\S+)\s+E([0-9.]+)\s+(.+)$")

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            group_match = group_re.match(line)
            if group_match:
                current_category = group_match.group(1).strip()
                continue

            emoji_match = emoji_re.match(line)
            if emoji_match:
                codes_str, char, version_str, raw_name = emoji_match.groups()
                version = float(version_str)
                name = raw_name.strip()

                # Clean name: strip off any skin tone descriptions to get the base name
                # E.g., "thumbs up: light skin tone" -> base is "thumbs up"
                is_skin_tone_variant = "skin tone" in name
                
                # Check if it has skin tone suffixes
                base_name = name
                skin_tone = None
                if is_skin_tone_variant:
                    parts = name.split(":")
                    base_name = parts[0].strip()
                    skin_tone = parts[1].strip()

                # Generate a hex identifier for reference
                hex_id = "-".join([c.lower() for c in codes_str.split()])

                if not is_skin_tone_variant:
                    emojis[char] = {
                        "char": char,
                        "hex_id": hex_id,
                        "version": version,
                        "category": current_category,
                        "name": base_name,
                        "aliases": [base_name.replace(" ", "-")],
                        "keywords": [],
                        "search_names": [base_name],
                        "skin_tones": False,
                        "variants": []
                    }
                else:
                    # Find the base emoji char by matching base name
                    # E.g. find base emoji char for "thumbs up"
                    base_char = None
                    for bc, b_data in emojis.items():
                        if b_data["name"] == base_name and b_data["category"] == current_category:
                            base_char = bc
                            break
                    
                    if base_char:
                        emojis[base_char]["skin_tones"] = True
                        emojis[base_char]["variants"].append({
                            "char": char,
                            "hex_id": hex_id,
                            "tone": skin_tone
                        })

    return emojis

def enrich_with_cldr(file_path, emojis):
    print("[Generator] Enriching with CLDR annotations...")
    tree = ET.parse(file_path)
    root = tree.getroot()

    for identity in root.findall(".//annotation"):
        cp = identity.attrib.get("cp")
        if cp not in emojis:
            continue

        text = identity.text.strip() if identity.text else ""
        if identity.attrib.get("type") == "tts":
            # Search name (TTS description)
            if text:
                emojis[cp]["search_names"].append(text)
                # Clean up description as a potential alias
                clean_alias = text.lower().replace(":", "").replace(",", "").replace(" ", "-")
                if clean_alias not in emojis[cp]["aliases"]:
                    emojis[cp]["aliases"].append(clean_alias)
        else:
            # Keywords
            kw_list = [k.strip().lower() for k in text.split("|") if k.strip()]
            emojis[cp]["keywords"] = list(set(emojis[cp]["keywords"] + kw_list))

def main():
    try:
        emoji_test_path = download_file(EMOJI_TEST_URL, "emoji-test.txt")
        cldr_path = download_file(CLDR_ANNOTATIONS_URL, "en.xml")

        emojis = parse_emoji_test(emoji_test_path)
        enrich_with_cldr(cldr_path, emojis)

        # Output to final clean JSON
        output_data = {
            "version": "15.0",
            "emojis": list(emojis.values())
        }

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        print(f"[Generator] Successfully generated {OUTPUT_FILE} with {len(emojis)} emojis.")
    except Exception as e:
        print(f"[Generator] ERROR: Build failed: {e}")
        exit(1)

if __name__ == "__main__":
    main()
