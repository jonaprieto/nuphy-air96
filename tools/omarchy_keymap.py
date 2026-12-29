"""Write the Omarchy plugin's keymap.json from the saved layout, with no keyboard attached."""

import json
import types

import kb
import keymap_view
from watch import Labels

from keycodes.keycodes import recreate_keyboard_keycodes
from kle_serial import Serial

KEYMAP = kb.ROOT / "keyboards/nuphy/air96_v2/ansi/keymaps/jonaprieto"
OUT = kb.ROOT / "omarchy/jonaprieto.nuphy/keymap.json"


def saved_keyboard():
    """jonaprieto.vil and vial.json, shaped like Vial's Keyboard object."""
    vil = json.loads(kb.VIL.read_text())
    board = json.loads((KEYMAP / "vial.json").read_text())
    keys = Serial().deserialize(board["layouts"]["keymap"]).keys
    for key in keys:
        key.row, key.col = map(int, key.labels[0].split(","))
    keyboard = types.SimpleNamespace(
        keys=keys,
        layers=len(vil["layout"]),
        layout={
            (n, row, col): code
            for n, rows in enumerate(vil["layout"])
            for row, codes in enumerate(rows)
            for col, code in enumerate(codes)
            if code != -1
        },
        custom_keycodes=board["customKeycodes"],
        save_macro=lambda: vil["macro"],
        macro_count=len(vil["macro"]),
        tap_dance_count=0,
        vial_protocol=vil["vial_protocol"],
        midi=None,
        supported_features=set(),
    )
    recreate_keyboard_keycodes(keyboard)
    return keyboard


if __name__ == "__main__":
    keyboard = saved_keyboard()
    keymap = keymap_view.keymap(keyboard, Labels(keyboard))
    del keymap["ramp"], keymap["min_typed"]
    OUT.write_text(json.dumps(keymap, ensure_ascii=False, separators=(",", ":")) + "\n")
