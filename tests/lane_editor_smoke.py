"""Opt-in Tk smoke test on a desktop session, using an in-memory fixture."""

from copy import deepcopy
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

import numpy as np

from src import lane_annotation as lanes
from src.annotate_lanes import Editor, enable_dpi_awareness, output_paths


class DesktopSmoke(unittest.TestCase):
    def test_shift_click_obeys_visible_image_and_marker_bounds(self):
        enable_dpi_awareness()
        window = tk.Tk()
        self.addCleanup(window.destroy)
        window.withdraw()
        image = lanes.ImageRef("1", "synthetic.jpg", "f" * 64, 160, 64)
        pixels = np.full((image.height_px, image.width_px, 3), 42, dtype=np.uint8)
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name)
        document = lanes.new_annotations(image)
        document["boundaries"][0].update(assessment="observed", parts=[{
            "kind": "segment", "segment_id": 0, "points": [
                {"point_index": 0, "u_px": 80, "v_px": 0, "valid": True, "invalid_reason": None},
                {"point_index": 1, "u_px": 24, "v_px": 40, "valid": True, "invalid_reason": None},
            ],
        }])
        path, _ = output_paths(root, "1")
        saved_revision = lanes.save_annotations(path, image, document, None)
        self.enter_fixture(window, root, image, pixels, path, saved_revision, document)

    def enter_fixture(self, window, root, image, pixels, path, saved_revision, document):
        with (
            patch.object(lanes, "read_catalog", return_value={"1": image}),
            patch.object(lanes, "open_source", return_value=pixels),
        ):
            editor = Editor(window, root, root, "1")
            window.geometry("1000x720+6000+6000")
            window.deiconify()
            window.update()

            def shift_click(x, y):
                editor.canvas.event_generate("<Shift-Button-1>", x=x, y=y)
                window.update()

            for label in ("letterbox", "outside viewport", "clipped marker"):
                with self.subTest(label=label):
                    editor._load("1")
                    window.update()
                    before = deepcopy(editor.document), editor.dirty, deepcopy(editor.undo)
                    view = editor.view
                    self.assertIsNotNone(view)
                    if label == "letterbox":
                        u, v = view.original_to_display(80, 0)
                        x, y = int(u), math.floor(view.ty) - 2
                        self.assertGreaterEqual(y, 0)
                        self.assertLess(y + 0.5, view.ty)
                        status = "outside the source-pixel center range"
                    else:
                        u, v = view.original_to_display(24, 40)
                        editor.canvas.event_generate("<ButtonPress-3>", x=320, y=280)
                        editor.canvas.event_generate("<B3-Motion>", x=320 + round(-3 - u), y=280)
                        window.update()
                        view = editor.view
                        u, v = view.original_to_display(24, 40)
                        self.assertLess(u, 0)
                        y = int(v)
                        if label == "outside viewport":
                            x, status = -2, "outside the viewport"
                        else:
                            x, status = 1, "No point of the selected side"
                            view.display_to_original(*lanes.device_pixel_center(x, y), image)
                    self.assertLess(math.hypot(x + 0.5 - u, y + 0.5 - v), 8)
                    shift_click(x, y)
                    unchanged = editor.document == before[0]
                    print(f"{label}: event=({x},{y}), near_marker=({u:.3f},{v:.3f}), "
                          f"document_unchanged={unchanged}, dirty={editor.dirty}, undo={len(editor.undo)}, "
                          f"status={editor.status.get()}")
                    self.assertEqual((editor.document, editor.dirty, editor.undo), before)
                    self.assertIn(status, editor.status.get())
                    self.assertEqual(lanes.sha256(path.read_bytes()), saved_revision)

            editor._load("1")
            window.update()
            view = editor.view
            self.assertIsNotNone(view)
            u, v = view.original_to_display(80, 0)
            x, y = int(u), math.ceil(v - 0.5)
            shift_click(x, y)
            point = editor.document["boundaries"][0]["parts"][0]["points"][0]
            self.assertFalse(point["valid"])
            self.assertEqual(point["invalid_reason"], "uncertain_mark")
            self.assertTrue(editor.dirty)
            self.assertEqual(editor.undo, [document])
            undo = next(
                widget for frame in window.winfo_children() for widget in frame.winfo_children()
                if isinstance(widget, tk.ttk.Button) and widget.cget("text") == "Undo"
            )
            undo.invoke()
            window.update()
            self.assertEqual(editor.document, document)
            self.assertEqual(editor.undo, [])
            self.assertEqual(lanes.sha256(path.read_bytes()), saved_revision)
            print(f"visible hit: event=({x},{y}), valid toggled and restored by Undo widget")

    def test_click_zoom_pan_gap_and_save_native_overlay(self):
        enable_dpi_awareness()
        window = tk.Tk()
        self.addCleanup(window.destroy)
        window.withdraw()
        image = lanes.ImageRef("1", "synthetic.jpg", "f" * 64, 128, 80)
        pixels = np.full((80, 128, 3), 42, dtype=np.uint8)
        with TemporaryDirectory() as workspace:
            root = Path(workspace)
            with (
                patch.object(lanes, "read_catalog", return_value={"1": image}),
                patch.object(lanes, "open_source", return_value=pixels),
            ):
                editor = Editor(window, root, root, "1")
            window.geometry("940x540+6000+6000")
            window.deiconify()
            window.update()

            def click(point, sequence="<Button-1>"):
                view = editor.view
                self.assertIsNotNone(view)
                display = view.original_to_display(*point)
                editor.canvas.event_generate(sequence, x=int(display[0]), y=int(display[1]))
                window.update()

            click((19.2, 68.3))
            view = editor.view
            left = editor.boundary()
            stored = left["parts"][0]["points"][0]
            self.assertLessEqual(abs(stored["u_px"] - 19.2), 0.5 / view.sx + 1e-6)
            self.assertLessEqual(abs(stored["v_px"] - 68.3), 0.5 / view.sy + 1e-6)
            editor.canvas.event_generate("<MouseWheel>", x=350, y=220, delta=120)
            window.update()
            self.assertGreater(editor.zoom, 1)
            editor.canvas.event_generate("<ButtonPress-3>", x=350, y=220)
            editor.canvas.event_generate("<B3-Motion>", x=370, y=235)
            window.update()
            self.assertNotEqual(editor.pan, (0, 0))
            editor.fit()
            click((29.8, 48.5))
            click((29.8, 48.5), "<Shift-Button-1>")
            self.assertFalse(left["parts"][0]["points"][1]["valid"])
            editor.undo_edit()
            left = editor.boundary()
            self.assertTrue(left["parts"][0]["points"][1]["valid"])
            editor.add_gap()
            self.assertEqual(left["parts"][1]["reason"], "occluded")
            click((46, 31))
            editor.side.set("right")
            editor.new_segment()
            click((97, 64))
            click((82, 45))
            editor.remove_last_point()
            self.assertEqual(len(editor.boundary()["parts"][0]["points"]), 1)
            editor.undo_edit()
            editor.save("complete")
            path, overlay = output_paths(root, "1")
            document, rev = lanes.load_annotations(path, image)
            self.assertEqual(document["annotation_method"], "manual")
            self.assertEqual(document["state"], "complete")
            self.assertEqual(lanes.overlay_status(overlay, image, rev), "current")
            print("Tk canvas", window.tk.call("info", "patchlevel"), window.tk.call("tk", "scaling"),
                  "| draft editing + zoom + pan + invalid toggle + gap + undo + save + PNG verified")


if __name__ == "__main__":
    unittest.main()
