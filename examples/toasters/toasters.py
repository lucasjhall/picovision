"""Fullscreen toaster animation. Press Y (GPIO 9) to return to the menu."""
import random
from picovision import PicoVision, PEN_RGB555
from pimoroni import Button

WIDTH, HEIGHT = 480, 270
TOASTER_IMAGE = "toaster.png"
SPRITE_SIZE = 32

class Toaster:
    def __init__(self, slot):
        self.slot = slot
        self.x = random.randint(0, WIDTH - SPRITE_SIZE)
        self.y = random.randint(0, HEIGHT - SPRITE_SIZE)
        self._set_drift()

    def _set_drift(self):
        # All toasters travel down-left; slight per-toaster speed differences add depth.
        self.vx = -random.uniform(0.65, 1.15)
        self.vy = random.uniform(0.55, 0.95)

    def _recycle_offscreen(self):
        # Enter from beyond the top or right, never teleport within the visible canvas.
        if random.randint(0, 1):
            self.x = random.randint(WIDTH // 4, WIDTH + 24)
            self.y = -SPRITE_SIZE - random.randint(0, 40)
        else:
            self.x = WIDTH + random.randint(1, 72)
            self.y = random.randint(-16, HEIGHT - 64)
        self._set_drift()

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.x + SPRITE_SIZE < 0 or self.y >= HEIGHT:
            self._recycle_offscreen()


def initialize_display(display):
    """Reset menu scroll/sprite state and clear both alternating frame buffers."""
    display.set_scroll_group_for_lines(0, 0, HEIGHT)
    for group in range(8):
        display.set_scroll_group_offset(group, 0, 0)
    display.set_pen(display.create_pen(0, 0, 0))
    for slot in range(4):
        display.clear_sprite(slot)
    for _ in range(2):
        display.clear()
        display.update()


def run(display, frames, toasters, button_exit, frame_limit=None):
    """Run frames; frame_limit is used by host validation, None runs until exit."""
    frame = 0
    while frame_limit is None or frame < frame_limit:
        if button_exit():
            return
        for toaster in toasters:
            toaster.update()
            display.display_sprite(toaster.slot, frames[(frame // 4) % len(frames)], int(toaster.x), int(toaster.y))
        display.update()
        frame += 1


def main():
    display = PicoVision(PEN_RGB555, WIDTH, HEIGHT)
    initialize_display(display)
    for _ in range(2):
        frames = display.load_animation(0, TOASTER_IMAGE, (SPRITE_SIZE, SPRITE_SIZE))
        display.update()
    # Wing animation ping-pongs rather than snapping from the last frame to first.
    frames = frames + list(reversed(frames[1:-1]))
    toasters = [Toaster(i) for i in range(4)]
    run(display, frames, toasters, Button(9, invert=True).read)
    import machine
    machine.reset()

main()
