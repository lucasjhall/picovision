# Stock widescreen apps

Copy `toasters/` and `yule_log/` to the PicoVision filesystem alongside `main.py`. The menu discovers each app from its matching `folder/folder.py` path. Copy `examples/toaster.png` to the device root as `toaster.png` for Toasters (four 32×32 frames). Yule Log needs no image asset. Both apps use a 480×270 logical RGB555 frame (16:9, square pixels), pixel-doubled by PicoVision to 960×540 at 50 Hz. The stock menu is unchanged and may remain 4:3 until an app launches.

**Widescreen firmware is required** for these modes: use the `pimoroni-picovision-widescreen-...-micropython.uf2` build described in [`docs/setting-up-micropython.md`](../docs/setting-up-micropython.md). Installing these example files does not itself flash firmware. PicoVision's [hardware mode notes](../docs/hardware.md#widescreen-modes) warn that some widescreen modes overclock the GPU and use PSRAM clock pulse widths outside the datasheet range; operation is not guaranteed on every PicoVision/display combination.

Both apps run fullscreen without a menu overlay. Press Y (GPIO 9) to return through the stock reset/menu workflow.

## Hardware validation

Installed on a PicoVision with existing widescreen MicroPython firmware on
2026-12-17, replacing a custom dashboard startup with the stock menu. All 54
installed files were verified against the source by SHA-256. Bounded 30-frame
on-device checks completed without app errors: Toasters took 597 ms (~50 FPS)
and Yule Log took 2994 ms (~10 FPS). These are short smoke checks, not sustained
performance or universal display-compatibility guarantees. The previous device
installation was backed up privately; credentials and backups are not included
in this repository.

## Local browser preview

From the repository root, run `python3 -m http.server 8000 --bind 127.0.0.1` and open <http://localhost:8000/preview/>. Choose Toasters or Yule Log; use Fullscreen to fill the browser display. The preview uses a 480×270 16:9 canvas with pixelated scaling and the same toaster sprite sheet. This is a browser simulation, not verification of PicoVision hardware rendering, output compatibility, or performance.
