# Geometry research notes
## Coordinates
Vehicle/world local frame: X forward, Y left, Z up (right-handed). OpenCV camera: x right, y down, z forward. Define world-to-camera P_c=R P_w+t; C=-R^T t. Use cv2.undistortPoints to obtain normalized rays (do not apply K inverse again). d_w=R^T [u_n,v_n,1]^T. P=C+lambda*d_w. Define rotation order and signs explicitly before using inferred Euler angles.

## Surface models
A: Z=0. B: Z=X tan(alpha)+Y tan(beta). C: Z=aX²+bY²+cXY+dX+eY+f. D: Z=Z0+(sqrt((X-Xc)²+(Y-Yc)²)-R0) tan(beta), a constant-bank annular surface, not a general road. Anchor surface to vehicle reference; camera height relative to local road must be consistent. Camera roll and road bank may be confounded.

Intersect ray with surface: C_z+lambda*d_z=f(C_x+lambda*d_x,C_y+lambda*d_y). For quadratic surface solve quadratic, including linear degeneracy. Reject negative/nonfinite roots and out-of-range points; select nearest physically valid intersection, check residual and visibility. For annular model validate roots against original unsquared equation.

## Curvature
For y(x)=C0+C1*x+C2*x²+C3*x³, signed horizontal curvature k=y''/(1+y'^2)^(3/2), radius=1/abs(k). For parametric 3D curve r, k3D=norm(r' cross r'')/norm(r')³; horizontal k=(X'Y''-Y'X'')/(X'^2+Y'^2)^(3/2). Use horizontal curvature for comparison; near zero report infinity or explicit straight state. Evaluate at fixed forward distances only within supported range. Fit using scaled coordinates and robust weighted least squares; report fit conditioning.

## Joint estimation
Parameterize concentric lane arcs with reference radius, signed bank, lane width, lateral offset and heading; define width as horizontal or surface width explicitly. Project 3D points using K,D,R,t and minimize point-to-projected-curve pixel residual plus documented width/geometry priors. Use bounded multi-start optimization, inspect Jacobian rank/conditioning and sensitivity; low pixel residual does not establish metric accuracy. Do not estimate unconstrained arbitrary surfaces. Compare synthetic known truth before real data. Keep straight model separate from finite-radius arc when needed.

## Reading leads (not independently reverified for this kit)
- LaneCPP: Continuous 3D Lane Detection using Physical Priors, CVPR 2024: https://openaccess.thecvf.com/content/CVPR2024/papers/Pittner_LaneCPP_Continuous_3D_Lane_Detection_using_Physical_Priors_CVPR_2024_paper.pdf
- Camera-based radius estimation, Vehicles 2024: https://www.mdpi.com/2624-8921/6/3/78
- Adaptive IPM: https://doi.org/10.1177/09544070251329317
Verify titles, methods and claims against originals before citing in a report.

- [LIT-01 · 2026-12-14 · 車道水平曲率、橫坡及超高估測文獻比較](outputs/research/LIT-01_LANE_BANKING_2026-12-14.md) — 含上述三條線索的核對範圍與限制。
