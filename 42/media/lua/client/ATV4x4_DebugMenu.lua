-- ATV4x4_DebugMenu.lua
-- Adds debug-only ATV spawn and cabin teleport submenus to the world context menu.

require "ATV4x4_CabinLocations"

local function spawnReadyATVHere(playerObj)
    if not playerObj or not addVehicleDebug then
        return nil
    end
    local sq = type(playerObj.getSquare) == "function" and playerObj:getSquare() or nil
    if not sq then
        return nil
    end
    local dir = (IsoDirections and IsoDirections.E) or nil
    local veh = addVehicleDebug("Base.ATV4x4", dir, -1, sq)
    if veh and ATV4x4 and type(ATV4x4.prepareReadyToDrive) == "function" then
        ATV4x4.prepareReadyToDrive(veh, playerObj)
    end
    if veh and type(veh.updatePartStats) == "function" then
        veh:updatePartStats()
    end
    return veh
end

local function spawnHalfTankATVWithGasCan(playerObj)
    local veh = spawnReadyATVHere(playerObj)
    if veh and type(veh.getPartById) == "function" then
        local gasPart = veh:getPartById("GasTank")
        if gasPart and type(gasPart.setContainerContentAmount) == "function" then
            gasPart:setContainerContentAmount(8, false, true)
        end
    end
    if playerObj and type(playerObj.getInventory) == "function" then
        local inv = playerObj:getInventory()
        if inv and type(inv.AddItem) == "function" then
            local can = inv:AddItem("Base.PetrolCan")
            if can then
                local fc = type(can.getFluidContainer) == "function" and can:getFluidContainer() or nil
                if fc and type(fc.addFluid) == "function" and Fluid and Fluid.Petrol then
                    local cap = (type(fc.getCapacity) == "function" and tonumber(fc:getCapacity())) or 10.0
                    local amt = (type(fc.getAmount) == "function" and tonumber(fc:getAmount())) or 0.0
                    if amt < cap then
                        fc:addFluid(Fluid.Petrol, cap - amt)
                    end
                elseif type(can.setUsedDelta) == "function" then
                    can:setUsedDelta(1.0)
                end
            end
        end
    end
end

local function teleportPlayerToCoords(playerObj, tx, ty, tz)
    if not playerObj then
        return
    end
    tz = tz or 0
    if type(playerObj.teleportTo) == "function" then
        playerObj:teleportTo(tx, ty, tz)
    else
        if type(playerObj.setX) == "function" then playerObj:setX(tx) end
        if type(playerObj.setY) == "function" then playerObj:setY(ty) end
        if type(playerObj.setZ) == "function" then playerObj:setZ(tz) end
        if type(playerObj.setLx) == "function" then playerObj:setLx(tx) end
        if type(playerObj.setLy) == "function" then playerObj:setLy(ty) end
        if type(playerObj.setLz) == "function" then playerObj:setLz(tz) end
    end
end

local function teleportPlayerToCabin(playerObj, cabin)
    if not playerObj or not cabin then
        return
    end
    local tx = (cabin.x2 or cabin.x) + 2.5
    local ty = (cabin.y or cabin.y1) + 0.5
    teleportPlayerToCoords(playerObj, tx, ty, 0)
end

local function getSortedCabins()
    local list = {}
    local src = (ATV4x4 and ATV4x4.CABIN_SITES) or {}
    for _, cabin in ipairs(src) do
        table.insert(list, cabin)
    end
    table.sort(list, function(a, b)
        return (a.name or a.id) < (b.name or b.id)
    end)
    return list
end

local function onFillWorldObjectContextMenu(player, context, worldobjects, test)
    local playerObj = getSpecificPlayer and getSpecificPlayer(player) or nil
    if not playerObj or not context then
        return
    end

    if isClient and isClient() then
        local role = type(playerObj.getRole) == "function" and playerObj:getRole() or nil
        if not role or not Capability or not Capability.UseDebugContextMenu or not role:hasCapability(Capability.UseDebugContextMenu) then
            return
        end
    elseif not (isDebugEnabled and isDebugEnabled()) then
        return
    end

    if test and ISWorldObjectContextMenu and ISWorldObjectContextMenu.Test then
        return true
    end

    context:addOption("Spawn Ready ATV Here", playerObj, spawnReadyATVHere)
    context:addOption("Spawn Half-Tank ATV + Gas Can", playerObj, spawnHalfTankATVWithGasCan)

    local cabins = getSortedCabins()
    if #cabins == 0 then
        return
    end

    local rootOpt = context:addOption("Teleport to Cabin")
    local subMenu = ISContextMenu:getNew(context)
    context:addSubMenu(rootOpt, subMenu)

    for _, cabin in ipairs(cabins) do
        local label = string.format("%s (%d, %d)", cabin.name or cabin.id, cabin.x, cabin.y)
        subMenu:addOption(label, playerObj, teleportPlayerToCabin, cabin)
    end
end

if Events and Events.OnFillWorldObjectContextMenu then
    Events.OnFillWorldObjectContextMenu.Add(onFillWorldObjectContextMenu)
end
