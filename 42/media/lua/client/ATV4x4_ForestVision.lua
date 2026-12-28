-- ATV4x4_ForestVision.lua
-- ATV-only forest navigation helper: while driving Base.ATV4x4, fades nearby
-- tree canopies and adds a crisp warm-amber outline to solid collision trunks.
-- Immediately restores all modified trees when exiting or switching vehicles.

ATV4x4 = ATV4x4 or {}
ATV4x4.SCRIPT_NAME = ATV4x4.SCRIPT_NAME or "Base.ATV4x4"
ATV4x4.FOREST_SCAN_RADIUS = 8
ATV4x4.FOREST_SCAN_RADIUS_SQ = 72.25
ATV4x4.FOREST_FORWARD_BIAS = 2.5
ATV4x4.FOREST_SOLID_ALPHA = 0.28
ATV4x4.FOREST_SAPLING_ALPHA = 0.50
ATV4x4.FOREST_OUTLINE_R = 0.95
ATV4x4.FOREST_OUTLINE_G = 0.72
ATV4x4.FOREST_OUTLINE_B = 0.25
ATV4x4.FOREST_OUTLINE_A = 0.50
ATV4x4.FOREST_MIN_STREET_TREES = 3

local trackedTrees = {}
local tickCounters = {}

local function isATV(vehicle)
    if type(ATV4x4.isATV) == "function" then
        return ATV4x4.isATV(vehicle)
    end
    return vehicle ~= nil and type(vehicle.getScriptName) == "function" and vehicle:getScriptName() == ATV4x4.SCRIPT_NAME
end

local function isVisionEnabled()
    if SandboxVars and SandboxVars.ATV4x4 and SandboxVars.ATV4x4.ForestTreeVisibility == false then
        return false
    end
    return true
end

local function restoreTree(tree, pIdx)
    if not tree then
        return
    end
    if type(tree.setOutlineHighlight) == "function" then
        tree:setOutlineHighlight(pIdx, false)
    end
    if type(tree.setTargetAlpha) == "function" then
        tree:setTargetAlpha(pIdx, 1.0)
    end
end

local function restorePlayerTrees(pIdx)
    local map = trackedTrees[pIdx]
    if not map then
        return
    end
    for tree in pairs(map) do
        restoreTree(tree, pIdx)
    end
    trackedTrees[pIdx] = nil
end

function ATV4x4.restoreAllForestTrees()
    for pIdx in pairs(trackedTrees) do
        restorePlayerTrees(pIdx)
    end
end

local function getForwardVector2D(vehicle)
    if not vehicle then
        return 0.0, 0.0
    end
    if Vector3f and type(Vector3f.new) == "function" and type(vehicle.getForwardVector) == "function" then
        local ok, vec = pcall(function()
            local v = Vector3f.new()
            vehicle:getForwardVector(v)
            return v
        end)
        if ok and vec then
            local okCoords, fx, fy = pcall(function()
                local vx = (type(vec.x) == "function" and vec:x()) or vec.x or 0
                local vz = (type(vec.z) == "function" and vec:z()) or vec.z or 0
                return vx, vz
            end)
            if okCoords and type(fx) == "number" and type(fy) == "number" then
                local len = math.sqrt(fx * fx + fy * fy)
                if len > 0.001 then
                    return fx / len, fy / len
                end
            end
        end
    end
    return 0.0, 0.0
end

local function isPavedStreetSquare(sq)
    if not sq or type(sq.getFloor) ~= "function" then
        return false
    end
    local floor = sq:getFloor()
    if not floor or type(floor.getSprite) ~= "function" then
        return false
    end
    local sprite = floor:getSprite()
    if not sprite or type(sprite.getName) ~= "function" then
        return false
    end
    local name = sprite:getName()
    if type(name) ~= "string" then
        return false
    end
    local lower = string.lower(name)
    return string.find(lower, "street", 1, true) ~= nil
        or string.find(lower, "asphalt", 1, true) ~= nil
        or string.find(lower, "road", 1, true) ~= nil
end

local function onPlayerUpdate(playerObj)
    if not playerObj then
        return
    end
    local pIdx = (type(playerObj.getPlayerNum) == "function" and playerObj:getPlayerNum()) or 0

    local vehicle = type(playerObj.getVehicle) == "function" and playerObj:getVehicle() or nil
    local drivingATV = isATV(vehicle) and (type(vehicle.getSeat) ~= "function" or vehicle:getSeat(playerObj) == 0)

    if not drivingATV or not isVisionEnabled() then
        if trackedTrees[pIdx] then
            restorePlayerTrees(pIdx)
        end
        tickCounters[pIdx] = 0
        return
    end

    local cnt = (tickCounters[pIdx] or 0) + 1
    if cnt < 3 and trackedTrees[pIdx] ~= nil then
        tickCounters[pIdx] = cnt
        return
    end
    tickCounters[pIdx] = 0

    local cell = getCell and getCell() or nil
    if not cell or type(cell.getGridSquare) ~= "function" then
        return
    end

    local fx, fy = getForwardVector2D(vehicle)
    local vx = math.floor(vehicle:getX())
    local vy = math.floor(vehicle:getY())
    local cx = math.floor(vehicle:getX() + fx * ATV4x4.FOREST_FORWARD_BIAS)
    local cy = math.floor(vehicle:getY() + fy * ATV4x4.FOREST_FORWARD_BIAS)
    local r = ATV4x4.FOREST_SCAN_RADIUS
    local r2 = ATV4x4.FOREST_SCAN_RADIUS_SQ

    local foundTrees = {}
    local solidCount = 0
    for dy = -r, r do
        for dx = -r, r do
            if (dx * dx + dy * dy) <= r2 then
                local sq = cell:getGridSquare(cx + dx, cy + dy, 0)
                local tree = (sq and type(sq.getTree) == "function") and sq:getTree() or nil
                if tree then
                    local size = (type(tree.getSize) == "function" and tonumber(tree:getSize())) or 2
                    local isSolidTree = size >= 2
                    if isSolidTree then
                        solidCount = solidCount + 1
                    end
                    foundTrees[#foundTrees + 1] = { tree = tree, isSolidTree = isSolidTree }
                end
            end
        end
    end

    local onStreet = isPavedStreetSquare(cell:getGridSquare(vx, vy, 0))
    local nextTracked = {}
    if not onStreet or solidCount >= ATV4x4.FOREST_MIN_STREET_TREES then
        for i = 1, #foundTrees do
            local entry = foundTrees[i]
            local tree = entry.tree
            local isSolidTree = entry.isSolidTree
            nextTracked[tree] = true
            local targetAlpha = isSolidTree and ATV4x4.FOREST_SOLID_ALPHA or ATV4x4.FOREST_SAPLING_ALPHA

            if type(tree.setAlphaAndTarget) == "function" then
                tree:setAlphaAndTarget(pIdx, targetAlpha)
            elseif type(tree.setTargetAlpha) == "function" then
                tree:setTargetAlpha(pIdx, targetAlpha)
            end

            if isSolidTree then
                if type(tree.setOutlineHighlight) == "function" then
                    tree:setOutlineHighlight(pIdx, true)
                end
                if type(tree.setOutlineHighlightCol) == "function" then
                    tree:setOutlineHighlightCol(
                        pIdx,
                        ATV4x4.FOREST_OUTLINE_R,
                        ATV4x4.FOREST_OUTLINE_G,
                        ATV4x4.FOREST_OUTLINE_B,
                        ATV4x4.FOREST_OUTLINE_A
                    )
                end
                if type(tree.setOutlineHlBlink) == "function" then
                    tree:setOutlineHlBlink(pIdx, false)
                end
            else
                if type(tree.setOutlineHighlight) == "function" then
                    tree:setOutlineHighlight(pIdx, false)
                end
            end
        end
    end

    local prevTracked = trackedTrees[pIdx]
    if prevTracked then
        for tree in pairs(prevTracked) do
            if not nextTracked[tree] then
                restoreTree(tree, pIdx)
            end
        end
    end
    trackedTrees[pIdx] = nextTracked
end

if Events and Events.OnPlayerUpdate then
    Events.OnPlayerUpdate.Add(onPlayerUpdate)
end
if Events and Events.OnMainMenuEnter then
    Events.OnMainMenuEnter.Add(ATV4x4.restoreAllForestTrees)
end

return ATV4x4
