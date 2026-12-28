-- ATV4x4_Spawns.lua
-- Adds Base.ATV4x4 to Build 42 VehicleZoneDistribution without overwriting other mods.

pcall(require, "VehicleZoneDefinition")

local SPAWN_CHANCES = {
    -- Core Build 42 vanilla zones
    farm         = 14,
    ranger       = 14,
    trailerpark  = 8,
    junkyard     = 7,
    mccoy        = 6,
    bad          = 3,
    parkingstall = 1,
    -- Optional map zones defined by custom maps
    rural        = 12,
    camping      = 12,
    mechanic     = 8,
}

local function registerATVSpawns()
    if type(VehicleZoneDistribution) ~= "table" then
        return
    end

    for zoneName, chance in pairs(SPAWN_CHANCES) do
        local zone = VehicleZoneDistribution[zoneName]
        if type(zone) == "table" and type(zone.vehicles) == "table" then
            if zone.vehicles["Base.ATV4x4"] == nil then
                zone.vehicles["Base.ATV4x4"] = {
                    index = -1,
                    spawnChance = chance,
                }
            end
        end
    end
end

registerATVSpawns()

if Events and Events.OnGameBoot then
    Events.OnGameBoot.Add(registerATVSpawns)
end
if Events and Events.OnInitGlobalModData then
    Events.OnInitGlobalModData.Add(registerATVSpawns)
end
