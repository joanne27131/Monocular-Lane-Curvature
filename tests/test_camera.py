import unittest

import numpy as np

from src.camera import Camera, CameraIntrinsics, CameraPose


SYNTHETIC_SIZE_PX = (1280, 720)
SYNTHETIC_K_PX = np.array(
    [[780.0, 0.0, 630.0], [0.0, 800.0, 360.0], [0.0, 0.0, 1.0]]
)
SYNTHETIC_D = np.array([-0.12, 0.03, 0.001, -0.002, 0.0])
SYNTHETIC_NORMALIZED_XY = np.array(
    [(x, y) for y in (-0.44, 0.0, 0.44) for x in (-0.8, 0.0, 0.82)]
)
SYNTHETIC_DEPTHS_M = np.linspace(5.0, 65.0, len(SYNTHETIC_NORMALIZED_XY))


class CameraTests(unittest.TestCase):
    def setUp(self) -> None:
        self.intrinsics = CameraIntrinsics(
            SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, np.zeros(5), "undistorted"
        )
        self.pose = CameraPose.from_yaw_pitch_roll(
            [0.0, 0.0, 1.5], yaw_left_deg=0, pitch_down_deg=0, roll_left_up_deg=0
        )
        self.camera = Camera(self.intrinsics, self.pose)

    def test_zero_pose_aligns_forward_left_and_up(self) -> None:
        pixels = self.camera.project_world_points(
            [[10.0, 0.0, 1.5], [10.0, 1.0, 1.5], [10.0, 0.0, 2.5]]
        )
        np.testing.assert_array_equal(pixels.status, ["ok", "ok", "ok"])
        np.testing.assert_allclose(
            pixels.pixels_px, [[630.0, 360.0], [552.0, 360.0], [630.0, 280.0]], atol=1e-10
        )
        rays = self.camera.pixels_to_world_rays(pixels.pixels_px)
        np.testing.assert_array_equal(rays.status, ["ok", "ok", "ok"])
        np.testing.assert_allclose(rays.origin_world_m, [0.0, 0.0, 1.5])
        np.testing.assert_allclose(
            rays.directions_world, [[1.0, 0.0, 0.0], [1.0, 0.1, 0.0], [1.0, 0.0, 0.1]]
        )

    def test_positive_pitch_raises_forward_vanishing_point(self) -> None:
        pose = CameraPose.from_yaw_pitch_roll(
            [0.0, 0.0, 1.5], yaw_left_deg=0, pitch_down_deg=6, roll_left_up_deg=0
        )
        result = Camera(self.intrinsics, pose).project_world_points([[50.0, 0.0, 1.5]])
        np.testing.assert_array_equal(result.status, ["ok"])
        expected_v_px = 360.0 - 800.0 * np.tan(np.deg2rad(6))
        np.testing.assert_allclose(result.pixels_px, [[630.0, expected_v_px]], rtol=0, atol=1e-10)

    def test_positive_yaw_turns_forward_axis_left(self) -> None:
        pose = CameraPose.from_yaw_pitch_roll(
            [0.0, 0.0, 1.5], yaw_left_deg=30, pitch_down_deg=0, roll_left_up_deg=0
        )
        camera = Camera(self.intrinsics, pose)
        px = camera.project_world_points([[25.0, 0.0, 1.5]]).pixels_px
        expected_u_px = 630.0 + 780.0 * np.tan(np.deg2rad(30))
        np.testing.assert_allclose(px, [[expected_u_px, 360.0]], rtol=0, atol=1e-10)
        ray = camera.pixels_to_world_rays([[630.0, 360.0]]).directions_world
        np.testing.assert_allclose(ray, [[np.sqrt(3) / 2, 0.5, 0]], rtol=0, atol=1e-10)

    def test_positive_roll_lifts_camera_left_axis(self) -> None:
        pose = CameraPose.from_yaw_pitch_roll(
            [0.0, 0.0, 1.5], yaw_left_deg=0, pitch_down_deg=0, roll_left_up_deg=30
        )
        left_px = [[552.0, 360.0]]
        rays = Camera(self.intrinsics, pose).pixels_to_world_rays(left_px)
        np.testing.assert_array_equal(rays.status, ["ok"])
        np.testing.assert_allclose(rays.directions_world, [[1.0, np.sqrt(3) / 20, 0.05]])

    def test_mixed_orientation_applies_intrinsic_yaw_pitch_roll(self) -> None:
        pose = CameraPose.from_yaw_pitch_roll(
            [1.0, -2.0, 1.5], yaw_left_deg=90, pitch_down_deg=30, roll_left_up_deg=90
        )
        expected_rotation = np.array(
            [[0.0, -0.5, -np.sqrt(3) / 2], [-1.0, 0.0, 0.0], [0.0, np.sqrt(3) / 2, -0.5]]
        )
        np.testing.assert_allclose(pose.rotation_world_to_camera, expected_rotation, atol=1e-10)

    def test_pixel_transform_matches_independent_resize_and_crop(self) -> None:
        intrinsics = CameraIntrinsics(
            SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, SYNTHETIC_D, "distorted"
        )
        samples_world_m = [[10.0, 0.0, 1.5], [12.0, 2.0, 3.0], [8.0, -3.0, 0.0]]
        source = Camera(intrinsics, self.pose).project_world_points(samples_world_m)
        for size_px, scale_xy, offset_xy_px in (
            ((2560, 1440), (2.0, 2.0), (0.0, 0.0)),
            ((2048, 900), (1.75, 1.5), (0.375 - 20, 0.25 - 70)),
        ):
            with self.subTest(scale_xy=scale_xy, offset_xy_px=offset_xy_px):
                target_intrinsics = intrinsics.transformed(size_px, scale_xy, offset_xy_px)
                target = Camera(target_intrinsics, self.pose).project_world_points(samples_world_m)
                np.testing.assert_array_equal(target.status, ["ok", "ok", "ok"])
                np.testing.assert_array_equal(target_intrinsics.distortion, SYNTHETIC_D)
                self.assertEqual(target_intrinsics.image_size_px, size_px)
                self.assertEqual(target_intrinsics.pixel_space, "distorted")
                expected_px = source.pixels_px * scale_xy + offset_xy_px
                error_px = np.linalg.norm(target.pixels_px - expected_px, axis=1)
                self.assertLessEqual(error_px.max(), 1e-6)

    def test_round_trip_with_and_without_distortion(self) -> None:
        pose = CameraPose.from_yaw_pitch_roll(
            [0.4, -0.2, 1.6], yaw_left_deg=7, pitch_down_deg=5, roll_left_up_deg=-3
        )
        x, y = SYNTHETIC_NORMALIZED_XY.T
        camera_directions = np.column_stack((x, y, np.ones_like(x)))
        camera_points_m = camera_directions * SYNTHETIC_DEPTHS_M[:, None]
        world_points_m = camera_points_m @ pose.rotation_world_to_camera + pose.center_world_m
        for pixel_space, distortion in (("undistorted", np.zeros(5)), ("distorted", SYNTHETIC_D)):
            with self.subTest(pixel_space=pixel_space):
                intrinsics = CameraIntrinsics(
                    SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, distortion, pixel_space
                )
                camera = Camera(intrinsics, pose)
                k1, k2, p1, p2, k3 = distortion
                r2 = x * x + y * y
                radial = 1 + k1 * r2 + k2 * r2**2 + k3 * r2**3
                expected_px = np.column_stack(
                    (
                        780 * (x * radial + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)) + 630,
                        800 * (y * radial + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y) + 360,
                    )
                )
                projection = camera.project_world_points(world_points_m)
                np.testing.assert_array_equal(projection.status, ["ok"] * len(world_points_m))
                np.testing.assert_allclose(projection.pixels_px, expected_px, rtol=0, atol=1e-9)
                rays = camera.pixels_to_world_rays(expected_px)
                np.testing.assert_array_equal(rays.status, ["ok"] * len(world_points_m))
                estimated_xy = rays.directions_world @ pose.rotation_world_to_camera.T
                error = np.linalg.norm(estimated_xy[:, :2] - SYNTHETIC_NORMALIZED_XY, axis=1)
                self.assertLessEqual(error.max(), 1e-6)
                self.assertLessEqual(rays.reprojection_error_px.max(), 1e-3)
                recovered_world_m = rays.origin_world_m + rays.directions_world * SYNTHETIC_DEPTHS_M[:, None]
                np.testing.assert_allclose(recovered_world_m, world_points_m, rtol=0, atol=1e-6)

    def test_projection_reports_nonfinite_points_and_nonpositive_depth(self) -> None:
        result = self.camera.project_world_points(
            [[np.nan, 1.0, 1.5], [-1.0, 0.0, 1.5], [0.0, 0.0, 3.0], [1.0, 0.0, 1.5]]
        )
        np.testing.assert_array_equal(
            result.status, ["nonfinite_input", "nonpositive_depth", "nonpositive_depth", "ok"]
        )
        self.assertTrue(np.isnan(result.pixels_px[:3]).all())
        np.testing.assert_array_equal(result.pixels_px[3], [630.0, 360.0])

    def test_rays_report_nonfinite_pixels_and_failed_undistortion(self) -> None:
        strong_distortion = CameraIntrinsics(
            SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, [-1.0, 0.0, 0.0, 0.0, 0.0], "distorted"
        )
        # r_d = 0.75 along +x has no solution with r >= 0 for r_d = r * (1 - r**2).
        rays = Camera(strong_distortion, self.pose).pixels_to_world_rays(
            [[np.inf, 360.0], [1215.0, 360.0], [630.0, 360.0]]
        )
        np.testing.assert_array_equal(rays.status, ["nonfinite_input", "undistortion_failed", "ok"])
        self.assertTrue(np.isnan(rays.directions_world[:2]).all())
        self.assertTrue(np.isnan(rays.reprojection_error_px[0]))
        self.assertGreater(rays.reprojection_error_px[1], 1e-3)
        np.testing.assert_array_equal(rays.directions_world[2], [1.0, 0.0, 0.0])

    def test_empty_batches_and_malformed_shapes(self) -> None:
        self.assertEqual(self.camera.project_world_points(np.empty((0, 3))).pixels_px.shape, (0, 2))
        self.assertEqual(self.camera.pixels_to_world_rays(np.empty((0, 2))).directions_world.shape, (0, 3))
        with self.assertRaisesRegex(ValueError, "point array"):
            self.camera.project_world_points([[1.0, 2.0]])
        with self.assertRaisesRegex(ValueError, "point array"):
            self.camera.pixels_to_world_rays([1.0, 2.0])

    def test_unknown_pixel_space_and_double_undistortion_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "explicitly declared"):
            CameraIntrinsics(SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, SYNTHETIC_D, "unknown")
        with self.assertRaisesRegex(ValueError, "require zero distortion"):
            CameraIntrinsics(SYNTHETIC_SIZE_PX, SYNTHETIC_K_PX, SYNTHETIC_D, "undistorted")


if __name__ == "__main__":
    unittest.main()
