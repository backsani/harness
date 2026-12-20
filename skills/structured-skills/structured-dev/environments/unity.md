# Unity

- id: unity
- 적용 버전: -

## Detection
- `ProjectSettings/ProjectVersion.txt`, `Assets/`, `Packages/manifest.json` at the project root
- Unity MCP tools in the session (supporting signal only)

## Facts to read
- `ProjectSettings/ProjectVersion.txt`: Unity version
- `Packages/manifest.json`: installed packages (render pipeline, Input System, UniTask, DI containers, test framework)
- `Assets/`: existing folders, scripts, scenes, prefabs

## Design topics
- Topic 1 becomes: genre, core game loop, target platforms, scale (prototype / small release / long-term live)
- Render pipeline (Built-in / URP / HDRP)
- Architecture pattern (MVC/MVP, ScriptableObject-driven, manager singletons, component-based, ECS/DOTS)
- Dependency management (direct references / singleton / service locator / VContainer or Zenject → LifetimeScope per scene or one root?)
- Scene composition and transitions (bootstrap scene, additive loading, Addressables)
- Data: static game data (ScriptableObject / JSON / CSV), save data (format, location, encryption)
- UI (UGUI / UI Toolkit), UI architecture
- Input (Input System / legacy Input Manager), rebinding
- Async (coroutines / UniTask / async-await)
- asmdef split
- Forbidden APIs (e.g. `FindObjectOfType`)
- Testing (none / EditMode / PlayMode)
- Prefab folder layout and prefab conventions (variants, nested prefabs)

## Structure terms
- module = asmdef
- data asset = ScriptableObject
- entry point = Bootstrap scene and its bootstrap objects
- `Project_Structure.md` and `Docs/` go at the project root next to `Assets/`, never inside `Assets/`

## Never edit by hand
- `.meta` files: never create or edit them. Unity generates them.
- `.unity` and `.prefab` files: never edit them as text.

## Tool-only operations
- Scenes, GameObjects, components, Inspector references and prefabs go through Unity MCP tools. Do not depend on any specific MCP's tool names; use whatever Unity MCP tools exist.
- If Unity MCP is unavailable: finish the code part and list the editor steps for the user.

## Work rules
- Prefab-first. Work on objects as prefabs:
  - New object: create it as a prefab asset in the folder the structure says prefabs go, then place an instance in the scene. Do not create objects directly in a scene and leave them there.
  - A scene holds prefab instances plus only the wiring that belongs to that scene.
  - Changing an existing object: edit the prefab asset, not the scene instance. Keep scene overrides only for values that truly belong to one scene, and say so in the plan.
  - Variations of an existing prefab: use a prefab variant, not a copied prefab. For a part shared by several prefabs, use a nested prefab.
  - If an object exists only in the scene and not as a prefab, propose converting it to a prefab in the plan before changing it.
  - In the plan's "도구 작업" line, name the prefab path and say whether the change goes to the prefab asset or to a scene override.

## Verification
- After writing scripts, let Unity refresh and compile through MCP and read the console. Fix every compile error.
- If EditMode or PlayMode tests exist for the affected systems, run them through MCP.
- Without Unity MCP: state that compilation was not verified.

## Skeleton
- asmdef files with the designed references
- ScriptableObject class definitions
- Base scenes and bootstrap objects through Unity MCP: build bootstrap and other core objects as prefabs, then place instances in the scenes
- Record the prefab folder layout and the prefab-first rule in `Project_Structure.md` (sections 2 and 8)
