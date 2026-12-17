# 專案開發狀態

更新日期為 2026-12-17（Asia/Taipei）。使用者負責最終技術決策，Review 負責獨立驗收。任務、未結案問題及負責人見 [TASK_BOARD.md](TASK_BOARD.md)，已批准事項見 [DECISIONS.md](DECISIONS.md)。

**Phase 2 已於 2026-12-17 正式結案。** [Review 技術驗收](outputs/phase_02/P02-R06_REVIEW_2026-12-17.md)通過，Project Owner 已批准 [P2-G03](DECISIONS.md)。[結案紀錄](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-17_P2_CLOSURE.md)涵蓋原圖 2D 標註工具、測試及 I04 四圖。Phase 3 未啟動。

| Phase | 開發完成度 | 測試完成度 | 獨立審查 | 使用者批准 | 下一關卡 |
|---|---|---|---|---|---|
| 0 資料盤點與設計 | [盤點與設計](outputs/phase_00/PHASE_00_REPORT.md) 已完成。 | [輸入檢查](outputs/phase_00/inventory_2026-12-13.json) 完成。4/4 JPEG 可解碼、尺寸相符、雜湊各異。 | 已完成，[複審 `PASS`](outputs/phase_00/P00-R01_REVIEW_2026-12-13.md)，[原判 `CONDITIONAL_PASS`](outputs/phase_00/PHASE_00_REVIEW.md)。 | 已授權啟動，未見整階段最終批准。 | 兩項 Finding 均結案，待使用者確認最終批准。 |
| 1A 研究可用性 | [相機幾何 API](outputs/phase_01/PHASE_01_REPORT.md) 已完成。 | [合成測試](outputs/phase_01/validation/unittest_2026-12-13.log) 11/11 通過。D-003 三項達標。 | 已完成，[`CONDITIONAL_PASS`](outputs/phase_01/P01-R02_REVIEW_2026-12-14.md)。 | D-006 已接受 1A 限定驗收。 | 每次記錄參數版本、像素空間、光心與姿態假設、有效域、失敗點及不確定性。僅使用域內通過數值檢查的射線。 |
| 1B 實景標定精度 | 已補來源，兩組錄製與標定畫幅的對應未完成。 | 同流程獨立觀測及實景誤差驗證未完成。 | 已完成分項複評，[`FAIL`](outputs/phase_01/P01-R02_REVIEW_2026-12-14.md)。 | 未批准驗收。 | `P01-001` 阻斷 1B。補證後交 `P01-R01`。公制用途另查 `P01-002`、`P01-003`，擴用模型另查 `P01-004`。 |
| 2 車道標註 | [工具](outputs/phase_02/PHASE_02_REPORT.md)、[修正](outputs/phase_02/P02-I02_FIX_2026-12-14.md)與 [I04 四圖](outputs/phase_02/revisions/P02-I04/P02-I04_REPORT_2026-12-16.md) 已交付。 | [回歸 24/24、Tk 2/2](outputs/phase_02/P02-R03_REVIEW_2026-12-14.md) 通過。[I04 疊圖重建 4/4 相符](outputs/phase_02/P02-R05_REVIEW_2026-12-17.md)。 | [R06](outputs/phase_02/P02-R06_REVIEW_2026-12-17.md) `PASS`，全部 Finding 已結案。 | [D-008](DECISIONS.md) 已批准最終驗收。 | 已結案。Phase 3 啟動另決。 |
| 3–8 | `NOT_STARTED`，僅見[研究構想](RESEARCH.md)及[路線圖](ROADMAP.md)。 | 未見測試交付 | 未審查 | 未見啟動批准 | 逐階段提案及核准。Phase 8 另需時間序列與車體運動資料。 |

## 交接摘要

- 2026-12-17 交接使用 `outputs/phase_02/revisions/P02-I04`，共 328 個有效點、71 個可連線段。CLI 預設路徑仍為首版，核對指令見[驗收摘要](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-17_P2_I04.md)。程式基準為本機 `b81d64c`，受檢資料另以 SHA-256 識別。

- 2026-12-14 Theory 已交付 [LIT-01 車道線與傾側道路文獻比較](outputs/research/LIT-01_LANE_BANKING_2026-12-14.md)，共 11 篇。優先核對相機 roll 與道路橫坡的混淆、左右標線是否屬同一橫斷面。Yan 與 Li 式（4）、（7）的 HTML 符號疑點仍待查證。僅供研究參考，未核准模型或新 Phase。

- 2026-12-14 依 [D-005](DECISIONS.md)，[Theory](outputs/phase_01/P01-T02_THEORY_2026-12-14.md) 和 [Review](outputs/phase_01/P01-R02_REVIEW_2026-12-14.md) 均建議原圖標註可單獨送批。[原 Phase 1 正式審查](outputs/phase_01/PHASE_01_REVIEW.md) 的 `FAIL` 保留，四項 Finding 均未結案。未取得整階段最終批准，未派發新實作。

- 2026-12-14 [使用者第二輪補充](outputs/phase_01/P01-001_OWNER_2026-12-14.md)確認 OpenCV 使用 4K 影像、主點直接指定、ADAS 1080p 由 ISP Hardware Scaler 產生。相機內參與實車安裝分兩個流程校正。現只保留 YAML 和 K、D，未保留原棋盤格影像。

- 2026-12-13 已向 Theory、執行及 Review 的既有專案對話正式派工。簽收與交付連結依[任務板](TASK_BOARD.md)更新。先前的[初始化報告](outputs/PROJECT_MANAGEMENT_REPORT_2026-12-13.md)保留派工前紀錄。
- [Phase 0 複審](outputs/phase_00/P00-R01_REVIEW_2026-12-13.md) 已關閉兩項 Finding。另由 Manager 查得 2026-12-11「執行」對話的 Phase 0 介面概要及 Phase 1 實作授權，詳見[原始批准依據](DECISIONS.md)。未找到 Phase 0 或 Phase 1 的獨立最終批准紀錄。
- 三方均已簽收。Review 已[複驗並關閉 P00-002](outputs/phase_00/P00-002_REVIEW_2026-12-13.md)。Phase 1 的 [Theory 來源表](outputs/phase_01/P01-001_THEORY_2026-12-13.md)與[執行證據索引](outputs/phase_01/P01-001_EVIDENCE_2026-12-13.md)均已交付。後續[使用者補充](outputs/phase_01/P01-001_OWNER_2026-12-13.md)確認同車同鏡頭、Sensor 為 4K、ADAS 與焦距欄位對應 1080p、D 來自 OpenCV、PotPlayer 截圖未去畸變、原始 YAML 由實車棋盤格校正取得。目前無相關原始碼。
- Manager 比對 [camera.py](src/camera.py) 及 [test_camera.py](tests/test_camera.py) 的 SHA-256，均符合 Phase 1 正式審查所列版本。程式含投影、射線反解及逐點狀態，現有 11 項測試使用合成資料。
- 正式 Phase 1 審查按完整 ROADMAP 判定。早期有條件通過僅支持合成及候選分析。使用者說明已補足部分來源資訊，兩路影像間的幾何對應、配對標定及獨立畫幅觀測仍待核對。設定檔保留當時的 `unknown`，另以補充紀錄保存使用者對截圖狀態的說明。
- 2026-12-13 依使用者要求於專案根目錄初始化本機 Git，分支 `main`，未設定遠端。初始化前的研究成果以路徑、日期和雜湊追溯。私有資料、相機設定及 `outputs/` 受[忽略規則](.gitignore)保護。[風險登錄](RISK_REGISTER.md)

## Phase 1B 補證順序（P01-001）

| 順序 | 證據與待驗收項目 | 負責與依賴 |
|---|---|---|
| 1．A–C | 使用者已確認焦距由 4K OpenCV 標定取得，1080p 取半，主點直接指定。 | 來源已記錄。Theory 核對同組 K/D 是否適用於四張影像。 |
| 2．D–E | 優先確認 4K 標定影像與截圖的視野、裁切及上游處理是否一致。 | 使用 1080p 安裝欄位時另查 ISP 縮放、ROI 與像素中心。 |
| 3．F | 原棋盤格影像未保留。待查同流程獨立觀測及畫幅殘差。 | Theory 提出補測選項，使用者事先決定範圍與實景容差。取得證據後交 Review 複審。缺件時保留 1B 未通過狀態。 |

## 2026-12-13 執行 Agent 重跑紀錄

以下數據取自開發交付。Manager 本次核對既有紀錄與檔案一致性，未重跑技術測試。

- `adas-test` 使用 Python 3.10.19、OpenCV 4.12.0、NumPy 2.1.2。11 個單元測試全部通過，退出碼為 0，耗時 0.110 秒。[執行日誌](outputs/phase_01/validation/unittest_2026-12-13.log)
- 合成驗證最大 World-to-Image 誤差為 `4.55e-13 px`，最大正規化射線誤差為 `8.81e-13`，最大射線重投影誤差為 `5.60e-10 px`。[逐點數值](outputs/phase_01/validation/synthetic_points.csv)
- 暫定畸變模型在 `109 × 193` 像素採樣網格有 `68 / 21,037` 個點反解失敗，重跑與 Review 的計數一致。二分參考解最大正向殘差為 `2.11e-12 px`。[加密網格結果](outputs/phase_01/validation/candidate_dense_grid_2026-12-13.json)
- 一般五係數模型的獨立合成反例可重現。兩個不同方向同投影到 `(890,360) px`，反解回傳單一射線與 `ok`，重投影殘差為 `6.87e-10 px`。[逆解歧義證據](outputs/phase_01/validation/inverse_ambiguity_2026-12-13.json)

共用文件以本目錄與 `outputs/phase_XX/` 為交接位置。Review 的協作盤點與早期 Phase 1 判定可供回溯。[審查交接快照](outputs/REVIEW_STATUS.md) · [早期 Phase 1 審查](outputs/PHASE1_INDEPENDENT_REVIEW.md)
