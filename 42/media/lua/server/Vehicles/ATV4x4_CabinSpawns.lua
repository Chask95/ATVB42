-- ATV4x4_CabinSpawns.lua
-- Guarantees one Base.ATV4x4 spawn outside each remote wooded cabin and forest camp
-- on the vanilla Knox Country map (idempotent via ModData).

if isClient and isClient() then
    return
end

require "ATV4x4_CabinLocations"

local MOD_DATA_KEY = "ATVB42_CabinSpawns" -- gitleaks:allow
local SCRIPT_NAME = "Base.ATV4x4"
local THROTTLE_TICKS = 15
local MAX_ATTEMPTS = 20
local EXISTING_CHECK_RADIUS = 28

local CABIN_SITES = (ATV4x4 and ATV4x4.CABIN_SITES) or {}

local TRIGGER_BY_KEY = {}
for _, cabin in ipairs(CABIN_SITES) do
    TRIGGER_BY_KEY[cabin.x .. "," .. cabin.y] = cabin
end

local pending = {}
local pendingCount = 0
local tickCounter = 0

local function isKnoxCountryMap()
    local world = getWorld and getWorld() or nil
    if not world or type(world.getMap) ~= "function" then
        return false
    end
    local mapName = world:getMap()
    return type(mapName) == "string" and string.find(mapName, "Muldraugh, KY", 1, true) ~= nil
end

local function vehiclesEnabled()
    if SandboxVars and SandboxVars.EnableVehicles == false then
        return false
    end
    if SandboxVars and SandboxVars.ATV4x4 and SandboxVars.ATV4x4.GuaranteedCabinSpawns == false then
        return false
    end
    return true
end

local function getSpawnData()
    if not ModData or type(ModData.getOrCreate) ~= "function" then
        return nil
    end
    return ModData.getOrCreate(MOD_DATA_KEY)
end

local function markCabinDone(cabinId)
    local data = getSpawnData()
    if data then
        data[cabinId] = true
        if isServer and isServer() and ModData and type(ModData.transmit) == "function" then
            ModData.transmit(MOD_DATA_KEY)
        end
    end
end

local function isCabinDone(cabinId)
    local data = getSpawnData()
    return data ~= nil and data[cabinId] == true
end

local function dequeueCabin(cabinId)
    if pending[cabinId] then
        pending[cabinId] = nil
        pendingCount = math.max(0, pendingCount - 1)
    end
end

local function enqueueCabin(cabin)
    if not cabin or pending[cabin.id] or isCabinDone(cabin.id) then
        return
    end
    if not vehiclesEnabled() or not isKnoxCountryMap() then
        return
    end
    pending[cabin.id] = { cabin = cabin, attempts = 0 }
    pendingCount = pendingCount + 1
end

local function getFloorSpriteName(sq)
    if not sq or type(sq.getFloor) ~= "function" then
        return ""
    end
    local floor = sq:getFloor()
    if not floor or type(floor.getSprite) ~= "function" then
        return ""
    end
    local sprite = floor:getSprite()
    if not sprite or type(sprite.getName) ~= "function" then
        return ""
    end
    local name = sprite:getName()
    return type(name) == "string" and string.lower(name) or ""
end

local function isWaterSquare(sq)
    if not sq then
        return true
    end
    if IsoFlagType and IsoFlagType.water and type(sq.getProperties) == "function" then
        local props = sq:getProperties()
        if props and type(props.Is) == "function" and props:Is(IsoFlagType.water) then
            return true
        end
    end
    local name = getFloorSpriteName(sq)
    if name ~= "" and string.find(name, "water", 1, true) then
        return true
    end
    return false
end

local function isOpenGroundSquare(sq)
    if not sq then
        return false
    end
    if type(sq.isOutside) == "function" and not sq:isOutside() then
        return false
    end
    if isWaterSquare(sq) then
        return false
    end
    if type(sq.isSolid) == "function" and sq:isSolid() then
        return false
    end
    if type(sq.isSolidTrans) == "function" and sq:isSolidTrans() then
        return false
    end
    if type(sq.HasTree) == "function" and sq:HasTree() then
        return false
    end
    if type(sq.getVehicleContainer) == "function" and sq:getVehicleContainer() ~= nil then
        return false
    end
    return true
end

local function isPreferredSurface(floorName)
    return string.find(floorName, "dirt", 1, true) ~= nil
        or string.find(floorName, "gravel", 1, true) ~= nil
        or string.find(floorName, "trail", 1, true) ~= nil
        or string.find(floorName, "street", 1, true) ~= nil
        or string.find(floorName, "sand", 1, true) ~= nil
end

local function hasWallOrBlockingObject(sq)
    if type(sq.getObjects) ~= "function" then
        return false
    end
    local objs = sq:getObjects()
    if not objs or type(objs.size) ~= "function" then
        return false
    end
    local n = objs:size()
    if n <= 1 then
        return false
    end
    for i = 0, n - 1 do
        local obj = objs:get(i)
        if obj and type(obj.isFloor) == "function" then
            if not obj:isFloor() then
                if type(obj.getType) == "function" then
                    local t = tostring(obj:getType())
                    if t == "wall" or t == "door" or t == "window" or t == "thumpable" then
                        return true
                    end
                end
            end
        elseif obj and type(obj.getProperties) == "function" then
            local p = obj:getProperties()
            if p and type(p.Is) == "function" and (p:Is("WallW") or p:Is("WallN") or p:Is("WallNW") or p:Is("collideW") or p:Is("collideN")) then
                return true
            end
        end
    end
    return false
end

local function hasNearbyATV(cabin)
    local cell = getCell and getCell() or nil
    if not cell or type(cell.getVehicles) ~= "function" then
        return false
    end
    local vehicles = cell:getVehicles()
    if not vehicles or type(vehicles.size) ~= "function" then
        return false
    end
    local rSq = EXISTING_CHECK_RADIUS * EXISTING_CHECK_RADIUS
    for i = 0, vehicles:size() - 1 do
        local v = vehicles:get(i)
        if v and type(v.getScriptName) == "function" and v:getScriptName() == SCRIPT_NAME then
            local dx = (v:getX() or 0) - cabin.x
            local dy = (v:getY() or 0) - cabin.y
            if (dx * dx + dy * dy) <= rSq then
                return true
            end
        end
    end
    return false
end

local function chooseFacingDir(cabin, x, y)
    if not IsoDirections then
        return nil
    end
    if y > cabin.y2 then
        return IsoDirections.E or IsoDirections.S
    elseif y < cabin.y1 then
        return IsoDirections.W or IsoDirections.N
    elseif x > cabin.x2 then
        return IsoDirections.S or IsoDirections.E
    end
    return IsoDirections.N or IsoDirections.W
end

local function evaluateCandidate(cell, cabin, x, y)
    local sq = cell:getGridSquare(x, y, 0)
    if not isOpenGroundSquare(sq) then
        return nil
    end
    if hasWallOrBlockingObject(sq) then
        return nil
    end

    local cornerTrees = 0
    local cardinalBlocked = false
    for dy = -1, 1 do
        for dx = -1, 1 do
            if dx ~= 0 or dy ~= 0 then
                local nsq = cell:getGridSquare(x + dx, y + dy, 0)
                if not nsq then
                    return nil
                end
                local isCardinal = (dx == 0 or dy == 0)
                if type(nsq.isOutside) == "function" and not nsq:isOutside() then
                    return nil
                end
                if isWaterSquare(nsq) then
                    return nil
                end
                if type(nsq.isSolid) == "function" and nsq:isSolid() then
                    if isCardinal then
                        return nil
                    end
                    cardinalBlocked = true
                end
                if type(nsq.isSolidTrans) == "function" and nsq:isSolidTrans() then
                    return nil
                end
                if hasWallOrBlockingObject(nsq) then
                    return nil
                end
                if type(nsq.HasTree) == "function" and nsq:HasTree() then
                    if isCardinal then
                        return nil
                    end
                    cornerTrees = cornerTrees + 1
                end
            end
        end
    end

    if cardinalBlocked or cornerTrees > 1 then
        return nil
    end

    local floorName = getFloorSpriteName(sq)
    local tier = 2
    if cornerTrees == 0 and isPreferredSurface(floorName) then
        tier = 1
    elseif cornerTrees > 0 then
        tier = 3
    end

    return {
        sq = sq,
        x = x,
        y = y,
        tier = tier,
        dir = chooseFacingDir(cabin, x, y),
    }
end

local function collectCandidates(cell, cabin)
    local tier1 = {}
    local tier2 = {}
    local tier3 = {}

    for margin = 2, 18 do
        local minX = cabin.x1 - margin
        local maxX = cabin.x2 + margin
        local minY = cabin.y1 - margin
        local maxY = cabin.y2 + margin

        local function consider(x, y)
            local c = evaluateCandidate(cell, cabin, x, y)
            if not c then
                return
            end
            c.dist = margin
            if c.tier == 1 then
                table.insert(tier1, c)
            elseif c.tier == 2 then
                table.insert(tier2, c)
            else
                table.insert(tier3, c)
            end
        end

        for x = minX, maxX do
            consider(x, minY)
            consider(x, maxY)
        end
        for y = minY + 1, maxY - 1 do
            consider(minX, y)
            consider(maxX, y)
        end

        if #tier1 >= 6 or (#tier1 + #tier2) >= 16 then
            break
        end
    end

    local candidates = {}
    for i = 1, #tier1 do table.insert(candidates, tier1[i]) end
    for i = 1, #tier2 do table.insert(candidates, tier2[i]) end
    for i = 1, #tier3 do table.insert(candidates, tier3[i]) end
    return candidates
end

local function getConditionRange()
    local opt = SandboxVars and SandboxVars.CarGeneralCondition or 3
    if opt == 1 then
        return 35, 65
    elseif opt == 2 then
        return 45, 75
    elseif opt == 4 then
        return 65, 92
    elseif opt == 5 then
        return 75, 100
    end
    return 55, 85
end

local function setItemCharge(item, value)
    if not item then
        return
    end
    local clamped = math.max(0.0, math.min(1.0, value))
    if type(item.setUsedDelta) == "function" then
        item:setUsedDelta(clamped)
    elseif type(item.setCurrentUsesFloat) == "function" then
        item:setCurrentUsesFloat(clamped)
    end
end

local function configureSpawnedATV(veh, spawnSq)
    if not veh then
        return
    end

    local minCond, maxCond = getConditionRange()
    if type(veh.getPartCount) == "function" and type(veh.getPartByIndex) == "function" then
        for i = 0, veh:getPartCount() - 1 do
            local part = veh:getPartByIndex(i)
            if part and type(part.getInventoryItem) == "function" and part:getInventoryItem() ~= nil then
                local cond = ZombRand and ZombRand(minCond, maxCond + 1) or maxCond
                if type(part.setCondition) == "function" then
                    part:setCondition(cond)
                end
                if type(veh.transmitPartCondition) == "function" then
                    veh:transmitPartCondition(part)
                end
            end
        end
    end

    local batPart = type(veh.getPartById) == "function" and veh:getPartById("Battery") or nil
    local batItem = batPart and batPart:getInventoryItem() or nil
    if batItem then
        local charge = 0.70
        if SandboxVars and SandboxVars.VehicleEasyUse then
            charge = 1.0
        elseif ZombRandFloat then
            charge = ZombRandFloat(0.45, 0.95)
        end
        setItemCharge(batItem, charge)
        if type(veh.transmitPartUsedDelta) == "function" then
            veh:transmitPartUsedDelta(batPart)
        end
    end

    local gasPart = type(veh.getPartById) == "function" and veh:getPartById("GasTank") or nil
    if gasPart and type(gasPart.setContainerContentAmount) == "function" then
        local capacity = (ATV4x4 and ATV4x4.GAS_TANK_CAPACITY) or 18
        if type(gasPart.getContainerCapacity) == "function" then
            local c = tonumber(gasPart:getContainerCapacity()) or 0
            if c > 0 then
                capacity = c
            end
        end
        local fuel = capacity * 0.50
        if SandboxVars and SandboxVars.VehicleEasyUse then
            fuel = capacity
        elseif ZombRandFloat then
            fuel = ZombRandFloat(capacity * 0.20, capacity * 0.70)
        end
        gasPart:setContainerContentAmount(fuel, false, true)
    end

    local spawnKey = (SandboxVars and SandboxVars.VehicleEasyUse) or (not ZombRand) or (ZombRand(100) < 80)
    if spawnKey and type(veh.createVehicleKey) == "function" then
        local key = veh:createVehicleKey()
        if key then
            local placed = false
            local rack = type(veh.getPartById) == "function" and veh:getPartById("FrontRack") or nil
            local rackCont = rack and type(rack.getItemContainer) == "function" and rack:getItemContainer() or nil
            if rackCont and type(rackCont.AddItem) == "function" then
                rackCont:AddItem(key)
                placed = true
            elseif type(veh.putKeyInIgnition) == "function" then
                veh:putKeyInIgnition(key)
                placed = true
            elseif spawnSq and type(spawnSq.AddWorldInventoryItem) == "function" then
                spawnSq:AddWorldInventoryItem(key, 0.5, 0.5, 0.0)
                placed = true
            end
            if not placed and type(veh.putKeyToContainer) == "function" then
                pcall(function() veh:putKeyToContainer(key) end)
            end
        end
    end

    if type(veh.updatePartStats) == "function" then
        veh:updatePartStats()
    end
    if ATV4x4 and type(ATV4x4.updateCargoVisuals) == "function" then
        ATV4x4.updateCargoVisuals(veh, true)
    end
end

local function trySpawnForCabin(entry)
    local cabin = entry.cabin
    if isCabinDone(cabin.id) then
        dequeueCabin(cabin.id)
        return
    end
    if not vehiclesEnabled() or not isKnoxCountryMap() then
        dequeueCabin(cabin.id)
        return
    end

    local cell = getCell and getCell() or nil
    if not cell or type(cell.getGridSquare) ~= "function" then
        return
    end

    if hasNearbyATV(cabin) then
        markCabinDone(cabin.id)
        dequeueCabin(cabin.id)
        return
    end

    local candidates = collectCandidates(cell, cabin)
    for _, cand in ipairs(candidates) do
        local veh = addVehicleDebug and addVehicleDebug(SCRIPT_NAME, cand.dir, -1, cand.sq) or nil
        if veh ~= nil and type(veh.getSquare) == "function" and veh:getSquare() ~= nil
            and type(veh.getChunk) == "function" and veh:getChunk() ~= nil then
            configureSpawnedATV(veh, cand.sq)
            markCabinDone(cabin.id)
            dequeueCabin(cabin.id)
            return
        end
    end

    entry.attempts = entry.attempts + 1
    if entry.attempts >= MAX_ATTEMPTS then
        dequeueCabin(cabin.id)
    end
end

local function onLoadGridsquare(sq)
    if not sq or type(sq.getZ) ~= "function" or sq:getZ() ~= 0 then
        return
    end
    local key = sq:getX() .. "," .. sq:getY()
    local cabin = TRIGGER_BY_KEY[key]
    if cabin then
        enqueueCabin(cabin)
    end
end

local function onGameStart()
    if not vehiclesEnabled() or not isKnoxCountryMap() then
        return
    end
    local cell = getCell and getCell() or nil
    if not cell or type(cell.getGridSquare) ~= "function" then
        return
    end
    for _, cabin in ipairs(CABIN_SITES) do
        if not isCabinDone(cabin.id) and cell:getGridSquare(cabin.x, cabin.y, 0) ~= nil then
            enqueueCabin(cabin)
        end
    end
end

local function onTick()
    if pendingCount == 0 then
        return
    end
    tickCounter = tickCounter + 1
    if tickCounter < THROTTLE_TICKS then
        return
    end
    tickCounter = 0

    local snapshot = {}
    for _, entry in pairs(pending) do
        table.insert(snapshot, entry)
    end
    for _, entry in ipairs(snapshot) do
        trySpawnForCabin(entry)
    end
end

if Events and Events.LoadGridsquare then
    Events.LoadGridsquare.Add(onLoadGridsquare)
end
if Events and Events.OnGameStart then
    Events.OnGameStart.Add(onGameStart)
end
if Events and Events.OnTick then
    Events.OnTick.Add(onTick)
end
