"""
Page 3: 0D Classic Daisyworld Interactive Experiment Site.
"""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import importlib
import models.daisy_0d as daisy_0d_model

daisy_0d_model = importlib.reload(daisy_0d_model)

from utils.ui import (
    apply_custom_styles,
    render_hero,
    render_stat_card,
    get_plotly_layout,
    render_plotly_chart,
    render_sync_input,
    set_param_value
)
import streamlit.components.v1 as components
import utils.interactive_daisy_0d as interactive_daisy_0d

interactive_daisy_0d = importlib.reload(interactive_daisy_0d)
run_daisyworld = daisy_0d_model.run_daisyworld
sweep_daisyworld_luminosity = daisy_0d_model.sweep_daisyworld_luminosity
beta_growth = daisy_0d_model.beta_growth

st.set_page_config(
    page_title="0D 經典雛菊世界 (Classic Daisyworld) | 獨立實驗網站",
    page_icon="🌼",
    layout="wide"
)

apply_custom_styles()

render_hero(
    title="經典雙物種雛菊世界 (Classic Daisyworld)",
    subtitle="基於 Watson & Lovelock (1983) 蓋亞模型：黑雛菊吸熱升溫 vs 白雛菊散熱降溫的自發恆溫調節 (Homeostasis)。",
    badges=["Daisyworld", "Gaia Hypothesis", "Temperature Regulation", "Biotic Feedback", "動態演變畫布"]
)

# Unified Master Parameter Control Panel in Sidebar (Controls BOTH Plotly & Dynamic Canvas)
with st.sidebar:
    st.header("⚙️ 雛菊世界參數控制面板")

    if "daisy0d_preset" not in st.session_state:
        st.session_state["daisy0d_preset"] = "標準經典設定 (L=1.0, S0=917)"

    preset = st.selectbox(
        "🎯 預設情境 (Scenario Presets)",
        [
            "自訂參數 (Custom)",
            "標準經典設定 (L=1.0, S0=917)",
            "低太陽光度冰冷期 (L=0.75 - 黑雛菊主導)",
            "高太陽光度炎熱期 (L=1.25 - 白雛菊主導)",
            "極端高光度生命崩潰 (L=1.55)"
        ],
        index=1
    )

    if preset != st.session_state["daisy0d_preset"] and preset != "自訂參數 (Custom)":
        st.session_state["daisy0d_preset"] = preset
        if preset == "標準經典設定 (L=1.0, S0=917)":
            set_param_value("s0_dw", 917.0)
            set_param_value("l_val_dw", 1.0)
        elif preset == "低太陽光度冰冷期 (L=0.75 - 黑雛菊主導)":
            set_param_value("s0_dw", 917.0)
            set_param_value("l_val_dw", 0.75)
        elif preset == "高太陽光度炎熱期 (L=1.25 - 白雛菊主導)":
            set_param_value("s0_dw", 917.0)
            set_param_value("l_val_dw", 1.25)
        elif preset == "極端高光度生命崩潰 (L=1.55)":
            set_param_value("s0_dw", 917.0)
            set_param_value("l_val_dw", 1.55)

    physics_mode_label = st.selectbox(
        "🌐 物理大氣體系 (Atmosphere Framework)",
        [
            "🌻 Lovelock (1983) 等效無大氣 (S₀=917)",
            "🌍 Wisconsin Stull (2000) 現代地球單層溫室 (S₀=1368)",
            "🌡️ 半透明灰體大氣 Grey (ε≈0.62, S₀=1368)"
        ],
        index={"lovelock": 0, "stull": 1, "grey": 2}.get(st.session_state.get("daisy0d_phys", "lovelock"), 0),
        key="daisy0d_phys_select"
    )
    if "Stull" in physics_mode_label:
        physics_mode = "stull"
    elif "Grey" in physics_mode_label or "灰體" in physics_mode_label:
        physics_mode = "grey"
    else:
        physics_mode = "lovelock"
    if st.session_state.get("daisy0d_phys") != physics_mode:
        st.session_state["daisy0d_phys"] = physics_mode
        if physics_mode in ("stull", "grey") and st.session_state.get("s0_dw", 917.0) == 917.0:
            set_param_value("s0_dw", 1368.0)
        elif physics_mode == "lovelock" and st.session_state.get("s0_dw", 1368.0) == 1368.0:
            set_param_value("s0_dw", 917.0)

    s0 = render_sync_input("太陽常數 S₀ (W/m²)", "s0_dw", 600.0, 1600.0, 1368.0 if physics_mode in ("stull", "grey") else 917.0, 10.0, format="%.1f")
    l_val = render_sync_input("太陽光度因子 L", "l_val_dw", 0.5, 1.8, 1.0, 0.02, format="%.2f")
    growth_function_label = st.selectbox(
        "🌱 生長函數",
        ["二次型", "帽型（倒 V）"],
        key="daisy0d_growth_function"
    )
    growth_function = "hat" if growth_function_label == "帽型（倒 V）" else "quadratic"

    # epsilon 滑桿：僅在 grey 模式下顯示
    if physics_mode == "grey":
        epsilon_val = render_sync_input("灰體大氣放射率 ε (epsilon)", "epsilon_dw", 0.1, 1.0, 0.62, 0.01, format="%.2f")
        # 即時估算裸地基線溫度（alpha_u 尚未讀入，用預設 0.5 估算）
        _sigma = 5.670374e-8
        _q_ref = s0 * l_val / (4.0 * _sigma)
        _Ts4_ref = _q_ref * (1.0 - 0.5) / max(1e-9, 1.0 - epsilon_val / 2.0)
        _T_base = max(1.0, _Ts4_ref) ** 0.25 - 273.15
        st.caption(
            f"ε=0 → 無溫室效應；ε=1 → 完全不透明 (等同 Stull)；ε≈0.62 → 現實地球大氣 | "
            f"目前設定下裸地基線約 **{_T_base:.1f} °C**（alpha_u=0.5 估算）。"
            f"若 < 5°C 建議調高 S₀ 或 L 讓雛菊有足夠熱量存活。"
        )
    else:
        epsilon_val = 0.62  # 非 grey 模式無需此參數，維持預設值

    with st.expander("🔬 生態與反照率參數 (滑桿 + 精確數值)", expanded=False):
        alpha_b_default = float(st.session_state.get("alpha_b_dw", 0.25))
        set_param_value("alpha_b_dw", min(0.98, max(0.0, alpha_b_default)))
        alpha_b = render_sync_input("黑雛菊反照率 α_b", "alpha_b_dw", 0.0, 0.98, 0.25, 0.01, format="%.2f")

        alpha_u_default = float(st.session_state.get("alpha_u_dw", 0.50))
        set_param_value("alpha_u_dw", min(0.99, max(alpha_b + 0.01, alpha_u_default)))
        alpha_u = render_sync_input("裸地反照率 α_u", "alpha_u_dw", alpha_b + 0.01, 0.99, 0.50, 0.01, format="%.2f")

        alpha_w_default = float(st.session_state.get("alpha_w_dw", 0.75))
        set_param_value("alpha_w_dw", min(1.0, max(alpha_u + 0.01, alpha_w_default)))
        alpha_w = render_sync_input("白雛菊反照率 α_w", "alpha_w_dw", alpha_u + 0.01, 1.0, 0.75, 0.01, format="%.2f")
        st.caption("反照率共用 0–1 範圍，並強制黑雛菊 < 裸地 < 白雛菊。")
        q_val = render_sync_input("局地微氣候反饋 q (℃)", "q_val_dw", 5.0, 40.0, 20.0, 1.0, format="%.1f")
        gamma_val = render_sync_input("雛菊死亡率 γ", "gamma_val_dw", 0.05, 0.6, 0.3, 0.02, format="%.2f")
        aw_init = render_sync_input("白雛菊初始值", "aw_init_dw", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        ab_init = render_sync_input("黑雛菊初始值", "ab_init_dw", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        itera = render_sync_input("迭代步數", "itera_dw", 50, 400, 150, 25, is_int=True)

with st.expander("📐 點擊展開：經典雛菊世界數學原理與生物物理聯立方程"):
    st.markdown(r"""
    ### 數學公式說明
    - **行星反照率**：由白雛菊覆蓋率 $a_w$、黑雛菊覆蓋率 $a_b$ 與裸地 $a_u = 1 - a_w - a_b$ 線性疊加：
      $$\alpha_p = a_w \alpha_w + a_b \alpha_b + a_u \alpha_u$$
    - **物理大氣體系**：
      - **🌻 Lovelock (1983) 等效無大氣**：$T_p = \left( \frac{S_0 L (1 - \alpha_p)}{\sigma} \right)^{1/4} - 273.15$
      - **🌍 Wisconsin Stull (2000) 單層溫室效應**：$q_{\text{flux}} = \frac{S_0 L}{4\sigma}, \quad T_s^4 = 2 q_{\text{flux}} (1 - \alpha_p), \quad T_p = (T_s^4)^{1/4} - 273.15$
      - **🌡️ 半透明灰體大氣 (Grey)**：$T_s^4 = \dfrac{S_0 L (1 - \alpha_p)}{4\sigma\left(1 - \varepsilon/2\right)}, \quad T_p = T_s - 273.15$，其中 $\varepsilon \approx 0.62$ 為可調放射率（$\varepsilon=1$ 時公式與 Stull 相同；$\varepsilon=0$ 僅表示此式沒有溫室增溫，因使用 $S_0/4$，不等於採用 $S_0=917$ 的 Lovelock 參數化）
    - **局地微氣候溫度**（局地反照率差異吸收能量，使黑雛菊周邊更熱、白雛菊周邊更冷）：
      - Lovelock 模式：$T_w = T_p + q(\alpha_p - \alpha_w), \quad T_b = T_p + q(\alpha_p - \alpha_b)$
      - Stull / Grey 模式：$T_w^4 = \max(10^5, (1 - T_r) q_{\text{flux}} (\alpha_p - \alpha_w) + T_s^4), \quad T_b^4 = \max(10^5, (1 - T_r) q_{\text{flux}} (\alpha_p - \alpha_b) + T_s^4)$（其中水平傳輸 $T_r = 0.6$）
    - **溫度生長函數**（最適溫度為 $22.5^\circ\text{C}$，可選二次型或帽型倒 V）：
      $$
      \begin{aligned}
      \beta_{\text{二次}}(T) &= \max\left(0,1-0.003265(22.5-T)^2\right),\\
      \beta_{\text{帽型}}(T) &= \max\left(0,1-\frac{|22.5-T|}{17.5}\right)
      \end{aligned}
      $$
      帽型函數在 $22.5^\circ\text{C}$ 達到 1，於 $5^\circ\text{C}$ 與 $40^\circ\text{C}$ 降至 0，區間外維持 0。
    - **族群消長方程式**：
      $$\frac{da_w}{dt} = a_w(a_u \beta(T_w) - \gamma), \quad \frac{da_b}{dt} = a_b(a_u \beta(T_b) - \gamma)$$

    ### 參數說明
    | 符號 | 意義 | 單位／範圍 |
    |---|---|---|
    | $S_0$ | 基準太陽常數；Lovelock 等效無大氣模式常用 917，Stull／Grey 模式常用 1368 | W/m² |
    | $L$ | 相對太陽光度因子 | 無因次 |
    | $a_w, a_b, a_u$ | 白雛菊、黑雛菊與裸地覆蓋率；$a_u=1-a_w-a_b$ | 0–1 |
    | $\alpha_w, \alpha_b, \alpha_u, \alpha_p$ | 各地表及行星平均反照率；$\alpha_p$ 為覆蓋率加權平均 | 0–1 |
    | $\sigma$ | Stefan–Boltzmann 常數 | $5.670374\times10^{-8}$ W·m⁻²·K⁻⁴ |
    | $\varepsilon$ | Grey 模式的灰體大氣放射率；控制單層大氣的溫室增溫 | 0.1–1.0 |
    | $q$ | Lovelock 模式局地微氣候溫度反饋係數 | ℃ |
    | $q_{\text{flux}}=S_0L/(4\sigma)$ | Stull／Grey 模式的入射平均輻射通量係數 | K⁴ |
    | $T_r$ | Stull／Grey 模式的水平熱傳輸係數 | 無因次；本模型固定為 0.6 |
    | $T_p, T_s, T_w, T_b$ | 行星均溫、表面溫度及白／黑雛菊局地溫度 | °C（輻射平衡計算使用 K⁴） |
    | $\beta(T)$ | 雛菊溫度生長函數，最適溫度為 22.5°C | 0–1 |
    | $\gamma$ | 雛菊死亡率 | 每單位時間 |
    | $dt, N$ | 數值積分時間步長與迭代步數 | 時間單位、步 |
    """)

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 1. 時間動態演化 (Time Dynamics)",
    "☀️ 2. 太陽光度掃描與恆溫相圖 (Luminosity Homeostasis)",
    "🧪 3. 溫度響應生長函數 $\\beta(T)$ (Growth Curve)",
    "📋 4. 數值診斷與數據下載 (Diagnostics)"
])

# Tab 1: Time Dynamics
df_dw, t_nobio = run_daisyworld(
    S0=s0, L=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
    q=q_val, gamma=gamma_val, aw_init=aw_init, ab_init=ab_init, itera=itera,
    physics_mode=physics_mode, epsilon=epsilon_val, growth_function=growth_function
)

# Tab 1: Time Dynamics
with tab1:
    st.subheader("經典雛菊世界時間演化軌跡")

    render_engine = st.radio(
        "圖表渲染模式",
        ["⚡ 動態演變畫布", "📊 標準 Plotly 向量圖表"],
        horizontal=True,
        key="daisy0d_engine_choice"
    )

    if "動態演變畫布" in render_engine:
        components.html(
            interactive_daisy_0d.get_interactive_daisy0d_html(
                s0=s0, l_val=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
                q_val=q_val, gamma_val=gamma_val, aw_init=aw_init, ab_init=ab_init, itera=itera,
                physics_mode=physics_mode, epsilon=epsilon_val, growth_function=growth_function
            ),
            height=2500,
            scrolling=False
        )
    else:
        last = df_dw.iloc[-1]
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            render_stat_card("行星調控溫度 $T_p$", f"{last['行星平均溫度 (℃)']:.2f} ℃", f"死星無生物溫: {t_nobio:.2f} ℃")
        with col2:
            render_stat_card("黑雛菊覆蓋率 $a_b$", f"{last['黑雛菊覆蓋率']*100:.1f} %", f"黑雛菊溫: {last['黑雛菊溫度 (℃)']:.1f} ℃")
        with col3:
            render_stat_card("白雛菊覆蓋率 $a_w$", f"{last['白雛菊覆蓋率']*100:.1f} %", f"白雛菊溫: {last['白雛菊溫度 (℃)']:.1f} ℃")
        with col4:
            render_stat_card("裸地覆蓋率 $a_u$", f"{last['裸地覆蓋率']*100:.1f} %", f"行星反照率: {last['行星反照率']:.3f}")

        d_col1, d_col2 = st.columns(2)
        with d_col1:
            fig_cov = go.Figure()
            fig_cov.add_trace(go.Scatter(
                x=df_dw["時間"], y=df_dw["黑雛菊覆蓋率"],
                mode="lines", line=dict(color="#334155", width=3), name="黑雛菊 (Black Daisy)"
            ))
            fig_cov.add_trace(go.Scatter(
                x=df_dw["時間"], y=df_dw["白雛菊覆蓋率"],
                mode="lines", line=dict(color="#f8fafc", width=3), name="白雛菊 (White Daisy)"
            ))
            fig_cov.add_trace(go.Scatter(
                x=df_dw["時間"], y=df_dw["裸地覆蓋率"],
                mode="lines", line=dict(color="#d97706", width=2, dash="dash"), name="裸地 (Bare Ground)"
            ))
            fig_cov.update_layout(get_plotly_layout("雛菊物種覆蓋率時間消長", "時間", "覆蓋率 (0~1)", y_range=[0.0, 1.0]))
            render_plotly_chart(fig_cov, key="dw0d_cov_chart")

        with d_col2:
            fig_tp = go.Figure()
            fig_tp.add_trace(go.Scatter(
                x=df_dw["時間"], y=df_dw["行星平均溫度 (℃)"],
                mode="lines", line=dict(color="#22c55e", width=3), name="雛菊調節後行星均溫 $T_p$"
            ))
            fig_tp.add_hline(y=t_nobio, line_dash="dash", line_color="#ef4444", annotation_text=f"無生物死星基線 ({t_nobio:.1f}℃)")
            fig_tp.add_hline(y=22.5, line_dash="dot", line_color="#00e5ff", annotation_text="最適生長溫度 (22.5℃)")
            fig_tp.update_layout(get_plotly_layout("行星溫度調控效應 vs 死星基線", "時間", "溫度 (℃)", y_range=[0.0, 50.0]))
            render_plotly_chart(fig_tp, key="dw0d_tp_chart")

# Tab 2: Luminosity Sweep
with tab2:
    st.subheader("太陽光度連續掃描：恆溫調節相圖 (Homeostasis Curve)")
    st.markdown("觀察隨恆星演化光度 $L$ 逐漸增強（0.6 至 1.6 倍）時，生命如何自動切換主導物種（冷時黑雛菊繁茂吸熱、熱時白雛菊繁茂散熱），維持幾乎恆定的宜居溫度！")

    sweep_mode_label = st.radio(
        "覆蓋率掃描模式",
        ["單次覆蓋模式", "迭代覆蓋模式"],
        horizontal=True,
        key="daisy0d_sweep_initialization"
    )
    sweep_args = dict(
        S0=s0, l_min=0.6, l_max=1.65, num_l=50,
        alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
        q=q_val, gamma=gamma_val, dt=0.1, itera_per_l=itera,
        physics_mode=physics_mode, epsilon=epsilon_val,
        aw_init=aw_init, ab_init=ab_init, growth_function=growth_function
    )

    with st.spinner("正在計算太陽光度連續平衡態..."):
        df_l = sweep_daisyworld_luminosity(
            **sweep_args,
            initialization_mode="continuation" if sweep_mode_label == "迭代覆蓋模式" else "fixed"
        )
        df_l_down = None
        if sweep_mode_label == "迭代覆蓋模式":
            df_l_down = sweep_daisyworld_luminosity(
                **{
                    **sweep_args,
                    "l_min": 1.65,
                    "l_max": 0.6,
                    "aw_init": float(df_l["白雛菊覆蓋率"].iloc[-1]),
                    "ab_init": float(df_l["黑雛菊覆蓋率"].iloc[-1]),
                },
                initialization_mode="continuation"
            )

    if df_l_down is None:
        sweep_branches = [(df_l, "光度遞增", "solid")]
        st.caption("每個光度點皆由相同初始覆蓋率開始，曲線為光度遞增方向。")
    else:
        sweep_branches = [
            (df_l, "光度遞增", "solid"),
            (df_l_down, "光度遞減", "dash"),
        ]
        st.caption(
            f"光度遞增時由初始覆蓋率開始；到達最高光度後，遞減支線從遞增末態接續。"
            f"每一光度點迭代 {itera} 步；實線為遞增、虛線為遞減。"
        )

    l_col1, l_col2 = st.columns(2)
    with l_col1:
        fig_l_temp = go.Figure()
        for sweep_df, direction, dash in sweep_branches:
            fig_l_temp.add_trace(go.Scatter(
                x=sweep_df["L"], y=sweep_df["調控溫度 (℃)"],
                mode="lines", line=dict(color="#22c55e", width=3.5, dash=dash),
                name=f"{direction}：雛菊調控行星溫度 $T_p$"
            ))
        fig_l_temp.add_trace(go.Scatter(
            x=df_l["L"], y=df_l["無生物溫度 (℃)"],
            mode="lines", line=dict(color="#ef4444", width=2.5, dash="dash"), name="無生物死星對照線"
        ))
        fig_l_temp.add_vline(x=l_val, line_dash="dash", line_color="#00e5ff", annotation_text=f"目前 L: {l_val:.2f}")
        fig_l_temp.update_layout(get_plotly_layout("光度 L vs 行星平衡溫度 (蓋亞恆溫平台)", "太陽光度 L", "平衡溫度 (℃)", x_range=[0.6, 1.65], y_range=[0.0, 60.0]))
        render_plotly_chart(fig_l_temp, key="dw0d_l_temp_chart")

    with l_col2:
        fig_l_cov = go.Figure()
        for sweep_df, direction, dash in sweep_branches:
            fig_l_cov.add_trace(go.Scatter(
                x=sweep_df["L"], y=sweep_df["黑雛菊覆蓋率"],
                mode="lines", line=dict(color="#475569", width=2.5, dash=dash),
                name=f"{direction}：黑雛菊 (低光度保溫)"
            ))
            fig_l_cov.add_trace(go.Scatter(
                x=sweep_df["L"], y=sweep_df["白雛菊覆蓋率"],
                mode="lines", line=dict(color="#f8fafc", width=2.5, dash=dash),
                name=f"{direction}：白雛菊 (高光度散熱)"
            ))
        fig_l_cov.add_vline(x=l_val, line_dash="dash", line_color="#00e5ff")
        fig_l_cov.update_layout(get_plotly_layout("物種隨光度演化的接替消長", "太陽光度 L", "平衡覆蓋率", x_range=[0.6, 1.65], y_range=[0.0, 1.0]))
        render_plotly_chart(fig_l_cov, key="dw0d_l_cov_chart")

    st.markdown("#### 整合相圖：行星溫度與物種覆蓋率")
    st.caption("共用太陽光度 L 橫軸；左縱軸為行星溫度，右縱軸為雛菊與裸地覆蓋率。")
    fig_l_temp_cov = make_subplots(specs=[[{"secondary_y": True}]])
    for sweep_df, direction, dash in sweep_branches:
        fig_l_temp_cov.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["調控溫度 (℃)"], mode="lines",
            line=dict(color="#22c55e", width=3.5, dash=dash),
            name=f"{direction}：調控行星溫度 $T_p$"
        ), secondary_y=False)
    fig_l_temp_cov.add_trace(go.Scatter(
        x=df_l["L"], y=df_l["無生物溫度 (℃)"], mode="lines",
        line=dict(color="#ef4444", width=2, dash="dash"), name="無生物溫度"
    ), secondary_y=False)
    for sweep_df, direction, dash in sweep_branches:
        for column, name, color in [
            ("白雛菊覆蓋率", "白雛菊覆蓋率", "#f8fafc"),
            ("黑雛菊覆蓋率", "黑雛菊覆蓋率", "#64748b"),
            ("裸地覆蓋率", "裸地覆蓋率", "#d97706"),
        ]:
            fig_l_temp_cov.add_trace(go.Scatter(
                x=sweep_df["L"], y=sweep_df[column], mode="lines",
                line=dict(color=color, width=2.2, dash=dash),
                name=f"{direction}：{name}"
            ), secondary_y=True)
    fig_l_temp_cov.add_vline(x=l_val, line_dash="dot", line_color="#00e5ff", annotation_text=f"目前 L={l_val:.2f}")
    fig_l_temp_cov.update_layout(get_plotly_layout(
        "整合光度相圖：行星溫度與物種覆蓋率", "太陽光度 L", "平衡溫度 (℃)",
        x_range=[0.6, 1.65], y_range=[0.0, 60.0], height=540
    ))
    fig_l_temp_cov.update_yaxes(title_text="平衡溫度 (℃)", range=[0.0, 60.0], secondary_y=False)
    fig_l_temp_cov.update_yaxes(title_text="覆蓋率", range=[0.0, 1.0], tickformat=".0%", secondary_y=True)
    render_plotly_chart(fig_l_temp_cov, key="dw0d_l_temp_cov_combo_chart")

    st.markdown("#### 整合相圖：行星溫度與反照率")
    st.caption("比較雛菊調節後的行星均溫與覆蓋率加權行星反照率；右縱軸為反照率。")
    fig_l_albedo = make_subplots(specs=[[{"secondary_y": True}]])
    for sweep_df, direction, dash in sweep_branches:
        fig_l_albedo.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["調控溫度 (℃)"], mode="lines",
            line=dict(color="#22c55e", width=3.5, dash=dash),
            name=f"{direction}：調控行星溫度 $T_p$"
        ), secondary_y=False)
    fig_l_albedo.add_trace(go.Scatter(
        x=df_l["L"], y=df_l["無生物溫度 (℃)"], mode="lines",
        line=dict(color="#ef4444", width=2, dash="dash"), name="無生物溫度"
    ), secondary_y=False)
    for sweep_df, direction, dash in sweep_branches:
        fig_l_albedo.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["行星反照率"], mode="lines",
            line=dict(color="#f59e0b", width=3, dash=dash),
            name=f"{direction}：行星反照率 $\\alpha_p$"
        ), secondary_y=True)
    fig_l_albedo.add_vline(x=l_val, line_dash="dot", line_color="#00e5ff", annotation_text=f"目前 L={l_val:.2f}")
    fig_l_albedo.update_layout(get_plotly_layout(
        "整合光度相圖：行星溫度與行星反照率", "太陽光度 L", "平衡溫度 (℃)",
        x_range=[0.6, 1.65], y_range=[0.0, 60.0], height=520
    ))
    fig_l_albedo.update_yaxes(title_text="平衡溫度 (℃)", range=[0.0, 60.0], secondary_y=False)
    fig_l_albedo.update_yaxes(title_text="行星反照率 $\\alpha_p$", range=[0.0, 1.0], secondary_y=True)
    render_plotly_chart(fig_l_albedo, key="dw0d_l_temp_albedo_combo_chart")

    st.markdown("#### 光度掃描下的行星溫度與雛菊生長函數")
    st.caption("左軸為行星均溫；右軸的白／黑雛菊生長函數依各自局地溫度 $T_w$、$T_b$ 計算，生長函數範圍為 0–1。")
    fig_l_growth = make_subplots(specs=[[{"secondary_y": True}]])
    for sweep_df, direction, dash in sweep_branches:
        fig_l_growth.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["調控溫度 (℃)"], mode="lines",
            line=dict(color="#22c55e", width=3.5, dash=dash),
            name=f"{direction}：調控行星溫度 $T_p$"
        ), secondary_y=False)
        fig_l_growth.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["白雛菊生長函數"], mode="lines",
            line=dict(color="#f8fafc", width=2.5, dash=dash),
            name=f"{direction}：白雛菊 $\\beta(T_w)$"
        ), secondary_y=True)
        fig_l_growth.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["黑雛菊生長函數"], mode="lines",
            line=dict(color="#64748b", width=2.5, dash=dash),
            name=f"{direction}：黑雛菊 $\\beta(T_b)$"
        ), secondary_y=True)
    fig_l_growth.add_vline(x=l_val, line_dash="dot", line_color="#00e5ff", annotation_text=f"目前 L={l_val:.2f}")
    fig_l_growth.update_layout(get_plotly_layout(
        "整合光度相圖：行星溫度與雛菊生長函數", "太陽光度 L", "行星均溫 (℃)",
        x_range=[0.6, 1.65], y_range=[0.0, 60.0], height=520
    ))
    fig_l_growth.update_yaxes(title_text="行星均溫 (℃)", range=[0.0, 60.0], secondary_y=False)
    fig_l_growth.update_yaxes(title_text="生長函數 $\\beta$", range=[0.0, 1.05], secondary_y=True)
    render_plotly_chart(fig_l_growth, key="dw0d_l_temp_growth_combo_chart")

    st.markdown("#### 覆蓋模式比較疊圖")
    st.caption("單次覆蓋模式以固定初始覆蓋率逐點計算；迭代覆蓋模式以前一光度狀態接續，實線為光度遞增、虛線為光度遞減。")
    if sweep_mode_label == "單次覆蓋模式":
        df_l_fixed = df_l
        df_l_iterative = sweep_daisyworld_luminosity(
            **sweep_args, initialization_mode="continuation"
        )
        df_l_iterative_down = sweep_daisyworld_luminosity(
            **{
                **sweep_args,
                "l_min": 1.65,
                "l_max": 0.6,
                "aw_init": float(df_l_iterative["白雛菊覆蓋率"].iloc[-1]),
                "ab_init": float(df_l_iterative["黑雛菊覆蓋率"].iloc[-1]),
            },
            initialization_mode="continuation"
        )
    else:
        df_l_fixed = sweep_daisyworld_luminosity(
            **sweep_args, initialization_mode="fixed"
        )
        df_l_iterative = df_l
        df_l_iterative_down = df_l_down

    fig_l_mode_comparison = go.Figure()
    fig_l_mode_comparison.add_trace(go.Scatter(
        x=df_l_fixed["L"], y=df_l_fixed["調控溫度 (℃)"],
        mode="lines", line=dict(color="#f59e0b", width=3),
        name="單次覆蓋：光度遞增"
    ))
    for branch_df, direction, dash in [
        (df_l_iterative, "光度遞增", "solid"),
        (df_l_iterative_down, "光度遞減", "dash"),
    ]:
        fig_l_mode_comparison.add_trace(go.Scatter(
            x=branch_df["L"], y=branch_df["調控溫度 (℃)"],
            mode="lines", line=dict(color="#22c55e", width=3, dash=dash),
            name=f"迭代覆蓋：{direction}"
        ))
    fig_l_mode_comparison.update_layout(get_plotly_layout(
        "單次與迭代覆蓋模式：光度－恆溫調節曲線",
        "太陽光度 L", "調控溫度 (℃)",
        x_range=[0.6, 1.65], y_range=[0.0, 60.0], height=480
    ))
    render_plotly_chart(fig_l_mode_comparison, key="dw0d_l_mode_comparison_chart")

# Tab 3: Growth Function
with tab3:
    st.subheader(f"{growth_function_label} 雛菊溫度生長率函數 $\\beta(T)$")
    t_range = np.linspace(0.0, 45.0, 200)
    beta_vals = beta_growth(t_range, growth_function)

    fig_beta = go.Figure()
    fig_beta.add_trace(go.Scatter(
        x=t_range, y=beta_vals,
        mode="lines", line=dict(color="#00e5ff", width=3), name="生長係數 $\\beta(T)$"
    ))
    fig_beta.add_vline(x=22.5, line_dash="dash", line_color="#22c55e", annotation_text="最適生長點 22.5℃")
    fig_beta.add_hline(y=gamma_val, line_dash="dot", line_color="#ef4444", annotation_text=f"死亡率臨界 \\gamma = {gamma_val}")
    growth_name = "帽型（倒 V）" if growth_function == "hat" else "二次型"
    fig_beta.update_layout(get_plotly_layout(f"{growth_name}生長函數 (最適溫度 22.5℃，可生存區間 5℃ ~ 40℃)", "溫度 (℃)", "生長率 $\\beta$", x_range=[0.0, 45.0], y_range=[0.0, 1.05]))
    render_plotly_chart(fig_beta, key="dw0d_beta_chart")

# Tab 4: Diagnostics
with tab4:
    st.subheader("模擬數值表格")
    st.dataframe(df_dw.style.format({
        "時間": "{:.1f}",
        "白雛菊覆蓋率": "{:.4f}",
        "黑雛菊覆蓋率": "{:.4f}",
        "裸地覆蓋率": "{:.4f}",
        "行星平均溫度 (℃)": "{:.2f}",
        "白雛菊溫度 (℃)": "{:.2f}",
        "黑雛菊溫度 (℃)": "{:.2f}",
        "行星反照率": "{:.4f}"
    }), use_container_width=True)

    csv_dw = df_dw.to_csv(index=False).encode('utf-8')
    st.download_button(
        "📥 下載經典雛菊世界模擬數據 (CSV)",
        data=csv_dw,
        file_name=f"daisyworld0d_S0_{s0}_L_{l_val}.csv",
        mime="text/csv"
    )
