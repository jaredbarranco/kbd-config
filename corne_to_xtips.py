"""
corne_to_xtips.py
-----------------
Converts a Corne v4 Vial keymap (.vil) to the Xtips v4 layout structure.

Usage:
    python3 corne_to_xtips.py
    python3 corne_to_xtips.py --corne my_corne.vil --output my_xtips.vil

The two keyboards share the same physical layout, but their PCB matrices
differ in two ways:

  1. Left/right column order
       Left half  — columns map 1-to-1 by index (direct mapping)
       Right half — the Xtips stores columns left-to-right, while the Corne
                    stores them right-to-left (mirrored). So Xtips column j
                    corresponds to Corne column (6 - j).

  2. Middle column row offset
       The innermost column (col 6 on the left, col 0 on the right after
       reversal) is physically present on both boards but wired to different
       rows. The Corne has middle keys on the top and home rows; the Xtips
       has them on the home and bottom rows. So each middle key shifts down
       by one row when mapping Corne → Xtips:

         Corne top-row  middle key  →  Xtips home-row  middle key
         Corne home-row middle key  →  Xtips bottom-row middle key

       The top-row middle position on the Xtips (-1) has no physical switch
       and is left as-is.

Hardware-specific fields (uid, encoder_layout, layout_options) are always
preserved from the Xtips base file. User config (keycodes, tap dances,
macros, combos, key overrides, settings) comes from the Corne file.
"""

import json
import argparse
import sys
from pathlib import Path

# ── Defaults (relative to this script's directory) ───────────────────────────
SCRIPT_DIR   = Path(__file__).parent
CORNE_FILE   = SCRIPT_DIR / "cornev4.vil"
XTIPS_BASE   = SCRIPT_DIR / "xtipsv4.vil"
OUTPUT_FILE  = SCRIPT_DIR / "xtips_cornekeymap.vil"


# ── Core transformation ───────────────────────────────────────────────────────

def get_corne_key(corne_layer, xtips_row_idx, corne_col):
    """
    Look up a Corne keycode, applying the middle-column row offset where needed.

    The middle column (col 6 on left, col 6 on right before reversal) is wired
    one row higher on the Corne than on the Xtips. So when filling an Xtips
    middle-column key we read from the Corne row above (row_idx - 1).

    Middle column positions:
      Left  half: col 6  (rows 0-2, thumb row 3 is unaffected)
      Right half: col 6  (rows 4-6, thumb row 7 is unaffected)
    """
    is_middle_col = (corne_col == 6)
    is_main_row   = (xtips_row_idx in (1, 2, 5, 6))  # home + bottom rows, both halves

    if is_middle_col and is_main_row:
        source_row = xtips_row_idx - 1  # read from the Corne row above
    else:
        source_row = xtips_row_idx

    corne_row = corne_layer[source_row]
    key = corne_row[corne_col] if 0 <= corne_col < len(corne_row) else None
    return key


def transform_layer(corne_layer, xtips_layer):
    """
    Map one Corne layer onto the Xtips row/column structure.

    Rows 0-3  = left half  → direct column mapping
    Rows 4-7  = right half → reversed column mapping (col j → col 6-j)

    The innermost column (col 6) is offset by one row — see get_corne_key().
    """
    new_layer = []

    for row_idx, (corne_row, xtips_row) in enumerate(zip(corne_layer, xtips_layer)):
        new_row = []

        for col_idx, xtips_key in enumerate(xtips_row):

            if xtips_key == -1:
                # No physical key at this position — preserve the placeholder
                new_row.append(-1)

            elif row_idx < 4:
                # Left half: direct 1-to-1 column mapping
                # (middle column row offset handled inside get_corne_key)
                corne_key = get_corne_key(corne_layer, row_idx, col_idx)
                if corne_key is not None and corne_key != -1:
                    new_row.append(corne_key)
                else:
                    new_row.append("KC_NO")

            else:
                # Right half: reversed column mapping (Xtips col j → Corne col 6-j)
                # (middle column row offset handled inside get_corne_key)
                corne_col = 6 - col_idx
                corne_key = get_corne_key(corne_layer, row_idx, corne_col)
                if corne_key is not None and corne_key != -1:
                    new_row.append(corne_key)
                else:
                    new_row.append("KC_NO")

        new_layer.append(new_row)

    return new_layer


def convert(corne_path: Path, xtips_base_path: Path, output_path: Path):
    print(f"  Corne source : {corne_path}")
    print(f"  Xtips base   : {xtips_base_path}")
    print(f"  Output       : {output_path}")
    print()

    with open(corne_path) as f:
        corne = json.load(f)
    with open(xtips_base_path) as f:
        xtips = json.load(f)

    corne_layout = corne["layout"]
    xtips_layout = xtips["layout"]

    # Transform each layer; keep extra Xtips layers (beyond Corne's count) as-is
    new_layout = []
    for i, xtips_layer in enumerate(xtips_layout):
        if i < len(corne_layout):
            new_layout.append(transform_layer(corne_layout[i], xtips_layer))
            print(f"  ✓ Layer {i} transformed")
        else:
            new_layout.append(xtips_layer)
            print(f"  – Layer {i} kept from Xtips (no Corne equivalent)")

    # Build output: Xtips hardware identity + Corne user config
    output = dict(xtips)
    output["layout"]         = new_layout
    output["macro"]          = corne["macro"]
    output["tap_dance"]      = corne["tap_dance"]
    output["combo"]          = corne["combo"]
    output["key_override"]   = corne["key_override"]
    output["settings"]       = corne["settings"]
    output["alt_repeat_key"] = corne.get("alt_repeat_key", [])
    # Preserved from Xtips: uid, encoder_layout, layout_options

    with open(output_path, "w") as f:
        json.dump(output, f, separators=(",", ":"))

    print(f"\n  Done! Saved to: {output_path.name}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Convert a Corne v4 Vial keymap to the Xtips v4 layout."
    )
    parser.add_argument(
        "--corne", type=Path, default=CORNE_FILE,
        help=f"Path to the Corne .vil file (default: {CORNE_FILE.name})"
    )
    parser.add_argument(
        "--xtips-base", type=Path, default=XTIPS_BASE,
        help=f"Path to the Xtips base .vil file (default: {XTIPS_BASE.name})"
    )
    parser.add_argument(
        "--output", type=Path, default=OUTPUT_FILE,
        help=f"Output path (default: {OUTPUT_FILE.name})"
    )
    args = parser.parse_args()

    for path, label in [(args.corne, "Corne"), (args.xtips_base, "Xtips base")]:
        if not path.exists():
            print(f"Error: {label} file not found: {path}", file=sys.stderr)
            sys.exit(1)

    print("Converting Corne keymap → Xtips layout...\n")
    convert(args.corne, args.xtips_base, args.output)


if __name__ == "__main__":
    main()
