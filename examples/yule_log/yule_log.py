"""Pixel-art Yule fire in a stone hearth. Press Y (GPIO 9) to return to the menu."""
import random
from picovision import PicoVision, PEN_RGB555
from pimoroni import Button
import machine

# Logical 16:9 frame; the widescreen firmware outputs this as 960x540.
WIDTH, HEIGHT = 480, 270
CELL = 4
FIRE_X, FIRE_Y = 144, 124
FIRE_W, FIRE_H = 48, 16
FLAME_BASE_Y = FIRE_Y + FIRE_H * CELL
LOG_X, LOG_Y, LOG_W, LOG_H = 168, 188, 144, 32


class Fire:
    def __init__(self):
        # A compact byte grid keeps the animation under 1 KB on the RP2040.
        self.heat = bytearray(FIRE_W * FIRE_H)
        self.palette = []
        self.embers = []

    def step(self):
        base = (FIRE_H - 1) * FIRE_W
        # Hot spots are concentrated along the log, not across the firebox.
        for x in range(FIRE_W):
            self.heat[base + x] = random.randint(190, 255) if 11 <= x <= 36 and random.randint(0, 4) else 0
        # Move/cool heat upward; ascending rows read the previous frame below.
        for y in range(FIRE_H - 1):
            row = y * FIRE_W
            below = (y + 1) * FIRE_W
            for x in range(FIRE_W):
                source_x = max(0, min(FIRE_W - 1, x + random.choice((-1, 0, 0, 1))))
                self.heat[row + x] = max(0, self.heat[below + source_x] - random.randint(14, 42))

        # A handful of detached pixels float above the flame and respawn near the log.
        for ember in self.embers:
            ember[1] -= ember[3]
            ember[0] += random.choice((-1, 0, 0, 1))
            ember[2] -= 1
        self.embers = [ember for ember in self.embers if ember[2] > 0 and ember[1] > FIRE_Y - 12]
        while len(self.embers) < 7:
            self.embers.append([random.randint(LOG_X + 24, LOG_X + LOG_W - 24), random.randint(LOG_Y - 24, LOG_Y - 4), random.randint(8, 20), random.choice((1, 1, 2))])

    def draw(self, display):
        for y in range(FIRE_H):
            row = y * FIRE_W
            for x in range(FIRE_W):
                heat = self.heat[row + x]
                if heat >= 48:
                    display.set_pen(self.palette[min(7, heat >> 5)])
                    # Stretch upward from the log line, keeping the flame base fixed.
                    top = FLAME_BASE_Y - round((FIRE_H - y) * CELL * 1.15)
                    bottom = FLAME_BASE_Y - round((FIRE_H - y - 1) * CELL * 1.15)
                    display.rectangle(FIRE_X + x * CELL, top, CELL, bottom - top)
        for x, y, life, speed in self.embers:
            display.set_pen(self.palette[6 if life % 3 else 7])
            size = 4 if life % 2 else 3
            display.rectangle(x, y, size, size)


def draw_fireplace(display, stone, stone_light, mortar, opening):
    """Redraw the restrained masonry surround and dark firebox each frame."""
    display.set_pen(mortar)
    display.rectangle(0, 0, WIDTH, HEIGHT)
    display.set_pen(stone)
    # Broad lintel, two block courses on each side, and a low hearth.
    for x, y, w, h in ((64, 18, 352, 24), (76, 46, 328, 18),
                        (64, 70, 48, 38), (64, 114, 48, 38), (64, 158, 48, 54),
                        (368, 70, 48, 38), (368, 114, 48, 38), (368, 158, 48, 54),
                        (84, 222, 312, 30)):
        display.rectangle(x, y, w, h)
    display.set_pen(stone_light)
    for x, y, w in ((72, 22, 152), (232, 22, 176), (84, 50, 144), (240, 50, 152),
                    (68, 74, 36), (68, 118, 36), (68, 162, 36),
                    (372, 74, 36), (372, 118, 36), (372, 162, 36), (96, 226, 128), (256, 226, 128)):
        display.rectangle(x, y, w, 3)
    display.set_pen(opening)
    display.rectangle(112, 68, 256, 150)
    # Subtle firebox inner lip; dark enough to keep the flame as the focus.
    display.set_pen(mortar)
    display.rectangle(112, 68, 256, 4)
    display.rectangle(112, 68, 4, 150)
    display.rectangle(364, 68, 4, 150)


def draw_log(display, log_dark, log_mid, log_top, ring):
    # Compact horizontal log, low in the firebox, with a cut end and bark marks.
    display.set_pen(log_dark)
    display.rectangle(LOG_X, LOG_Y, LOG_W, LOG_H)
    display.rectangle(LOG_X + 4, LOG_Y - 4, LOG_W - 8, 4)
    display.set_pen(log_mid)
    display.rectangle(LOG_X + 8, LOG_Y + 4, LOG_W - 12, 8)
    display.rectangle(LOG_X + 8, LOG_Y + 16, LOG_W - 12, 8)
    display.set_pen(log_top)
    display.rectangle(LOG_X + 12, LOG_Y, LOG_W - 16, 4)
    display.rectangle(LOG_X + 14, LOG_Y + 12, 24, 4)
    display.rectangle(LOG_X + 74, LOG_Y + 8, 20, 4)
    display.rectangle(LOG_X + 106, LOG_Y + 18, 22, 4)
    display.set_pen(ring)
    display.rectangle(LOG_X, LOG_Y, 16, LOG_H)
    display.rectangle(LOG_X + 4, LOG_Y + 4, 4, LOG_H - 8)
    display.rectangle(LOG_X + 8, LOG_Y + 8, 4, LOG_H - 16)


def draw_scene(display, fire):
    draw_fireplace(display, fire.scene_pens[0], fire.scene_pens[1], fire.scene_pens[2], fire.scene_pens[3])
    fire.draw(display)
    draw_log(display, *fire.scene_pens[4:])


def run(display, fire, button_exit, frame_limit=None):
    frame = 0
    while frame_limit is None or frame < frame_limit:
        if button_exit():
            return
        fire.step()
        draw_scene(display, fire)
        display.update()
        frame += 1


def main():
    display = PicoVision(PEN_RGB555, WIDTH, HEIGHT)
    display.set_scroll_group_for_lines(0, 0, HEIGHT)
    for group in range(8):
        display.set_scroll_group_offset(group, 0, 0)
    display.set_pen(display.create_pen(0, 0, 0))
    for slot in range(4):
        display.clear_sprite(slot)
    for _ in range(2):
        display.clear()
        display.update()

    fire = Fire()
    fire.palette = [display.create_pen(*rgb) for rgb in (
        (40, 10, 8), (92, 18, 10), (155, 30, 12), (218, 58, 22),
        (245, 96, 48), (255, 145, 86), (255, 198, 138), (255, 235, 195))]
    # Muted stone blocks, a near-black warm opening, and layered glowing wood.
    fire.scene_pens = (
        display.create_pen(62, 53, 53), display.create_pen(86, 73, 70),
        display.create_pen(39, 33, 34), display.create_pen(17, 12, 14),
        display.create_pen(61, 30, 24), display.create_pen(116, 57, 39),
        display.create_pen(177, 91, 54), display.create_pen(209, 128, 75))
    run(display, fire, Button(9, invert=True).read)
    machine.reset()

main()
