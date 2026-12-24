-- Autos offen: zwei Schalter, beide nach dem Spielstart AUS.
-- Alt+0: Tueren. AN = Autos in der Naehe sind aufgeschlossen, AUS = altes Schloss zurueck.
-- Alt+6: Schluessel. AN = Autos fahren ohne Schluesselklonen, AUS = Schluessel wieder noetig.
-- English: Alt+0 toggles door locks, Alt+6 toggles driving without cloning the key.
-- OFF restores the old state. Both start OFF.
-- Braucht den Mod-Lader VISE. Datei in den Ordner "scripts" legen.

local ALT, NULL_TASTE, SECHS_TASTE = 0x12, 0x30, 0x36
local UMKREIS = 40.0 -- Meter
local OFFEN = 1 -- Schlosszustand "aufgeschlossen"

local tueren_an, schluessel_an = false, false
local gedrueckt = {} -- Taste -> war im letzten Bild gedrueckt
local warten = 0
local alt = {} -- Auto -> Schlosszustand vorher
local ohne = {} -- Auto -> brauchte vorher einen Schluessel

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

local function braucht_schluessel(auto)
    local ok, ja = call("VEHICLE::_VEHICLE_IS_KEY_LOCKED", "h->b", auto)
    return ok and ja or false
end

local function tuer_auf(auto)
    local zustand = schloss(auto)
    if zustand and zustand > OFFEN then
        if call("VEHICLE::SET_VEHICLE_DOORS_LOCKED", "h,i32->", auto, OFFEN) then
            alt[auto] = alt[auto] or zustand
        end
    end
end

local function schluessel_weg(auto)
    local gesperrt = braucht_schluessel(auto)
    if ohne[auto] ~= nil and not gesperrt then
        return -- schon erledigt
    end
    local ok, kann = call("VEHICLE::_SUPPORTS_VEHICLE_KEYS", "h->b", auto)
    if ok and kann and call("VEHICLE::_SET_VEHICLE_NEEDS_KEYS", "h,b->", auto, false) then
        ohne[auto] = ohne[auto] or gesperrt
    end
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

local function autos_bearbeiten()
    local ok, ich = call("PLAYER::PLAYER_PED_ID", "->h")
    if not ok or not vise.native.handle_valid(ich) then
        return
    end
    local ok_p, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", ich, true)
    if not ok_p then
        return
    end
    for _, auto in ipairs(autos_in_der_naehe(x, y, z)) do
        if tueren_an then
            tuer_auf(auto)
        end
        if schluessel_an then
            schluessel_weg(auto)
        end
    end
end

local function tueren_zurueck()
    for auto, zustand in pairs(alt) do
        -- nur zuschliessen, was noch so ist, wie wir es hinterlassen haben
        if vise.native.handle_valid(auto) and schloss(auto) == OFFEN then
            call("VEHICLE::SET_VEHICLE_DOORS_LOCKED", "h,i32->", auto, zustand)
        end
    end
    alt = {}
end

local function schluessel_zurueck()
    for auto, gesperrt in pairs(ohne) do
        if gesperrt and vise.native.handle_valid(auto) then
            call("VEHICLE::_SET_VEHICLE_NEEDS_KEYS", "h,b->", auto, true)
        end
    end
    ohne = {}
end

-- true nur in dem Bild, in dem Alt+Taste neu gedrueckt wird
local function neu_gedrueckt(taste)
    local jetzt = vise.input.is_key_down(ALT) and vise.input.is_key_down(taste)
    local neu = jetzt and not gedrueckt[taste]
    gedrueckt[taste] = jetzt
    return neu
end

vise.events.on("vise.mods.restore_all", function()
    tueren_an, schluessel_an = false, false
    tueren_zurueck()
    schluessel_zurueck()
end)

vise.on_tick(function(dt)
    if not vise.native.available() then
        return
    end
    if neu_gedrueckt(NULL_TASTE) then
        tueren_an = not tueren_an
        warten = 0
        if not tueren_an then
            tueren_zurueck()
        end
        sagen(tueren_an and "Alle Autos offen: AN" or "Alle Autos offen: AUS")
    end
    if neu_gedrueckt(SECHS_TASTE) then
        schluessel_an = not schluessel_an
        warten = 0
        if not schluessel_an then
            schluessel_zurueck()
        end
        sagen(schluessel_an and "Fahren ohne Schluessel: AN" or "Fahren ohne Schluessel: AUS")
    end
    warten = warten - dt
    if (tueren_an or schluessel_an) and warten <= 0 then
        warten = 0.5
        autos_bearbeiten()
    end
end)

vise.log("autos_offen: geladen (Alt+0 Tueren, Alt+6 Schluessel, beides AUS)")
