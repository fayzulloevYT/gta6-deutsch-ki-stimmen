-- Prueft autos_offen.luau ohne Spiel: nachgebaute VISE-Funktionen, vier Autos.
local autos = { A = 2, B = 1, C = 7, D = 2 } -- D ist weit weg
local nah = { "A", "B", "C", "X" } -- X gibt es nicht mehr
local tasten, tick, ereignis, offen_mengen = {}, nil, {}, 0
local N = {
  ["PLAYER::PLAYER_PED_ID"] = function() return "ich" end,
  ["ENTITY::GET_ENTITY_COORDS"] = function() return 1, 2, 3 end,
  ["ITEMSETS::CREATE_ITEMSET"] = function() offen_mengen = offen_mengen + 1 return 5 end,
  ["ITEMSETS::DESTROY_ITEMSET"] = function() offen_mengen = offen_mengen - 1 end,
  ["ENTITY::_GET_ENTITIES_NEAR_POINT"] = function(x, y, z, r, m, art) assert(m == 5 and art == 2) return #nah end,
  ["ITEMSETS::GET_ITEMSET_SIZE"] = function() return #nah end,
  ["ITEMSETS::GET_INDEXED_ITEM_IN_ITEMSET"] = function(i) return i + 1 end,
  ["MISC::_GET_VEHICLE_FROM_INDEXED_ITEM"] = function(i) return nah[i] end,
  ["VEHICLE::GET_VEHICLE_DOOR_LOCK_STATUS"] = function(a) return autos[a] end,
  ["VEHICLE::SET_VEHICLE_DOORS_LOCKED"] = function(a, s) autos[a] = s end,
}
vise = {
  log = function() end,
  subtitle = { show = function() end },
  events = { on = function(n, f) ereignis[n] = f end },
  input = { is_key_down = function(k) return tasten[k] or false end },
  on_tick = function(f) tick = f end,
  native = {
    available = function() return true end,
    handle_valid = function(h) return h == "ich" or autos[h] ~= nil end,
    call = function(name, sig, ...) return assert(N[name], name)(...) end,
  },
}
dofile("autos_offen.luau")
local function stand(a, b, c, d)
  assert(autos.A == a and autos.B == b and autos.C == c and autos.D == d,
    table.concat({ autos.A, autos.B, autos.C, autos.D }, ","))
  assert(offen_mengen == 0)
end
local function druecken() tasten[0x12], tasten[0x30] = true, true tick(0.02) tick(0.02) tasten = {} tick(0.02) end
tick(1) stand(2, 1, 7, 2)            -- startet AUS
druecken() stand(1, 1, 1, 2)         -- AN: nahe Autos offen, gehaltene Taste schaltet nur einmal
nah = { "D" } tick(1) stand(1, 1, 1, 1) -- neues Auto in der Naehe
autos.C = 3                           -- das Spiel hat C selbst umgestellt
druecken() stand(2, 1, 3, 2)         -- AUS: alte Schloesser zurueck, C bleibt
tick(1) stand(2, 1, 3, 2)
druecken() ereignis["vise.mods.restore_all"]() tick(1) stand(2, 1, 3, 2) -- VISE stellt alles zurueck
tasten[0x30] = true tick(1) stand(2, 1, 3, 2) -- 0 ohne Alt macht nichts
return "ok"
