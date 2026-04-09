# Grand Tiny Auto 6 (local, self-contained)

This repository now includes a **fully original, locally playable GTA-style prototype** made from scratch without any external assets.

## What it is
- A top-down open-world mini game inspired by sandbox crime games.
- Everything is generated in code (roads, buildings, cars, pedestrians, pickups, police).
- No images, audio files, models, or third-party game assets required.

## Run
```bash
python3 game.py
```

## Controls
- `WASD` or Arrow keys: move
- `E`: enter/exit nearest car
- `Space`: boost while driving (nitro)
- `M`: toggle minimap
- `R`: clear wanted level
- `Q`: quit

## Gameplay loop
- Collect green cash pickups to increase score.
- Colliding with pedestrians/police increases wanted level.
- Police spawn and chase you at higher wanted levels.
- Avoid damage and survive as long as possible.

## Notes
- This is **not Rockstar's GTA VI** and contains no copyrighted assets.
- It is an original playable prototype you can run locally and extend.
