# Camera geometry

`camera.py` accepts an explicit OpenCV intrinsic matrix, distortion coefficients,
pixel space, and camera pose. Use the intrinsics of the pixel coordinates being
passed in. For an undistorted or rectified image, supply that image's intrinsic
matrix and zero distortion coefficients. The starter configuration leaves the
JPEG pixel space unresolved.

`CameraIntrinsics.transformed()` uses `target_px = scale_xy * source_px + offset_xy_px`.
Supply offsets for the chosen pixel-center convention and any crop. Projection
and ray conversion return a status per row. A status of `ok` describes the
geometry operation, and image-bound checks belong to the caller. Inverse
distortion checks the pixel reprojection residual. The calibrated field of view
and uniqueness of the inverse require separate evidence.

World points are in meters. World ray directions have camera-space depth
component one, so in `origin + lambda * direction`, `lambda` is camera depth
in meters. The rotation maps world to camera and translation is `-R @ center`.
