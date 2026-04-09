#!/usr/bin/env python3
"""
Grand Tiny Auto 6 (GTA6-ish): a fully self-contained, original mini open-world game.
No external art/audio assets are required.

Controls
--------
WASD / Arrow keys: Move
E: Enter/exit nearest car
Space: Boost while driving (uses nitro)
M: Toggle minimap
R: Reset wanted level
Q: Quit

Objective
---------
Earn score by collecting cash pickups while evading police.
Wanted level rises when you hit pedestrians or police cars.
"""

import math
import random
import sys
import tkinter as tk
from dataclasses import dataclass

WIDTH, HEIGHT = 1100, 700
WORLD_W, WORLD_H = 3200, 2200
FPS_MS = 16

ROAD_W = 90
BLOCK_SIZE = 240

PLAYER_SPEED = 3.2
CAR_SPEED = 6.5
BOOST_SPEED = 9.2


@dataclass
class Vec2:
    x: float
    y: float

    def copy(self):
        return Vec2(self.x, self.y)


@dataclass
class Car:
    x: float
    y: float
    vx: float
    vy: float
    angle: float
    color: str
    police: bool = False


@dataclass
class Pickup:
    x: float
    y: float
    value: int
    taken: bool = False


class Game:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Grand Tiny Auto 6 — local prototype")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#1f2937", highlightthickness=0)
        self.canvas.pack()

        self.keys = set()
        self.rng = random.Random(42)

        self.player = Vec2(WORLD_W / 2, WORLD_H / 2)
        self.player_angle = 0.0
        self.in_car = False
        self.current_car = None
        self.nitro = 100.0

        self.score = 0
        self.health = 100
        self.wanted = 0
        self.ticks = 0
        self.show_map = True

        self.cars = []
        self.pickups = []
        self.pedestrians = []
        self.police_spawn_cd = 0

        self._generate_world()
        self._bind()
        self._tick()

    def _bind(self):
        self.root.bind("<KeyPress>", self._on_key_down)
        self.root.bind("<KeyRelease>", self._on_key_up)

    def _on_key_down(self, e):
        k = e.keysym.lower()
        self.keys.add(k)
        if k == "e":
            self._toggle_car()
        elif k == "m":
            self.show_map = not self.show_map
        elif k == "r":
            self.wanted = 0
        elif k == "q":
            self.root.destroy()
            sys.exit(0)

    def _on_key_up(self, e):
        self.keys.discard(e.keysym.lower())

    def _generate_world(self):
        # Civilian traffic
        for _ in range(42):
            x = self.rng.randint(100, WORLD_W - 100)
            y = self.rng.randint(100, WORLD_H - 100)
            v = self.rng.uniform(1.0, 2.6)
            a = self.rng.uniform(0, math.tau)
            self.cars.append(Car(x, y, math.cos(a) * v, math.sin(a) * v, a, self._rand_car_color(), False))

        # Pedestrians as points that wander sidewalks
        for _ in range(110):
            self.pedestrians.append(Vec2(self.rng.randint(80, WORLD_W - 80), self.rng.randint(80, WORLD_H - 80)))

        # Money pickups
        for _ in range(80):
            self.pickups.append(Pickup(self.rng.randint(80, WORLD_W - 80), self.rng.randint(80, WORLD_H - 80), self.rng.randint(10, 60)))

    def _rand_car_color(self):
        return self.rng.choice(["#ef4444", "#60a5fa", "#f59e0b", "#10b981", "#a78bfa", "#f472b6", "#f87171"])

    def _toggle_car(self):
        if self.in_car:
            self.in_car = False
            if self.current_car:
                self.player.x = self.current_car.x + 22
                self.player.y = self.current_car.y + 22
            return

        nearest = None
        best = 1e9
        for c in self.cars:
            d = (c.x - self.player.x) ** 2 + (c.y - self.player.y) ** 2
            if d < best:
                nearest = c
                best = d
        if nearest and best < 42 ** 2:
            self.in_car = True
            self.current_car = nearest

    def _walkable_speed(self):
        # roads are fast, grass/concrete are slower
        on_road = self._is_road(self.player.x, self.player.y)
        return PLAYER_SPEED if on_road else PLAYER_SPEED * 0.65

    def _is_road(self, x, y):
        gx = x % BLOCK_SIZE
        gy = y % BLOCK_SIZE
        return gx < ROAD_W or gy < ROAD_W

    def _move_player(self):
        if self.in_car and self.current_car:
            ax = ay = 0
            if "w" in self.keys or "up" in self.keys:
                ay -= 1
            if "s" in self.keys or "down" in self.keys:
                ay += 1
            if "a" in self.keys or "left" in self.keys:
                ax -= 1
            if "d" in self.keys or "right" in self.keys:
                ax += 1

            mag = math.hypot(ax, ay)
            if mag > 0:
                ax /= mag
                ay /= mag

            speed = CAR_SPEED
            if ("space" in self.keys) and self.nitro > 0:
                speed = BOOST_SPEED
                self.nitro -= 0.5
            else:
                self.nitro = min(100, self.nitro + 0.15)

            self.current_car.vx = self.current_car.vx * 0.85 + ax * speed * 0.25
            self.current_car.vy = self.current_car.vy * 0.85 + ay * speed * 0.25
            self.current_car.x += self.current_car.vx
            self.current_car.y += self.current_car.vy
            self.current_car.angle = math.atan2(self.current_car.vy, self.current_car.vx + 1e-9)
            self.current_car.x = min(max(20, self.current_car.x), WORLD_W - 20)
            self.current_car.y = min(max(20, self.current_car.y), WORLD_H - 20)
            self.player.x, self.player.y = self.current_car.x, self.current_car.y
        else:
            dx = dy = 0
            if "w" in self.keys or "up" in self.keys:
                dy -= 1
            if "s" in self.keys or "down" in self.keys:
                dy += 1
            if "a" in self.keys or "left" in self.keys:
                dx -= 1
            if "d" in self.keys or "right" in self.keys:
                dx += 1
            mag = math.hypot(dx, dy)
            if mag > 0:
                dx /= mag
                dy /= mag
                sp = self._walkable_speed()
                self.player.x += dx * sp
                self.player.y += dy * sp
                self.player_angle = math.atan2(dy, dx)

            self.player.x = min(max(10, self.player.x), WORLD_W - 10)
            self.player.y = min(max(10, self.player.y), WORLD_H - 10)

    def _move_npcs(self):
        for c in self.cars:
            if c is self.current_car:
                continue
            c.x += c.vx
            c.y += c.vy
            if c.x < 0 or c.x > WORLD_W:
                c.vx *= -1
            if c.y < 0 or c.y > WORLD_H:
                c.vy *= -1

            # nudge toward roads for city-like feel
            if not self._is_road(c.x, c.y):
                target_x = c.x - (c.x % BLOCK_SIZE) + ROAD_W / 2
                target_y = c.y - (c.y % BLOCK_SIZE) + ROAD_W / 2
                c.vx += (target_x - c.x) * 0.0007
                c.vy += (target_y - c.y) * 0.0007

            vmax = 3.2 if not c.police else 5.1 + self.wanted * 0.6
            vmag = math.hypot(c.vx, c.vy)
            if vmag > vmax:
                c.vx *= vmax / vmag
                c.vy *= vmax / vmag

        for p in self.pedestrians:
            p.x += self.rng.uniform(-0.9, 0.9)
            p.y += self.rng.uniform(-0.9, 0.9)
            p.x = min(max(15, p.x), WORLD_W - 15)
            p.y = min(max(15, p.y), WORLD_H - 15)

    def _spawn_police_if_needed(self):
        if self.wanted <= 0:
            return
        self.police_spawn_cd -= 1
        if self.police_spawn_cd > 0:
            return
        self.police_spawn_cd = max(70 - self.wanted * 10, 20)

        angle = self.rng.uniform(0, math.tau)
        dist = self.rng.uniform(260, 420)
        x = min(max(40, self.player.x + math.cos(angle) * dist), WORLD_W - 40)
        y = min(max(40, self.player.y + math.sin(angle) * dist), WORLD_H - 40)
        self.cars.append(Car(x, y, 0, 0, 0, "#ffffff", True))

    def _police_ai(self):
        for c in self.cars:
            if not c.police:
                continue
            tx, ty = self.player.x, self.player.y
            dx, dy = tx - c.x, ty - c.y
            d = math.hypot(dx, dy) + 1e-6
            c.vx += (dx / d) * 0.45
            c.vy += (dy / d) * 0.45
            if d < 30:
                self.health -= 0.4 + self.wanted * 0.08

    def _collisions(self):
        # pickups
        for pk in self.pickups:
            if pk.taken:
                continue
            if (pk.x - self.player.x) ** 2 + (pk.y - self.player.y) ** 2 < 18 ** 2:
                pk.taken = True
                self.score += pk.value

        # with pedestrians (only if in car)
        if self.in_car:
            for p in self.pedestrians:
                d2 = (p.x - self.player.x) ** 2 + (p.y - self.player.y) ** 2
                if d2 < 16 ** 2:
                    p.x += self.rng.uniform(-120, 120)
                    p.y += self.rng.uniform(-120, 120)
                    self.wanted = min(self.wanted + 1, 5)
                    self.score = max(0, self.score - 25)

        # with cars
        for c in self.cars:
            if c is self.current_car:
                continue
            d2 = (c.x - self.player.x) ** 2 + (c.y - self.player.y) ** 2
            if d2 < 20 ** 2:
                impact = 0.7 if self.in_car else 1.4
                self.health -= impact
                if c.police:
                    self.wanted = min(5, self.wanted + 1)

    def _draw_world(self):
        self.canvas.delete("all")

        cam_x = self.player.x - WIDTH / 2
        cam_y = self.player.y - HEIGHT / 2
        cam_x = min(max(0, cam_x), WORLD_W - WIDTH)
        cam_y = min(max(0, cam_y), WORLD_H - HEIGHT)

        # ground
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#14532d", outline="")

        # roads/building blocks
        for gx in range(0, WORLD_W + 1, BLOCK_SIZE):
            sx = gx - cam_x
            self.canvas.create_rectangle(sx, -cam_y, sx + ROAD_W, WORLD_H - cam_y, fill="#374151", outline="")
        for gy in range(0, WORLD_H + 1, BLOCK_SIZE):
            sy = gy - cam_y
            self.canvas.create_rectangle(-cam_x, sy, WORLD_W - cam_x, sy + ROAD_W, fill="#374151", outline="")

        # buildings
        for bx in range(0, WORLD_W, BLOCK_SIZE):
            for by in range(0, WORLD_H, BLOCK_SIZE):
                x1 = bx + ROAD_W + 8 - cam_x
                y1 = by + ROAD_W + 8 - cam_y
                x2 = bx + BLOCK_SIZE - 8 - cam_x
                y2 = by + BLOCK_SIZE - 8 - cam_y
                if x2 < 0 or y2 < 0 or x1 > WIDTH or y1 > HEIGHT:
                    continue
                c = ["#3f3f46", "#52525b", "#334155", "#44403c"][(bx + by) // BLOCK_SIZE % 4]
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=c, outline="#111827")

        # pickups
        for pk in self.pickups:
            if pk.taken:
                continue
            x, y = pk.x - cam_x, pk.y - cam_y
            if -10 <= x <= WIDTH + 10 and -10 <= y <= HEIGHT + 10:
                self.canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill="#22c55e", outline="")

        # pedestrians
        for p in self.pedestrians:
            x, y = p.x - cam_x, p.y - cam_y
            if -10 <= x <= WIDTH + 10 and -10 <= y <= HEIGHT + 10:
                self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#fde68a", outline="")

        # cars
        for c in self.cars:
            x, y = c.x - cam_x, c.y - cam_y
            if -30 <= x <= WIDTH + 30 and -30 <= y <= HEIGHT + 30:
                w, h = 18, 11
                if c.police:
                    self.canvas.create_rectangle(x - w, y - h, x + w, y + h, fill="#e5e7eb", outline="#111827")
                    self.canvas.create_rectangle(x - 7, y - h - 4, x + 7, y - h + 1, fill="#3b82f6", outline="")
                    self.canvas.create_rectangle(x - 2, y - h - 4, x + 2, y - h + 1, fill="#ef4444", outline="")
                else:
                    self.canvas.create_rectangle(x - w, y - h, x + w, y + h, fill=c.color, outline="#111827")

        # player
        px, py = self.player.x - cam_x, self.player.y - cam_y
        if self.in_car:
            self.canvas.create_rectangle(px - 20, py - 12, px + 20, py + 12, fill="#06b6d4", outline="#0f172a", width=2)
        else:
            self.canvas.create_oval(px - 6, py - 6, px + 6, py + 6, fill="#60a5fa", outline="#0f172a")
            self.canvas.create_line(px, py, px + math.cos(self.player_angle) * 12, py + math.sin(self.player_angle) * 12, fill="#bfdbfe", width=2)

        # HUD
        hud = (
            f"Score: {self.score}    Health: {max(0, int(self.health))}    "
            f"Wanted: {'★' * self.wanted}{'☆' * (5 - self.wanted)}    Nitro: {int(self.nitro)}"
        )
        self.canvas.create_rectangle(10, 10, WIDTH - 10, 44, fill="#000000", outline="", stipple="gray25")
        self.canvas.create_text(20, 27, anchor="w", text=hud, fill="#f8fafc", font=("TkDefaultFont", 12, "bold"))

        self.canvas.create_text(
            12,
            HEIGHT - 40,
            anchor="w",
            text="WASD move • E enter/exit car • Space boost • M minimap • R clear wanted • Q quit",
            fill="#e5e7eb",
        )

        if self.show_map:
            self._draw_minimap(cam_x, cam_y)

        if self.health <= 0:
            self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#000", stipple="gray50", outline="")
            self.canvas.create_text(
                WIDTH / 2,
                HEIGHT / 2 - 20,
                text="BUSTED",
                fill="#fecaca",
                font=("TkDefaultFont", 44, "bold"),
            )
            self.canvas.create_text(
                WIDTH / 2,
                HEIGHT / 2 + 25,
                text=f"Final Score: {self.score} — Press Q to quit",
                fill="#fef2f2",
                font=("TkDefaultFont", 16, "bold"),
            )

    def _draw_minimap(self, cam_x, cam_y):
        mw, mh = 220, 150
        x0, y0 = WIDTH - mw - 14, 52
        self.canvas.create_rectangle(x0, y0, x0 + mw, y0 + mh, fill="#0b1220", outline="#334155")

        # roads
        for gx in range(0, WORLD_W + 1, BLOCK_SIZE):
            x = x0 + (gx / WORLD_W) * mw
            self.canvas.create_line(x, y0, x, y0 + mh, fill="#334155")
        for gy in range(0, WORLD_H + 1, BLOCK_SIZE):
            y = y0 + (gy / WORLD_H) * mh
            self.canvas.create_line(x0, y, x0 + mw, y, fill="#334155")

        # player dot
        px = x0 + (self.player.x / WORLD_W) * mw
        py = y0 + (self.player.y / WORLD_H) * mh
        self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3, fill="#38bdf8", outline="")

        # police dots
        for c in self.cars:
            if c.police:
                x = x0 + (c.x / WORLD_W) * mw
                y = y0 + (c.y / WORLD_H) * mh
                self.canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill="#ef4444", outline="")

        # viewport rectangle
        vx1 = x0 + (cam_x / WORLD_W) * mw
        vy1 = y0 + (cam_y / WORLD_H) * mh
        vx2 = x0 + ((cam_x + WIDTH) / WORLD_W) * mw
        vy2 = y0 + ((cam_y + HEIGHT) / WORLD_H) * mh
        self.canvas.create_rectangle(vx1, vy1, vx2, vy2, outline="#93c5fd")

    def _tick(self):
        self.ticks += 1
        if self.health > 0:
            self._move_player()
            self._move_npcs()
            self._spawn_police_if_needed()
            self._police_ai()
            self._collisions()

            # passive wanted decay
            if self.ticks % 220 == 0 and self.wanted > 0:
                self.wanted -= 1

        self._draw_world()
        self.root.after(FPS_MS, self._tick)


def main():
    root = tk.Tk()
    Game(root)
    root.mainloop()


if __name__ == "__main__":
    main()
