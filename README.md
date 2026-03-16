# kbd-config
A repository for managing my QMK enabled keyboard configurations

Currently:
- 2x Corne v4.1
- 1x X.Tips V4s

## Corne to Xtips Conversion Script

This repository includes a Python script (`corne_to_xtips.py`) that converts a Corne v4 Vial keymap (`.vil`) to the Xtips V4 layout structure.

### Why this script exists

The two keyboards share the same physical 3x6 split layout, but their PCB matrices differ:

1. **Left/right column order**: The left half maps 1-to-1 by column index. The right half is mirrored—the Xtips stores columns left-to-right while the Corne stores them right-to-left.

2. **Middle column row offset**: The innermost column is wired to different rows on each board. The Corne has middle keys on the top and home rows; the Xtips has them on the home and bottom rows. Each middle key shifts down by one row when converting.

### Usage

```bash
# Use defaults (cornev4.vil → xtipsv4.vil → xtips_cornekeymap.vil)
python3 corne_to_xtips.py

# Specify custom input/output files
python3 corne_to_xtips.py --corne my_corne.vil --output my_xtips.vil
```

The script preserves hardware-specific fields (uid, encoder_layout, layout_options) from the Xtips base file while transferring user config (keycodes, tap dances, macros, combos, key overrides, settings) from the Corne file.


