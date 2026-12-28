-- ATV4x4_Distributions.lua
-- Rural/outdoor loot tables for Base.ATV4x4 racks and seats.

require "Vehicles/VehicleDistributions"

if type(VehicleDistributions) ~= "table" or type(VehicleDistributions[1]) ~= "table" then
    return
end

VehicleDistributions.ATV4x4FrontRack = {
    rolls = 2,
    items = {
        "Rope", 18,
        "HandTorch", 16,
        "Wrench", 12,
        "LugWrench", 10,
        "Screwdriver", 12,
        "TirePump", 10,
        "DuctTape", 10,
        "Matches", 12,
        "Lighter", 10,
        "Compass", 6,
        "Gloves_LeatherGloves", 10,
    },
}

VehicleDistributions.ATV4x4RearRack = {
    rolls = 3,
    items = {
        "PetrolCan", 16,
        "Tarp", 12,
        "Rope", 16,
        "TirePump", 10,
        "Jack", 8,
        "Wrench", 10,
        "LugWrench", 8,
        "HandAxe", 6,
        "HuntingKnife", 5,
        "TentKit", 5,
        "WaterBottle", 14,
        "BeefJerky", 10,
        "CannedBeans", 8,
        "FirstAidKit", 5,
        "Bandage", 10,
        "Twine", 12,
    },
}

VehicleDistributions.ATV4x4Seat = {
    rolls = 1,
    items = {
        "WaterBottle", 12,
        "BeefJerky", 8,
        "Lighter", 8,
        "Matches", 8,
        "HandTorch", 6,
        "Gloves_LeatherGloves", 6,
        "Bandana", 6,
        "Map", 6,
    },
}

VehicleDistributions.ATV4x4 = {
    FrontRack = VehicleDistributions.ATV4x4FrontRack,
    RearRack = VehicleDistributions.ATV4x4RearRack,
    SeatFrontLeft = VehicleDistributions.ATV4x4Seat,
    SeatRearLeft = VehicleDistributions.ATV4x4Seat,
}

if VehicleDistributions[1]["ATV4x4"] == nil then
    VehicleDistributions[1]["ATV4x4"] = {
        Normal = VehicleDistributions.ATV4x4,
    }
end
