import contextlib
import copy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image, PngImagePlugin

from src.annotate_lanes import main, render_viewport
from src import lane_annotation as lanes


def point(index, x, y, valid=True):
    return {
        "point_index": index, "u_px": x, "v_px": y, "valid": valid,
        "invalid_reason": None if valid else "uncertain_mark",
    }


def segment(index, points):
    return {"kind": "segment", "segment_id": index, "points": points}


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.image = lanes.ImageRef("1", "source.jpg", "a" * 64, 128, 80)
        self.path = self.root / "image_1.json"
        self.overlay = self.root / "image_1.png"
        self.pixels = np.zeros((80, 128, 3), dtype=np.uint8)
        self.document = lanes.new_annotations(self.image)
        self.document["state"] = "complete"
        left, right = self.document["boundaries"]
        left.update(assessment="observed", parts=[
            segment(0, [point(0, 10.5, 60), point(1, 35, 60), point(2, 45, 57, False), point(3, 53, 50)]),
            {"kind": "gap", "reason": "occluded"},
            segment(1, [point(0, 17, 23), point(1, 36, 23)]),
        ])
        right.update(assessment="observed", parts=[segment(0, [point(0, 100, 74), point(1, 107, 40)])])

    def test_independent_display_anchor_and_round_trip(self):
        source = lanes.ImageRef("1", "source.jpg", "a" * 64, 3840, 2160)
        view = lanes.ViewTransform(73.125, -27.5, 0.5, 0.5, 2100, 1200)
        np.testing.assert_allclose(view.original_to_display(3214.25, 875.5), (1680.5, 410.5), atol=1e-6, rtol=0)
        np.testing.assert_allclose(view.display_to_original(1680.5, 410.5, source),
                                   (3214.25, 875.5), atol=1e-6, rtol=0)
        points = [(0, 0), (3839, 0), (0, 2159), (3839, 2159), (215.375, 916.25)]
        for scale in (0.25, 0.333333, 0.75, 1.125, 2.37):
            view = lanes.ViewTransform(2.1, 5.7, scale, scale * 0.999, 10000, 5300)
            errors = [np.abs(np.subtract(view.display_to_original(*view.original_to_display(*xy), source), xy)).max()
                      for xy in points]
            self.assertLessEqual(max(errors), 1e-6)

    def test_pointer_bounds_clipping_and_invalid_scale(self):
        view = lanes.ViewTransform(-4, 6, 0.5, 0.5, 50, 60)
        for x, y, reason in ((-2, 7, "viewport"), (0, 6, "v_px"), (50, 20, "viewport"),
                             (30, 50, "v_px"), (float("nan"), 20, "viewport")):
            with self.subTest(x=x, y=y), self.assertRaisesRegex(lanes.AnnotationError, reason):
                view.display_to_original(x, y, self.image)
        for sx in (0, -1, float("inf")):
            with self.subTest(sx=sx), self.assertRaisesRegex(lanes.AnnotationError, "view"):
                lanes.ViewTransform(0, 0, sx, 1, 60, 60)

    def test_device_pixel_events_at_four_dpr_values(self):
        u, v = 42.125, 29.375
        for dpr in (1, 1.25, 1.5, 2):
            view = lanes.ViewTransform(7.25, 6.75, 1.17, 1.31, 170, 150)
            x, y = view.original_to_display(u, v)
            event = (int(x * dpr), int(y * dpr))
            mapped = view.display_to_original(*lanes.device_pixel_center(*event, dpr), self.image)
            independent = ((event[0] + 0.5) / dpr, (event[1] + 0.5) / dpr)
            self.assertEqual(lanes.device_pixel_center(*event, dpr), independent)
            self.assertLessEqual(abs(mapped[0] - u), 0.5 / (view.sx * dpr) + 1e-6)
            self.assertLessEqual(abs(mapped[1] - v), 0.5 / (view.sy * dpr) + 1e-6)

    def test_viewport_raster_and_pointer_share_pixel_centers(self):
        lattice = Image.new("RGB", (8, 6))
        color = (210, 99, 51)
        lattice.putpixel((3, 2), color)
        small = lanes.ImageRef("1", "source.jpg", "", 8, 6)
        view = lanes.ViewTransform(2, 3, 1, 1, 13, 12)
        shown = render_viewport(lattice, view)
        self.assertEqual(shown.getpixel((5, 5)), color)
        self.assertEqual(view.display_to_original(*lanes.device_pixel_center(5, 5), small), (3, 2))
        self.assertEqual(shown.getpixel((0, 0)), (32, 35, 40))

    def test_source_identity_swapped_bytes_dimensions_and_corrupt_jpeg(self):
        data = cv2.imencode(".jpg", self.pixels)[1].tobytes()
        (self.root / "source.jpg").write_bytes(data)
        ref = lanes.ImageRef("1", "source.jpg", lanes.sha256(data), 128, 80)
        self.assertEqual(lanes.open_source(self.root, ref).shape, (80, 128, 3))
        with self.assertRaisesRegex(lanes.AnnotationError, "dimensions"):
            lanes.open_source(self.root, lanes.ImageRef("1", "source.jpg", ref.source_sha256, 127, 80))
        other_data = cv2.imencode(".jpg", np.full_like(self.pixels, 220))[1].tobytes()
        (self.root / "source.jpg").write_bytes(other_data)
        with self.assertRaisesRegex(lanes.AnnotationError, "source_sha256"):
            lanes.open_source(self.root, ref)
        corrupt = b"\xff\xd8 invalid data"
        (self.root / "source.jpg").write_bytes(corrupt)
        with self.assertRaisesRegex(lanes.AnnotationError, "decode"):
            lanes.open_source(self.root, lanes.ImageRef("1", "source.jpg", lanes.sha256(corrupt), 128, 80))

    def test_round_trip_is_exact_with_draft_and_invalid_points(self):
        self.document["state"] = "draft"
        rev = lanes.save_annotations(self.path, self.image, self.document, None)
        got, read_revision = lanes.load_annotations(self.path, self.image)
        self.assertEqual(got, self.document)
        self.assertEqual(rev, read_revision)
        self.assertEqual(got["boundaries"][0]["parts"][0]["points"][0]["u_px"], 10.5)
        wrong_image = lanes.ImageRef("2", "source.jpg", self.image.source_sha256, 128, 80)
        with self.assertRaisesRegex(lanes.AnnotationError, "image_id"):
            lanes.load_annotations(self.path, wrong_image)

    def test_f01_both_sides_normal_no_edges_across_invalid_or_gap(self):
        summary = lanes.summarize(self.document)
        self.assertEqual(summary["state"], "complete")
        self.assertEqual({side: summary["sides"][side]["drawable_segments"] for side in lanes.SIDES},
                         {"left": 2, "right": 1})
        self.assertEqual(summary["sides"]["left"]["isolated_valid_points"], 1)
        _, edges = lanes.boundary_geometry(self.document["boundaries"][0])
        self.assertEqual([(a["u_px"], b["u_px"]) for a, b in edges], [(10.5, 35), (17, 36)])

    def test_f01_singleton_and_both_unobservable_are_distinct_from_drawable(self):
        doc = copy.deepcopy(self.document)
        left, right = doc["boundaries"]
        left["parts"] = [segment(0, [point(0, 2, 3)])]
        right.update(assessment="unobservable", unobservable_reason="occluded",
                     parts=[{"kind": "gap", "reason": "occluded"}])
        lanes.validate_annotations(doc, self.image)
        result = lanes.summarize(doc)["sides"]
        self.assertEqual((result["left"]["drawable_segments"], result["left"]["isolated_valid_points"]), (0, 1))
        self.assertEqual(result["right"]["assessment"], "unobservable")
        left.update(assessment="unobservable", unobservable_reason="out_of_frame",
                    parts=[segment(0, [point(0, 2, 3, False)])])
        lanes.validate_annotations(doc, self.image)
        result = lanes.summarize(doc)["sides"]
        self.assertEqual([result[side]["assessment"] for side in lanes.SIDES], ["unobservable"] * 2)
        self.assertEqual([result[side]["edges"] for side in lanes.SIDES], [0, 0])
        self.assertEqual(result["left"]["invalid_points"], 1)

    def test_f02_invalid_json_rejected_on_read_and_save(self):
        current = lanes.save_annotations(self.path, self.image, self.document, None)
        candidates = self.root / "candidates.json"

        def first_point(doc):
            return doc["boundaries"][0]["parts"][0]["points"][0]

        cases = [
            ("schema_version", lambda doc: doc.update(schema_version=2)),
            ("side", lambda doc: doc["boundaries"][1].update(side="left")),
            ("point_index", lambda doc: first_point(doc).update(point_index=1)),
            ("u_px", lambda doc: first_point(doc).update(u_px=float("nan"))),
            ("v_px", lambda doc: first_point(doc).update(v_px=float("inf"))),
            ("u_px", lambda doc: first_point(doc).update(u_px=-0.001)),
            ("v_px", lambda doc: first_point(doc).update(v_px=80)),
            ("assessment", lambda doc: doc["boundaries"][0].update(
                assessment="unobservable", unobservable_reason="occluded")),
            ("invalid_reason", lambda doc: first_point(doc).update(valid=False)),
            ("segment_id", lambda doc: doc["boundaries"][0]["parts"][2].update(segment_id=0)),
            ("source_sha256", lambda doc: doc.update(source_sha256="b" * 64)),
        ]
        for index, (field, mutate) in enumerate(cases):
            with self.subTest(index=index, field=field):
                bad = copy.deepcopy(self.document)
                mutate(bad)
                candidates.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaisesRegex(lanes.AnnotationError, field):
                    lanes.load_annotations(candidates, self.image)
                with self.assertRaisesRegex(lanes.AnnotationError, field):
                    lanes.save_annotations(self.path, self.image, bad, current)
                self.assertEqual(lanes.sha256(self.path.read_bytes()), current)

    def test_storage_conflict_and_injected_failures_leave_old_revision(self):
        current = lanes.save_annotations(self.path, self.image, self.document, None)
        changed = copy.deepcopy(self.document)
        changed["state"] = "draft"
        with self.assertRaisesRegex(lanes.RevisionConflict, "stale base"):
            lanes.save_annotations(self.path, self.image, changed, "bad")
        lock = self.path.with_suffix(".lock")
        lock.touch()
        with self.assertRaisesRegex(lanes.RevisionConflict, "another writer"):
            lanes.save_annotations(self.path, self.image, changed, current)
        lock.unlink()
        for step in ("fsync", "replace"):
            with self.subTest(step=step), patch.object(lanes.os, step, side_effect=OSError("injected")):
                with self.assertRaisesRegex(OSError, "injected"):
                    lanes.save_annotations(self.path, self.image, changed, current)
            self.assertEqual(lanes.sha256(self.path.read_bytes()), current)
            self.assertEqual(list(self.root.iterdir()), [self.path])
        newest = lanes.save_annotations(self.path, self.image, changed, current)
        with self.assertRaisesRegex(lanes.RevisionConflict, "stale base"):
            lanes.save_annotations(self.path, self.image, self.document, current)
        self.assertEqual(lanes.sha256(self.path.read_bytes()), newest)

    def test_native_overlay_no_bridge_with_version_and_source_checks(self):
        revision = lanes.save_annotations(self.path, self.image, self.document, None)
        self.assertEqual(lanes.overlay_status(self.overlay, self.image, revision), "missing")
        lanes.render_overlay(self.image, self.pixels, self.path, self.overlay)
        self.assertEqual(lanes.overlay_status(self.overlay, self.image, revision), "current")
        with Image.open(self.overlay) as rendered:
            self.assertEqual(rendered.size, (128, 80))
            self.assertEqual(rendered.info["annotation_sha256"], revision)
            self.assertEqual(rendered.getpixel((24, 60)), (0, 229, 255))
            self.assertEqual(rendered.getpixel((50, 51)), (0, 0, 0))
            self.assertEqual(rendered.getpixel((25, 39)), (0, 0, 0))
        changed = copy.deepcopy(self.document)
        changed["state"] = "draft"
        new_rev = lanes.save_annotations(self.path, self.image, changed, revision)
        self.assertNotEqual(revision, new_rev)
        self.assertEqual(lanes.overlay_status(self.overlay, self.image, new_rev), "needs_regeneration")
        lanes.render_overlay(self.image, self.pixels, self.path, self.overlay)
        self.assertEqual(lanes.overlay_status(self.overlay, self.image, new_rev), "current")
        metadata = PngImagePlugin.PngInfo()
        for field, value in {"image_id": "1", "source_sha256": "x", "annotation_sha256": new_rev}.items():
            metadata.add_text(field, value)
        Image.new("RGB", (128, 80)).save(self.overlay, pnginfo=metadata)
        self.assertEqual(lanes.overlay_status(self.overlay, self.image, new_rev), "needs_regeneration")

    def test_marker_rounding_bounds(self):
        for x, y in ((0, 0), (127, 79), (10.5, 12.5), (2.4999, 9.9999)):
            u, v = lanes.anchor(x, y)
            self.assertLessEqual(max(abs(u - x), abs(v - y)), 0.5)
        self.assertEqual(lanes.anchor(10.5, 12.5), (11, 13))

    def test_cli_check_detects_stale_overlay_and_render_repairs(self):
        root = self.root / "output"
        path = root / "annotations" / "image_1.json"
        rev = lanes.save_annotations(path, self.image, self.document, None)
        with (
            patch.object(lanes, "read_catalog", return_value={"1": self.image}),
            patch.object(lanes, "open_source", return_value=self.pixels),
            contextlib.redirect_stdout(io.StringIO()) as report,
        ):
            cmd = ["--image", "1", "--output", str(root)]
            with patch("sys.argv", ["annotate", "render", *cmd]):
                self.assertEqual(main(), 0)
            changed = {**self.document, "state": "draft"}
            lanes.save_annotations(path, self.image, changed, rev)
            with patch("sys.argv", ["annotate", "check", *cmd]):
                self.assertEqual(main(), 2)
            with patch("sys.argv", ["annotate", "render", *cmd]):
                self.assertEqual(main(), 0)
        self.assertEqual([json.loads(row)["overlay"] for row in report.getvalue().splitlines()],
                         ["current", "needs_regeneration", "current"])


if __name__ == "__main__":
    unittest.main()
