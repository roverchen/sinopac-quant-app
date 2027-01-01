# Sinopac Quant Pro (股市報明牌)

[![Version](https://img.shields.io/badge/version-2.8.6-blue.svg)](CHANGELOG.md) [![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()

Sinopac Quant Pro 是一個強大的多市場資產篩選與自動化交易系統，支援 **台股 (TW)**、**美股 (US)** 以及 **加密貨幣 (Crypto)**。本系統結合了動態權重配置策略、技術面計分引擎與基本面濾網，為量化交易者提供從選股、分析到下單的一站式解決方案。

---

## 🚀 核心特點 (Core Features)

### 1. 多市場全方位支援
- **台股**：整合 Shioaji (永豐金) API，支援 **上市、上櫃、興櫃與基金 (ETF)** 全市場掃描 (約 2,500+ 檔)。
- **美股**：支援 **S&P 500 與 NASDAQ** 指數成分股 (約 3,500+ 檔)。
- **加密貨幣**：深度整合 MAX 交易所，支援 TWD 交易對優先策略與實時損益追蹤。
- **混合數據源**：結合 Yahoo Finance 公開數據與券商 API，兼顧數據廣度與交易深度。

### 2. 量化選股引擎 v2.0 (Quant Engine v2)
系統採用「權重動態配置」策略，透過四大維度進行綜合評分（滿分 100）：

#### 🛡️ 價值防禦 (Value Score) - 權重 50/10/20/20
- **價格空間 (50%)**：計算 52 週位階百分比，優先選擇接近年線底部之標的。
- **量能特徵 (20%)**：
  - **窒息量 (Choking)**：自動識別位階極低且成交量萎縮至 20MA 0.5 倍以下的賣壓真空區。
  - **止跌量 (Bottom)**：偵測具備長下影線且量能溫和回升的底部轉折。
- **市場強度 (20%)**：**相對強度 (RS)** 偵測，篩選出走勢強於大盤指數 (^TWII / ^GSPC / BTC) 的領頭羊。
- **趨勢動能 (10%)**：輔以 MACD 與乖離率支撐判定。

#### 📈 強勢拉回 (Pullback Score) - 權重 10/50/20/20
- **趨勢動能 (50%)**：鎖定 MACD 0 軸上方之強勢股。
  - **柱狀體斜率 (Hist Slope)**：偵測 MACD 柱狀體收斂，提供比金叉更早的轉折訊號。
- **量能特徵 (20%)**：
  - **洗盤量 (Washout)**：在強勢股回測月線時，確認成交量萎縮，代表主力並未棄守。
  - **攻擊量**：發動時需具備 1.2 倍以上的攻擊量能。
- **市場強度 (20%)**：優先選擇在大盤回檔時維持抗跌屬性的標的。
- **價格空間 (10%)**：保留基本位階參考。

#### 🚀 動能追擊 (Momentum Chase) - v2.3.0 新增
當系統偵測到以下極端強勢訊號時，會自動進入「動能追擊模式」：
- **開盤強度 (Opening Strength)**：偵測開盤價強勢跳空 (Gap up > 7%) 的標的。
- **位階攻擊過濾**：
  - **強勢起漲**：若標的處於 52 週低位階 (<30%) 且出現早盤鎖死，系統給予最高分加成。
  - **噴出過熱**：若位階已過高 (>80%) 則自動扣分，防範末升段風險。
- **波動容許度**：自動優化 ATR 過濾邏輯，接受合理的跳空波動，避免誤判。

#### 🧭 Eric 波段轉折邏輯 (Eric Swing Logic) - v2.6.8 新增
專為台股設計的波段操作策略，結合 Eric 的交易哲學：
- **技術指標架構**：以 MA (8/21/55) 為趨勢核心，輔以 MAV (5/13/34) 觀察量先價行之特徵。
- **波段轉折預警**：自動偵測「由上而下」或「由下而上」的極限大量與守穩訊號。
- **嚴格入場濾網**：僅在 MACD 多頭排列、位階處於 15-82% 安全區間，且股價貼近月線 (MA20) 支撐時發動攻擊。

#### 🚫 智能過濾與風控
- **ATR 波動過濾**：自動檢測最近 5 天 ATR 波動，若出現異常劇震 (ATR5 > 1.5x ATR) 則自動減分。
- **強制停損懲罰**：價格跌破月線 3% 或 MACD 動能急轉直下時，評分將立即減半。

### 3. 進階跟單與自動交易 (Advanced Mirror Trading)
- **多重系統帳戶**：自動交易由獨立帳號執行，與個人帳號分離。您可以在「交易環境控管」中切換至 **「系統」** 標籤查看以下不同策略的實時持倉：
    - **`system_auto` (Rover)**：US/Crypto 核心動力配置模型（2026-12-29 起停用台股進場，台股由 Eric 專屬；既有 Rover 台股持倉仍監控出場）。
    - **`system_eric` (Eric)**：台股唯一進場策略，純波段強勢股選股與轉折偵測模型。
- **時區精確鎖定排程**：系統強制鎖定 `Asia/Taipei` 時區，並以每日一次的統一 wakeup 排程驅動補單邏輯；系統會在該次執行時自動補齊 US / TW / Crypto 當天應跑的任務。
- **定期定額模式 (SIP Mode)**：系統帳戶預設以 `sip_amount_twd` 控制單次投入金額，預設為 `10,000 TWD`，不再使用固定張數或固定股數。
- **跨市場數量換算**：台股支援零股以貼近定額投入；美股採整股；Crypto 依交易精度自動換算數量。
- **預算與策略比例分配**：實盤跟單支援設定 **「單筆跟單總權重 (Total Allocation)」** 作為預算上限，並透過 **「策略比例 (Strategy Ratio)」** 自由調配價值與拉回策略的佔比。
- **標準化持倉管理**：支援 **「合併均價 (Average Cost Basis)」**，確保部位管理邏輯與專業法人一致。
- **多重安全鎖**：內建單筆交易最高金額上限 (Max Order Limit)、安全宣告彈窗，以及嚴謹的自動停損/停利邏輯，嚴格控制下單風險。
- **郵件自動通知**：當系統自動觸發買入與賣出動作時，將會即時發送 Email 至有開啟通知的使用者信箱。

### 4. 進場門檻 (Entry Gates, v2.8.3 回測驅動)
2026-12-28 兩年回測（含成本）顯示：基準策略每筆期望值 TW +0.30%（同期 0050 +87.2%）、US +4.40%、CRYPTO -0.23%；分數本身有鑑別力，問題在「每天被迫買第一名」。因此新增：
- **最低分數**：TW/US 65、CRYPTO **75**（2026-12-29 調整：回測 65 分期望值 +0.82%/筆 PF 1.12，75 分 +4.35% PF 1.72 勝率 39.8%，約每週一筆）。最高分候選低於門檻當日不交易。
- **台股大盤濾網**：^TWII 在 MA200 下方時不進場台股（回測顯示此濾網僅對台股有效，美股/加密不套用）。Regime 狀態隨掃描結果存入 Firestore，重啟後仍有效。
- **Eric 策略取消 fallback**：篩不到符合條件的標的就空手，不再硬買第一名。
- **加密貨幣排除穩定幣**（DAI/USDT/USDC 等不進候選池）。
- **Rover 台股停用（2026-12-29）**：Eric 回測（門檻+濾網）期望值 +4.47%/筆、PF 2.36、回撤 -1.0%，優於 Rover 台股 +2.57%；台股進場改 Eric 專屬。Eric 原始版（含 fallback、無門檻）期望值為 -0.22%，是門檻與濾網救了它。

**現行策略配置（2026-12-29）**

| 市場 | 策略 | 進場門檻 | TP / SL | 倉位 |
|---|---|---|---|---|
| TW | Eric | ≥65 且 ^TWII > MA200 | +25% / -5% | 1.0x |
| US | Rover | ≥65 | +25% / -10% | 1.0x |
| CRYPTO | Rover | ≥75 | +30% / -10% | 0.5x |

出場參數經 grid 回測調整：台股 TP +20→+25（期望值 +4.47→+5.50%）、美股 SL -7→-10（+5.65→+8.17%，勝率 45.3→58.5%，回撤 -3.6→-5.9%）；時間停損與分批停利經測試三市場皆降低期望值，不採用。

### 5. Agent 唯讀 API + MCP
以 `X-Agent-Token` header 認證（`AGENT_READ_TOKEN`，未設定時端點關閉，fail-closed）。**唯讀：不能下單、觸發交易、改設定或讀憑證**，寫入操作不開放給 agent。

| Endpoint | 說明 |
|---|---|
| `GET /api/diag/agent-report?top=5` | 三市場 top 候選、gate 判定、regime、robot 狀態、持倉 |
| `GET /api/diag/agent/positions?account=all` | 持倉（`system_auto`/`system_eric`/`all`） |
| `GET /api/diag/agent/trades?account=all&limit=50` | 近期交易紀錄（limit 1-200） |
| `GET /api/diag/agent/params` | 分市場 TP/SL/min_score/regime 與策略帳戶 markets |
| `GET /api/diag/agent/market/{TW\|US\|CRYPTO}?top=5` | 單一市場 pool/regime/gate/top 候選 |
| `GET /api/diag/agent/scan-status` | 各市場掃描診斷：最後嘗試/成功/錯誤、pool 年齡、regime 是否存在 |
| `GET /api/diag/agent/trade-decisions?limit=5` | 各市場近期交易決策：候選、gate、跳過原因或下單結果 |

MCP server 在 `mcp/`（stdio，工具：`get_agent_report`、`get_positions`、`get_trades`、`get_strategy_params`、`get_market`、`get_scan_status`、`get_trade_decisions`），設定見 `mcp/README.md`。Token 只從環境變數讀取，不進 repo。

### 6. 深度優化與安全
- **Dashboard 載入優化**：透過平行加載機制與趨勢圖快取，首頁加載速度提升 300% 以上。
- **憑證加密存儲**：所有 API Key、PFX 憑證均採加密處理，單一使用者 allowlist 環境（見安全部署檢查清單）。
- **快取備援機制**：實作雲端環境防封鎖保護、UARotation 以及海選快取共享機制。
- **模擬績效校正**：US / Crypto 模擬成交與損益計算已納入 `USD/TWD` 換算與匯率快取，避免跨市場績效失真。
- **高頻出場檢查**：自動交易出場條件固定以 1 分鐘頻率巡檢，提高風險控管即時性。
- **行動端適應**：全站具備 RWD 響應式佈局，支援手機與平板流暢操作。

---

## 🤖 AI Agent Skills 架構 (Antigravity Integration)

本系統不僅是一個交易工具，更被設計為可與 **Antigravity**（或類似 AI Agent 框架）深度整合的「智慧選股技能組」。核心思維是從傳統 App 的「被動接收推播」轉向 AI Agent 的 **「主動邏輯驗證」**。

### 1. 核心 Skill 模組設計 (Skillset Design)

將 Antigravity 的 Skills 拆解為以下三個原子化功能，並整合到 **Sinopac Quant Pro** 體系中：

*   **A. 策略過濾器 (Strategy Scraper & Filter)**
    *   **功能**：讓 Agent 自動存取公開資訊（如公開資訊觀測站或財經新聞），尋找符合「價值防禦」與「成長回檔」邏輯的標的。
    *   **實現**：利用 `get_market_snapshot` 技能，讓 AI 主動抓取營收趨勢與技術面數據（如位階是否接近 MA20 或年線低點）。
*   **B. 動態權益評估 (Dynamic Risk Manager)**
    *   **功能**：自動化計算「該買多少」，取代傳統報牌 App 的模糊建議。
    *   **實現**：串接 **ATR 動態停損** 邏輯。建立 `calculate_position_size` 技能，輸入標的代號後，AI 自動計算基於當前波動率應配置的規模，並維持 **50/50 策略權重分配**。
*   **C. 報名牌「反驗證」系統 (Anti-Hype Validator)**
    *   **功能**：當市場出現熱門標的時，讓 AI 幫你做冷靜期評估。
    *   **實現**：Agent 自動調用歷史數據執行快速回測，檢查熱門標的是否符合 `Shioaji` 系統的選股標準。若不符合，AI 將明確輸出「不建議跟進」的邏輯原因。

### 2. 系統架構對比

| 功能層級 | 傳統報名牌 App | 本系統 (AI Agent Skill) |
| :--- | :--- | :--- |
| **資料來源** | 投顧、小道消息 | **量化回測 + 營收趨勢 + 技術指標** |
| **互動方式** | 被動接收 (Push) | **主動對話 / 自動化監控 (Pull/Agent)** |
| **風險控管** | 無（或僅給目標價） | **ATR 動態停損 + 50/50 資金管理** |
| **環境依賴** | 手機 App | **Localized FastAPI + Shioaji + Antigravity** |

### 3. 高效能 Agent 運作策略

為優化 AI Agent 的存取效率，系統建議採取 **「白名單 API 優先」** 策略：
1.  **優先使用本地數據**：限制 AI 優先檢索本地資料庫或已連線的 API（如 Shioaji/Yahoo Finance），僅在缺乏特定財務比率時才開啟瀏覽器。
2.  **背景驗證 (Headless)**：確保 AI 在背景執行瀏覽器驗證，只在需要用戶確認「圖表分析」或「關鍵新聞」時才彈出通知。
3.  **異步通知機制**：將 AI 篩選出的結果與驗證報告，透過自動化腳本發送至 Email 或 Slack，確保資訊傳遞不佔用前端操作流。

### 4. 執行模式對照與注意事項 (Execution & Operational Guidelines)

當系統從「傳統量化 App」轉向「AI Agent Skills 架構」時，執行維度將產生以下變化：

| 維度 | 原有系統 App (Legacy Flow) | 加入 Skills 架構後 (Agent-Centric) |
| :--- | :--- | :--- |
| **觸發方式** | **定時觸發 (Schedule)**：時間到了就跑，不論市場氣氛。 | **邏輯觸發 (On-Demand)**：根據 AI 對指令的理解，決定調用哪些 Skills。 |
| **執行邏輯** | **線性硬編碼**：固定路徑 (A->B->C)，中間異常則跳過。 | **組合式能力**：AI 根據需求，動態組合「篩選+風控+驗證」技能。 |
| **輸出結果** | **數值與狀態**：提供評分、價格、買入/賣出狀態。 | **解釋性建議**：提供行動建議，並附帶邏輯推導原因。 |

#### **特別注意事項：**
*   **避免重複執行**：若 `AutoRobot` 正在執行定時交易，應避免手動啟動「執行類 Skill」，以防重複建倉。
*   **數據一致性**：Skills 具備主動抓取非結構化資訊（如即時新聞）的能力，當其建議與系統硬性評分衝突時，應視 Skills 為「智慧過濾器」做最後防線。
*   **資源管理**：落實「本地 API 優先」原則，僅在核心數據不足時才放行 AI 開啟瀏覽器，以節省系統資源。

### 5. 在 AI 助手 (如 Gemini/Antigravity) 中調用 Skills

本架構的一大特色是將 `.md` 定義文件作為 AI 的「操作說明書」。當您在與 Gemini 或 Antigravity 對話時，可以直接透過自然語言調用這些技能：

*   **指令範例**：
    *   「請幫我對 **2317** 執行 `ATR 風險評估`。」
    *   「現在執行 `MA20 支撐掃描`，我想看目前台股有哪些標的貼近月線。」
    *   「幫我檢查剛才名單的 `營收動能`，並將通過驗證的標的執行 `模擬下單`。」
*   **執行原理**：AI 助手會讀取 `api/skills/` 下的邏輯定義，並透過 Tool Calling 自動調用後端的 Python 腳本（如 `quant_service.py`），最後將硬數據轉化為結構化的決策報告。

---

## 📊 數據策略 (Data Strategy)

系統採取 **「混合雲端數據策略 (Hybrid Data Strategy)」**，以平衡開發成本與交易精準度：

### 1. Yahoo Finance：量化分析的「大數據骨幹」
*   **角色**：擔任 **1-year 歷史數據** 的核心供應源，用於計算 MA、MACD 與相對位階。
*   **優勢**：無需各別券商 API 限制，即可高效完成全市場（如 2,000+ 台股）的日線掃描。
*   **撮合基礎**：虛擬帳戶的 **「模擬撮合引擎 (Simulation Matcher)」** 均以 Yahoo Finance 的收盤價作為即時行情參考，實現無成本的策略驗證。

### 2. MAX & 幣安 (Crypto Strategy)：全球價格與在地交易
*   **幣安 (Binance) 角色**：作為全球最大的流動性池，系統透過 Yahoo Finance 的 `[SYMBOL]-USD` 接口間接引用幣安定價，確保分析採用的是最具代表性的全球市價。
*   **MAX 交易所角色**：擔任 **「在地實盤出口」**。系統整合 MAX API 管理 TWD 與加密貨幣的資金，並實作 **USD/TWD 匯率換算機制** (自動抓取最新美元匯率)，讓全球定價與在地 TWD 資產能無縫接軌。
*   **數據補全**：對於 MAX 上特有的 TWD 交易對，系統會自動在 Yahoo (USD 全球價) 與 MAX (實體交易介面) 間自動進行標的對齊與換算。

---

## 📈 交易機制說明 (Trading Lifecycle)

系統區分為 **「虛擬模擬 (Simulation)」** 與 **「實盤交易 (Live)」** 兩種模式，其生命週期如下：

### 1. 委託下單 (Order Placement)
*   **模擬模式 (v2.4.0 優化)**：跳過 `PENDING` 狀態，直接根據目標價或現價成交，並轉為持倉或歷史紀錄。這確保了模擬環境的即時性與簡潔。
*   **實盤模式**：同步發送 API 請求至永豐金 (Shioaji) 或 MAX 交易所，取得真實委託代碼。

### 2. 成交轉換 (Confirmation & Matching)
由後端 **Matching Engine** 每 30 秒自動偵測：
*   **模擬撮合**：(v2.4.0 已升級為即時成交，不再需要撮合等待)。
*   **實盤撮合**：透過券商 API 輪詢委託狀態。當回報為 `Filled (已成交)` 時，更新為正式持倉。

### 3. 結案與損益計算 (History & PnL)
*   **結案歸檔**：賣單成交後，系統自動將標的移除持倉清單，並轉入 **History (歷史)** 清單。
*   **績效計算**：
    *   **實現損益**：`(賣出成交價 - 買入成本) * 數量`。
    *   **獲利率 %**：`((賣出成交價 - 買入成本) / 買入成本) * 100%`。
    *   實盤交易會額外透過定期對帳服務 (Reconciliation) 修正真實的手續費與稅金支出。

### 4. 部位管理與出場邏輯 (Position Aggregation & Exits)
為高度還原真實券商環境，系統採用 **「合併均價 (Average Cost Basis)」** 的部位管理機制：
*   **均價攤平合併**：當系統在不同時間對同一檔標的進行多次買進時（如昨日買進 1000 股、今日加碼 5000 股），系統會自動將其合併為單一持倉，並統一計算總平均成本。這不僅能保持介面的整潔，更是專業法人進行整體資金控管 (Total Exposure) 的標準作法。
*   **整體出場觸發**：系統的停損 (SL) 與停利 (TP) 觸發條件，均是基於「合併後的總平均成本」進行評估。一旦總未實現損益 (PnL%) 觸及閾值，系統會一次性清空該標的。這有效避免了單筆結算所衍生的「先進先出 (FIFO)」帳務混亂，以及「同檔標的又買又賣」的手續費內耗問題。
*   **分市場風險參數 (v2.8.0)**：三個市場具有截然不同的波動與崩盤特性，因此 TP/SL/倉位獨立設定：
    *   **TW（Eric）**：TP 25% / SL -5% / 倉位 1.0x —— 2026-12-29 grid 回測 TP 由 20 放寬至 25。
    *   **US**：TP 25% / SL -10% / 倉位 1.0x —— 主要獲利來源；2026-12-29 grid 回測 SL 由 -7 放寬至 -10（更寬不採用，屬多頭樣本假象）。
    *   **CRYPTO**：TP 30% / SL -10% / 倉位 0.5x —— 崩盤風險高，半倉建倉，並以 **-50% 硬停損** 兜底災難性虧損。
*   **出場檢查頻率 (v2.8.0)**：每 **1 分鐘** 執行一次停損/停利掃描（原 5 分鐘），大幅降低快速下跌行情的滑價。超出 -50% 的持倉一律觸發硬停損出場（CRYPTO 不套用 >90% 資料保護跳過，確保真崩盤可正常停損）。
*   **績效指標標準化**：Dashboard 與系統績效摘要以 **`Total PnL / Total Invested Capital`** 作為主要 ROI 指標，避免模擬帳戶餘額稀釋報酬率。

---

## 🛠️ 技術架構 (Tech Stack)

- **Frontend**: React 18, Vite, Tailwind CSS, Framer Motion (動態視覺效果), Lucide React (圖標).
- **Backend**: FastAPI (Python 3.9), Uvicorn.
- **Legacy App**: 舊版 Streamlit 工具已收納於 `streamlit/` 子目錄，與現行 FastAPI + Vite 主系統解耦。
- **Data & APIs**: 
  - [Shioaji](https://github.com/Sinopac/shioaji) (永豐證券 API)
  - [Max-Exchange](https://max.maicoin.com/) (Maicoin MAX API)
  - [FinMind](https://finmind.github.io/) (台股基本面數據)
  - [Yahoo Finance](https://pypi.org/project/yfinance/) (歷史 K 線與即時價)

---

## 📦 安裝與啟動 (Getting Started)

### 本地開發環境
1. **設定環境變數**：建立 `.env` 檔案並配置必要金鑰。
2. **安裝依賴**：
   ```bash
   pip install -r requirements.txt
   cd web && npm install && cd ..
   ```
3. **啟動服務**：
   ```bash
   chmod +x run_local.sh
   ./run_local.sh
   ```
   - 後端 API: `http://localhost:8001`
   - 前端 UI: `http://localhost:5173`

### 雲端部署 (Cloud Run，自動部署)
正式環境：GCP 專案 `financial-products-489807`、Cloud Run 服務 `quant-pro`（asia-east1、2Gi/1CPU、**max-instances=1**）、網址 https://quant-pro-666086971776.asia-east1.run.app 。服務以 `--allow-unauthenticated` 部署，存取控制在應用層（Google 登入 allowlist + token 端點，見下方安全清單）。

**Merge 到 `main` = 部署到正式站。** Cloud Build trigger `deploy-quant-pro`（2026-07 起存在）會在每次 push 到 `main` 時自動以 `cloudbuild.yaml` build 並部署。手動部署僅為備援：

```bash
gcloud builds submit --config cloudbuild.yaml --project=financial-products-489807 .
```

排程：Cloud Scheduler `quant-auto-crypto` 每日 23:20 (Asia/Taipei) 以 `X-Wakeup-Token` header 呼叫 `GET /api/diag/wakeup`，驅動掃描與補單邏輯。Wakeup token **只接受 header**（query string token 會寫進 access log，已移除）。

> 2026-12-28 repo 歷史已重寫（移除 cache/、shared_results_*.pkl、web/node_modules，.git 369MB → 1.6MB）。舊 clone 必須重新 clone，不可 pull。

---

## 變更紀錄 (Revision History)

關於系統的歷次更新細節、Bug Fix 以及版本迭代說明，請參閱：
👉 **[CHANGELOG.md](CHANGELOG.md)**

## 🛠 數據修正與系統穩定性說明 (Data Correction & Stability) - v2.7.1

為確保自動化交易與海選分析的精準度，系統於 2026/04/20 進行了以下重大修正：

### 1. 跨市場損益計算校正 (Currency Accuracy Fix)
- **問題**：先前系統在計算美股與加密貨幣損益時，誤將 **USD 美金現價** 直接對比 **TWD 台幣成本**，導致 Dashboard 顯示虛假的 -97% 虧損，並錯誤觸發機器人停損。
- **修正**：全面導入 `TWD=X` 實時匯率換算機制，確保所有 PnL 與 ROI 計算均統一在 TWD 基準下執行。

### 2. 混合式海選掃描模型 (Hybrid Scanning Model)
- **問題**：因 MacOS/雲端環境對交易所官網的連線限制 (SSL/404)，動態抓取標的名單時常失敗，導致掃描範圍縮水。
- **修正**：導入「保底名單」機制。即便外部抓取受阻，系統仍能針對台股全市場 (2,500+)、美股 (3,500+) 等 **6,000+ 檔核心標的** 執行全盤量化分析，確保 `AutoRobot` 選股範圍最大化。
- **目標範圍**：
    - **台股**：上市、上櫃、興櫃、基金 (以永豐 API 可操作者為主)。
    - **美股**：S&P 500、NASDAQ。
    - **加密貨幣**：MAX 交易所可交易之所有標的。

### 3. 快取數據一致性 (Cache Integrity)
- **修正**：修復了單一標的在不同「價值/成長」比重下分數互相污染的 Bug，現在您的追蹤清單在調整滑桿時，分數將更加穩定且精準。

---

## 📜 開發與維運規範 (Development Rules & Habits)

以下為本專案所遵循的開發模式與最佳實踐（整合自 `rules.md`）：

### 1. 版本控制與文件規範 (Versioning & Documentation)
- **語意化版本**: 每次功能更新或 Bug 修復，皆須更新 `api/main.py` 中的 `version`。
- **版本紀錄**: 任何部署發布前，必須在 `CHANGELOG.md` 中詳細記錄變更。
- **README 同步**: 確保公用文件的技術細節與當前版本一致（包含 Port、啟動腳本等變更）。
- **投置資本 ROI**: 模擬績效一律以 `(Total PnL / Total Invested Capital)` 為主要指標，防範帳戶資金稀釋報酬率。

### 2. 後端開發規範 (Backend Standards)
- **模組化服務**: 核心邏輯封裝於 `api/services/`（如 `quant_service.py`、`auto_trade_service.py`），維持 Route 層簡潔。
- **Schema 完整性**: 新增 API 欄位時，同步更新 `api/models/schemas.py`。
- **資料清洗**: 返回前端 JSON 前，使用 `sanitize()` 處理 `NaN` 或 `Inf`。
- **跨市場貨幣安全**: 美股與加密貨幣的模擬交易及損益計算須先折算為 TWD 再做比較與呈現。
- **定期定額 (SIP) 部位計算**: 自動交易一律以定額 `sip_amount_twd` 換算交易數量，台股支援零股、美股採整股、Crypto 依精度換算。

### 3. 前端 UI/UX 原則 (Frontend Design)
- **視覺一致性**: 買入/看漲使用 `#10b981` (綠色)，賣出/看跌使用 `#f43f5e` (紅色)；策略拉動條左側代表防守 Value，右側代表成長 Pullback。
- **互動流暢**: 採用 `Framer Motion` 微動畫與 `Lucide React` 圖標。
- **系統帳戶安全**: `system_auto` 為獨立系統帳戶，檢視此帳戶時，手動賣出與撤單按鈕須保持禁用。

### 4. 量化引擎邏輯 (Quant Engine Logic)
- **相對強度 (RS)**：選股評分須對照大盤指數（^TWII, ^GSPC, BTC）。
- **量能形態定義**：
  - *窒息量 (Choking)*：低位階 + 極致縮量。
  - *止跌量 (Bottoming)*：長下影線 + 溫和增量。
  - *洗盤量 (Washout)*：強勢股拉回時縮量。
  - *動能追擊 (Momentum Chase)*：自底部向上跳空 >7%。
- **安全防護與風控**：
  - *流動性過濾*：日成交值台股 > 10M TWD、加密貨幣 > 1M TWD。
  - *價格防護*：掃描價與下單執行價容許偏差最大 3%。
  - *數據錯誤防禦*：當 ROI 異常低於 -90% 時（通常為匯率或 API 錯誤），自動跳過出場以防恐慌拋售。
  - *即時出場巡檢*：維持 1 分鐘一次的自動交易出場檢查。
- **海選範圍保底**：維護大於 500 檔的核心標的 JSON 保底名單，防範雲端環境 SSL/404 爬蟲失效。

### 5. 部署流程 (Deployment Workflow)
- **自動部署**：Cloud Build trigger `deploy-quant-pro` 在 push 到 `main` 時自動部署；merge 前確認變更，tag 僅作版本標記、不觸發部署。
- **雲端部署**：以 GCP Cloud Run 為主。
- **原子操作防併發**：自動交易等任務須透過 Firestore 分布式鎖（Distributed Lock）確保多實例併發時僅執行一次。

### 6. 協作與驗證習慣 (Interaction & Verification)
- **任務追蹤**：任何更新均在 `CHANGELOG.md` 中留下足跡。
- **主動驗證**：部署後主動調用 `/health` 或相關診斷 API，確保線上版本與本地程式碼一致。

---

## ⚖️ 免責聲明 (Disclaimer)

本系統僅供學術研究與模擬交易參考，不構成任何形式的投資建議。使用者在本系統內所進行的任何實盤下單行為，其後果由使用者自行承擔。

---

## 🔐 安全部署檢查清單 (Security Deployment)

本 repo 為公開 repo，**所有密鑰只能放在環境變數 / Secret Manager，不可寫進程式碼**。部署前必須設定：

| 環境變數 | 用途 | 未設定時 |
| :--- | :--- | :--- |
| `JWT_SECRET` | 簽發登入 token（至少 32 字元，務必用新產生的值） | 服務拒絕啟動 |
| `ALLOWED_EMAILS` | 允許登入的 Google 帳號（逗號分隔） | 所有登入被拒絕 |
| `ADMIN_EMAILS` | 可觸發自動交易/看診斷 log 的帳號（未設則等同 allowlist） | 使用 allowlist |
| `WAKEUP_TOKEN` | 排程 wakeup 端點的共享密鑰（**只接受 `X-Wakeup-Token` header**） | wakeup 端點關閉 |
| `AGENT_READ_TOKEN` | Agent 唯讀報告 API 的 token（`X-Agent-Token` header） | agent-report 端點關閉 |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASS` | 交易通知郵件 | 不寄通知 |
| `RESTART_NOW` | 強制重啟旗標 | 無 |
| `USD_TWD_FALLBACK` | 匯率抓取失敗時的 USD/TWD 備援值（預設 32.0） | 32.0 |
| `CREDENTIALS_ENCRYPTION_KEY` | Fernet 金鑰，加密儲存的券商/MAX 憑證 | 明文儲存（log 會警告） |
| `ALLOWED_ORIGINS` | CORS 允許來源（正式前端為同源，預設只含本機開發） | 本機開發來源 |

產生密鑰範例：

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

---

## ⚠️ 已知問題 (Known Issues, 2026-12-29)
- 交易通知郵件寄送失敗中（SMTP 連線被關閉，2026-12-28 觀察到）。
- 全市場掃描（台股約 1,351 檔）期間單一 instance 被佔滿，網站暫時無回應。
- Yahoo Finance 偶有 rate limit，報價可能延遲或缺漏。
- 歷史持倉含舊穩定幣部位（新候選池已排除穩定幣）。
