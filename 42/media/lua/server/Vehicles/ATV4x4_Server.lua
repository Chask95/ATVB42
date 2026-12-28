-- ATV4x4_Server.lua
-- Server-side vehicle part initialization callbacks for Base.ATV4x4.

ATV4x4 = ATV4x4 or {}
ATV4x4.Create = ATV4x4.Create or {}
ATV4x4.Init = ATV4x4.Init or {}

ATV4x4.SCRIPT_NAME = "Base.ATV4x4"
ATV4x4.FRONT_RACK_CAPACITY = 15
ATV4x4.REAR_RACK_CAPACITY = 25
ATV4x4.GAS_TANK_CAPACITY = 18

local function ensurePartItemAndCapacity(part, capacity)
    if not part then
        return nil
    end
    local item = part:getInventoryItem()
    if not item and VehicleUtils and VehicleUtils.createPartInventoryItem then
        item = VehicleUtils.createPartInventoryItem(part)
    end
    if item and type(item.setMaxCapacity) == "function" then
        item:setMaxCapacity(capacity)
    end
    local container = type(part.getItemContainer) == "function" and part:getItemContainer() or nil
    if container and type(container.setCapacity) == "function" then
        container:setCapacity(capacity)
    end
    return item
end

function ATV4x4.Create.NoDoorPart(vehicle, part)
    if not part then
        return
    end
    part:setInventoryItem(nil)
    local door = type(part.getDoor) == "function" and part:getDoor() or nil
    if door then
        door:setOpen(false)
        door:setLocked(false)
        door:setLockBroken(false)
    end
    local window = type(part.getWindow) == "function" and part:getWindow() or nil
    if window then
        window:setOpen(true)
    end
end

ATV4x4.Init.NoDoorPart = ATV4x4.Create.NoDoorPart

function ATV4x4.Init.FrontRack(vehicle, part)
    ensurePartItemAndCapacity(part, ATV4x4.FRONT_RACK_CAPACITY)
end

function ATV4x4.Create.FrontRack(vehicle, part)
    if Vehicles and Vehicles.Create and Vehicles.Create.Default then
        Vehicles.Create.Default(vehicle, part)
    end
    ATV4x4.Init.FrontRack(vehicle, part)
end

function ATV4x4.Init.RearRack(vehicle, part)
    ensurePartItemAndCapacity(part, ATV4x4.REAR_RACK_CAPACITY)
    if type(ATV4x4.updateCargoVisuals) == "function" then
        ATV4x4.updateCargoVisuals(vehicle, true)
    end
end

function ATV4x4.Create.RearRack(vehicle, part)
    if Vehicles and Vehicles.Create and Vehicles.Create.Default then
        Vehicles.Create.Default(vehicle, part)
    end
    ATV4x4.Init.RearRack(vehicle, part)
end

function ATV4x4.Init.GasTank(vehicle, part)
    ensurePartItemAndCapacity(part, ATV4x4.GAS_TANK_CAPACITY)
    if part and type(part.getContainerContentAmount) == "function" and type(part.setContainerContentAmount) == "function" then
        local cur = tonumber(part:getContainerContentAmount()) or 0.0
        if cur > ATV4x4.GAS_TANK_CAPACITY then
            part:setContainerContentAmount(ATV4x4.GAS_TANK_CAPACITY, false, true)
        end
    end
end

function ATV4x4.Create.GasTank(vehicle, part)
    if Vehicles and Vehicles.Create and Vehicles.Create.GasTank then
        Vehicles.Create.GasTank(vehicle, part)
    end
    ATV4x4.Init.GasTank(vehicle, part)
end

local function createPreferredPartItem(part, fullType)
    if not part then
        return nil
    end

    local item = nil
    if type(instanceItem) == "function" then
        item = instanceItem(fullType)
    elseif InventoryItemFactory and type(InventoryItemFactory.CreateItem) == "function" then
        item = InventoryItemFactory.CreateItem(fullType)
    end

    if item then
        if type(part.setInventoryItem) == "function" then
            part:setInventoryItem(item)
        end
        if type(part.setRandomCondition) == "function" then
            part:setRandomCondition(item)
        end
        return item
    end

    if VehicleUtils and type(VehicleUtils.createPartInventoryItem) == "function" then
        return VehicleUtils.createPartInventoryItem(part)
    end
    return nil
end

function ATV4x4.Create.Tire(vehicle, part)
    if not part then
        return
    end
    createPreferredPartItem(part, "Base.ATVTire1")

    local cap = type(part.getContainerCapacity) == "function" and (tonumber(part:getContainerCapacity()) or 0) or 0
    if cap > 0 and type(part.setContainerContentAmount) == "function" then
        local pressure = cap
        if vehicle and type(vehicle.isGoodCar) == "function" and vehicle:isGoodCar() then
            pressure = ZombRand(cap / 1.5, cap)
        else
            pressure = ZombRand(cap - (cap / 3), cap)
        end
        part:setContainerContentAmount(pressure, false, true)
    end

    if vehicle and type(vehicle.setTireRemoved) == "function" and type(part.getWheelIndex) == "function" then
        vehicle:setTireRemoved(part:getWheelIndex(), part:getInventoryItem() == nil)
    end
end

function ATV4x4.Create.Suspension(vehicle, part)
    if not part then
        return
    end
    createPreferredPartItem(part, "Base.ATVSuspension1")
end

return ATV4x4
