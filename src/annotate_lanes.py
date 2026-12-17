"""Local editor for the four inventoried source JPEGs."""

from __future__ import annotations

import argparse
from copy import deepcopy
import ctypes
import json
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import cv2
from PIL import Image, ImageTk

from . import lane_annotation as lanes


def output_paths(root: Path, image_id: str) -> tuple[Path, Path]:
    return root / "annotations" / f"image_{image_id}.json", root / "overlays" / f"image_{image_id}.png"


def enable_dpi_awareness() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:
            pass


def render_viewport(image: Image.Image, view: lanes.ViewTransform) -> Image.Image:
    return image.transform(
        (view.viewport_width, view.viewport_height), Image.Transform.AFFINE,
        (1 / view.sx, 0, -view.tx / view.sx, 0, 1 / view.sy, -view.ty / view.sy),
        resample=Image.Resampling.BILINEAR, fillcolor=(32, 35, 40),
    )


class Editor:
    def __init__(self, window: tk.Tk, root: Path, output: Path, first: str) -> None:
        self.window = window
        self.root = root
        self.output = output
        self.catalog = lanes.read_catalog(root)
        self.image_choice = tk.StringVar(value=first)
        self.side = tk.StringVar(value="left")
        self.gap_reason = tk.StringVar(value="occluded")
        self.invalid_reason = tk.StringVar(value="uncertain_mark")
        self.unobservable_reason = tk.StringVar(value="unidentifiable")
        self.invalid = tk.BooleanVar(value=False)
        self.status = tk.StringVar()
        self.photo: ImageTk.PhotoImage | None = None
        self.canvas = tk.Canvas(window, background="#202328", highlightthickness=0)
        self.view: lanes.ViewTransform | None = None
        self.zoom = 1.0
        self.pan = (0.0, 0.0)
        self.drag: tuple[int, int] | None = None
        self.active_segment: int | None = None
        self.undo: list[lanes.Document] = []
        self.dirty = False
        self.source_image: Image.Image | None = None
        self.overlay_visible = tk.BooleanVar(value=True)
        self._build()
        self._load(first)

    def _build(self) -> None:
        self.window.title("Original JPEG Lane Annotation")
        self.window.geometry("1200x790")
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        first = ttk.Frame(self.window, padding=4)
        first.pack(fill="x")
        choice = ttk.Combobox(first, textvariable=self.image_choice, values=tuple(self.catalog),
                              width=3, state="readonly")
        choice.pack(side="left")
        choice.bind("<<ComboboxSelected>>", lambda _: self.switch_image())
        for side in lanes.SIDES:
            ttk.Radiobutton(first, text=side.title(), variable=self.side, value=side,
                            command=self.new_segment).pack(side="left")
        for label, callback in (
            ("New segment", self.new_segment), ("Continue last", self.continue_segment),
            ("Remove last point", self.remove_last_point), ("Undo", self.undo_edit), ("Fit", self.fit),
            ("Save draft", lambda: self.save("draft")), ("Complete + overlay", lambda: self.save("complete")),
            ("Rebuild saved overlay", self.rebuild),
        ):
            ttk.Button(first, text=label, command=callback).pack(side="left", padx=2)
        ttk.Checkbutton(first, text="Show markers", variable=self.overlay_visible,
                        command=self.redraw).pack(side="left")
        second = ttk.Frame(self.window, padding=4)
        second.pack(fill="x")
        ttk.Combobox(second, values=lanes.GAP_REASONS, textvariable=self.gap_reason,
                     state="readonly", width=14).pack(side="left")
        ttk.Button(second, text="Record gap", command=self.add_gap).pack(side="left", padx=2)
        ttk.Checkbutton(second, text="Mark click invalid", variable=self.invalid).pack(side="left")
        ttk.Combobox(second, values=lanes.INVALID_REASONS, textvariable=self.invalid_reason,
                     state="readonly", width=16).pack(side="left")
        ttk.Combobox(second, values=lanes.UNOBSERVABLE_REASONS, textvariable=self.unobservable_reason,
                     state="readonly", width=14).pack(side="left", padx=(10, 0))
        ttk.Button(second, text="Set side unobservable", command=self.set_unobservable).pack(side="left", padx=2)
        ttk.Label(self.window, textvariable=self.status, relief="sunken", anchor="w").pack(side="bottom", fill="x")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.redraw())
        self.canvas.bind("<Button-1>", self.add_point)
        self.canvas.bind("<Shift-Button-1>", self.toggle_point)
        self.canvas.bind("<ButtonPress-3>", self.start_pan)
        self.canvas.bind("<B3-Motion>", self.move_pan)
        self.canvas.bind("<MouseWheel>", lambda event: self.zoom_at(event, event.delta > 0))
        self.canvas.bind("<Button-4>", lambda event: self.zoom_at(event, True))
        self.canvas.bind("<Button-5>", lambda event: self.zoom_at(event, False))
        self.window.bind("<Control-z>", lambda _: self.undo_edit())
        self.window.bind("<Control-s>", lambda _: self.save("draft"))

    def _load(self, image_id: str) -> None:
        image = self.catalog[image_id]
        pixels = lanes.open_source(self.root, image)
        path, overlay = output_paths(self.output, image_id)
        try:
            document, revision = lanes.load_annotations(path, image)
        except FileNotFoundError:
            document, revision = lanes.new_annotations(image), None
        self.image, self.pixels = image, pixels
        self.source_image = Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB))
        self.document, self.revision = document, revision
        self.image_choice.set(image_id)
        self.active_segment = None
        self.undo.clear()
        self.dirty = False
        self.fit()
        badge = lanes.overlay_status(overlay, image, revision) if revision else "missing"
        self.status.set(f"Image {image_id} | overlay {badge} | left click to add, right drag to pan, wheel to zoom")

    def switch_image(self) -> None:
        image_id = self.image_choice.get()
        if image_id == self.image.image_id:
            return
        if self.confirm_leave():
            try:
                self._load(image_id)
                return
            except (OSError, ValueError, cv2.error) as exc:
                self.status.set(str(exc))
        self.image_choice.set(self.image.image_id)

    def confirm_leave(self) -> bool:
        return not self.dirty or messagebox.askyesno(
            "Unsaved annotation", "Discard unsaved edits?", parent=self.window
        )

    def close(self) -> None:
        if self.confirm_leave():
            self.window.destroy()

    def fit(self) -> None:
        self.zoom = 1.0
        self.pan = (0.0, 0.0)
        self.redraw()

    def redraw(self) -> None:
        if self.source_image is None:
            return
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if min(width, height) < 2:
            self.view = None
            return
        iw, ih = self.source_image.size
        scale = min(width / iw, height / ih) * self.zoom
        tx = (width - iw * scale) / 2 + self.pan[0]
        ty = (height - ih * scale) / 2 + self.pan[1]
        view = lanes.ViewTransform(tx, ty, scale, scale, width, height)
        preview = render_viewport(self.source_image, view)
        self.photo = ImageTk.PhotoImage(preview, master=self.window)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        if self.overlay_visible.get():
            self.draw_annotations(view)
        self.view = view

    def draw_annotations(self, view: lanes.ViewTransform) -> None:
        def position(point: lanes.Document) -> lanes.Point:
            return view.original_to_display(point["u_px"], point["v_px"])

        for bound in self.document["boundaries"]:
            color = lanes.SIDE_COLORS[bound["side"]]
            markers, edges = lanes.boundary_geometry(bound)
            for a, b in edges:
                self.canvas.create_line(*position(a), *position(b), fill=color, width=2)
            for point, segment_id in markers:
                x, y = position(point)
                if point["valid"]:
                    self.canvas.create_oval(x-3, y-3, x+3, y+3, outline=color, width=2)
                else:
                    self.canvas.create_line(x-4, y-4, x+4, y+4, fill="magenta", width=2)
                    self.canvas.create_line(x-4, y+4, x+4, y-4, fill="magenta", width=2)
                if point["point_index"] == 0:
                    self.canvas.create_text(x+6, y, anchor="w", text=f"{bound['side'][0].upper()}{segment_id}",
                                            fill=color)

    def start_pan(self, event: tk.Event) -> None:
        self.drag = event.x, event.y

    def move_pan(self, event: tk.Event) -> None:
        if self.drag is not None:
            self.pan = self.pan[0] + event.x - self.drag[0], self.pan[1] + event.y - self.drag[1]
            self.drag = event.x, event.y
            self.redraw()

    def zoom_at(self, event: tk.Event, zoom_in: bool) -> None:
        if self.view is None:
            return
        old_zoom = self.zoom
        view = self.view
        self.zoom = max(1.0, min(32.0, self.zoom * (1.25 if zoom_in else 0.8)))
        ratio = self.zoom / old_zoom
        x, y = lanes.device_pixel_center(event.x, event.y)
        self.pan = (
            ratio * self.pan[0] + (1 - ratio) * (x - view.viewport_width / 2),
            ratio * self.pan[1] + (1 - ratio) * (y - view.viewport_height / 2),
        )
        self.redraw()

    def boundary(self) -> lanes.Document:
        return next(item for item in self.document["boundaries"] if item["side"] == self.side.get())

    def before_edit(self) -> None:
        self.undo.append(deepcopy(self.document))
        self.dirty = True
        self.document["state"] = "draft"
        if self.document["annotation_method"] == "agent_visual":
            self.document["annotation_method"] = "mixed"

    def new_segment(self) -> None:
        self.active_segment = None
        self.status.set(f"{self.side.get().title()} | next click starts a segment")

    def continue_segment(self) -> None:
        parts = self.boundary()["parts"]
        if parts and parts[-1]["kind"] == "segment":
            self.active_segment = parts[-1]["segment_id"]
            self.status.set(f"Continuing segment {self.active_segment} | click after its last point")
        else:
            self.status.set("No segment after the last gap. Start a new segment.")

    def refresh_assessment(self, bound: lanes.Document) -> None:
        markers, _ = lanes.boundary_geometry(bound)
        if any(point["valid"] for point, _ in markers):
            bound.update(assessment="observed", unobservable_reason=None)
        elif bound["assessment"] == "observed":
            bound.update(assessment="pending", unobservable_reason=None)

    def remove_last_point(self) -> None:
        bound = self.boundary()
        parts = bound["parts"]
        if not parts or parts[-1]["kind"] != "segment":
            self.status.set("No point at the end of this side. Gaps remain recorded.")
            return
        self.before_edit()
        points = parts[-1]["points"]
        points.pop()
        if not points:
            parts.pop()
            self.active_segment = None
        self.refresh_assessment(bound)
        self.status.set("Removed last point | undo is available | unsaved")
        self.redraw()

    def _map_edit_pointer(
        self, event: tk.Event
    ) -> tuple[lanes.ViewTransform, lanes.Point, lanes.Point] | None:
        view = self.view
        if view is None or (view.viewport_width, view.viewport_height) != (
            self.canvas.winfo_width(), self.canvas.winfo_height()
        ):
            self.status.set("Pointer rejected: stale viewport")
            return None
        display = lanes.device_pixel_center(event.x, event.y)
        try:
            original = view.display_to_original(*display, self.image)
        except lanes.AnnotationError as exc:
            self.status.set(str(exc))
            return None
        return view, display, original

    def toggle_point(self, event: tk.Event) -> None:
        mapped = self._map_edit_pointer(event)
        if mapped is None:
            return
        view, (x, y), _ = mapped
        bound = self.boundary()
        markers, _ = lanes.boundary_geometry(bound)
        nearest, smallest = None, 8 ** 2
        for point, _ in markers:
            u, v = view.original_to_display(point["u_px"], point["v_px"])
            if not (0 <= u < view.viewport_width and 0 <= v < view.viewport_height):
                continue
            distance = (u - x) ** 2 + (v - y) ** 2
            if distance < smallest:
                nearest, smallest = point, distance
        if nearest is None:
            self.status.set("No point of the selected side within 8 display pixels")
            return
        self.before_edit()
        valid = not nearest["valid"]
        nearest.update(valid=valid, invalid_reason=None if valid else self.invalid_reason.get())
        self.refresh_assessment(bound)
        self.status.set(f"Point validity set to {valid} | unsaved")
        self.redraw()

    def add_point(self, event: tk.Event) -> None:
        mapped = self._map_edit_pointer(event)
        if mapped is None:
            return
        _, _, (u_px, v_px) = mapped
        self.before_edit()
        bound = self.boundary()
        parts = bound["parts"]
        if self.active_segment is None:
            next_id = max((part["segment_id"] for part in parts if part["kind"] == "segment"), default=-1) + 1
            self.active_segment = next_id
            parts.append({"kind": "segment", "segment_id": next_id, "points": []})
        points = parts[-1]["points"]
        valid = not self.invalid.get()
        points.append({
            "point_index": len(points), "u_px": u_px, "v_px": v_px,
            "valid": valid, "invalid_reason": None if valid else self.invalid_reason.get(),
        })
        if valid:
            bound.update(assessment="observed", unobservable_reason=None)
        self.status.set(f"{self.side.get().title()} | original ({u_px:.2f}, {v_px:.2f}) | unsaved")
        self.redraw()

    def add_gap(self) -> None:
        self.before_edit()
        self.boundary()["parts"].append({"kind": "gap", "reason": self.gap_reason.get()})
        self.new_segment()

    def set_unobservable(self) -> None:
        bound = self.boundary()
        if bound["assessment"] == "observed":
            self.status.set("Side has valid points. Undo them before marking unobservable.")
            return
        self.before_edit()
        bound.update(assessment="unobservable", unobservable_reason=self.unobservable_reason.get())
        self.new_segment()
        self.status.set(f"{self.side.get().title()} | unobservable: {self.unobservable_reason.get()} | unsaved")

    def undo_edit(self) -> None:
        if self.undo:
            self.document = self.undo.pop()
            self.dirty = True
            self.active_segment = None
            self.redraw()
            self.status.set("Undone | unsaved")

    def save(self, state: str) -> None:
        path, _ = output_paths(self.output, self.image.image_id)
        candidate = {**self.document, "state": state}
        try:
            revision = lanes.save_annotations(path, self.image, candidate, self.revision)
        except (OSError, ValueError) as exc:
            self.status.set(f"Save failed: {exc}")
            return
        self.revision, self.document, self.dirty = revision, candidate, False
        if state == "complete":
            self.rebuild()
        else:
            self.status.set(f"Saved draft {revision[:12]} | overlay may need rebuilding")

    def rebuild(self) -> None:
        path, target = output_paths(self.output, self.image.image_id)
        try:
            revision = lanes.render_overlay(self.image, self.pixels, path, target)
        except (OSError, ValueError, cv2.error) as exc:
            self.status.set(f"Overlay failed: {exc}")
            return
        self.status.set(f"Rebuilt saved overlay {revision[:12]} | {target.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=("edit", "render", "check"), default="edit")
    parser.add_argument("--image", choices=("1", "2", "3", "4"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="Defaults to ROOT/outputs/phase_02")
    args = parser.parse_args()
    output = args.output or args.root / "outputs/phase_02"
    try:
        if args.command == "edit":
            enable_dpi_awareness()
            window = tk.Tk()
            Editor(window, args.root, output, args.image or "1")
            window.mainloop()
        else:
            catalog = lanes.read_catalog(args.root)
            ids = (args.image,) if args.image else tuple(catalog)
            all_current = True
            for image_id in ids:
                image = catalog[image_id]
                pixels = lanes.open_source(args.root, image)
                path, target = output_paths(output, image_id)
                if args.command == "render":
                    lanes.render_overlay(image, pixels, path, target)
                document, revision = lanes.load_annotations(path, image)
                status = lanes.overlay_status(target, image, revision)
                all_current &= status == "current"
                print(json.dumps({
                    "image_id": image_id, "source_sha256": image.source_sha256,
                    "json_sha256": revision, "overlay": status, **lanes.summarize(document),
                }, allow_nan=False))
            if not all_current:
                return 2
    except (OSError, ValueError, cv2.error, tk.TclError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
