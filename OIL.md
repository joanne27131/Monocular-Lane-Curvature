# OIL｜Open Issue List（未結問題清單）

更新日期 2026-12-17（Asia/Taipei） · Manager 維護 · [任務與簽收](TASK_BOARD.md) · [風險](RISK_REGISTER.md) · [決策](DECISIONS.md)

**合計 5 項未結，High 3 項、Medium 2 項。** Phase 1 維持 4 項。Phase 2 軟體已由 [P02-R03](outputs/phase_02/P02-R03_REVIEW_2026-12-14.md) 複驗通過。僅餘 P02-F01 待 I04 逐圖確認與複驗。

## Phase 2 未結問題

依[設計審查](outputs/phase_02/P02-R01_REVIEW_2026-12-14.md)與[實作驗收](outputs/phase_02/PHASE_02_REVIEW.md)追蹤。

| ID | 嚴重度 | 狀態 | 問題與影響 | 主責及下一步 | 交 Review 複驗的證據 |
|---|---|---|---|---|---|
| P02-F01 | Medium | `WAITING_FOR_EVIDENCE` | [首版覆核](outputs/phase_02/review/P02-F01_HUMAN_20261216034328520.md)要求補遠端，圖 2 限左線。I04 已補點，保留圖 2 右及圖 4 左暗痕連線。 | Owner 使用[修訂對照表](outputs/phase_02/review/P02-F01_I04_COMPARE_2026-12-17.html)，含圖 1、4 細線放大圖。 | 依 [R05](outputs/phase_02/P02-R05_REVIEW_2026-12-17.md)，Manager 核對匯出的四圖結果及版本，交 Review 判定線別、中心、可見區間和缺口是否可接受。 |

## Phase 1 未結問題

沿用[原審查](outputs/phase_01/PHASE_01_REVIEW.md)的 ID 與嚴重度，影響範圍依 [P01-R02 獨立複評](outputs/phase_01/P01-R02_REVIEW_2026-12-14.md)。以下狀態與[任務板](TASK_BOARD.md)同步。

| ID | 嚴重度 | 狀態 | 已知問題與證據 | 影響範圍 | 主責 |
|---|---|---|---|---|---|
| P01-001 | High | `WAITING_FOR_EVIDENCE` | 兩組錄製的 4K 標定畫幅到截圖的映射、上游畸變處理與實景誤差未驗證。兩種解析度焦距同源，原棋盤格影像未保留。[來源紀錄](outputs/phase_01/P01-001_OWNER_2026-12-14.md) | 阻斷 1B 與 P01-R01 送審。 | Theory，執行協助 |
| P01-002 | High | `OPEN` | 安裝高度單位及基準、光心位置、yaw 方向與單位待查。pitch 依賴水平路面假設，roll 為暫定值。[外參假設](outputs/phase_01/P01-T02_THEORY_2026-12-14.md) | 阻斷經驗證的實景公制投影與精度宣稱。 | Theory，執行協助 |
| P01-003 | High | `OPEN` | [候選密網格](outputs/phase_01/validation/candidate_dense_grid_2026-12-13.json)有 68 / 21,037 點反解失敗，集中於角落。車道 ROI 受影響比例未知。 | 無法保證實際使用區域的射線覆蓋率。原圖標點須保留。 | 執行 |
| P01-004 | Medium | `OPEN` | [另一組合成畸變係數的反例](outputs/phase_01/validation/inverse_ambiguity_2026-12-13.json)中有兩個方向投影重合，API 仍回傳 `ok`。現有候選模型的迭代失敗另見 P01-003。 | 擴用一般五係數模型前，須處理逆解唯一性與分支歧義。 | Theory 定義，執行驗證 |

## Phase 1 補證與結案條件

| ID | 下一步與依賴 | 交 Review 複驗的證據 |
|---|---|---|
| P01-001 | 優先核對兩組錄製的 K/D 版本、視野、縮放、裁切、像素中心及處理鏈。引用 1080p 安裝欄位時另核對 ISP 映射。無同流程獨立觀測時，補測方案交使用者裁定。 | 事先核定 ROI、覆蓋及實景容差，提交有效映射、未參與校正或選模的已知幾何觀測、分區偏差、RMSE、P95、最大誤差、缺測及不確定性。交 P01-R01。 |
| P01-002 | 取得安裝量測後可與 P01-001 並行，區分相機俯角與道路坡度。 | 可追溯的單位、座標基準、光心位置、姿態方向、獨立量測與不確定性。 |
| P01-003 | 待像素空間、模型及實際操作區域確定後，比對失敗區與標點。重疊時提限域或修正方案，經批准再驗。 | 逐點狀態、有效與排除點數、原因與殘差，附四角、加密網格及既有測試的回歸結果。 |
| P01-004 | 先定義支援模型、唯一逆解域、域外與歧義回報方式。API 變更須另行批准。 | 提交唯一性依據及現有候選模型、歧義反例與域外案例的回歸結果。 |

## 已結案紀錄

- 2026-12-14 P02-F03（Medium）經 [P02-R03](outputs/phase_02/P02-R03_REVIEW_2026-12-14.md) `PASS／CLOSED`。原版可重現留白誤改點位，修正版拒絕圖外及裁出標記的操作，不改文件或復原紀錄，圖內編輯仍可復原。
- 2026-12-14 P02-F04（Low）經 [P02-R03](outputs/phase_02/P02-R03_REVIEW_2026-12-14.md) `PASS／CLOSED`。Pillow 已明列，Tk 前提已說明，7 項宣告依賴與 CLI、GUI 已於 adas-test 核實。[修正交付](outputs/phase_02/P02-I02_FIX_2026-12-14.md)

- 2026-12-14 P02-F02（Medium）由 [P02-R02](outputs/phase_02/PHASE_02_REVIEW.md) 複驗 `PASS／CLOSED`。載入與儲存均拒絕 11 組無效案例，既有 JSON 版本未變。舊 PNG、錯來源版本與更新後重建已核對。[證據](outputs/phase_02/review/P02-R02_VERIFICATION_2026-12-14.json)

## 維護與追溯

Manager 收錄已確認問題，保留原 ID、嚴重度、責任與證據。承接人將補件連結回填任務板，只有 Review 可判定 Finding 結案。結案後將該項移出未結表，留存日期及複驗連結。批准研究用途不會自動結案。

Phase 0 的 P00-001、P00-002 已由 [P00-R01](outputs/phase_00/P00-R01_REVIEW_2026-12-13.md) 結案。歷史批准缺口見[專案進度](PROJECT_STATUS.md)。尚未發生的風險及待批事項分別由風險登錄與決策文件追蹤。
