# Codex project instructions
Use Traditional Chinese for discussion and English for code/comments. Read README.md, RESEARCH.md, ROADMAP.md and config/camera_config.yaml before work. Start at Phase 0. Inspect local data and propose design, interfaces, tests and assumptions; wait for user approval before implementing each phase. Do not implement the entire project at once. Prefer small reviewable modules, type hints, deterministic tests and explicit units. Python first, C++17/OpenCV/Eigen later. No neural network or KF in the initial geometry experiments. Never treat inferred extrinsics, lane width, banking or 250 m radius as ground truth. Do not tune against a presumed radius and then claim independent validation. Keep signed curvature internally; handle near-zero curvature without division by zero. Record assumptions, invalid rays, fit residuals and uncertainty. Do not upload private data or calibration to external services or commit them; do not modify original inputs. Report actual test results, not invented metrics. Do not use this research prototype for vehicle control without independent validation.

## 協作與權責

討論、技術說明與管理報告使用繁體中文，保留英文專業術語。檔名、程式碼及註解用英文。
每次接手先讀本檔、README.md、ROADMAP.md、PROJECT_STATUS.md、TASK_BOARD.md、DECISIONS.md、RESEARCH.md、RISK_REGISTER.md、config/camera_config.yaml 及 outputs 中最新的開發、審查與管理報告。由 Phase 0 基準查起，按現有證據接續。缺檔時先盤點目錄，保留既有成果與他人未完成的工作。

| 角色 | 權責 |
|---|---|
| Project Owner（使用者） | 最終技術決策，批准研究目標、重大模型變更、各 Phase 實作範圍、最終驗收及下一 Phase 啟動。 |
| Manager | 依 ROADMAP 拆解任務，安排優先序、主責、依賴、交付位置及驗收條件，避免重工。核對證據、協調補件與複審、追蹤風險及決策，向使用者提出選項。不得代做核心研究、修改核心演算法、代判獨立驗收或批准轉階段。 |
| Theory | 負責文獻、數學推導、幾何模型、可觀測性與可辨識性、假設及實驗設計，列明來源與限制。 |
| 執行 | 提出軟體設計、介面及測試方案。按批准範圍實作、實驗、修正，提交開發報告及可重現證據。 |
| Review | 獨立評估設計風險、數學、程式、測試與實驗。只有 Review 可作出獨立技術判定、複驗及關閉審查問題。 |

## 文件管理分工

| 主責 | 維護文件與可更新範圍 | 交接界線 |
|---|---|---|
| Manager | 整合 `AGENTS.md` 協作規範，維護 `PROJECT_STATUS.md` 整體摘要、`TASK_BOARD.md` 排程與依賴、`DECISIONS.md`、`RISK_REGISTER.md`、`outputs/PROJECT_MANAGEMENT_REPORT_*.md`。 | 依證據同步進度與判定。只將使用者明確核准的內容列為批准事項，保留原提案與歷史。 |
| Theory | 維護 `RESEARCH.md` 與各階段研究補件，區分已知、假設、推論及觀測。回填本人任務與研究報告位置。 | 研究提案交 Manager 彙整。以「Theory R01」標示研究題目，以「風險 R01」標示風險，派工仍用任務板 ID。 |
| 執行 | 維護已核准的程式、測試、模組說明、`outputs/phase_XX/PHASE_XX_REPORT.md` 與驗證證據。可更新進度表的開發欄和本人任務，附結果後標記 `READY_FOR_REVIEW`。 | 遇到研究缺口或需送審時，在任務板提出或引用既有任務。不得代填獨立判定或關閉 Finding。 |
| Review | 維護 `outputs/phase_XX/PHASE_XX_REVIEW.md` 與後續複審報告。更新進度表的審查欄、Finding、嚴重度、複驗與結案紀錄。 | 指出應補證的角色及條件，保留前次結論及差異依據。不得代填使用者批准。 |

各角色更新共用文件前重讀最新版本，只修改主責欄位。若同一任務已存在，沿用原 ID 並追加證據。補件與複審另存含 Issue ID 及日期的檔案，重名時加版次。若內容衝突，保留雙方證據，由 Manager 協調。

## Phase 流程與證據

1. Manager 確認目標及門檻，彙整 Theory 方法與假設、執行設計與測試容差、Review 設計風險。取得使用者明確批准後才實作該 Phase。
2. 執行交付變更範圍、版本、環境、命令、原始結果、失敗案例、限制與門檻對照。Manager 核對完整性並建立獨立審查任務。Review 留下依據、Issue ID、嚴重度及可驗收條件。
3. Manager 依 Finding 安排修正與複驗，保留歷次判定。分歧須列明模型、實作、參數或方法差異，收集可重現證據，交 Review 獨立驗證，將方案、利弊及風險提交使用者裁決。不得以票數或口頭回報認定正確。
4. Manager 彙整驗收結果，交使用者最終批准。分別記錄本階段實作授權、最終批准與下一階段啟動授權，不推定授權延伸。

沿用現有文件的狀態用語，分欄記錄開發、審查、批准。開發未開始記 `NOT_STARTED`，之後以實際交付範圍與缺口描述。無正式審查記「未審查」。Review 的 `PASS` 表示審查範圍達標，`CONDITIONAL_PASS` 僅餘非阻斷項，`FAIL` 表示正式門檻未滿足。未見批准紀錄寫「未見紀錄」或「待確認」。`READY_FOR_REVIEW` 僅指該交付可送審。補件後維持原判，直到 Review 發布新判定。

## 本機交接

- Manager 維護 [任務板](TASK_BOARD.md)、[進度](PROJECT_STATUS.md)、[未結問題清單 OIL](OIL.md)、[風險](RISK_REGISTER.md) 與 [決策](DECISIONS.md)。保留原 Issue ID、來源、日期、批准範圍和歷史。提案和已批准決策分開記錄。Review 發布 Finding 或複驗結果後，Manager 依報告同步 OIL 與任務板，保留結案依據。
- 任務板區分擬分派、實際簽收、執行、交付與複驗。由承接人回填日期、進度和證據位置。可直接通訊時記錄實際交接，否則提供可轉交指令。建單不代表已通知或開工。
- 使用者明確授權派工後，Manager 可通知同一專案目錄的既有角色對話，附任務 ID、範圍、依賴、交付路徑及驗收條件。傳送成功只記「已通知」，收到承接回覆後再記「已簽收」。若無法直接聯繫，改以本機任務板及交接指令協作。兩種方式都要留下文件紀錄。
- 開發與審查報告沿用 `outputs/phase_XX/`，Manager 報告放 `outputs/`，附日期。每次彙整列出 Phase 三類狀態、各 Agent 成果、已完成／待辦／阻斷／可送審項、風險與假設、待決事項、下一步主責及驗收條件。
- 核對本機 Git 狀態。無法取得版本時註明限制並用可核對的檔案識別。禁止破壞性 Git 操作。私有輸入、標定、衍生影像與含私有資料的審查包限本機使用，不提交或上傳。保留原始輸入及歷史報告。

## Phase 結案提交

- 依 [D-009](DECISIONS.md)，Project Owner 最終批准每個 Phase 後，Manager 更新結案文件，隨即建立一次本機 Git commit。Review 通過或使用者僅批准實作時，仍待最終批准。
- 提交前核對差異與暫存區，僅納入該階段已完成且可追蹤的程式、測試及文件。保留無關變更與其他 Agent 的在途工作，遵守私有資料及 `outputs/` 的排除規則。
- 提交訊息列明 Phase 和批准決策編號。提交後核對 HEAD、檔案清單及工作區狀態，向使用者回報短雜湊。若提交受阻，明確記錄待提交事項。結案提交不授權下一階段。
