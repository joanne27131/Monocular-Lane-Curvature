# Monocular Lane Curvature Estimation
基於三維道路曲面重建之單目車道線水平曲率估測。

目標：比較平面 IPM、傾斜平面、二次曲面、環形超高道路及重投影最佳化。單張影像與內外參不足以唯一重建任意道路曲面，需額外幾何先驗。

## Start
Open this folder in Codex. Read AGENTS.md and paste CODEX_START.md. Suggested Python 3.11+ environment:
```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```
Phase 1 implements the camera geometry API in `src/camera.py`. See
`tests/README.md` for the synthetic calibration checks. The JPEG calibration
and capture preprocessing are pending source verification.

## Phase 2 原圖標註工具

在可使用桌面視窗的 Python 環境執行。已驗證的本機環境為 Conda
`adas-test`，使用 Python 3.10.19、Pillow 11.3.0 與 Tk 8.6.15。
Pillow 由 `requirements.txt` 宣告，Tk 由 Python 環境提供。
從專案根目錄執行下列指令，確認 Tk 測試視窗可開啟，關閉測試視窗後再啟動編輯器。

```powershell
conda activate adas-test
python -m tkinter
python -B -m src.annotate_lanes edit --image 1
python -B -m src.annotate_lanes check
```

左鍵新增標點、右鍵拖曳平移、滾輪縮放。在可見原圖內用 Shift＋左鍵靠近同側可見標記，可切換其有效性；按 `Undo` 可復原。留白、視窗外及已裁出的標記無法透過此操作變更。`Save draft` 儲存草稿，`Complete + overlay` 儲存完成版並回讀產生原尺寸疊圖。

既有資料帶有原圖及標註版本識別。查到疊圖為 `needs_regeneration` 時，可用 `Rebuild saved overlay` 或 `python -B -m src.annotate_lanes render --image 1` 重建。逐圖結果及完整操作說明見 [Phase 2 開發報告](outputs/phase_02/PHASE_02_REPORT.md)，本次邊界修正與複驗證據見 [P02-I02](outputs/phase_02/P02-I02_FIX_2026-12-14.md)。

## Inputs
Keep the four original JPEGs in `data/images/`, the original OpenCV YAML in
`data/calibration/`, and the input mapping in `data/manifest.csv`. Private
inputs, [camera settings](config/camera_config.yaml) and [local notes](outputs/BASELINE_LOCAL_NOTES.md)
stay outside Git. See the [calibration source record](outputs/phase_01/P01-001_OWNER_2026-12-14.md)
for the distinction between calibration and installation parameters. Image
mapping, camera pose and road geometry still require independent verification.

The initial Git baseline covers the source, tests, dependencies and project
documents through Phase 2. Links under `outputs/` require the local evidence
directory. The baseline does not grant phase approval.

## Outputs (planned)
Annotated images, BEV, 3D lane points, curvature vs distance, radius comparison, CSV, fit residuals and timing. Q4 may be a comparator, not ground truth.
