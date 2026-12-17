import ast
import pathlib
import random
import struct
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ResetCalled(Exception):
    pass


class Button:
    def __init__(self, *args, **kwargs): pass
    def read(self): return True


class Display:
    def __init__(self, *args):
        self.calls = []
        self.next_pen = 0
    def display_sprite(self, *args): self.calls.append(("sprite", args))
    def rectangle(self, *args): self.calls.append(("rect", args))
    def set_pen(self, *args): pass
    def create_pen(self, *args):
        self.calls.append(("create_pen", args))
        self.next_pen += 1
        return self.next_pen
    def clear_sprite(self, *args): self.calls.append(("clear_sprite", args))
    def set_scroll_group_for_lines(self, *args): self.calls.append(("scroll_lines", args))
    def set_scroll_group_offset(self, *args): self.calls.append(("scroll_offset", args))
    def clear(self): self.calls.append(("clear", ()))
    def load_animation(self, slot, path, size):
        self.calls.append(("load_animation", (slot, path, size)))
        return [10, 11, 12, 13]
    def update(self): self.calls.append(("update", ()))


class StripImports(ast.NodeTransformer):
    def visit_Import(self, node): return None
    def visit_ImportFrom(self, node): return None


def load_app(path, namespace, execute_main=False):
    source = (ROOT / path).read_text()
    tree = StripImports().visit(ast.parse(source))
    tree = ast.fix_missing_locations(tree)
    tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
    if path == "examples/main.py":
        tree.body = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "get_applications"]
    if not execute_main:
        tree.body = [node for node in tree.body if not (
            isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name) and node.value.func.id == "main")]
    namespace.setdefault("random", random)
    exec(compile(tree, path, "exec"), namespace)


class StockAppTests(unittest.TestCase):
    def test_menu_discovery_function_finds_apps(self):
        class StatError(OSError): pass
        root_files = ["toasters", "yule_log"]
        def fake_stat(path):
            if path in ("toasters/toasters.py", "yule_log/yule_log.py"):
                return True
            raise StatError()
        ns = {"listdir": lambda: root_files, "stat": fake_stat}
        load_app("examples/main.py", ns)
        apps = ns["get_applications"]()
        self.assertEqual({app["file"] for app in apps}, {"toasters.toasters", "yule_log.yule_log"})

    def test_toaster_asset_is_four_horizontal_frames(self):
        data = (ROOT / "examples/toaster.png").read_bytes()
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (128, 32))
        self.assertEqual(width // 32, 4)

    def test_browser_preview_uses_native_widescreen_canvas(self):
        html = (ROOT / "preview/index.html").read_text()
        self.assertIn('width="480" height="270"', html)
        self.assertIn("16 / 9", html)
        self.assertIn("480×270", html)

    def test_toaster_downleft_drift_and_offscreen_recycling(self):
        ns = {}
        load_app("examples/toasters/toasters.py", ns)
        toaster = ns["Toaster"](0)
        toaster.x, toaster.y, toaster.vx, toaster.vy = 100, 80, -1, .75
        toaster.update()
        self.assertEqual((toaster.x, toaster.y), (99, 80.75))
        self.assertLess(toaster.vx, 0)
        self.assertGreater(toaster.vy, 0)
        toaster.x, toaster.y = -32, 80
        toaster.update()
        self.assertTrue(toaster.x >= ns["WIDTH"] or toaster.y <= -32)
        self.assertLess(toaster.vx, 0)
        self.assertGreater(toaster.vy, 0)
        toaster.x, toaster.y = 120, ns["HEIGHT"]
        toaster.update()
        self.assertTrue(toaster.x >= ns["WIDTH"] or toaster.y <= -32)

    def test_toaster_setup_animation_and_reset(self):
        display = Display()
        created = []
        ns = {"PicoVision": lambda *args: created.append(args) or display, "PEN_RGB555": 0,
              "Button": Button, "machine": type("Machine", (), {"reset": staticmethod(lambda: (_ for _ in ()).throw(ResetCalled()))})}
        load_app("examples/toasters/toasters.py", ns)
        self.assertEqual(sum(c[0] == "load_animation" for c in display.calls), 0)
        self.assertEqual(sum(c[0] == "clear" for c in display.calls), 0)
        self.assertEqual(sum(c[0] == "clear_sprite" for c in display.calls), 0)
        with self.assertRaises(ResetCalled):
            ns["main"]()
        # Main's exit button is already active: setup runs, then reset is requested.
        self.assertEqual(created, [(0, 480, 270)])
        self.assertEqual(sum(c[0] == "clear" for c in display.calls), 2)
        self.assertEqual(sum(c[0] == "load_animation" for c in display.calls), 2)
        self.assertEqual(sum(c[0] == "clear_sprite" for c in display.calls), 4)
        loaded = [c[1] for c in display.calls if c[0] == "load_animation"]
        self.assertTrue(all(call[1] == "toaster.png" and call[2] == (32, 32) for call in loaded))

    def test_pingpong_animation_cycle(self):
        ns = {}
        load_app("examples/toasters/toasters.py", ns)
        display = Display()
        toaster = ns["Toaster"](0)
        ns["run"](display, [0, 1, 2, 3, 2, 1], [toaster], lambda: False, 24)
        actual = [c[1][1] for c in display.calls if c[0] == "sprite"]
        self.assertEqual(actual, [0] * 4 + [1] * 4 + [2] * 4 + [3] * 4 + [2] * 4 + [1] * 4)

    def test_fire_setup_warmup_palette_and_reset(self):
        display = Display()
        created = []
        ns = {"PicoVision": lambda *args: created.append(args) or display, "PEN_RGB555": 0,
              "Button": Button, "machine": type("Machine", (), {"reset": staticmethod(lambda: (_ for _ in ()).throw(ResetCalled()))})}
        load_app("examples/yule_log/yule_log.py", ns)
        with self.assertRaises(ResetCalled):
            ns["main"]()
        self.assertEqual(created, [(0, 480, 270)])
        self.assertEqual(sum(c[0] == "clear" for c in display.calls), 2)
        self.assertEqual(sum(c[0] == "clear_sprite" for c in display.calls), 4)
        colors = [c[1] for c in display.calls if c[0] == "create_pen"]
        brightness = [sum(rgb) for rgb in colors[:8]]
        self.assertEqual(brightness, sorted(brightness))
        self.assertNotEqual(colors[8], colors[9])
        fire = ns["Fire"]()
        self.assertIsInstance(fire.heat, bytearray)
        for _ in range(8):
            fire.step()
        self.assertEqual((ns["WIDTH"], ns["HEIGHT"]), (480, 270))
        self.assertEqual((ns["LOG_X"], ns["LOG_Y"], ns["LOG_W"], ns["LOG_H"]), (168, 188, 144, 32))
        self.assertEqual(len(fire.heat), ns["FIRE_W"] * ns["FIRE_H"])
        self.assertLess(len(fire.heat), 1024)
        self.assertTrue(all(0 <= heat <= 255 for heat in fire.heat))
        self.assertTrue(any(fire.heat))
        fire.palette = list(range(8))
        fire.scene_pens = tuple(range(8))
        fire.embers = []
        display.calls = []
        ns["draw_scene"](display, fire)
        self.assertTrue(any(c[0] == "rect" and c[1] == (168, 188, 144, 32) for c in display.calls))
        self.assertTrue(all(x >= 0 and y >= 0 and x + w <= 480 and y + h <= 270
                            for kind, (x, y, w, h) in display.calls if kind == "rect"))
        # A fully hot column checks the 15% upward stretch and fixed base.
        fire.heat[:] = bytes([255]) * len(fire.heat)
        display.calls = []
        fire.draw(display)
        flame_pixels = [c[1] for c in display.calls if c[0] == "rect"]
        self.assertTrue(flame_pixels)
        self.assertEqual(min(y for _, y, _, _ in flame_pixels), 114)
        self.assertEqual(max(y + h for _, y, _, h in flame_pixels), 188)
        self.assertTrue(all(144 <= x < 336 and w == 4 and h in (4, 5) for x, y, w, h in flame_pixels))
        display.calls = []
        ns["run"](display, fire, lambda: False, 2)
        self.assertEqual(sum(c[0] == "update" for c in display.calls), 2)
        self.assertTrue(any(c[0] == "rect" and c[1] == (64, 18, 352, 24) for c in display.calls))


if __name__ == "__main__":
    unittest.main()
