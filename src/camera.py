"""OpenCV camera geometry in the local X-forward, Y-left, Z-up frame."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
StatusArray = NDArray[np.str_]
PixelSpace = Literal["distorted", "undistorted"]

_ZERO_VECTOR = np.zeros(3, dtype=np.float64)
_WORLD_TO_CAMERA_AT_ZERO = np.array(
    [[0.0, -1.0, 0.0], [0.0, 0.0, -1.0], [1.0, 0.0, 0.0]]
)
_UNDISTORT_CRITERIA = (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 200, 1e-9)
_UNDISTORT_MAX_ERROR_PX = 1e-6


def _read_only_array(values: ArrayLike, shape: tuple[int, ...], name: str) -> FloatArray:
    array = np.array(values, dtype=np.float64, copy=True)
    if array.shape != shape or not np.isfinite(array).all():
        raise ValueError(f"{name} must be finite with shape {shape}")
    array.setflags(write=False)
    return array


def _point_batch(values: ArrayLike, columns: int) -> FloatArray:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != columns:
        raise ValueError(f"Expected a point array with shape (N, {columns})")
    return array


@dataclass(frozen=True, init=False)
class CameraIntrinsics:
    """Intrinsics for a declared pixel space, in OpenCV coefficient order."""

    image_size_px: tuple[int, int]
    matrix_px: FloatArray
    distortion: FloatArray
    pixel_space: PixelSpace

    def __init__(
        self,
        image_size_px: tuple[int, int],
        matrix_px: ArrayLike,
        distortion: ArrayLike,
        pixel_space: PixelSpace,
    ) -> None:
        size = tuple(image_size_px)
        if len(size) != 2 or any(
            not isinstance(value, (int, np.integer)) or value <= 0 for value in size
        ):
            raise ValueError("image_size_px must contain positive integer width and height")
        matrix = _read_only_array(matrix_px, (3, 3), "matrix_px")
        if (
            matrix[0, 0] <= 0
            or matrix[1, 1] <= 0
            or matrix[0, 1] != 0
            or matrix[1, 0] != 0
            or not np.array_equal(matrix[2], [0.0, 0.0, 1.0])
        ):
            raise ValueError("matrix_px must be a zero-skew OpenCV intrinsic matrix")
        coefficients = _read_only_array(distortion, (5,), "distortion")
        if pixel_space not in ("distorted", "undistorted"):
            raise ValueError("pixel_space must be explicitly declared")
        if pixel_space == "undistorted" and np.any(coefficients != 0):
            raise ValueError("Undistorted pixels require zero distortion coefficients")
        object.__setattr__(self, "image_size_px", size)
        object.__setattr__(self, "matrix_px", matrix)
        object.__setattr__(self, "distortion", coefficients)
        object.__setattr__(self, "pixel_space", pixel_space)

    def transformed(
        self,
        image_size_px: tuple[int, int],
        scale_xy: tuple[float, float],
        offset_xy_px: tuple[float, float],
    ) -> CameraIntrinsics:
        """Apply target_px = scale_xy * source_px + offset_xy_px."""
        scale_x, scale_y = scale_xy
        offset_x, offset_y = offset_xy_px
        if not np.isfinite([scale_x, scale_y, offset_x, offset_y]).all() or (
            scale_x <= 0 or scale_y <= 0
        ):
            raise ValueError("Pixel scales must be positive and scales and offsets must be finite")
        pixel_transform = np.array(
            [[scale_x, 0.0, offset_x], [0.0, scale_y, offset_y], [0.0, 0.0, 1.0]]
        )
        return CameraIntrinsics(
            image_size_px, pixel_transform @ self.matrix_px, self.distortion, self.pixel_space
        )


@dataclass(frozen=True, init=False)
class CameraPose:
    """Camera center in meters and the rotation from world to camera."""

    center_world_m: FloatArray
    rotation_world_to_camera: FloatArray

    def __init__(self, center_world_m: ArrayLike, rotation_world_to_camera: ArrayLike) -> None:
        center = _read_only_array(center_world_m, (3,), "center_world_m")
        rotation = _read_only_array(
            rotation_world_to_camera, (3, 3), "rotation_world_to_camera"
        )
        if not np.allclose(rotation @ rotation.T, np.eye(3), rtol=0, atol=1e-10) or (
            np.linalg.det(rotation) <= 0
        ):
            raise ValueError("rotation_world_to_camera must be a proper rotation")
        object.__setattr__(self, "center_world_m", center)
        object.__setattr__(self, "rotation_world_to_camera", rotation)

    @classmethod
    def from_yaw_pitch_roll(
        cls,
        center_world_m: ArrayLike,
        *,
        yaw_left_deg: float,
        pitch_down_deg: float,
        roll_left_up_deg: float,
    ) -> CameraPose:
        """Use intrinsic yaw, pitch, roll, in that order, with angles in degrees."""
        angles_deg = np.array([yaw_left_deg, pitch_down_deg, roll_left_up_deg])
        if not np.isfinite(angles_deg).all():
            raise ValueError("Pose angles must be finite")
        angles_rad = np.deg2rad(angles_deg)
        cy, cp, cr = np.cos(angles_rad)
        sy, sp, sr = np.sin(angles_rad)
        yaw = np.array([[cy, -sy, 0.0], [sy, cy, 0.0], [0.0, 0.0, 1.0]])
        pitch = np.array([[cp, 0.0, sp], [0.0, 1.0, 0.0], [-sp, 0.0, cp]])
        roll = np.array([[1.0, 0.0, 0.0], [0.0, cr, -sr], [0.0, sr, cr]])
        camera_to_world = yaw @ pitch @ roll @ _WORLD_TO_CAMERA_AT_ZERO.T
        return cls(center_world_m, camera_to_world.T)


@dataclass(frozen=True)
class ProjectionResult:
    pixels_px: FloatArray
    status: StatusArray


@dataclass(frozen=True)
class RayResult:
    origin_world_m: FloatArray
    directions_world: FloatArray
    reprojection_error_px: FloatArray
    status: StatusArray


@dataclass(frozen=True)
class Camera:
    intrinsics: CameraIntrinsics
    pose: CameraPose

    def _project_camera_points(self, points_camera: FloatArray) -> FloatArray:
        pixels_px, _ = cv2.projectPoints(
            points_camera,
            _ZERO_VECTOR,
            _ZERO_VECTOR,
            self.intrinsics.matrix_px,
            self.intrinsics.distortion,
        )
        return pixels_px.reshape(-1, 2)

    def project_world_points(self, points_world_m: ArrayLike) -> ProjectionResult:
        """Project an (N, 3) batch, with NaNs for invalid rows. No image clipping."""
        points_world_m = _point_batch(points_world_m, 3)
        center = self.pose.center_world_m
        rotation = self.pose.rotation_world_to_camera
        pixels_px = np.full((len(points_world_m), 2), np.nan)
        status = np.full(len(points_world_m), "nonfinite_input", dtype="<U24")

        input_indices = np.flatnonzero(np.isfinite(points_world_m).all(axis=1))
        with np.errstate(over="ignore", invalid="ignore"):
            points_camera = (points_world_m[input_indices] - center) @ rotation.T
        finite_camera = np.isfinite(points_camera).all(axis=1)
        status[input_indices] = "projection_failed"
        status[input_indices[finite_camera & (points_camera[:, 2] <= 0)]] = "nonpositive_depth"
        in_front = finite_camera & (points_camera[:, 2] > 0)
        if np.any(in_front):
            projected = self._project_camera_points(points_camera[in_front])
            valid = np.isfinite(projected).all(axis=1)
            valid_indices = input_indices[in_front][valid]
            pixels_px[valid_indices] = projected[valid]
            status[valid_indices] = "ok"
        return ProjectionResult(pixels_px, status)

    def pixels_to_world_rays(self, pixels_px: ArrayLike) -> RayResult:
        """Return P = origin + lambda * direction, where lambda is camera depth."""
        pixels_px = _point_batch(pixels_px, 2)
        directions = np.full((len(pixels_px), 3), np.nan)
        errors_px = np.full(len(pixels_px), np.nan)
        status = np.full(len(pixels_px), "nonfinite_input", dtype="<U24")
        input_indices = np.flatnonzero(np.isfinite(pixels_px).all(axis=1))
        if input_indices.size:
            samples_px = pixels_px[input_indices]
            status[input_indices] = "undistortion_failed"
            normalized = cv2.undistortPointsIter(
                samples_px.reshape(-1, 1, 2),
                self.intrinsics.matrix_px,
                self.intrinsics.distortion,
                None,
                None,
                _UNDISTORT_CRITERIA,
            ).reshape(-1, 2)
            finite = np.isfinite(normalized).all(axis=1)
            if np.any(finite):
                rays_camera = np.column_stack((normalized[finite], np.ones(np.count_nonzero(finite))))
                finite_indices = input_indices[finite]
                reprojected_px = self._project_camera_points(rays_camera)
                with np.errstate(over="ignore", invalid="ignore"):
                    delta_px = reprojected_px - samples_px[finite]
                    residual_px = np.hypot(delta_px[:, 0], delta_px[:, 1])
                    rays_world = rays_camera @ self.pose.rotation_world_to_camera
                errors_px[finite_indices] = residual_px
                valid = (residual_px <= _UNDISTORT_MAX_ERROR_PX) & np.isfinite(rays_world).all(axis=1)
                directions[finite_indices[valid]] = rays_world[valid]
                status[finite_indices[valid]] = "ok"
        return RayResult(self.pose.center_world_m, directions, errors_px, status)
