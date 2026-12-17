# 已批准的技術決策

本檔紀錄使用者明確批准的範圍，以及用於執行批准內容的技術約定。待查證的實景數值、未通過的驗收項目及提案依 [TASK_BOARD.md](TASK_BOARD.md) 追蹤。

| ID | 決策與依據 | 適用範圍 |
|---|---|---|
| `D-001` | 使用者回覆 `phase1 ok`，批准 Phase 1 相機幾何實作與提案中的合成驗收。採 Python/OpenCV，使用本機 Conda 環境。 | 內參轉換、姿態、投影、反投射線與合成測試。[Phase 1 報告](outputs/phase_01/PHASE_01_REPORT.md) |
| `D-002` | 依 Phase 1 核准提案，局部 Vehicle/World 採 X 前、Y 左、Z 上，長度用公尺。Camera 採 OpenCV 的 x 右、y 下、z 前。採 `Pc = R(Pw−C)`、`t = −RC`，內旋 yaw → pitch → roll，正值依序為向左轉、向下俯及左側抬升。 | 局部座標及合成姿態驗證。實景外參的來源核對由 `P01-002` 追蹤。[RESEARCH.md](RESEARCH.md) · [姿態與座標推導](outputs/PHASE1_REPORT.md#4-rotation-matrix-與-translation-vector) |
| `D-003` | 依 Phase 1 核准提案，縮放和裁切一致性容差為 `1e-6 px`，正規化射線誤差為 `1e-6`，合成射線重投影誤差為 `1e-3 px`。反投使用 OpenCV 去畸變後的正規化座標與逐點有效狀態。 | 預先定義的合成測試範圍。程式另以 `1e-6 px` 殘差上限判定單一候選反解的狀態。[測試程式](tests/test_camera.py) · [相機程式](src/camera.py) |
| `D-004` | 使用者於 2026-12-13 指定分階段批准及獨立審查流程。執行負責交付與證據，Review 負責重新確認並關閉審查問題，使用者為最終技術決策者。 | 協作與階段狀態依 [PROJECT_STATUS.md](PROJECT_STATUS.md) 與 [TASK_BOARD.md](TASK_BOARD.md) 同步。 |
| `D-005` | 2026-12-14 Project Owner 明確同意採用現有內外參作研究 Baseline，將研究可用性（1A）與實景標定精度驗證（1B）分開管理，指定 Manager 協調 Theory、Review 重評 Phase 1，並提出進入 Phase 2 的建議。 | 允許以[現有參數](config/camera_config.yaml)作為研究假設，保留[來源與限制](outputs/phase_01/P01-001_OWNER_2026-12-14.md)。不認定外參或精度已驗證，不關閉既有 Finding。未批准 Phase 1 最終驗收或 Phase 2 實作。 |
| `D-006` | 2026-12-14 Project Owner 回覆「A, 把目前已知問題單獨列OIL」，選定[分項驗收提案](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-14.md)的方案 A。接受 1A 限定研究用途的有條件驗收，1B 維持待驗證。`P2-G01` 批准四張原始 JPEG 的 2D 車道標註設計及獨立設計審查。 | 沿用 [Review 的 1A 使用限制](outputs/phase_01/P01-R02_REVIEW_2026-12-14.md)。[OIL](OIL.md) 單獨追蹤未結問題。1B 仍為 `FAIL`，未批准整個 Phase 1 驗收、Phase 2 實作、實際標註或新實驗。實作另交 `P2-G02`。 |
| `D-007` | 2026-12-14 Project Owner 對 P2-G02 實作建議回覆「Approve」。批准依 [P02-D01](outputs/phase_02/P02-D01_DESIGN_2026-12-14.md)、[P02-R01](outputs/phase_02/P02-R01_REVIEW_2026-12-14.md) 及 [P2-G02 提案](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-14_A.md) 實作原始 JPEG 2D 車道標註工具、四圖標註、測試及獨立審查。 | 採提案的軟體容差及 P02-F01、P02-F02 驗收條件。本車道左右可見標線中心，同段至少兩個相鄰有效點才可連線。缺口、單點及不可見另記。不得延伸為實景標定驗收、Phase 2 最終批准或 Phase 3 授權。 |
| `D-008` | 2026-12-17 Project Owner 在本對話對 [P2-G03 最終驗收提案](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-17_P2_I04.md)回覆「Approve」，批准 Phase 2 最終驗收。 | 限 D-007 原圖 2D 標註工具、測試及 [I04 四圖](outputs/phase_02/review/P02-F01_HUMAN_I04_20261217035612427.md)。[P02-R06](outputs/phase_02/P02-R06_REVIEW_2026-12-17.md) 技術判定 `PASS`，四項 Finding 均結案。未授權 Phase 3，未變更 Phase 1B 狀態。[結案紀錄](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-17_P2_CLOSURE.md) |
| `D-009` | 2026-12-17 Project Owner 指示每個 Phase 結束後建立 Git commit，從本次 Phase 2 結案起適用。 | Manager 在最終批准後依 [AGENTS.md](AGENTS.md) 將該階段成果及結案文件提交至本機 Git。沿用私有資料排除規則，保留未完成及無關工作。 |

2026-12-13 收到[使用者來源補充](outputs/phase_01/P01-001_OWNER_2026-12-13.md)，涵蓋焦距欄位的適用尺寸、校正來源與截圖狀態。未新增模型批准。完整配對標定、主點、兩路像素映射、載高、姿態和車身基準仍待核對。一般畸變模型支援的有效域和唯一性條件待 Theory 提案及使用者確認（`P01-004`）。下游介面仍屬設計提案。車道寬、超高、真實曲率皆未知。250 m 僅用於已規劃的合成測試。

## 協作方式確認（2026-12-13）

依本次初始化要求及 `D-004` 補記文件分工。Manager 維護決策與跨階段摘要，Theory 維護研究，執行維護開發證據，Review 維護獨立判定，詳見 [AGENTS.md](AGENTS.md)。本機已辨識四個專案角色對話，可於明確授權後直接通知並回讀。以[任務板](TASK_BOARD.md)保存簽收及證據，無法直接聯繫時使用共用檔案交接。此次僅確認能力，未發送任務，未新增技術批准或更動 `D-001` 至 `D-004`。

## 本輪派工及本機版本管理（2026-12-13）

使用者要求依驗收依賴分派任務並建立本地 Git。Manager 已向三個角色正式交接，簽收與實際交付見[任務板](TASK_BOARD.md)。Theory 提出驗證設計，執行依批准範圍實作，Review 獨立複驗，Manager 協調並追蹤。已在專案根目錄初始化 `main` 分支，未設定遠端。既有技術決策、獨立審查及 Phase 批准範圍不變。

## 原始批准依據補查（2026-12-13）

Manager 於 [P00-001 回溯索引](outputs/phase_00/P00-001_THEORY_2026-12-13.md) 交付後，查閱同一專案的本機 Codex「執行」對話。以下為新找到的歷史證據，時間採 Asia/Taipei，以對話回合起始時間定位。僅記可追溯範圍，不延伸授權。

| 本機對話定位 | 可確認範圍 | 仍無證據的事項 |
|---|---|---|
| 2026-12-11 18:15，回合 `01a26499-caaf-71e2-9e66-255485c34e5b` | 使用者要求開始 Phase 0。該回合的最終回覆列出盤點、假設、座標和四組模組介面提案（相機、原圖標註、射線交會、曲線擬合），最後明確詢問 Phase 1 範圍與容差。 | 可追溯當時提出的介面概要。未見 Phase 0 最終批准或逐一批准下游介面。 |
| 2026-12-11 20:49，回合 `01a26527-1c58-7a83-9b99-1449fbb455ae` | 使用者以 `phase1 ok` 回應上述提案並指定檢查 Conda 環境。支持 `D-001` 的實作授權及 `D-002`、`D-003` 所載提案約定與合成容差。 | 未見三項各別簽核、實景標定驗收、Phase 1 最終批准或 Phase 2 啟動授權。 |

## 標定來源更新（2026-12-14）

依 [Q1–Q5 與後續回覆 A](outputs/phase_01/P01-001_OWNER_2026-12-14.md)，4K 焦距直接來自 OpenCV 校正，主點直接指定。1080p ADAS 焦距由 4K 焦距除以二得到。實車安裝校正另行進行。這項來源澄清未新增技術批准或實景精度證據。

## Phase 2 首版覆核意見（2026-12-16）

[Project Owner 逐圖紀錄](outputs/phase_02/review/P02-F01_HUMAN_20261216034328520.md)要求四圖補遠端點，圖 2 只補左線。圖 2 右側與圖 4 左側的暗痕保留連線。[兩處像素位置](outputs/BASELINE_LOCAL_NOTES.md)限本機查閱。兩項選擇只適用於這兩處。依 D-007 辦理補件，未變更一般分段規則。

## Phase 2 修訂版逐圖覆核（2026-12-17）

[Project Owner 的 I04 覆核紀錄](outputs/phase_02/review/P02-F01_HUMAN_I04_20261217035612427.md)顯示圖 1 至 4 均選「保留補標版」，沒有其他備註。四組原圖、首版與 I04 的 20 項 SHA-256 均相符。採用範圍限四圖原始像素的可見標線。整體驗收與 Phase 3 授權分開決定。

## 待決事項（2026-12-17，均未批准）

D-008 已完成 Phase 2 最終驗收。以下事項另行決定。

| 關聯任務 | 供 Project Owner 決定的選項與取捨 | 決定時機與依據 |
|---|---|---|
| Phase 3 設計授權 | 是否依 [ROADMAP](ROADMAP.md)啟動平面 IPM 設計，提出合成直線與圓弧測試、有效射線及誤差驗收條件。 | 啟動前由 Owner 裁定。設計、風險與測試條件確認後再決定實作。 |
| `P01-001` | 1B 先查同流程的獨立觀測。若無資料，選擇另案補測或維持 1B 待驗證。後者保留研究用途，但無法量化實景標定精度。 | 補測前另訂觀測覆蓋、ROI、誤差統計與容差。不得照搬 D-003 合成門檻。[Theory 分項建議](outputs/phase_01/P01-T02_THEORY_2026-12-14.md) |
| `P01-003`、`P01-004` | 明訂支援模型與區域可減少變更，但可能排除資料。若必要區域仍有失敗，再評估修正反解與歧義回報，需增加回歸驗證。 | 依 [密網格](outputs/phase_01/validation/candidate_dense_grid_2026-12-13.json)、[歧義反例](outputs/phase_01/validation/inverse_ambiguity_2026-12-13.json) 與 Theory 提案分別決定覆蓋及唯一性要求。 |
| 變更標註範圍 | 若改用校正圖或跨畫幅標註，須重新評估映射依賴。 | 目前僅核准原圖標註設計，不含投影或實景曲率估測。 |

使用者裁定後另記批准日期、原始依據、適用範圍與影響，並同步任務板和進度。
