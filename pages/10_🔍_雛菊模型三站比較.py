"""Compare the two public Daisyworld implementations with this project's models."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from models.daisy_0d import run_daisyworld
from utils.ui import apply_custom_styles, render_hero


SIGMA = 5.67032e-8


def _growth(temp_c, optimum_c, tolerance_c):
    """Parabolic growth response, zero outside the viable temperature range."""
    if tolerance_c <= 0:
        return np.zeros_like(np.asarray(temp_c, dtype=float))
    return np.maximum(0.0, 1.0 - ((np.asarray(temp_c) - optimum_c) / tolerance_c) ** 2)


def _simulate_ginger(luminosity, alpha_black, alpha_white, alpha_bare, death,
                     initial_cover, steps, ideal_c=22.5, tolerance_c=17.5,
                     insulation=0.12):
    """Replay Ginger Booth's single-location DaisyLogic equations."""
    black = float(initial_cover)
    white = float(initial_cover)
    history = []
    solar_base = 3668.0
    temp_offset = 273.0

    for step in range(steps + 1):
        bare = max(0.0, 1.0 - black - white)
        planet_albedo = (black * alpha_black + white * alpha_white + bare * alpha_bare)
        planet_temp_k = (
            luminosity * solar_base * (1.0 - planet_albedo) / (4.0 * SIGMA)
        ) ** 0.25
        flux_factor = insulation * luminosity * solar_base / (4.0 * SIGMA)
        black_temp_k = (
            planet_temp_k**4 + flux_factor * (planet_albedo - alpha_black)
        ) ** 0.25
        white_temp_k = (
            planet_temp_k**4 + flux_factor * (planet_albedo - alpha_white)
        ) ** 0.25

        history.append({
            "step": step,
            "black": black,
            "white": white,
            "bare": bare,
            "temperature": planet_temp_k - temp_offset,
        })
        if step == steps:
            break

        black_growth = float(_growth(
            black_temp_k - temp_offset, ideal_c, tolerance_c
        ))
        white_growth = float(_growth(
            white_temp_k - temp_offset, ideal_c, tolerance_c
        ))
        black *= 1.0 + black_growth * bare - death
        white *= 1.0 + white_growth * bare - death
        black = min(1.0, max(0.0, black))
        white = min(1.0, max(0.0, white))

    return pd.DataFrame(history)


def _simulate_wisconsin(luminosity, alpha_black, alpha_white, alpha_bare,
                        death, initial_cover, seeded, steps):
    """Replay the Stull page's JS, with an optional seed for diagnosis only."""
    black = float(initial_cover) if seeded else 0.0
    white = float(initial_cover) if seeded else 0.0
    history = []
    solar = 1368.0
    transport = 0.6
    optimum_k = 295.5
    growth_coefficient = 0.003265
    previous_surface_k = 0.0

    for step in range(steps + 1):
        bare = 1.0 - black - white
        planet_albedo = bare * alpha_bare + black * alpha_black + white * alpha_white
        q_flux = luminosity * solar / (4.0 * SIGMA)
        effective_temp4 = q_flux * (1.0 - planet_albedo)
        surface_temp4 = 2.0 * effective_temp4
        black_temp4 = (1.0 - transport) * q_flux * (
            planet_albedo - alpha_black
        ) + surface_temp4
        white_temp4 = (1.0 - transport) * q_flux * (
            planet_albedo - alpha_white
        ) + surface_temp4
        surface_k = surface_temp4**0.25
        black_temp_k = black_temp4**0.25
        white_temp_k = white_temp4**0.25

        history.append({
            "step": step,
            "black": black,
            "white": white,
            "bare": bare,
            "temperature": surface_k - 273.15,
        })
        if step == steps:
            break

        converged = step > 30 and abs(surface_k - previous_surface_k) < 0.004
        previous_surface_k = surface_k

        black_birth = 1.0 - growth_coefficient * (optimum_k - black_temp_k) ** 2
        white_birth = 1.0 - growth_coefficient * (optimum_k - white_temp_k) ** 2
        if black_birth < 0.0:
            black_birth = 0.01
        if white_birth < 0.0:
            white_birth = 0.01
        black = max(0.01, black + black * (bare * black_birth - death))
        white = max(0.01, white + white * (bare * white_birth - death))
        if converged:
            history.append({
                "step": step + 1,
                "black": black,
                "white": white,
                "bare": 1.0 - black - white,
                "temperature": surface_k - 273.15,
            })
            break

    return pd.DataFrame(history)


st.set_page_config(
    page_title="雛菊模型三站比較 | 氣候互動實驗室",
    page_icon="🔍",
    layout="wide",
)
apply_custom_styles()
render_hero(
    title="雛菊世界：三種實作比較與判讀",
    subtitle=(
        "逐式對照 Ginger Booth、Wisconsin Stull 教材範例與本實驗室 Python 模型；"
        "辨認哪些結果符合雛菊世界理論，哪些是模型假設或程式實作造成的差異。"
    ),
    badges=["原始 JavaScript 稽核", "0D / 1D 模型", "理論判讀", "互動重播"],
)

st.info(
    "先讀結論：Ginger 的 Classic DaisyWorld 實作了標準的反照率—局地溫度—族群回饋；"
    "Wisconsin 頁面的熱平衡式符合 Stull 單層溫室架構。它雖從零覆蓋率開始，"
    "但隨即將族群強制設為至少 1%，所以能運行但不能真正呈現物種滅絕。"
    "本地模型提供有初始雛菊的可運算版本，並明確區分無大氣、單層溫室與 1D 緯度擴充。"
)

with st.sidebar:
    st.header("共同測試參數")
    luminosity = st.slider("太陽光度 L", 0.50, 1.80, 1.10, 0.01)
    alpha_black = st.slider("黑雛菊反照率", 0.10, 0.40, 0.25, 0.01)
    alpha_white = st.slider("白雛菊反照率", 0.50, 0.90, 0.75, 0.01)
    alpha_bare = st.slider("裸地反照率", 0.30, 0.70, 0.50, 0.01)
    death = st.slider("死亡率 γ", 0.05, 0.60, 0.30, 0.01)
    initial_cover = st.slider("兩種雛菊初始覆蓋率", 0.001, 0.10, 0.01, 0.001)
    steps = st.slider("重播迭代步數", 40, 400, 150, 10)
    local_physics_label = st.selectbox(
        "本地模型大氣架構",
        ["單層不透明溫室 (Stull 對照)", "Lovelock 等效無大氣"],
    )

local_physics = "stull" if local_physics_label.startswith("單層") else "lovelock"
ginger = _simulate_ginger(
    luminosity, alpha_black, alpha_white, alpha_bare, death,
    initial_cover, steps,
)
wisconsin_original = _simulate_wisconsin(
    luminosity, alpha_black, alpha_white, alpha_bare, death,
    initial_cover, seeded=False, steps=steps,
)
wisconsin_seeded = _simulate_wisconsin(
    luminosity, alpha_black, alpha_white, alpha_bare, death,
    initial_cover, seeded=True, steps=steps,
)
local_df, _ = run_daisyworld(
    S0=1368.0 if local_physics == "stull" else 917.0,
    L=luminosity,
    alpha_w=alpha_white,
    alpha_b=alpha_black,
    alpha_u=alpha_bare,
    gamma=death,
    aw_init=initial_cover,
    ab_init=initial_cover,
    dt=0.1,
    itera=steps,
    physics_mode=local_physics,
)
local = pd.DataFrame({
    "step": local_df["迭代步"],
    "black": local_df["黑雛菊覆蓋率"],
    "white": local_df["白雛菊覆蓋率"],
    "bare": local_df["裸地覆蓋率"],
    "temperature": local_df["行星平均溫度 (℃)"],
})

st.subheader("一、模型結構與正確性")
comparison = pd.DataFrame([
    {
        "實作": "Ginger Booth：DaisyWorld Classic",
        "空間／氣候": "單一全球格點、Stefan–Boltzmann 無大氣平衡；頁面另可切換 DaisyBall 3D",
        "生態／數值": "黑白兩種；二次溫度生長函數；死亡率固定；每次光度掃描沿用前態並要求最低族群",
        "判讀": "主要回饋方向正確；其局地溫度採輻射式隔熱參數化，並非原論文常見的線性 q 溫差式",
    },
    {
        "實作": "Wisconsin：Stull (2000) 教材範例",
        "空間／氣候": "單一全球格點；S=1368 W/m²；單層不透明溫室 Ts⁴=2Te⁴；固定水平傳輸 Tr=0.6",
        "生態／數值": "死亡率 0.3；1 步 Euler 更新；雛菊生長率依局地溫度；原始程式初值 Cb=Cw=0",
        "判讀": "熱平衡式合理；JS 將覆蓋率最低強制為 1%，且不限制兩種總覆蓋率上限，滅絕與覆蓋率結果須審慎解讀",
    },
    {
        "實作": "本地 climate_interactive_lab：0D",
        "空間／氣候": "可選 Lovelock 等效無大氣、Stull 單層溫室或灰體單層大氣",
        "生態／數值": "白黑雛菊有非零初值；dt=0.1；覆蓋率設下限並將總覆蓋率限制在 0.99",
        "判讀": "可用於數值實驗；不同物理模式和數值防護不是同一組原始論文假設",
    },
    {
        "實作": "本地 climate_interactive_lab：1D",
        "空間／氣候": "9 個離散緯度帶；Budyko 型線性長波冷卻 A+BT 與 K 緯向熱輸送",
        "生態／數值": "每緯度獨立的局地生長及覆蓋率；緯度日照權重是模型輸入",
        "判讀": "有空間結構的延伸模型，適合看生態位分化；不應把溫度數值直接當成另外兩個 0D 網站的對照",
    },
])
st.dataframe(comparison, hide_index=True, width="stretch")
st.markdown("""
**判斷摘要：** 三種實作都有相同的核心回饋概念，但不是完全相同的模型。Ginger 的無大氣能量收支與演算法在 Daisyworld 框架下合理，局地輻射式是可接受的近似而非原始線性 q 公式；Wisconsin 的 Stull 單層溫室平衡式成立於該理想化假設，但把低覆蓋率托底到 1%、把負出生率換成正值且未明確封頂總覆蓋率，會影響滅絕邊界與部分數值結果；本地程式提供可比較的完整 0D / 1D 版本，但其物理模式、最低族群與覆蓋率正規化亦是模型選擇。若要判斷數值平衡是否可信，應再降低 `dt`、增加迭代直到收斂，並確認總覆蓋率與能量收支，而不只看畫面是否穩定。
""")

st.subheader("二、互動重播：原始行為與顯式種源的對照")
st.caption(
    "以下同時設定反照率、死亡率與 L；但各站輻射框架、局地溫度、時間步長不同，"
    "因此是程式診斷與定性比較，不是控制所有物理假設後的嚴格等價實驗。橫軸為各自的迭代步。"
)

fig = go.Figure()
for frame, name, color, dash in [
    (ginger, "Ginger JS 方程重播（無大氣）", "#f59e0b", "solid"),
    (wisconsin_original, "Wisconsin 原始 JS（零初值後強制 1%）", "#ef4444", "dash"),
    (wisconsin_seeded, "Wisconsin 方程＋顯式種源（診斷對照）", "#22c55e", "solid"),
    (local, f"本地 Python（{local_physics_label}）", "#38bdf8", "solid"),
]:
    fig.add_trace(go.Scatter(
        x=frame["step"], y=frame["black"], mode="lines",
        name=f"{name}｜黑雛菊", line=dict(color=color, dash=dash),
    ))
    fig.add_trace(go.Scatter(
        x=frame["step"], y=frame["white"], mode="lines",
        name=f"{name}｜白雛菊", line=dict(color=color, dash=dash, width=2),
        opacity=0.65,
    ))
fig.update_layout(
    title="覆蓋率時間演化（各來源原生更新規則）",
    xaxis_title="迭代步（不同網站的步長不等價）",
    yaxis_title="覆蓋率",
    yaxis=dict(range=[0, 1]),
    height=520,
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
)
st.plotly_chart(fig, width="stretch")

last_ginger = ginger.iloc[-1]
last_wisconsin = wisconsin_original.iloc[-1]
last_seeded = wisconsin_seeded.iloc[-1]
last_local = local.iloc[-1]
metric_cols = st.columns(4)
for col, label, row in [
    (metric_cols[0], "Ginger 方程重播", last_ginger),
    (metric_cols[1], "Wisconsin 原始 JS", last_wisconsin),
    (metric_cols[2], "Wisconsin 加種源診斷", last_seeded),
    (metric_cols[3], f"本地 Python ({local_physics})", last_local),
]:
    col.metric(label, f"{row['temperature']:.1f} °C", "全球／表面溫度")
    col.caption(
        f"黑 {row['black']:.1%} · 白 {row['white']:.1%} · 裸地 {row['bare']:.1%}"
    )

st.warning(
    "Wisconsin 原始 JS 雖從 Cb=Cw=0 開始，但更新後若任一覆蓋率低於 Cs=0.01，"
    "立即把它設成 1%；因此它暗中採用最低種源／保種規則。即使溫度不適生長，"
    "程式亦把負出生率改成 0.01，且沒有明確把 Cb+Cw 限制在 1 以內。"
    "「顯式種源診斷」只把種源提前放在初態，用來比較啟動瞬態；它不是原網站輸出。"
)

csv = pd.concat([
    ginger.assign(model="Ginger equations"),
    wisconsin_original.assign(model="Wisconsin source as written"),
    wisconsin_seeded.assign(model="Wisconsin equations with seed (diagnostic)"),
    local.assign(model=f"Local Python ({local_physics})"),
], ignore_index=True).to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "下載本次重播資料 CSV",
    data=csv,
    file_name="daisyworld_three_implementations.csv",
    mime="text/csv",
)

st.subheader("三、方程式：共同理論與各自近似")
st.markdown(r"""
**共同生態回饋。** 若白、黑雛菊和裸地覆蓋率分別為 $a_w,a_b,a_u$，則
$a_w+a_b+a_u=1$，行星反照率為
$\alpha_p=a_w\alpha_w+a_b\alpha_b+a_u\alpha_u$。較暗的黑雛菊吸收更多短波，
較亮的白雛菊反射更多短波；族群只在裸地上擴張：
$\frac{da_i}{dt}=a_i(a_u\beta(T_i)-\gamma)$。溫度生長率常用
$\beta(T)=\max[0,1-b(T-T_{\rm opt})^2]$。這個「局地生長改變行星反照率，
行星反照率再改變局地生長」的閉環，是模型的核心，不是植物有意識地調溫。

**無大氣全球能量平衡。** $T_e^4=S_0L(1-\alpha_p)/(4\sigma)$。
Ginger 的 `solarBase=3668` 並除以 4，等效全球平均入射通量基準為
917 W/m²。其色塊局地溫度依
$T_i^4=T_e^4+R\,S_0L(\alpha_p-\alpha_i)/(4\sigma)$ 估算，$R=0.12$。
Ginger 官方數學說明亦明確指出，Watson–Lovelock 原模型常用線性局地溫差近似；
這個輻射式版本是後續實作採用的替代參數化。

**單層溫室。** 若大氣短波透明、長波放射率為 $\varepsilon$，單層灰體平衡可寫為
$T_s^4=S_0L(1-\alpha_p)/[4\sigma(1-\varepsilon/2)]$。
Wisconsin 的 $\varepsilon=1$ 即 $T_s^4=2T_e^4$；局地溫差再以固定
$T_r=0.6$ 的經驗式加到 $T_s^4$。本地 `stull` 模式使用相同全球表面熱平衡式，
但對人口初值、時間步長和總覆蓋率另作數值處理。
灰體模式是簡化理想化大氣，不等於完整的地球溫室效應。
""")

st.subheader("四、怎麼解讀結果？")
interpretation_cols = st.columns(2)
with interpretation_cols[0]:
    st.markdown("""
    **有雛菊覆蓋且氣溫較無生命基準平緩**：表示在該參數範圍內，生物—反照率回饋有助於緩衝外部光度變化。

    **光度太低或太高、雛菊消失**：覆蓋率回到近裸地，溫度應趨近無生物基準；這是調節能力的邊界，不代表模型失敗。

    **曲線依掃描方向／初值而變**：可能是生態動力尚未收斂或有多個平衡態。Ginger 掃描沿用前一個光度的狀態，且會把太低的物種重新設回 1%；不能將掃描點全當作獨立實驗。
    """)
with interpretation_cols[1]:
    st.markdown("""
    **三站溫度不同不等於哪站錯**：先核對入射通量是否除以 4、是否有溫室效應、裸地反照率、局地溫度式和時間步長。尤其 917 W/m² 的 Lovelock 參數化與 1368 W/m² 的現代太陽常數不是同一個變數慣例。

    **1D 模型回答不同問題**：緯度日照、經向熱傳輸與局地雛菊競爭可形成空間分帶；它不再是單一全球平均溫度的原始 0D 模型。

    **理論結論的限度**：Daisyworld 是展示條件式負回饋的思想實驗，不是地球氣候預報，也不能單獨證明強式蓋亞假說。反照率、溫度適生範圍、死亡率與輸送係數皆是理想化參數。
    """)

st.subheader("五、程式碼與資料來源")
st.markdown("""
- [Ginger Booth — DaisyWorld Classic / DaisyBall 3D](https://gingerbooth.com/html5/daisy/daisy.html)：頁面可切換單點 Classic 與球面 DaisyBall；本頁查核 `daisylogic.js`、`daisy.js`、`daisy3dlogic.js` 及官方數學說明。
- [Ginger Booth — DaisyWorld 的數學與演算法](https://gingerbooth.com/html5/daisy/help/daisyworldmath.html)：反照率、輻射平衡、局地溫度、出生率和逐光度收斂流程。
- [University of Wisconsin — DaisyWorld](https://profhorn.aos.wisc.edu/wxwise/radiation/h5/daisyworld.html)：頁面所述參考 Stull, *Meteorology for Scientists and Engineers*, 2nd ed. (2000)；程式為 `daisyworld.js`。
- 本地模型：`climate_interactive_lab/models/daisy_0d.py` 與 `models/daisy_1d.py`；以 0D 覆蓋率方程及 1D Budyko 型熱輸送作比較。
- 經典理論：Watson, A. J. & Lovelock, J. E. (1983), “Biological homeostasis of the global environment: the parable of Daisyworld,” *Tellus B*, 35(4), 284–289.

外部程式碼檢視日期：2026-11-10。互動重播是依已檢視方程式在本頁重算；Wisconsin 原始曲線包含其 1% 覆蓋率下限，顯式種源曲線只比較啟動瞬態，兩者不冒充原網站的圖表輸出。
""")
