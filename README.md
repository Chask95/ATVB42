# 4x4 Utility ATV (`ATVB42`)

Project Zomboid Build 42 mod adding an open-air 2-seater 4x4 utility ATV (`Base.ATV4x4`) with custom procedural 3D meshes, DirectX `.x` straddle animations, progressive rear cargo visuals, and forest-driving visibility assistance.

## Problem & Purpose

Project Zomboid's vanilla vehicle roster lacks a nimble, open-air off-road utility vehicle with readable forest navigation and reproducible open-source asset generation. `ATVB42` solves both gameplay variety and modding maintainability by generating its FBX meshes, textures, and DirectX `.x` straddle animations procedurally using only the Python 3 standard library.

## Architecture / Stack

- **Runtime:** Project Zomboid Build 42 (Lua / Kahlua2, XML AnimSets, FBX meshes, DirectX `.x` animations, PNG textures)
- **Asset Pipeline:** Pure Python 3 standard library (`tools/build_atv4x4_assets.py`, `tools/build_atv4x4_anims.py`)
- **Features:**
  - **Custom 3D ATV & Straddle Animations**: Open-air 2-seater (`seats = 2`) with wide knobby off-road tires, 5 matte utility skins (olive, red, tan, blue, and black), mechanic UI overlays, and custom seated, aim, shove, enter, exit, and seat-switch AnimSets driven by `Bob_ATV4x4_Driver.x` and `Bob_ATV4x4_Passenger.x`.
  - **Off-Road Tuning & Racks**: Lightweight frame (`mass = 360`, `engineForce = 1280`, `maxSpeed = 48.0`, `offRoadEfficiency = 1.95`) with front and rear steel cargo racks (`FrontRack`, `RearRack`), 3 progressive rear cargo visual stages, and light trailer towing (`trailer` and `trailerfront` attachments).
  - **Forest Navigation Aid**: While driving `Base.ATV4x4`, fades nearby tree canopies and outlines solid collision trunks to keep dense woods readable. Controlled by the `ATV4x4.ForestTreeVisibility` sandbox option; all modified trees restore immediately when exiting or switching vehicles.
  - **Non-Destructive Spawns**: Adds `Base.ATV4x4` to farm, ranger, trailer park, junkyard, McCoy, parking stall, rural, camping, and mechanic vehicle zones without overwriting spawn tables from other mods, plus optional guaranteed cabin spawns via the `ATV4x4.GuaranteedCabinSpawns` sandbox option.

## Quickstart

### Install the Mod
1. Copy the repository folder into your Project Zomboid Build 42 mods directory (`~/Zomboid/mods/ATVB42` on Linux/SteamOS or `%USERPROFILE%\Zomboid\mods\ATVB42` on Windows).
2. Enable **`ATVB42`** in the **Mods** menu (and optionally tune `ATV42` sandbox options when starting a new save).

### Regenerate Assets (Optional)
Both generator scripts use the Python 3 standard library only:
```bash
python3 tools/build_atv4x4_assets.py
python3 tools/build_atv4x4_anims.py --pz-dir <path/to/ProjectZomboid/projectzomboid>
```
- `build_atv4x4_assets.py` outputs FBX vehicle, wheel, and cargo stage meshes (`42/media/models_X/vehicles/`) and RGBA PNG textures (`vehicle_atv4x4_*`, poster, icon).
- `build_atv4x4_anims.py` reads vanilla `Bob_IdleDriving.x` and `Bob_SatChair.x` skeletons and writes `Bob_ATV4x4_Driver.x` and `Bob_ATV4x4_Passenger.x` using row-vector matrix and quaternion math.

## Usage / Output

In normal gameplay, locate `Base.ATV4x4` across rural, farm, ranger, camping, and junkyard vehicle zones (or enable guaranteed cabin spawns in sandbox settings).

With `-debug` enabled (or appropriate admin capabilities on multiplayer servers):
- Right-click the ground → `Spawn Ready ATV Here`
- Right-click the ground → `Spawn Half-Tank ATV + Gas Can`
- Right-click the ground → `Teleport to Cabin`
- Chat/admin command: `/addvehicle Base.ATV4x4`
