# Roadmap and acceptance gates
Phase 0 passed independent review. Phase 1 camera geometry passes synthetic checks.
Source verification for the real calibration is pending. Obtain approval
before implementing each subsequent phase.

依 [D-005](DECISIONS.md)（2026-12-14），Phase 1 分兩項追蹤，保留下表原始驗收項目。

- **1A 研究可用性**涵蓋已核准的合成幾何測試及受限的 Baseline 使用。現有參數作研究假設，須揭露適用域、失敗點及不確定性。
- **1B 實景標定精度**另查實際影像的像素映射、畸變處理、獨立幾何觀測和誤差。實景公制用途還需外參與操作區域驗證。1A 的結果不能用作 1B 的精度證據。

兩項均屬 Phase 1。使用者接受 1A 限定研究用途的有條件驗收，1B 持續補證。依 [D-006、D-007](DECISIONS.md) 已批准 Phase 2 原圖 2D 標註設計、實作與驗證。最終驗收及 Phase 3 另行批准。詳見[進度表](PROJECT_STATUS.md)與 [OIL](OIL.md)。

| Phase | Task | Acceptance |
|---|---|---|
| 0 | Inspect data, design modules | Confirm file inventory, assumptions, coordinate convention, proposed interfaces |
| 1 | Calibration | Verify resolution scaling, distortion status, synthetic projection/undistortion round trip, axes and pitch sign |
| 2 | Lane annotation | Save left/right pixel points in original image coordinates, overlay for review, label lane identity and invalid points |
| 3 | Planar IPM | Synthetic straight and 250 m arc (test fixture only); valid ray checks, BEV, signed curvature at supported 10/30/50 m |
| 4 | Surface projection | Flat surface equivalence, synthetic tilted/quadratic/banked cases, intersection residual and invalid root tests |
| 5 | Joint optimization | Recover known synthetic parameters with noise; multi-start, identifiability and sensitivity report; real-image results labeled estimates |
| 6 | Evaluation | Compare same annotations and range across models; curvature error on known truth, radius MAE on finite curves, straight classification, residual, timing; no real accuracy claim without independent truth |
| 7 | C++17 | CMake build, parity with Python fixtures, benchmark |
| 8 | Temporal estimation | Only after time-series and ego-motion data available; Clothoid/KF, entry/exit latency |

Proposed modules: camera.py, lane_extraction.py, planar_ipm.py, road_surface.py, ray_intersection.py, curve_fitting.py, optimization.py, visualization.py. Four stills cannot establish temporal response. Agree numeric tolerances before each implementation.
