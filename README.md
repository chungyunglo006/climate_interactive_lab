# 氣候與生態模擬互動實驗室 (Climate & Ecological Interactive Simulation Lab)

本專案將氣候科學中的**能量平衡模型 (Energy Balance Model, EBM)** 與**雛菊世界 (Daisyworld)** 演化模型，重構為現代化、模組化且具備豐富互動界面的獨立實驗網站套件。目前網站僅開放 0D 實驗；1D/2D 程式與頁面原始碼保留，但不列入導覽。

---

## 🌟 核心特色

1. **模組化物理計算核心 (`models/`)**：
   - 完全解耦純 Python / NumPy 科學計算邏輯，忠實重現並延伸 `climate_models copy 2.ipynb` 中的所有數學公式。
   - 保留 0D、1D 與 2D 計算模組；目前僅開放 0D 互動頁面。
2. **多個獨立可調整的互動實驗網站 (`pages/`)**：
   - 每個實驗均可作為**獨立網站**啟動，亦可透過統一導覽門戶 (`app.py`) 自由切換。
   - 提供 0D 實驗的即時參數調整、時間序列動態演化與光度掃描分析。
3. **0D 雙雛菊初始條件動態比較 (`pages/9`)**：
   - 沿用經典雛菊世界互動畫布，可調整模型參數與動畫演變變數，切換固定初值或前次平衡覆蓋率延續策略。
4. **維度頁面暫時停用**：
   - 1D/2D 頁面與專用動畫匯出頁面原始碼保留，但目前不顯示於網站導覽。
5. **雛菊模型三站比較與判讀 (`pages/10`)**：
   - 對照 Ginger Booth、Wisconsin Stull 範例與本地 0D Daisyworld 的方程、物理假設及數值更新。
   - 互動重播公開 JavaScript 的實際行為，並檢查族群下限與覆蓋率限制。
6. **現代化工程環境**：
   - 使用高效 Python 套件管理器 **`uv`**（Python 3.11 環境）與 **Git** 版本控制。

---

## 📁 目錄結構

```text
climate_interactive_lab/
├── .python-version               # 指定 Python 3.11.15
├── pyproject.toml                # uv 專案依賴管理設定
├── app.py                        # 僅列出目前啟用頁面的導覽
├── home.py                       # 實驗室總覽首頁
├── main.py                       # CLI 啟動中樞 (支援獨立啟動各實驗或全站)
├── test_models.py                # 物理模型單元驗證測試
├── utils/
│   └── ui.py                     # 現代化 Dark Theme、CSS 樣式與統一 Plotly 佈局
├── models/                       # 核心科學計算模組
│   ├── __init__.py
│   ├── ebm_0d.py                 # 零維 EBM、三平衡態求根、S-curve 分歧圖、崩潰模擬
│   ├── daisy_0d.py               # 零維雙物種與灰雛菊世界、光度 L 恆溫調節相圖
└── pages/                        # 獨立互動實驗網站
    ├── 1_🌍_0D_能量平衡模型.py
    ├── 3_🌼_0D_經典雛菊世界.py
    ├── 4_⚪_0D_灰雛菊世界.py
    ├── 9_🌼_0D_雙雛菊初始條件動態比較.py
    └── 10_🔍_雛菊模型三站比較.py
    # 1D/2D 頁面與動畫匯出頁面原始碼保留，暫不啟用
```

---

## 🚀 快速開始

### 1. 啟動綜合實驗室大廳 (所有實驗網站自由切換)

在專案目錄下執行：

```powershell
uv run python main.py
```

或直接使用 Streamlit：

```powershell
uv run streamlit run app.py
```

預設會在瀏覽器開啟 `http://localhost:8501`。

### 2. 獨立啟動特定實驗網站

本專案每個實驗皆為獨立完整網站，您可以透過 `main.py --page <編號>` 或直接執行該頁面檔案：

| 實驗編號 | 實驗網站名稱 | CLI 啟動指令 |
| :---: | :--- | :--- |
| **1** | 0D 能量平衡模型 (EBM) | `uv run python main.py --page 1` |
| **3** | 0D 經典雙物種雛菊世界 (Daisyworld) | `uv run python main.py --page 3` |
| **4** | 0D 灰雛菊世界 (Grey Daisyworld) | `uv run python main.py --page 4` |
| **9** | 0D 雙雛菊初始條件動態比較 | `uv run python main.py --page 9` |
| **10** | 雛菊模型三站比較與判讀 | `uv run python main.py --page 10` |

### 3. 執行數值物理驗證測試

```powershell
uv run python main.py --test
```

---

## 🔬 實驗物理與生態理論重點

1. **冰雪反照率回饋與臨界點 (Ice-Albedo Tipping Point)**：
   - 0D EBM 中，因溫度低於冰雪臨界點 $T_{\text{ice}}$ 反照率急升，導致吸收輻射 $R_{\text{in}}$ 呈非線性 S 型，與長波冷卻輻射 $R_{\text{out}}$ 產生 3 個交點（狀態①溫暖穩定、狀態②部分結冰不穩定、狀態③雪球地球穩定）。
   - 當太陽常數 $S_0$ 低於臨界點 $\sim 1288.6 \text{ W/m}^2$ 時，溫暖態突然崩潰墜入雪球地球。
2. **蓋亞恆溫調節 (Planetary Homeostasis)**：
   - 0D 雛菊世界展示生物個體無需全球意識或預見能力，僅憑局地適應性微氣候溫差 $q(\alpha_p - \alpha_i)$ 與最適生長溫度（$22.5^\circ\text{C}$），在太陽光度變化下產生氣候回饋。
   - 光度掃描可選單次固定初值或沿用前態的迭代模式，並比較光度遞增／遞減支線。
3. **反照率與生長函數敏感度**：
   - 雛菊反照率限制為黑雛菊 < 裸地／灰雛菊 < 白雛菊；生長函數可切換二次型或帽型（倒 V）。
