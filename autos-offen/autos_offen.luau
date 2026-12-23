-- Autos offen: Alt+0 schaltet um. AN = Autos in der Naehe sind aufgeschlossen,
-- AUS = sie bekommen ihr altes Schloss zurueck. Nach dem Spielstart immer AUS.
-- English: Alt+0 toggles. ON unlocks nearby cars, OFF restores their locks. Starts OFF.
-- Braucht den Mod-Lader VISE. Datei in den Ordner "scripts" legen.

local ALT, NULL_TASTE = 0x12, 0x30
local UMKREIS = 40.0 -- Meter
local OFFEN = 1 -- Schlosszustand "aufgeschlossen"

local an = false
local gedrueckt = false
local warten = 0
local alt = {} -- Auto -> Schlosszustand vorher

local function call(...)
    return pcall(vise.native.call, ...)
end

local function sagen(text)
    vise.log("autos_offen: " .. text)
    pcall(vise.subtitle.show, text, 4000)
end

local function schloss(auto)
    local ok, zustand = call("VEHICLE::GET_VEHICLE_DOOR_LOCK_STATUS", "h->i32", auto)
    return ok and zustand or nil
end

local function autos_in_der_naehe(x, y, z)
    local gefunden = {}
    local ok, menge = call("ITEMSETS::CREATE_ITEMSET", "b->i32", true)
    if not ok then
        return gefunden
    end
    call("ENTITY::_GET_ENTITIES_NEAR_POINT", "v3,f32,i32,i32->i32", x, y, z, UMKREIS, menge, 2)
    local ok_n, n = call("ITEMSETS::GET_ITEMSET_SIZE", "i32->i32", menge)
    for i = 0, (ok_n and n or 0) - 1 do
        local ok_i, ding = call("ITEMSETS::GET_INDEXED_ITEM_IN_ITEMSET", "i32,i32->i32", i, menge)
        if ok_i then
            local ok_a, auto = call("MISC::_GET_VEHICLE_FROM_INDEXED_ITEM", "i32->h", ding)
            if ok_a and vise.native.handle_valid(auto) then
                table.insert(gefunden, auto)
            end
        end
    end
    call("ITEMSETS::DESTROY_ITEMSET", "i32->", menge)
    return gefunden
end

local function aufschliessen()
    local ok, ich = call("PLAYER::PLAYER_PED_ID", "->h")
    if not ok or not vise.native.handle_valid(ich) then
        return
    end
    local ok_p, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", ich, true)
    if not ok_p then
        return
    end
    for _, auto in ipairs(autos_in_der_naehe(x, y, z)) do
        local zustand = schloss(auto)
        if zustand and zustand > OFFEN then
            if call("VEHICLE::SET_VEHICLE_DOORS_LOCKED", "h,i32->", auto, OFFEN) then
                alt[auto] = alt[auto] or zustand
            end
        end
    end
end

local function zuruecksetzen()
    for auto, zustand in pairs(alt) do
        -- nur zuschliessen, was noch so ist, wie wir es hinterlassen haben
        if vise.native.handle_valid(auto) and schloss(auto) == OFFEN then
            call("VEHICLE::SET_VEHICLE_DOORS_LOCKED", "h,i32->", auto, zustand)
        end
    end
    alt = {}
end

vise.events.on("vise.mods.restore_all", function()
    an = false
    zuruecksetzen()
end)

vise.on_tick(function(dt)
    if not vise.native.available() then
        return
    end
    local taste = vise.input.is_key_down(ALT) and vise.input.is_key_down(NULL_TASTE)
    local neu = taste and not gedrueckt
    gedrueckt = taste
    if neu then
        an = not an
        warten = 0
        if not an then
            zuruecksetzen()
        end
        sagen(an and "Alle Autos offen: AN" or "Alle Autos offen: AUS")
    end
    warten = warten - dt
    if an and warten <= 0 then
        warten = 0.5
        aufschliessen()
    end
end)

vise.log("autos_offen: geladen (Alt+0 schaltet um, jetzt AUS)")
