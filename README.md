# nuphy-air96

Vial keymap for a NuPhy Air96 V2 (ANSI). The `qmk_firmware` submodule is the
`nuphy-air96-v2` branch of
[jonaprieto/vial-qmk](https://github.com/jonaprieto/vial-qmk): Vial's QMK plus
the board from [ablasik/nuphy-qmk](https://github.com/ablasik/nuphy-qmk) v1.2.4.

```sh
git clone --recurse-submodules git@github.com:jonaprieto/nuphy-air96.git
make gui     # edit the layout live in Vial
make watch   # menu bar app, started at login
make flash   # build and flash the firmware (brew install dfu-util)
```

## Layers

| # | Layer | How |
|---|-------|-----|
| 0 | Mac | Caps taps Esc, holds Ctrl; A S D F and J K L ; hold Ctrl Opt Cmd Shift |
| 1 | Mac Fn | hold Fn: F-keys, Bluetooth, lighting; E S D F = Mission Control, Spaces, app windows; A app switcher; Z X V screenshots |
| 5 | Nav | hold Space: arrows on H J K L, line start/end on Y/O, word jumps on U/I, undo/cut/copy/paste/redo on Z X C V B |
| 6 | Symbols + Numbers | hold right Cmd: `\ { ( ) }` on the left home row, numpad on the right, `-> => \|> != <= >= :=` on the number row |
| 7 | Math | tap right Ctrl to turn it on, tap again to turn it off: Greek and math symbols; with Shift the capital (or the logic symbol) |
| 7 + 6 | LaTeX | hold right Cmd too: the same keys type `\alpha`, `\forall`, `\mathbb{R}` ... |
| 8 | Mouse | hold Space + right Cmd: pointer on H J K L, scroll on Y U I O, clicks on N M , |

Layers 2-4 (Windows, Windows Fn, board settings) are the board's own. Combos:
J+K is Esc, `,`+`.` is Enter, C+V is Tab.

While a layer is on, the keys that do something on it light up and the rest go
dark. Fn is mint and M mustard; on the others each kind of key has its own colour.
Math: Greek purple, sets green, relations and logic cyan, operators and brackets
amber (all pink while they type LaTeX). Symbols: numbers green, brackets orange,
the operator macros cyan, other symbols yellow. Nav: arrows blue, word and line
jumps cyan, editing keys green, PgUp/PgDn purple. Mouse: pointer red, scroll
orange, clicks yellow. Modifiers are dim white.

Math symbols are typed by the menu bar app (`make watch`): for each math key the
board sends a shortcut (F13-F20 with Ctrl, Opt or Cmd) and the app types the
symbol, in any app and over Bluetooth too. Give it Accessibility access once
(System Settings > Privacy & Security > Accessibility > nuphy-watch). `make
watch` signs it with your Apple Development certificate so the access survives
rebuilds; without one it is signed ad hoc and macOS forgets it on every rebuild.
LaTeX output needs nothing.

## How to change things

Most changes need no flashing:

1. `make gui` opens Vial. Security > Unlock, then hold Esc + Enter.
2. Keymap: pick a layer (0-8), click a key, pick its new action; it applies at
   once. Tap/hold keys are typed in "Any", e.g. `LSFT_T(KC_F)` or `LT5(KC_SPC)`.
3. Macros (M0-M6 are the operator keys), Combos, and QMK Settings > Tap-Hold
   (tapping term, Permissive Hold, Chordal Hold, Flow Tap) work the same way.
   Tap dance is off: it does not fit in the chip's memory.
4. File > Save current layout, to `jonaprieto.vil` here, then `make save` to
   commit and push it. File > Load saved layout puts it back.

The math table (symbols and LaTeX names) is in `tools/math_keys.py`. After
editing it, run `python3 tools/math_keys.py` and `make flash`.

`make flash` builds, asks you to hold Esc + Enter, sends the board to its
bootloader and flashes it; click Allow if macOS asks about the keyboard. The
saved layout is loaded back afterwards. If the firmware ever fails to start,
enter the bootloader by hand (hold Esc while plugging in, or pull the Caps
Lock keycap and hold the button under it while plugging in), then run
`make flash FLASH_ARGS=--clear-eeprom`, which starts from `keymap.c` before
the saved layout is loaded.

## Menu bar watcher

`make watch` builds a small native menu bar app (`tools/NuphyWatch.swift`) and
adds it as a login item, restarted if it ever crashes; Quit in its menu stops it
until the next login. It is just a keyboard icon; with Show typing in menu bar
(in its menu, off by default) it also shows the active layer and the last key,
and for two seconds the combo you just used. Its menu shows held modifiers and
Caps Word, changes the tap-hold settings, saves the layout to `jonaprieto.vil`, and opens
Vial. Show keymap opens a live page: the current keymap with the board's real
key positions and the same colours as the layer lighting, switching layers as
you do and flashing each key you press (click a layer to pin it). The keyboard
side is `tools/watch.py`, on Vial's own protocol code. It pauses while Vial or
`make flash` uses the keyboard.

The menu also shows typing metrics: WPM now, today and over the last 7 days, the
share of keys corrected with Backspace, and the keys you correct most (if they
are home-row keys, the tap/hold settings are worth a look). The keymap page has
two heatmaps: keys by how often you type them, and by how often you correct
them. These come from the keys the Mac gets from the Air96, so they are the same
over USB and Bluetooth; only daily counts are kept, in
`~/.cache/nuphy-air96/metrics.json`, never what you type. They need Input
Monitoring (System Settings > Privacy & Security > Input Monitoring >
nuphy-watch).

Over Bluetooth the keymap page shows the layout as it was the last time the cable
was in, and flashes keys on the base layer. The active layer, combos, held
modifiers, tap-hold settings and saving the layout need the USB cable: Bluetooth
carries no raw HID.

## Omarchy plugin

On Omarchy the menu bar app's job is done by a shell plugin in `omarchy/jonaprieto.nuphy`.

```sh
make plugin
omarchy plugin enable jonaprieto.nuphy
```

Then add these lines at the end of `~/.config/hypr/hyprland.lua`, after MacMode if you use it:

```lua
local nuphy = loadfile(os.getenv("HOME") .. "/.config/omarchy/plugins/jonaprieto.nuphy/hypr.lua")
if nuphy then nuphy() end
```

They type the math symbols, and give the Air96 its own keymap so that MacMode's
Alt/Super swap does not reach it: in the Mac position the board already sends Cmd
next to Space.

The card shows the connection, the battery and every layer of `jonaprieto.vil`.
Run `make plugin` and `omarchy restart shell` after changing the layout. The
active layer and the tap-hold settings need the USB cable; they and the typing
metrics also need a device rule:

```sh
sudo install -m644 omarchy/jonaprieto.nuphy/70-nuphy-air96.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

The rule lets every program you run read what you type on the Air96. Leave it out
to use only the keymap and the math symbols.

## Upgrading the firmware base

Rebase the fork's `nuphy-air96-v2` branch on `vial-kb/vial-qmk` `vial`, push it,
then:

```sh
git -C qmk_firmware fetch origin nuphy-air96-v2
git -C qmk_firmware checkout FETCH_HEAD
git -C qmk_firmware submodule update --init --recursive
git add qmk_firmware && git commit -m "chore: bump vial-qmk"
```

Every push builds the firmware in GitHub Actions; the `.bin` is in the run's
artifacts.
