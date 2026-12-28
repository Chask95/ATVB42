-- ATV4x4_CargoVisuals.lua
-- Client logic for Base.ATV4x4: progressive rear rack cargo meshes,
-- open-air rider animation variables, heater guards, and mechanics overlay.

require "Vehicles/TimedActions/ISEnterVehicle"
require "Vehicles/TimedActions/ISExitVehicle"
require "Vehicles/TimedActions/ISSwitchVehicleSeat"
require "Vehicles/ISUI/ISVehicleMenu"
pcall(require, "Vehicles/ISUI/ISVehicleDashboard")
pcall(require, "TimedActions/ISInventoryTransferAction")
pcall(require, "ISUI/ISButtonPrompt")

ATV4x4 = ATV4x4 or {}
ATV4x4.SCRIPT_NAME = ATV4x4.SCRIPT_NAME or "Base.ATV4x4"
ATV4x4.FRONT_RACK_CAPACITY = ATV4x4.FRONT_RACK_CAPACITY or 15
ATV4x4.REAR_RACK_CAPACITY = ATV4x4.REAR_RACK_CAPACITY or 25
ATV4x4.PASSENGER_BASE_WEIGHT = ATV4x4.PASSENGER_BASE_WEIGHT or 10.0
ATV4x4.GAS_TANK_CAPACITY = ATV4x4.GAS_TANK_CAPACITY or 18
ATV4x4.CARGO_MODELS = { "CargoStage1", "CargoStage2", "CargoStage3" }
ATV4x4._cargoStageCache = ATV4x4._cargoStageCache or {}

function ATV4x4.isATV(vehicle)
    if not vehicle or type(vehicle.getScriptName) ~= "function" then
        return false
    end
    return vehicle:getScriptName() == ATV4x4.SCRIPT_NAME
end

function ATV4x4.resolvePreferredEntrySeat(playerObj, vehicle, requestedSeat)
    if not ATV4x4.isATV(vehicle) then
        return requestedSeat
    end
    if requestedSeat ~= 0 then
        local installed = (type(vehicle.isSeatInstalled) ~= "function") or vehicle:isSeatInstalled(0)
        local occupied = (type(vehicle.isSeatOccupied) == "function") and vehicle:isSeatOccupied(0)
        local blocked = (type(vehicle.isEnterBlocked) == "function") and vehicle:isEnterBlocked(playerObj, 0)
        if installed and not occupied and not blocked then
            return 0
        end
    end
    return requestedSeat
end

function ATV4x4.getPassengerRackWeight(character)
    if not character then
        return 0.0
    end
    local invWeight = 0.0
    if type(character.getInventoryWeight) == "function" then
        invWeight = tonumber(character:getInventoryWeight()) or 0.0
    end
    return ATV4x4.PASSENGER_BASE_WEIGHT + invWeight
end

function ATV4x4.canSitOnRearRack(vehicle, character)
    if not ATV4x4.isATV(vehicle) or type(vehicle.getPartById) ~= "function" then
        return true
    end
    local part = vehicle:getPartById("RearRack")
    local container = part and type(part.getItemContainer) == "function" and part:getItemContainer() or nil
    local curWeight = container and (tonumber(container:getContentsWeight()) or 0.0) or 0.0
    local riderLoad = ATV4x4.getPassengerRackWeight(character)
    return (curWeight + riderLoad) <= (ATV4x4.REAR_RACK_CAPACITY + 0.01)
end

function ATV4x4.syncRearRackPassengerLoad(vehicle)
    if not ATV4x4.isATV(vehicle) or type(vehicle.getPartById) ~= "function" then
        return false
    end
    local part = vehicle:getPartById("RearRack")
    if not part then
        return false
    end

    local passenger = type(vehicle.getCharacter) == "function" and vehicle:getCharacter(1) or nil
    local hasPassenger = passenger ~= nil
    local targetCap = ATV4x4.REAR_RACK_CAPACITY
    if hasPassenger then
        local riderLoad = ATV4x4.getPassengerRackWeight(passenger)
        targetCap = math.max(0, math.floor(ATV4x4.REAR_RACK_CAPACITY - riderLoad))
    end

    local container = type(part.getItemContainer) == "function" and part:getItemContainer() or nil
    if container and type(container.setCapacity) == "function" then
        local curCap = type(container.getCapacity) == "function" and tonumber(container:getCapacity()) or nil
        if curCap ~= targetCap then
            container:setCapacity(targetCap)
        end
    end

    local item = type(part.getInventoryItem) == "function" and part:getInventoryItem() or nil
    if item and type(item.setMaxCapacity) == "function" then
        local curMax = type(item.getMaxCapacity) == "function" and tonumber(item:getMaxCapacity()) or nil
        if curMax ~= targetCap then
            item:setMaxCapacity(targetCap)
        end
    end

    return hasPassenger
end

function ATV4x4.updateCargoVisuals(vehicle, force)
    if not ATV4x4.isATV(vehicle) or type(vehicle.getPartById) ~= "function" then
        return
    end
    local part = vehicle:getPartById("RearRack")
    if not part or type(part.setModelVisible) ~= "function" then
        return
    end

    local hasPassenger = ATV4x4.syncRearRackPassengerLoad(vehicle)

    local container = type(part.getItemContainer) == "function" and part:getItemContainer() or nil
    local weight = container and (tonumber(container:getContentsWeight()) or 0.0) or 0.0
    local physicalCap = ATV4x4.REAR_RACK_CAPACITY

    local stage = 0
    if weight > 0.001 then
        local ratio = weight / physicalCap
        if ratio <= 0.33 then
            stage = 1
        elseif ratio <= 0.66 then
            stage = 2
        else
            stage = 3
        end
    end

    if hasPassenger then
        stage = 0
    end

    local vid = (type(vehicle.getId) == "function" and vehicle:getId()) or vehicle
    if not force and ATV4x4._cargoStageCache[vid] == stage then
        return
    end
    ATV4x4._cargoStageCache[vid] = stage

    for i, modelName in ipairs(ATV4x4.CARGO_MODELS) do
        part:setModelVisible(modelName, i == stage)
    end
end

function ATV4x4.prepareReadyToDrive(vehicle, playerObj)
    if not ATV4x4.isATV(vehicle) then
        return
    end

    local enginePart = vehicle:getPartById("Engine")
    if enginePart then
        enginePart:setCondition(100)
    end

    local batPart = vehicle:getPartById("Battery")
    if batPart then
        if not batPart:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
            VehicleUtils.createPartInventoryItem(batPart)
        end
        batPart:setCondition(100)
        local batItem = batPart:getInventoryItem()
        if batItem then
            if type(batItem.setCurrentUsesFloat) == "function" then
                batItem:setCurrentUsesFloat(1.0)
            elseif type(batItem.setUsedDelta) == "function" then
                batItem:setUsedDelta(1.0)
            end
        end
    end

    local gasPart = vehicle:getPartById("GasTank")
    if gasPart then
        if not gasPart:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
            VehicleUtils.createPartInventoryItem(gasPart)
        end
        gasPart:setCondition(100)
        gasPart:setContainerContentAmount(ATV4x4.GAS_TANK_CAPACITY, false, true)
    end

    local mufflerPart = vehicle:getPartById("Muffler")
    if mufflerPart then
        if not mufflerPart:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
            VehicleUtils.createPartInventoryItem(mufflerPart)
        end
        mufflerPart:setCondition(100)
    end

    for _, rackCfg in ipairs({
        { id = "FrontRack", cap = ATV4x4.FRONT_RACK_CAPACITY },
        { id = "RearRack", cap = ATV4x4.REAR_RACK_CAPACITY },
    }) do
        local rackPart = vehicle:getPartById(rackCfg.id)
        if rackPart then
            if not rackPart:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
                VehicleUtils.createPartInventoryItem(rackPart)
            end
            rackPart:setCondition(100)
            local rackItem = rackPart:getInventoryItem()
            if rackItem and type(rackItem.setMaxCapacity) == "function" then
                rackItem:setMaxCapacity(rackCfg.cap)
            end
            local rackCont = type(rackPart.getItemContainer) == "function" and rackPart:getItemContainer() or nil
            if rackCont and type(rackCont.setCapacity) == "function" then
                rackCont:setCapacity(rackCfg.cap)
            end
        end
    end

    for _, tireId in ipairs({ "TireFrontLeft", "TireFrontRight", "TireRearLeft", "TireRearRight" }) do
        local tirePart = vehicle:getPartById(tireId)
        if tirePart then
            if not tirePart:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
                VehicleUtils.createPartInventoryItem(tirePart)
            end
            tirePart:setCondition(100)
            tirePart:setContainerContentAmount(tirePart:getContainerCapacity(), false, true)
            if tirePart.getWheelIndex and vehicle.setTireRemoved then
                vehicle:setTireRemoved(tirePart:getWheelIndex(), false)
            end
        end
    end

    for _, brakeId in ipairs({ "BrakeFrontLeft", "BrakeFrontRight", "BrakeRearLeft", "BrakeRearRight" }) do
        local part = vehicle:getPartById(brakeId)
        if part then
            if not part:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
                VehicleUtils.createPartInventoryItem(part)
            end
            part:setCondition(100)
        end
    end

    for _, suspId in ipairs({ "SuspensionFrontLeft", "SuspensionFrontRight", "SuspensionRearLeft", "SuspensionRearRight" }) do
        local part = vehicle:getPartById(suspId)
        if part then
            if not part:getInventoryItem() and VehicleUtils and VehicleUtils.createPartInventoryItem then
                VehicleUtils.createPartInventoryItem(part)
            end
            part:setCondition(100)
        end
    end

    ATV4x4.updateCargoVisuals(vehicle, true)

    if type(vehicle.setLocked) == "function" then
        vehicle:setLocked(false)
    end
    if playerObj and type(vehicle.createVehicleKey) == "function" and type(playerObj.getInventory) == "function" then
        local key = vehicle:createVehicleKey()
        local inv = playerObj:getInventory()
        if key and inv and type(inv.AddItem) == "function" then
            inv:AddItem(key)
        end
    end
end

local function setSeatAnimVars(character, seat)
    if not character or type(character.setVariable) ~= "function" then
        return
    end
    local isDriver = (seat == 0)
    character:setVariable("ATV4x4Seated", true)
    character:setVariable("ATV4x4Driver", isDriver)
    character:setVariable("ATV4x4Passenger", not isDriver)
    character:setVariable("ATV4x4SeatSide", isDriver and "Left" or "Right")
end

local function clearSeatAnimVars(character)
    if not character or type(character.clearVariable) ~= "function" then
        return
    end
    if type(character.getVariableBoolean) == "function" then
        if character:getVariableBoolean("ATV4x4Seated") then
            character:clearVariable("ATV4x4Seated")
        end
        if character:getVariableBoolean("ATV4x4Driver") then
            character:clearVariable("ATV4x4Driver")
        end
        if character:getVariableBoolean("ATV4x4Passenger") then
            character:clearVariable("ATV4x4Passenger")
        end
    end
    if type(character.getVariableString) == "function" then
        local side = character:getVariableString("ATV4x4SeatSide")
        if side and side ~= "" then
            character:clearVariable("ATV4x4SeatSide")
        end
    end
end

local function setVehicleSeatPos(vehicle, character, seat, posId)
    if not vehicle or not character or not seat or seat < 0 then
        return
    end
    vehicle:setCharacterPosition(character, seat, posId)
    if type(vehicle.transmitCharacterPosition) == "function" then
        vehicle:transmitCharacterPosition(seat, posId)
    end
end

if ISEnterVehicle and not ISEnterVehicle._atv4x4Hooked then
    ISEnterVehicle._atv4x4Hooked = true
    local originalEnterStart = ISEnterVehicle.start
    local originalEnterStop = ISEnterVehicle.stop
    local originalEnterPerform = ISEnterVehicle.perform

    function ISEnterVehicle:start()
        if ATV4x4.isATV(self.vehicle) and self.seat == 1 and not ATV4x4.canSitOnRearRack(self.vehicle, self.character) then
            if self.character and type(self.character.Say) == "function" then
                self.character:Say("The rear rack is too loaded to sit on.")
            end
            if type(self.forceStop) == "function" then
                self:forceStop()
            end
            return
        end
        local result = originalEnterStart(self)
        if ATV4x4.isATV(self.vehicle) then
            setSeatAnimVars(self.character, self.seat)
            setVehicleSeatPos(self.vehicle, self.character, self.seat, "seatstep")
        end
        return result
    end

    function ISEnterVehicle:stop()
        local result = originalEnterStop(self)
        if ATV4x4.isATV(self.vehicle) then
            clearSeatAnimVars(self.character)
        end
        return result
    end

    function ISEnterVehicle:perform()
        if ATV4x4.isATV(self.vehicle) then
            setSeatAnimVars(self.character, self.seat)
        end
        local result = originalEnterPerform(self)
        if ATV4x4.isATV(self.vehicle) then
            ATV4x4.updateCargoVisuals(self.vehicle, true)
        end
        return result
    end
end

if ISExitVehicle and not ISExitVehicle._atv4x4Hooked then
    ISExitVehicle._atv4x4Hooked = true
    local originalExitStart = ISExitVehicle.start
    local originalExitStop = ISExitVehicle.stop
    local originalExitPerform = ISExitVehicle.perform

    function ISExitVehicle:start()
        local result = originalExitStart(self)
        local vehicle = self.character and self.character:getVehicle() or nil
        if ATV4x4.isATV(vehicle) then
            local seat = vehicle:getSeat(self.character)
            if seat and seat >= 0 then
                setSeatAnimVars(self.character, seat)
                setVehicleSeatPos(vehicle, self.character, seat, "seatstep")
            end
        end
        return result
    end

    function ISExitVehicle:stop()
        local vehicle = self.character and self.character:getVehicle() or nil
        local seat = (vehicle and vehicle.getSeat and self.character) and vehicle:getSeat(self.character) or -1
        local result = originalExitStop(self)
        if ATV4x4.isATV(vehicle) and seat and seat >= 0 and self.character and self.character:getVehicle() == vehicle then
            setVehicleSeatPos(vehicle, self.character, seat, "inside")
        end
        return result
    end

    function ISExitVehicle:perform()
        local vehicle = self.character and self.character:getVehicle() or nil
        local wasATV = ATV4x4.isATV(vehicle)
        local result = originalExitPerform(self)
        if wasATV then
            clearSeatAnimVars(self.character)
            ATV4x4.updateCargoVisuals(vehicle, true)
        end
        return result
    end
end

if ISSwitchVehicleSeat and not ISSwitchVehicleSeat._atv4x4Hooked then
    ISSwitchVehicleSeat._atv4x4Hooked = true
    local originalSwitchStart = ISSwitchVehicleSeat.start
    local originalSwitchStop = ISSwitchVehicleSeat.stop
    local originalSwitchPerform = ISSwitchVehicleSeat.perform

    function ISSwitchVehicleSeat:start()
        local vehicle = self.character and self.character:getVehicle() or nil
        if ATV4x4.isATV(vehicle) and self.seatTo == 1 and not ATV4x4.canSitOnRearRack(vehicle, self.character) then
            if self.character and type(self.character.Say) == "function" then
                self.character:Say("The rear rack is too loaded to sit on.")
            end
            if type(self.forceStop) == "function" then
                self:forceStop()
            end
            return
        end
        local result = originalSwitchStart(self)
        if ATV4x4.isATV(vehicle) then
            local seat = vehicle:getSeat(self.character)
            if seat and seat >= 0 then
                setSeatAnimVars(self.character, seat)
                setVehicleSeatPos(vehicle, self.character, seat, "seatbase")
            end
        end
        return result
    end

    function ISSwitchVehicleSeat:stop()
        local vehicle = self.character and self.character:getVehicle() or nil
        local seat = (vehicle and vehicle.getSeat and self.character) and vehicle:getSeat(self.character) or -1
        local result = originalSwitchStop(self)
        if ATV4x4.isATV(vehicle) and seat and seat >= 0 and self.character and self.character:getVehicle() == vehicle then
            setVehicleSeatPos(vehicle, self.character, seat, "inside")
        end
        return result
    end

    function ISSwitchVehicleSeat:perform()
        local vehicle = self.character and self.character:getVehicle() or nil
        if ATV4x4.isATV(vehicle) then
            setSeatAnimVars(self.character, self.seatTo)
        end
        local result = originalSwitchPerform(self)
        if ATV4x4.isATV(vehicle) then
            ATV4x4.updateCargoVisuals(vehicle, true)
        end
        return result
    end
end

if ISInventoryTransferAction and ISInventoryTransferAction.perform and not ISInventoryTransferAction._atv4x4Hooked then
    ISInventoryTransferAction._atv4x4Hooked = true
    local originalTransferPerform = ISInventoryTransferAction.perform

    function ISInventoryTransferAction:perform()
        local result = originalTransferPerform(self)
        local srcParent = self.srcContainer and type(self.srcContainer.getParent) == "function" and self.srcContainer:getParent() or nil
        if ATV4x4.isATV(srcParent) then
            ATV4x4.updateCargoVisuals(srcParent, false)
        end
        local destParent = self.destContainer and type(self.destContainer.getParent) == "function" and self.destContainer:getParent() or nil
        if destParent ~= srcParent and ATV4x4.isATV(destParent) then
            ATV4x4.updateCargoVisuals(destParent, false)
        end
        return result
    end
end

if ISVehicleMenu and ISVehicleMenu.onEnter and not ISVehicleMenu._atv4x4EnterHooked then
    ISVehicleMenu._atv4x4EnterHooked = true
    local originalOnEnter = ISVehicleMenu.onEnter

    function ISVehicleMenu.onEnter(playerObj, vehicle, seat)
        seat = ATV4x4.resolvePreferredEntrySeat(playerObj, vehicle, seat)
        return originalOnEnter(playerObj, vehicle, seat)
    end
end

if ISVehicleMenu and ISVehicleMenu.showRadialMenu and not ISVehicleMenu._atv4x4RadialHooked then
    ISVehicleMenu._atv4x4RadialHooked = true
    local originalShowRadialMenu = ISVehicleMenu.showRadialMenu

    function ISVehicleMenu.showRadialMenu(playerObj)
        local vehicle = playerObj and type(playerObj.getVehicle) == "function" and playerObj:getVehicle() or nil
        if not ATV4x4.isATV(vehicle) or type(getPlayerRadialMenu) ~= "function" then
            return originalShowRadialMenu(playerObj)
        end

        local pNum = (type(playerObj.getPlayerNum) == "function" and playerObj:getPlayerNum()) or 0
        local menu = getPlayerRadialMenu(pNum)
        if not menu or type(menu.addSlice) ~= "function" then
            return originalShowRadialMenu(playerObj)
        end

        local lockLabel = (type(getText) == "function" and getText("ContextMenu_Lock_Doors")) or "ContextMenu_Lock_Doors"
        local unlockLabel = (type(getText) == "function" and getText("ContextMenu_Unlock_Doors")) or "ContextMenu_Unlock_Doors"
        local origAddSlice = menu.addSlice

        menu.addSlice = function(self, text, texture, command, arg1, arg2, arg3, arg4, arg5, arg6)
            if text == lockLabel or text == unlockLabel then
                return
            end
            return origAddSlice(self, text, texture, command, arg1, arg2, arg3, arg4, arg5, arg6)
        end

        local ok, res = pcall(originalShowRadialMenu, playerObj)
        menu.addSlice = origAddSlice
        if not ok then
            error(res)
        end
        return res
    end
end

if ISVehicleMenu and ISVehicleMenu.onToggleHeater and not ISVehicleMenu._atv4x4HeaterHooked then
    ISVehicleMenu._atv4x4HeaterHooked = true
    local originalOnToggleHeater = ISVehicleMenu.onToggleHeater

    function ISVehicleMenu.onToggleHeater(playerObj)
        local vehicle = playerObj and playerObj:getVehicle() or nil
        if ATV4x4.isATV(vehicle) and not (type(vehicle.getHeater) == "function" and vehicle:getHeater()) then
            return
        end
        return originalOnToggleHeater(playerObj)
    end
end

if ISVehicleDashboard and ISVehicleDashboard.prerender and not ISVehicleDashboard._atv4x4Hooked then
    ISVehicleDashboard._atv4x4Hooked = true
    local originalDashPrerender = ISVehicleDashboard.prerender

    function ISVehicleDashboard:prerender()
        local result = originalDashPrerender(self)
        if self.heaterTex and self.vehicle then
            if ATV4x4.isATV(self.vehicle) and not self.vehicle:getPartById("Heater") then
                self.heaterTex:setVisible(false)
                self._atv4x4HidHeater = true
            elseif self._atv4x4HidHeater then
                self.heaterTex:setVisible(true)
                self._atv4x4HidHeater = false
            end
        end
        return result
    end
end

if ISButtonPrompt and ISButtonPrompt.testInteractButtonAction and not ISButtonPrompt._atv4x4Hooked then
    ISButtonPrompt._atv4x4Hooked = true
    local originalTestInteractButtonAction = ISButtonPrompt.testInteractButtonAction

    function ISButtonPrompt:testInteractButtonAction(dir)
        local result = originalTestInteractButtonAction(self, dir)
        if self.aPrompt ~= nil then
            return result
        end

        local playerObj = getSpecificPlayer(self.player)
        local vehicle = playerObj and playerObj:getUseableVehicle() or nil
        if not ATV4x4.isATV(vehicle) then
            return result
        end

        local part = vehicle:getUseablePart(playerObj)
        if not part or not part:getDoor() then
            return result
        end

        local seatForDoor = -1
        for seat = 0, vehicle:getMaxPassengers() - 1 do
            if vehicle:getPassengerDoor(seat) == part then
                seatForDoor = seat
                break
            end
            if vehicle.getPassengerDoor2 and vehicle:getPassengerDoor2(seat) == part then
                seatForDoor = seat
                break
            end
        end

        if seatForDoor ~= -1 then
            local targetSeat = ATV4x4.resolvePreferredEntrySeat(playerObj, vehicle, seatForDoor)
            self:setButtonBindingPrompt(
                CharacterJoypadButtonBinding.Interact,
                getText("IGUI_EnterVehicle"),
                self.cmdEnterVehicle,
                vehicle,
                targetSeat
            )
        end

        return result
    end
end

local function registerMechanicsOverlay()
    if not ISCarMechanicsOverlay or not ISCarMechanicsOverlay.CarList then
        return
    end

    local hiddenPart = { multipleImg = true, img = {}, vehicles = {} }
    ISCarMechanicsOverlay.CarList[ATV4x4.SCRIPT_NAME] = {
        imgPrefix = "atv4x4_",
        x = 10,
        y = 0,
        PartList = {
            DoorFrontLeft = hiddenPart,
            DoorRearLeft = hiddenPart,
            WindowFrontLeft = hiddenPart,
            WindowRearLeft = hiddenPart,
        },
    }

    if ISCarMechanicsOverlay.PartList then
        ISCarMechanicsOverlay.PartList["FrontRack"] = ISCarMechanicsOverlay.PartList["FrontRack"] or {
            img = "front_rack",
            vehicles = {},
        }
        ISCarMechanicsOverlay.PartList["FrontRack"].vehicles = ISCarMechanicsOverlay.PartList["FrontRack"].vehicles or {}
        ISCarMechanicsOverlay.PartList["FrontRack"].vehicles["atv4x4_"] = { x = 100, y = 178, x2 = 184, y2 = 214 }

        ISCarMechanicsOverlay.PartList["RearRack"] = ISCarMechanicsOverlay.PartList["RearRack"] or {
            img = "rear_rack",
            vehicles = {},
        }
        ISCarMechanicsOverlay.PartList["RearRack"].vehicles = ISCarMechanicsOverlay.PartList["RearRack"].vehicles or {}
        ISCarMechanicsOverlay.PartList["RearRack"].vehicles["atv4x4_"] = { x = 98, y = 368, x2 = 186, y2 = 414 }

        local wheelBoxes = {
            TireFrontLeft  = { x = 76,  y = 185, x2 = 98,  y2 = 248 },
            TireFrontRight = { x = 186, y = 185, x2 = 208, y2 = 248 },
            TireRearLeft   = { x = 76,  y = 355, x2 = 98,  y2 = 418 },
            TireRearRight  = { x = 186, y = 355, x2 = 208, y2 = 418 },
            HeadlightLeft  = { x = 126, y = 215, x2 = 140, y2 = 230 },
            HeadlightRight = { x = 144, y = 215, x2 = 158, y2 = 230 },
        }
        for partId, box in pairs(wheelBoxes) do
            local entry = ISCarMechanicsOverlay.PartList[partId]
            if entry then
                entry.vehicles = entry.vehicles or {}
                entry.vehicles["atv4x4_"] = box
            end
        end
    end
end

local cargoSyncCounter = {}

local function onPlayerUpdate(playerObj)
    if not playerObj then
        return
    end

    local pkey = (type(playerObj.getPlayerNum) == "function" and playerObj:getPlayerNum()) or 0
    local cnt = (cargoSyncCounter[pkey] or 0) + 1
    if cnt >= 20 then
        cnt = 0
        local cell = getCell and getCell() or nil
        local vehicles = (cell and type(cell.getVehicles) == "function") and cell:getVehicles() or nil
        if vehicles then
            if type(vehicles.iterator) == "function" then
                local it = vehicles:iterator()
                while it and it:hasNext() do
                    local v = it:next()
                    if ATV4x4.isATV(v) then
                        ATV4x4.updateCargoVisuals(v, false)
                    end
                end
            elseif type(vehicles.size) == "function" and type(vehicles.get) == "function" then
                for i = 0, vehicles:size() - 1 do
                    local v = vehicles:get(i)
                    if ATV4x4.isATV(v) then
                        ATV4x4.updateCargoVisuals(v, false)
                    end
                end
            end
        end
    end
    cargoSyncCounter[pkey] = cnt

    local vehicle = playerObj:getVehicle()
    if not ATV4x4.isATV(vehicle) then
        clearSeatAnimVars(playerObj)
        return
    end

    local seat = type(vehicle.getSeat) == "function" and vehicle:getSeat(playerObj) or 0
    setSeatAnimVars(playerObj, seat)

    if cnt == 0 then
        ATV4x4.updateCargoVisuals(vehicle, false)
    end

    -- Keep hidden side doors/windows uninstalled and open so zombies can reach in.
    for _, doorId in ipairs({ "DoorFrontLeft", "DoorRearLeft" }) do
        local doorPart = vehicle:getPartById(doorId)
        if doorPart then
            if doorPart:getInventoryItem() then
                doorPart:setInventoryItem(nil)
            end
            if doorPart:getDoor() and doorPart:getDoor():isLocked() then
                doorPart:getDoor():setLocked(false)
            end
        end
    end
    for _, winId in ipairs({ "WindowFrontLeft", "WindowRearLeft" }) do
        local winPart = vehicle:getPartById(winId)
        if winPart then
            if winPart:getInventoryItem() then
                winPart:setInventoryItem(nil)
            end
            if winPart:getWindow() and not winPart:getWindow():isOpen() then
                winPart:getWindow():setOpen(true)
            end
        end
    end
end

if Events and Events.OnGameBoot then
    Events.OnGameBoot.Add(registerMechanicsOverlay)
end
if Events and Events.OnGameStart then
    Events.OnGameStart.Add(registerMechanicsOverlay)
end
if Events and Events.OnPlayerUpdate then
    Events.OnPlayerUpdate.Add(onPlayerUpdate)
end

return ATV4x4
