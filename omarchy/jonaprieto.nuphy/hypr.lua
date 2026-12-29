local plugin = os.getenv("HOME") .. "/.config/omarchy/plugins/jonaprieto.nuphy/"

local function own_keymap(name)
  hl.device({ name = name, kb_file = plugin .. "nuphy.xkb" })
end
for _, name in ipairs({ "nuphy-air96-v2", "nuphy-nuphy-air96-v2" }) do
  own_keymap(name)
  own_keymap(name .. "-keyboard")
  for slot = 1, 3 do
    own_keymap(name .. "-" .. slot .. "-keyboard")
  end
end

o.bind("XF86DoNotDisturb", "Toggle silencing notifications", { ipc = "notifications.toggleDnd" })
if o.dictation_installed() then
  o.bind("XF86VoiceCommand", "Toggle dictation", "omarchy-dictation toggle")
end

local first_code = 191
local modifiers = { "CTRL", "ALT", "SUPER", "CTRL + ALT", "CTRL + SUPER", "ALT + SUPER" }
local file = io.open(plugin .. "../../tools/math_keys.json", "r")
if not file then return end
local index = 0
for symbol, shifted in file:read("*a"):gmatch('%["(.-)", "(.-)"%]') do
  local mods = modifiers[index // 8 + 1]
  local key = " + code:" .. first_code + index % 8
  hl.bind(mods .. key, hl.dsp.exec_cmd("wtype '" .. symbol .. "'"))
  hl.bind(mods .. " + SHIFT" .. key, hl.dsp.exec_cmd("wtype '" .. shifted .. "'"))
  index = index + 1
end
file:close()
