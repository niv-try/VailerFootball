# VailerMatch: Unreal renderer for the match view

The game (Electron, `app/unreal.cjs` and `public/js/unreal.js`) computes everything: poses, cameras, referees, replays. This project only draws it.

1. `Tools/build.ps1` compiles the C++ and runs `Tools/setup.py`, which imports `Import/Chars/*.glb` and creates the materials in `/Game/VF`.
2. `node Tools/replay.mjs Tools/day.rec 39000 60` plays a recorded match with no game. Start the renderer with
   `UnrealEditor.exe VailerMatch.uproject -game -windowed -ResX=1920 -ResY=1080 -VFPort=39000 -VFToken=t`.
3. In the game, `unreal.json` in the app folder names `editor` and `project` (or `exe` for a packaged build). `U` switches engines during a match.

Protocol: local TCP, every message is `uint32 length` then a body. Body `1`: `uint32 jsonLength`, JSON, binary payload. Body `2`: one picture (see `Scene.frame` in `unreal.js` and `AVFDirector::ReadFrame`).
Axes: game (x, y up, z) in metres becomes Unreal (x, z, y) in centimetres.
Objects are sent only when they move, so no message may be dropped.
