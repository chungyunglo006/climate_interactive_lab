"""
Page 4: 0D Daisyworld with Grey Daisies Interactive Experiment Site.
"""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from utils.ui import (
    apply_custom_styles,
    render_hero,
    render_stat_card,
    get_plotly_layout,
    render_plotly_chart,
    render_sync_input,
    set_param_value
)
from models.daisy_0d import (
    run_daisyworld_with_grey,
    sweep_daisyworld_grey_luminosity,
    run_daisyworld
)
import streamlit.components.v1 as components
from utils.interactive_daisy_grey_0d import get_interactive_daisy_grey_0d_html

st.set_page_config(
    page_title="0D 灰雛菊世界 (Daisyworld with Grey Daisies) | 獨立實驗網站",
    page_icon="⚪",
    layout="wide"
)

apply_custom_styles()

render_hero(
    title="帶有灰雛菊因子的三物種雛菊世界 (Grey Daisyworld)",
    subtitle="引入反照率等於裸地的中性物種（灰雛菊），探討「無氣候調節貢獻的物種」在生態系中的競爭動態與自然選擇效應。",
    badges=["Grey Daisy", "Neutral Albedo", "3-Species Competition", "Ecological Cheater Hypothesis", "動態演變畫布"]
)

# Unified Master Parameter Control Panel in Sidebar (Controls BOTH Plotly & Dynamic Canvas)
with st.sidebar:
    st.header("⚙️ 灰雛菊實驗參數控制面板")

    if "daisygrey0d_preset" not in st.session_state:
        st.session_state["daisygrey0d_preset"] = "標準三物種共存 (L=1.0, ag=0.01)"

    preset = st.selectbox(
        "🎯 預設情境 (Scenario Presets)",
        [
            "自訂參數 (Custom)",
            "標準三物種共存 (L=1.0, ag=0.01)",
            "灰雛菊強勢入侵 (ag_init=0.10)",
            "高光度三物種競爭 (L=1.20)",
            "低光度黑灰競爭 (L=0.80)"
        ],
        index=1
    )

    if preset != st.session_state["daisygrey0d_preset"] and preset != "自訂參數 (Custom)":
        st.session_state["daisygrey0d_preset"] = preset
        if preset == "標準三物種共存 (L=1.0, ag=0.01)":
            set_param_value("s0_dwg", 917.0)
            set_param_value("l_val_dwg", 1.0)
            set_param_value("ag_init_dwg", 0.01)
        elif preset == "灰雛菊強勢入侵 (ag_init=0.10)":
            set_param_value("s0_dwg", 917.0)
            set_param_value("l_val_dwg", 1.0)
            set_param_value("ag_init_dwg", 0.10)
        elif preset == "高光度三物種競爭 (L=1.20)":
            set_param_value("s0_dwg", 917.0)
            set_param_value("l_val_dwg", 1.20)
            set_param_value("ag_init_dwg", 0.01)
        elif preset == "低光度黑灰競爭 (L=0.80)":
            set_param_value("s0_dwg", 917.0)
            set_param_value("l_val_dwg", 0.80)
            set_param_value("ag_init_dwg", 0.01)

    physics_mode_label = st.selectbox(
        "🌐 物理大氣體系 (Atmosphere Framework)",
        [
            "🌻 Lovelock (1983) 等效無大氣 (S₀=917)",
            "🌍 Wisconsin Stull (2000) 現代地球單層溫室 (S₀=1368)"
        ],
        index=0 if st.session_state.get("daisygrey0d_phys", "lovelock") == "lovelock" else 1,
        key="daisygrey0d_phys_select"
    )
    physics_mode = "stull" if "Stull" in physics_mode_label else "lovelock"
    if st.session_state.get("daisygrey0d_phys") != physics_mode:
        st.session_state["daisygrey0d_phys"] = physics_mode
        if physics_mode == "stull" and st.session_state.get("s0_dwg", 917.0) == 917.0:
            set_param_value("s0_dwg", 1368.0)
        elif physics_mode == "lovelock" and st.session_state.get("s0_dwg", 1368.0) == 1368.0:
            set_param_value("s0_dwg", 917.0)

    s0 = render_sync_input("太陽常數 S₀ (W/m²)", "s0_dwg", 600.0, 1600.0, 1368.0 if physics_mode == "stull" else 917.0, 10.0, format="%.1f")
    l_val = render_sync_input("太陽光度因子 L", "l_val_dwg", 0.5, 1.8, 1.0, 0.02, format="%.2f")
    growth_function_label = st.selectbox(
        "🌱 生長函數",
        ["二次型", "帽型（倒 V）"],
        key="daisygrey0d_growth_function"
    )
    growth_function = "hat" if growth_function_label == "帽型（倒 V）" else "quadratic"

    with st.expander("🔬 反照率與初始覆蓋率 (滑桿 + 精確數值)", expanded=False):
        alpha_b_default = float(st.session_state.get("alpha_b_dwg", 0.25))
        set_param_value("alpha_b_dwg", min(0.98, max(0.0, alpha_b_default)))
        alpha_b = render_sync_input("黑雛菊反照率 α_b", "alpha_b_dwg", 0.0, 0.98, 0.25, 0.01, format="%.2f")

        alpha_u_default = float(st.session_state.get("alpha_u_dwg", 0.50))
        set_param_value("alpha_u_dwg", min(0.99, max(alpha_b + 0.01, alpha_u_default)))
        alpha_u = render_sync_input("裸地／灰雛菊反照率 α_u = α_g", "alpha_u_dwg", alpha_b + 0.01, 0.99, 0.50, 0.01, format="%.2f")

        alpha_w_default = float(st.session_state.get("alpha_w_dwg", 0.75))
        set_param_value("alpha_w_dwg", min(1.0, max(alpha_u + 0.01, alpha_w_default)))
        alpha_w = render_sync_input("白雛菊反照率 α_w", "alpha_w_dwg", alpha_u + 0.01, 1.0, 0.75, 0.01, format="%.2f")
        alpha_g = alpha_u
        st.caption("黑、裸地／灰、白共用 0–1 反照率範圍，並強制黑雛菊 < 裸地／灰雛菊 < 白雛菊；灰雛菊反照率等於裸地。")
        q_val = render_sync_input("微氣候係數 q (℃)", "q_val_dwg", 5.0, 40.0, 20.0, 1.0, format="%.1f")
        gamma_val = render_sync_input("死亡率 γ", "gamma_val_dwg", 0.05, 0.6, 0.3, 0.02, format="%.2f")
        aw_init = render_sync_input("白雛菊初始值", "aw_init_dwg", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        ab_init = render_sync_input("黑雛菊初始值", "ab_init_dwg", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        ag_init = render_sync_input("灰雛菊初始值", "ag_init_dwg", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        itera = render_sync_input("迭代步數", "itera_dwg", 50, 400, 150, 25, is_int=True)

with st.expander("📐 點擊展開：灰雛菊模型原理與演化論批判"):
    st.markdown(r"""
    ### 灰雛菊的科學意涵
    蓋亞假說常受到傳統達爾文主義演化生物學家的質疑：
    *「如果生物只為了自身繁殖優勢，那麼一個反照率等於裸地（不費力調控氣候，坐享其成的『搭便車者/中性突變種』灰雛菊）是否會淘汰黑白雛菊，導致氣候恆溫調控崩潰？」*

    在數學上：
    $$\alpha_p = a_w \alpha_w + a_b \alpha_b + a_g \alpha_g + a_u \alpha_u$$
    - **物理大氣體系**：
      - **🌻 Lovelock (1983) 等效無大氣**：$T_p = \left( \frac{S_0 L (1 - \alpha_p)}{\sigma} \right)^{1/4} - 273.15$
      - **🌍 Wisconsin Stull (2000) 單層溫室效應**：$q_{\text{flux}} = \frac{S_0 L}{4\sigma}, \quad T_s^4 = 2 q_{\text{flux}} (1 - \alpha_p), \quad T_p = (T_s^4)^{1/4} - 273.15$
    - 局地微氣候方面，灰雛菊與裸地共用中間反照率 $\alpha_g = \alpha_u$：
      - Lovelock 模式：$T_g = T_p + q(\alpha_p - \alpha_g)$
      - Stull 模式：$T_g^4 = \max(10^5, (1 - T_r) q_{\text{flux}} (\alpha_p - \alpha_g) + T_s^4)$（其中水平傳輸 $T_r = 0.6$）
    - 模擬證明：即使加入中性灰雛菊，在黑白雛菊建立的最適溫度環境下，灰雛菊能共存，但在偏離最適溫度的極端氣候下，具備**主動微氣候保溫/散熱優勢**的黑白雛菊依然能在局部取得更高生長率！

    - **溫度生長函數**（最適溫度為 $22.5^\circ\text{C}$，可選二次型或帽型倒 V）：
      $$
      \begin{aligned}
      \beta_{\text{二次}}(T) &= \max\left(0,1-0.003265(22.5-T)^2\right),\\
      \beta_{\text{帽型}}(T) &= \max\left(0,1-\frac{|22.5-T|}{17.5}\right)
      \end{aligned}
      $$
      帽型函數在 $22.5^\circ\text{C}$ 達到 1，於 $5^\circ\text{C}$ 與 $40^\circ\text{C}$ 降至 0，區間外維持 0。

    ### 參數說明
    | 符號 | 意義 | 單位／範圍 |
    |---|---|---|
    | $S_0$、$L$ | 基準太陽常數與相對太陽光度因子 | W·m⁻²；無因次 |
    | $a_w,a_b,a_g,a_u$ | 白、黑、灰雛菊及裸地覆蓋率；總和為 1 | 0–1 |
    | $\alpha_w,\alpha_b,\alpha_g,\alpha_u,\alpha_p$ | 各地表與行星平均反照率 | 0–1 |
    | $T_p,T_s,T_w,T_b,T_g$ | 行星均溫、表面溫度與各雛菊局地溫度 | °C（輻射平衡使用 K⁴） |
    | $\sigma$ | Stefan–Boltzmann 常數 | $5.670374\times10^{-8}$ W·m⁻²·K⁻⁴ |
    | $q$ | Lovelock 模式局地微氣候溫度反饋係數 | ℃ |
    | $q_{\text{flux}}=S_0L/(4\sigma)$ | Stull 模式入射平均輻射係數 | K⁴ |
    | $T_r$ | Stull 模式水平熱傳輸係數（固定值 0.6） | 無因次 |
    | $\beta(T)$ | 雛菊溫度生長函數，最適溫度為 22.5°C | 0–1 |
    | $\gamma$ | 雛菊死亡率 | 每單位時間 |
    | $dt,N$ | 數值時間步長與迭代步數 | 時間單位；步 |
    """)

tab1, tab2, tab3 = st.tabs([
    "📈 1. 三物種時間動態消長 (Three-Species Dynamics)",
    "☀️ 2. 光度掃描與氣候調控比較 (Luminosity Comparison)",
    "📋 3. 診斷表格與數據導出 (Diagnostics)"
])

# Tab 1: Three-Species Dynamics
df_grey, t_nobio = run_daisyworld_with_grey(
    S0=s0, L=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_g=alpha_g, alpha_u=alpha_u,
    q=q_val, gamma=gamma_val, aw_init=aw_init, ab_init=ab_init, ag_init=ag_init, itera=itera,
    physics_mode=physics_mode, growth_function=growth_function
)

# Tab 1: Three-Species Dynamics
with tab1:
    st.subheader("黑、白、灰三物種共存與時間演化")

    render_engine = st.radio(
        "圖表渲染模式",
        ["⚡ 動態演變畫布", "📊 標準 Plotly 向量圖表"],
        horizontal=True,
        key="daisygrey0d_engine_choice"
    )

    if "動態演變" in render_engine:
        components.html(
            get_interactive_daisy_grey_0d_html(
                s0=s0, l_val=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_g=alpha_g, alpha_u=alpha_u,
                q_val=q_val, gamma_val=gamma_val, aw_init=aw_init, ab_init=ab_init, ag_init=ag_init, itera=itera,
                physics_mode=physics_mode, growth_function=growth_function
            ),
            height=2500,
            scrolling=False
        )
    else:
        last = df_grey.iloc[-1]
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            render_stat_card("調控均溫 $T_p$", f"{last['行星平均溫度 (℃)']:.2f} ℃")
        with col2:
            render_stat_card("黑雛菊覆蓋率", f"{last['黑雛菊覆蓋率']*100:.1f} %")
        with col3:
            render_stat_card("白雛菊覆蓋率", f"{last['白雛菊覆蓋率']*100:.1f} %")
        with col4:
            render_stat_card("灰雛菊覆蓋率", f"{last['灰雛菊覆蓋率']*100:.1f} %")
        with col5:
            render_stat_card("裸地覆蓋率", f"{last['裸地覆蓋率']*100:.1f} %")

        c_col1, c_col2 = st.columns(2)
        with c_col1:
            fig_cov3 = go.Figure()
            fig_cov3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["黑雛菊覆蓋率"],
                mode="lines", line=dict(color="#334155", width=3), name="黑雛菊 (保溫)"
            ))
            fig_cov3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["白雛菊覆蓋率"],
                mode="lines", line=dict(color="#f8fafc", width=3), name="白雛菊 (散熱)"
            ))
            fig_cov3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["灰雛菊覆蓋率"],
                mode="lines", line=dict(color="#94a3b8", width=3, dash="dash"), name="灰雛菊 (中性競爭者)"
            ))
            fig_cov3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["裸地覆蓋率"],
                mode="lines", line=dict(color="#d97706", width=1.5, dash="dot"), name="裸地資源"
            ))
            fig_cov3.update_layout(get_plotly_layout("三物種覆蓋率時間消長", "時間", "覆蓋率 (0~1)", y_range=[0.0, 1.0]))
            render_plotly_chart(fig_cov3, key="dw0d_grey_cov_chart")

        with c_col2:
            fig_temp3 = go.Figure()
            fig_temp3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["行星平均溫度 (℃)"],
                mode="lines", line=dict(color="#22c55e", width=3), name="行星平均溫度 $T_p$"
            ))
            fig_temp3.add_trace(go.Scatter(
                x=df_grey["時間"], y=df_grey["灰雛菊溫度 (℃)"],
                mode="lines", line=dict(color="#94a3b8", width=2, dash="dash"), name="灰雛菊局地溫度 $T_g$"
            ))
            fig_temp3.add_hline(y=t_nobio, line_dash="dash", line_color="#ef4444", annotation_text=f"無生物基線 ({t_nobio:.1f}℃)")
            fig_temp3.update_layout(get_plotly_layout("行星平均溫度與物種局部溫度", "時間", "溫度 (℃)", y_range=[0.0, 50.0]))
            render_plotly_chart(fig_temp3, key="dw0d_grey_temp_chart")

# Tab 2: Luminosity Comparison
with tab2:
    st.subheader("太陽光度連續掃描：雙物種 vs 三物種恆溫平台對比")
    st.markdown("觀察加入灰雛菊後，恆溫調節平台的範圍與穩定性是否改變。")

    sweep_mode_label = st.radio(
        "覆蓋率掃描模式",
        ["單次覆蓋模式", "迭代覆蓋模式"],
        horizontal=True,
        key="daisygrey0d_sweep_initialization"
    )
    sweep_args = dict(
        S0=s0, l_min=0.6, l_max=1.65, num_l=45,
        alpha_w=alpha_w, alpha_b=alpha_b, alpha_g=alpha_g, alpha_u=alpha_u,
        q=q_val, gamma=gamma_val, physics_mode=physics_mode,
        growth_function=growth_function, aw_init=aw_init,
        ab_init=ab_init, ag_init=ag_init,
        initialization_mode="continuation" if sweep_mode_label == "迭代覆蓋模式" else "fixed"
    )
    with st.spinner("計算三物種光度掃描中..."):
        df_l_grey = sweep_daisyworld_grey_luminosity(
            **sweep_args
        )
        df_l_grey_down = None
        if sweep_mode_label == "迭代覆蓋模式":
            df_l_grey_down = sweep_daisyworld_grey_luminosity(
                **{
                    **sweep_args,
                    "l_min": 1.65,
                    "l_max": 0.6,
                    "aw_init": float(df_l_grey["白雛菊覆蓋率"].iloc[-1]),
                    "ab_init": float(df_l_grey["黑雛菊覆蓋率"].iloc[-1]),
                    "ag_init": float(df_l_grey["灰雛菊覆蓋率"].iloc[-1]),
                    "initialization_mode": "continuation",
                }
            )

    l_fig = go.Figure()
    branches = [(df_l_grey, "光度遞增", "solid")]
    if df_l_grey_down is not None:
        branches.append((df_l_grey_down, "光度遞減", "dash"))
    st.caption("實線為光度遞增、虛線為光度遞減；迭代模式會從前一光度狀態接續覆蓋率。")
    for branch_df, direction, dash in branches:
        l_fig.add_trace(go.Scatter(
            x=branch_df["L"], y=branch_df["調控溫度 (℃)"],
            mode="lines", line=dict(color="#00e5ff", width=3.5, dash=dash),
            name=f"{direction}：三物種調控溫度"
        ))
    l_fig.add_trace(go.Scatter(
        x=df_l_grey["L"], y=df_l_grey["無生物溫度 (℃)"],
        mode="lines", line=dict(color="#ef4444", width=2, dash="dash"), name="無生物死星基線"
    ))
    l_fig.update_layout(get_plotly_layout("光度 L vs 行星溫度 (含灰雛菊)", "太陽光度 L", "溫度 (℃)", x_range=[0.6, 1.65], y_range=[0.0, 60.0]))
    render_plotly_chart(l_fig, key="dw0d_grey_l_fig")

    cov_fig = go.Figure()
    for branch_df, direction, dash in branches:
        cov_fig.add_trace(go.Scatter(x=branch_df["L"], y=branch_df["黑雛菊覆蓋率"], mode="lines", name=f"{direction}：黑雛菊", line=dict(color="#475569", dash=dash)))
        cov_fig.add_trace(go.Scatter(x=branch_df["L"], y=branch_df["白雛菊覆蓋率"], mode="lines", name=f"{direction}：白雛菊", line=dict(color="#f8fafc", dash=dash)))
        cov_fig.add_trace(go.Scatter(x=branch_df["L"], y=branch_df["灰雛菊覆蓋率"], mode="lines", name=f"{direction}：灰雛菊", line=dict(color="#94a3b8", dash=dash)))
    cov_fig.update_layout(get_plotly_layout("三物種平衡覆蓋率隨光度之分佈", "太陽光度 L", "覆蓋率", x_range=[0.6, 1.65], y_range=[0.0, 1.0]))
    render_plotly_chart(cov_fig, key="dw0d_grey_cov_fig")

    st.markdown("#### 覆蓋模式比較疊圖")
    st.caption("單次覆蓋模式以固定初始覆蓋率逐點計算；迭代覆蓋模式以前一光度狀態接續，實線為光度遞增、虛線為光度遞減。")
    if sweep_mode_label == "單次覆蓋模式":
        df_l_grey_fixed = df_l_grey
        iterative_args = {**sweep_args, "initialization_mode": "continuation"}
        df_l_grey_iterative = sweep_daisyworld_grey_luminosity(**iterative_args)
        df_l_grey_iterative_down = sweep_daisyworld_grey_luminosity(
            **{
                **iterative_args,
                "l_min": 1.65,
                "l_max": 0.6,
                "aw_init": float(df_l_grey_iterative["白雛菊覆蓋率"].iloc[-1]),
                "ab_init": float(df_l_grey_iterative["黑雛菊覆蓋率"].iloc[-1]),
                "ag_init": float(df_l_grey_iterative["灰雛菊覆蓋率"].iloc[-1]),
            }
        )
    else:
        fixed_args = {**sweep_args, "initialization_mode": "fixed"}
        df_l_grey_fixed = sweep_daisyworld_grey_luminosity(**fixed_args)
        df_l_grey_iterative = df_l_grey
        df_l_grey_iterative_down = df_l_grey_down

    comparison_fig = go.Figure()
    comparison_fig.add_trace(go.Scatter(
        x=df_l_grey_fixed["L"], y=df_l_grey_fixed["調控溫度 (℃)"],
        mode="lines", line=dict(color="#f59e0b", width=3),
        name="單次覆蓋：光度遞增"
    ))
    for branch_df, direction, dash in [
        (df_l_grey_iterative, "光度遞增", "solid"),
        (df_l_grey_iterative_down, "光度遞減", "dash"),
    ]:
        comparison_fig.add_trace(go.Scatter(
            x=branch_df["L"], y=branch_df["調控溫度 (℃)"],
            mode="lines", line=dict(color="#22c55e", width=3, dash=dash),
            name=f"迭代覆蓋：{direction}"
        ))
    comparison_fig.update_layout(get_plotly_layout(
        "單次與迭代覆蓋模式：光度－恆溫調節曲線",
        "太陽光度 L", "調控溫度 (℃)",
        x_range=[0.6, 1.65], y_range=[0.0, 60.0], height=480
    ))
    render_plotly_chart(comparison_fig, key="dw0d_grey_mode_comparison_chart")

# Tab 3: Diagnostics
with tab3:
    st.subheader("模擬數據矩陣")
    st.dataframe(df_grey.style.format({
        "時間": "{:.1f}",
        "白雛菊覆蓋率": "{:.4f}",
        "黑雛菊覆蓋率": "{:.4f}",
        "灰雛菊覆蓋率": "{:.4f}",
        "裸地覆蓋率": "{:.4f}",
        "行星平均溫度 (℃)": "{:.2f}",
        "白雛菊溫度 (℃)": "{:.2f}",
        "黑雛菊溫度 (℃)": "{:.2f}",
        "灰雛菊溫度 (℃)": "{:.2f}",
        "行星反照率": "{:.4f}"
    }), use_container_width=True)

    csv_grey = df_grey.to_csv(index=False).encode('utf-8')
    st.download_button(
        "📥 下載灰雛菊模擬數據 (CSV)",
        data=csv_grey,
        file_name=f"daisyworld_grey_S0_{s0}_L_{l_val}.csv",
        mime="text/csv"
    )
