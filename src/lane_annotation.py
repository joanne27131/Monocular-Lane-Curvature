"""Source-pixel lane annotations, revision-safe storage, and overlay rendering."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageDraw, PngImagePlugin

Document = dict[str, Any]
Raster = NDArray[np.uint8]
Point = tuple[float, float]
Pixel = tuple[int, int]
Marker = tuple[Document, int]
Edge = tuple[Document, Document]
SIDES = ("left", "right")
GAP_REASONS = ("occluded", "paint_gap", "out_of_frame", "unidentifiable")
INVALID_REASONS = ("occluded", "glare", "uncertain_mark", "operator_rejected")
UNOBSERVABLE_REASONS = ("occluded", "out_of_frame", "unidentifiable")
SIDE_COLORS = {"left": "#00e5ff", "right": "#ffae30"}


class AnnotationError(ValueError):
    """An input or stored document violates the annotation contract."""


class RevisionConflict(AnnotationError):
    """An editor's base revision differs from the current revision."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class ImageRef:
    image_id: str
    source_relpath: str
    source_sha256: str
    width_px: int
    height_px: int

    def fields(self) -> Document:
        return {
            "image_id": self.image_id,
            "source_relpath": self.source_relpath,
            "source_sha256": self.source_sha256,
            "width_px": self.width_px,
            "height_px": self.height_px,
        }


def read_catalog(root: Path) -> dict[str, ImageRef]:
    inventory = json.loads(
        (root / "outputs/phase_00/inventory_2026-12-13.json").read_text(encoding="utf-8")
    )
    indexed = {image["id"]: image for image in inventory["images"]}
    catalog: dict[str, ImageRef] = {}
    with (root / "data/manifest.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            image_id = row["id"]
            item = indexed.get(image_id)
            name = row["filename"]
            size = int(row["width"]), int(row["height"])
            if (
                image_id in catalog or item is None or Path(name).name != name
                or size != (3840, 2160) or size != (item["width_px"], item["height_px"])
            ):
                raise AnnotationError(f"manifest[{image_id}]: source does not match inventory")
            catalog[image_id] = ImageRef(image_id, f"data/images/{name}", item["sha256"], *size)
    if set(catalog) != {"1", "2", "3", "4"} or len(indexed) != len(catalog):
        raise AnnotationError("manifest: expected the four inventoried source IDs")
    return catalog


def open_source(root: Path, image: ImageRef) -> Raster:
    field = f"source[{image.image_id}]"
    try:
        data = (root / image.source_relpath).read_bytes()
    except OSError as exc:
        raise AnnotationError(f"{field}: unable to read JPEG ({exc})") from exc
    if sha256(data) != image.source_sha256:
        raise AnnotationError(f"{field}.source_sha256: JPEG bytes do not match the inventory")
    if not data.startswith(b"\xff\xd8"):
        raise AnnotationError(f"{field}: invalid JPEG signature")
    pixels = cv2.imdecode(
        np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION
    )
    if pixels is None:
        raise AnnotationError(f"{field}: unable to decode JPEG")
    if pixels.shape[:2] != (image.height_px, image.width_px):
        raise AnnotationError(f"{field}.dimensions: decoded dimensions differ from inventory")
    return pixels


@dataclass(frozen=True)
class ViewTransform:
    tx: float
    ty: float
    sx: float
    sy: float
    viewport_width: int
    viewport_height: int

    def __post_init__(self) -> None:
        if (
            not all(map(math.isfinite, (self.tx, self.ty, self.sx, self.sy)))
            or min(self.sx, self.sy) <= 0
            or min(self.viewport_width, self.viewport_height) <= 0
        ):
            raise AnnotationError("view: expected finite offsets and positive scale and viewport")

    def original_to_display(self, u_px: float, v_px: float) -> Point:
        return self.tx + self.sx * (u_px + 0.5), self.ty + self.sy * (v_px + 0.5)

    def display_to_original(self, x: float, y: float, image: ImageRef) -> Point:
        if not (0 <= x < self.viewport_width and 0 <= y < self.viewport_height):
            raise AnnotationError("pointer: outside the viewport")
        u_px = (x - self.tx) / self.sx - 0.5
        v_px = (y - self.ty) / self.sy - 0.5
        return (
            _viewport_coordinate(u_px, image.width_px, "u_px"),
            _viewport_coordinate(v_px, image.height_px, "v_px"),
        )


def _viewport_coordinate(value: float, size: int, field: str) -> float:
    if -1e-9 <= value <= size - 1 + 1e-9:
        return max(0.0, min(value, float(size - 1)))
    raise AnnotationError(f"pointer.{field}: outside the source-pixel center range")


def device_pixel_center(x: int, y: int, dpr: float = 1.0) -> Point:
    if not math.isfinite(dpr) or dpr <= 0:
        raise AnnotationError("pointer.dpr: expected a finite positive scale")
    return (x + 0.5) / dpr, (y + 0.5) / dpr


def new_annotations(image: ImageRef, method: str = "manual") -> Document:
    return {
        "schema_version": 1,
        **image.fields(),
        "pixel_space": "original_jpeg",
        "state": "draft",
        "annotation_method": method,
        "boundaries": [
            {
                "lane_id": "ego", "side": side, "assessment": "pending",
                "unobservable_reason": None, "parts": [],
            }
            for side in SIDES
        ],
    }


def _require(condition: bool, field: str, reason: str) -> None:
    if not condition:
        raise AnnotationError(f"{field}: {reason}")


def _object(value: Any, fields: str, path: str) -> Document:
    expected = set(fields.split())
    _require(isinstance(value, dict), path, "expected an object")
    missing = expected - value.keys()
    extra = value.keys() - expected
    _require(not missing and not extra, path, f"missing {sorted(missing)}, unexpected {sorted(extra, key=str)}")
    return value


def _in_bounds(value: Any, size: int) -> bool:
    return type(value) in (int, float) and 0 <= value <= size - 1


def validate_annotations(document: Any, image: ImageRef) -> None:
    doc = _object(
        document,
        "schema_version image_id source_relpath source_sha256 width_px height_px "
        "pixel_space state annotation_method boundaries",
        "document",
    )
    _require(type(doc["schema_version"]) is int and doc["schema_version"] == 1,
             "schema_version", "unsupported schema, expected 1")
    for field, value in image.fields().items():
        _require(type(doc[field]) is type(value) and doc[field] == value, field, "source identity mismatch")
    _require(doc["pixel_space"] == "original_jpeg", "pixel_space", "expected original_jpeg")
    _require(doc["state"] in ("draft", "complete"), "state", "expected draft or complete")
    _require(doc["annotation_method"] in ("manual", "agent_visual", "mixed"),
             "annotation_method", "unsupported method")
    boundaries = doc["boundaries"]
    _require(isinstance(boundaries, list) and len(boundaries) == 2,
             "boundaries", "expected one left and one right boundary")
    seen: set[str] = set()
    for bi, item in enumerate(boundaries):
        path = f"boundaries[{bi}]"
        bound = _object(item, "lane_id side assessment unobservable_reason parts", path)
        side = bound["side"]
        _require(side in SIDES and side not in seen, f"{path}.side", "unknown or duplicate side")
        seen.add(side)
        _require(bound["lane_id"] == "ego", f"{path}.lane_id", "expected ego")
        state, reason = bound["assessment"], bound["unobservable_reason"]
        _require(state in ("pending", "observed", "unobservable"), f"{path}.assessment", "unknown assessment")
        _require(doc["state"] != "complete" or state != "pending",
                 f"{path}.assessment", "complete document requires a side assessment")
        _require(reason in UNOBSERVABLE_REASONS if state == "unobservable" else reason is None,
                 f"{path}.unobservable_reason", "required for unobservable; otherwise null")
        valid_points = _validate_parts(bound["parts"], image, f"{path}.parts")
        _require((valid_points > 0) == (state == "observed"),
                 f"{path}.assessment", "observed requires valid points; other states forbid them")


def _validate_parts(parts: Any, image: ImageRef, path: str) -> int:
    _require(isinstance(parts, list), path, "expected an ordered array")
    ids: set[int] = set()
    valid_count = 0
    for index, value in enumerate(parts):
        loc = f"{path}[{index}]"
        _require(isinstance(value, dict), loc, "expected segment or gap object")
        if value.get("kind") == "gap":
            gap = _object(value, "kind reason", loc)
            _require(gap["reason"] in GAP_REASONS, f"{loc}.reason", "unknown gap reason")
            continue
        part = _object(value, "kind segment_id points", loc)
        _require(part["kind"] == "segment", f"{loc}.kind", "expected segment or gap")
        sid = part["segment_id"]
        _require(type(sid) is int and sid >= 0 and sid not in ids,
                 f"{loc}.segment_id", "expected unique nonnegative integer")
        ids.add(sid)
        _require(isinstance(part["points"], list) and bool(part["points"]),
                 f"{loc}.points", "expected at least one point")
        for j, value in enumerate(part["points"]):
            point_path = f"{loc}.points[{j}]"
            point = _object(value, "point_index u_px v_px valid invalid_reason", point_path)
            _require(type(point["point_index"]) is int and point["point_index"] == j,
                     f"{point_path}.point_index", "point indices must be consecutive from 0")
            for field, size in (("u_px", image.width_px), ("v_px", image.height_px)):
                _require(_in_bounds(point[field], size), f"{point_path}.{field}",
                         f"expected finite coordinate in [0, {size - 1}]")
            valid = point["valid"]
            _require(type(valid) is bool, f"{point_path}.valid", "expected boolean")
            reason = point["invalid_reason"]
            _require(reason is None if valid else reason in INVALID_REASONS,
                     f"{point_path}.invalid_reason", "required for invalid point; otherwise null")
            valid_count += valid
    return valid_count


def _distinct_object(pairs: list[tuple[str, Any]]) -> Document:
    result = {}
    for name, value in pairs:
        _require(name not in result, name, "duplicate JSON key")
        result[name] = value
    return result


def _decode_annotations(data: bytes, image: ImageRef) -> Document:
    try:
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=_distinct_object)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise AnnotationError(f"document: invalid UTF-8 JSON ({exc})") from exc
    validate_annotations(doc, image)
    return doc


def load_annotations(path: Path, image: ImageRef) -> tuple[Document, str]:
    data = path.read_bytes()
    return _decode_annotations(data, image), sha256(data)


def _verified_write(path: Path, data: bytes, verify: Callable[[bytes], object]) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
            file.close()
            staged = temporary.read_bytes()
            _require(staged == data, str(path), "staged file differs from requested bytes")
            verify(staged)
            os.replace(temporary, path)
            _require(path.read_bytes() == data, str(path), "commit status uncertain; inspect saved revision")
        finally:
            file.close()
            temporary.unlink(missing_ok=True)


def save_annotations(
    path: Path, image: ImageRef, document: Document, expected_revision: str | None
) -> str:
    validate_annotations(document, image)
    data = (json.dumps(document, indent=2, allow_nan=False) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    try:
        handle = lock.open("x", encoding="ascii")
    except FileExistsError as exc:
        raise RevisionConflict(f"{path.name}: another writer holds {lock.name}") from exc
    try:
        with handle:
            handle.write(f"{os.getpid()}\n")
        try:
            current = sha256(path.read_bytes())
        except FileNotFoundError:
            current = None
        if current != expected_revision:
            raise RevisionConflict(f"{path.name}: stale base {expected_revision}; current={current}")
        _verified_write(path, data, lambda content: _decode_annotations(content, image))
        return sha256(data)
    finally:
        lock.unlink(missing_ok=True)


def anchor(u_px: float, v_px: float) -> Pixel:
    return math.floor(u_px + 0.5), math.floor(v_px + 0.5)


def boundary_geometry(boundary: Document) -> tuple[list[Marker], list[Edge]]:
    """Return drawable (point, segment ID) pairs and adjacent valid edges."""
    markers: list[Marker] = []
    edges: list[Edge] = []
    for part in boundary["parts"]:
        if part["kind"] == "gap":
            continue
        points = part["points"]
        markers.extend((point, part["segment_id"]) for point in points)
        edges.extend((a, b) for a, b in zip(points, points[1:]) if a["valid"] and b["valid"])
    return markers, edges


def summarize(document: Document) -> Document:
    result = {"state": document["state"], "sides": {}}
    for boundary in document["boundaries"]:
        markers, edges = boundary_geometry(boundary)
        connected = {id(point) for edge in edges for point in edge}
        valid = [point for point, _ in markers if point["valid"]]
        segments = [part for part in boundary["parts"] if part["kind"] == "segment"]
        result["sides"][boundary["side"]] = {
            "assessment": boundary["assessment"],
            "unobservable_reason": boundary["unobservable_reason"],
            "segments": len(segments),
            "drawable_segments": sum(
                any(a["valid"] and b["valid"] for a, b in zip(part["points"], part["points"][1:]))
                for part in segments
            ),
            "edges": len(edges),
            "valid_points": len(valid),
            "invalid_points": len(markers) - len(valid),
            "isolated_valid_points": sum(id(point) not in connected for point in valid),
            "gap_reasons": [part["reason"] for part in boundary["parts"] if part["kind"] == "gap"],
        }
    return result


def _anchor(point: Document) -> Pixel:
    return anchor(point["u_px"], point["v_px"])


def render_overlay(image: ImageRef, pixels: Raster, document_path: Path, output: Path) -> str:
    document, revision = load_annotations(document_path, image)
    _require(pixels.shape[:2] == (image.height_px, image.width_px),
             "overlay.dimensions", "source raster dimensions differ")
    picture = Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(picture)
    for boundary in document["boundaries"]:
        side = boundary["side"]
        color = SIDE_COLORS[side]
        markers, edges = boundary_geometry(boundary)
        for a, b in edges:
            draw.line([_anchor(a), _anchor(b)], fill=color, width=2)
        for point, segment_id in markers:
            u, v = _anchor(point)
            radius = 5
            if point["valid"]:
                draw.ellipse((u-radius, v-radius, u+radius, v+radius), outline=color, width=2)
            else:
                draw.line((u-radius, v-radius, u+radius, v+radius), fill="magenta", width=2)
                draw.line((u-radius, v+radius, u+radius, v-radius), fill="magenta", width=2)
            draw.text((u + 8, v), f"{side[0].upper()}{segment_id}.{point['point_index']}",
                      fill=color if point["valid"] else "magenta", stroke_width=1, stroke_fill="black")
    metadata = PngImagePlugin.PngInfo()
    for key, value in _overlay_identity(image, revision).items():
        metadata.add_text(key, value)
    data = io.BytesIO()
    picture.save(data, format="PNG", pnginfo=metadata)
    output.parent.mkdir(parents=True, exist_ok=True)

    def verify(payload: bytes) -> None:
        with Image.open(io.BytesIO(payload)) as reloaded:
            reloaded.load()
            _require(_overlay_matches(reloaded, image, revision), "overlay", "PNG identity mismatch")

    _verified_write(output, data.getvalue(), verify)
    return revision


def _overlay_identity(image: ImageRef, revision: str) -> dict[str, str]:
    return {"image_id": image.image_id, "source_sha256": image.source_sha256, "annotation_sha256": revision}


def _overlay_matches(picture: Image.Image, image: ImageRef, revision: str) -> bool:
    return (
        picture.format == "PNG" and picture.size == (image.width_px, image.height_px)
        and all(picture.info.get(key) == value for key, value in _overlay_identity(image, revision).items())
    )


def overlay_status(path: Path, image: ImageRef, revision: str) -> str:
    try:
        with Image.open(path) as picture:
            picture.load()
            if _overlay_matches(picture, image, revision):
                return "current"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "needs_regeneration"
    return "needs_regeneration"
