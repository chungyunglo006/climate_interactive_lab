"""
Page 3: 0D Classic Daisyworld Interactive Experiment Site.
"""

import streamlit as st
import plotly.graph_objects as go
import numpy as np
import importlib
import math
import models.daisy_0d as daisy_0d_model

daisy_0d_model = importlib.reload(daisy_0d_model)

from utils.ui import (
    apply_custom_styles,
    render_hero,
    get_plotly_layout,
    render_plotly_chart,
    render_sync_input,
    set_param_value
)
import streamlit.components.v1 as components
import utils.interactive_daisy_0d as interactive_daisy_0d

interactive_daisy_0d = importlib.reload(interactive_daisy_0d)
sweep_daisyworld_luminosity = daisy_0d_model.sweep_daisyworld_luminosity
beta_growth = daisy_0d_model.beta_growth


def _normalize_albedo_state(key, minimum, maximum, default):
    value = float(st.session_state.get(key, default))
    if not math.isfinite(value):
        value = default
    value = round(min(maximum, max(minimum, value)), 2)
    set_param_value(key, value)
    return value


def _render_albedo_input(label, key, minimum, maximum, default):
    if minimum >= maximum:
        set_param_value(key, minimum)
        st.markdown(f"**{label}:** `{minimum:.2f}`")
        return minimum
    return render_sync_input(label, key, minimum, maximum, default, 0.01, format="%.2f")


def _render_chart_pair(figures, chart_keys, layout):
    layout_suffix = "single" if layout == "單欄（寬版）" else "double"
    for figure in figures:
        figure.update_layout(autosize=True)

    if layout == "雙欄（並排）":
        columns = st.columns(2)
        for column, figure, chart_key in zip(columns, figures, chart_keys):
            with column:
                render_plotly_chart(figure, key=f"{chart_key}_{layout_suffix}")
        return

    for figure, chart_key in zip(figures, chart_keys):
        render_plotly_chart(figure, key=f"{chart_key}_{layout_suffix}")


st.set_page_config(
    page_title="0D 經典雛菊世界 (Classic Daisyworld) | 獨立實驗網站",
    page_icon="🌼",
    layout="wide"
)

apply_custom_styles()

render_hero(
    title="經典雙物種雛菊世界 (Classic Daisyworld)",
    subtitle="基於 Watson & Lovelock (1983) 蓋亞模型：黑雛菊吸熱升溫 vs 白雛菊散熱降溫的自發恆溫調節 (Homeostasis)。",
    badges=["Daisyworld", "Gaia Hypothesis", "Temperature Regulation", "Luminosity Sweep"]
)

# Sidebar parameters drive both luminosity sweeps and the single-point dashboard.
with st.sidebar:
    st.header("⚙️ 雛菊世界參數控制面板")
    st.subheader("📊 圖表版面")
    chart_layout = st.selectbox(
        "欄數（同時決定圖表寬度）",
        ["雙欄（並排）", "單欄（寬版）"],
        key="daisy0d_chart_layout"
    )
    chart_height = st.slider(
        "圖表高度（px）",
        min_value=320,
        max_value=800,
        value=480,
        step=40,
        key="daisy0d_chart_height"
    )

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
        _normalize_albedo_state("alpha_b_dw", 0.0, 0.98, 0.25)
        alpha_b = _render_albedo_input("黑雛菊反照率 α_b", "alpha_b_dw", 0.0, 0.98, 0.25)

        alpha_u_min = round(alpha_b + 0.01, 2)
        _normalize_albedo_state("alpha_u_dw", alpha_u_min, 0.99, 0.50)
        alpha_u = _render_albedo_input("裸地反照率 α_u", "alpha_u_dw", alpha_u_min, 0.99, 0.50)

        alpha_w_min = round(alpha_u + 0.01, 2)
        _normalize_albedo_state("alpha_w_dw", alpha_w_min, 1.0, 0.75)
        alpha_w = _render_albedo_input("白雛菊反照率 α_w", "alpha_w_dw", alpha_w_min, 1.0, 0.75)
        st.caption("反照率共用 0–1 範圍，並強制黑雛菊 < 裸地 < 白雛菊。")
        q_val = render_sync_input("局地微氣候反饋 q (℃)", "q_val_dw", 5.0, 40.0, 20.0, 1.0, format="%.1f")
        gamma_val = render_sync_input("雛菊死亡率 γ", "gamma_val_dw", 0.05, 0.6, 0.3, 0.02, format="%.2f")
        aw_init = render_sync_input("白雛菊初始值", "aw_init_dw", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        ab_init = render_sync_input("黑雛菊初始值", "ab_init_dw", 0.001, 0.3, 0.01, 0.005, format="%.3f")
        itera = render_sync_input("迭代步數", "itera_dw", 50, 400, 150, 25, is_int=True)

with st.expander("📐 點擊展開：經典雛菊世界數學原理與生物物理聯立方程"):
    st.markdown("### 數學公式說明\n\n**行星反照率**：白雛菊、黑雛菊與裸地的覆蓋率加權平均，裸地覆蓋率為 \(a_u=1-a_w-a_b\)。")
    st.latex(r"\alpha_p=a_w\alpha_w+a_b\alpha_b+a_u\alpha_u")

    st.markdown("**行星能量平衡**")
    st.markdown("Lovelock (1983) 等效無大氣：")
    st.latex(r"T_p=\left(\frac{S_0L(1-\alpha_p)}{\sigma}\right)^{1/4}-273.15")
    st.markdown("Wisconsin Stull (2000) 單層溫室：")
    st.latex(r"q_{\text{flux}}=\frac{S_0L}{4\sigma},\qquad T_s^4=2q_{\text{flux}}(1-\alpha_p),\qquad T_p=T_s-273.15")
    st.markdown(
        "半透明灰體大氣："
        r"\(T_s^4=\frac{S_0L(1-\alpha_p)}{4\sigma(1-\varepsilon/2)}\)，"
        r"\(T_p=T_s-273.15\)。\(\varepsilon=1\) 時與 Stull 公式相同；"
        r"\(\varepsilon=0\) 表示此式沒有溫室增溫，但因仍使用 \(S_0/4\)，"
        "不等於採用 S₀=917 的 Lovelock 參數化。"
    )

    st.markdown("**局地微氣候溫度**")
    st.markdown("Lovelock：")
    st.latex(r"T_w=T_p+q(\alpha_p-\alpha_w),\qquad T_b=T_p+q(\alpha_p-\alpha_b)")
    st.markdown("Stull／Grey（水平熱傳輸係數 \(T_r=0.6\)）：")
    st.latex(r"T_i^4=\max\left(10^5,(1-T_r)q_{\text{flux}}(\alpha_p-\alpha_i)+T_s^4\right),\qquad i\in\{w,b\}")

    st.markdown("**溫度生長函數**（最適溫度 \(22.5^\circ\mathrm{C}\)）")
    st.latex(r"\beta_{\text{二次}}(T)=\max\left(0,1-0.003265(22.5-T)^2\right)")
    st.latex(r"\beta_{\text{帽型}}(T)=\max\left(0,1-\frac{|22.5-T|}{17.5}\right)")
    st.markdown("帽型函數於 \(5^\circ\mathrm{C}\) 與 \(40^\circ\mathrm{C}\) 降至零。")

    st.markdown("**雛菊覆蓋率演化**")
    st.latex(r"\frac{da_w}{dt}=a_w\left(a_u\beta(T_w)-\gamma\right)")
    st.latex(r"\frac{da_b}{dt}=a_b\left(a_u\beta(T_b)-\gamma\right)")

    st.markdown(r"""
### 參數說明
| 符號 | 意義 | 單位／範圍 |
|---|---|---|
| $S_0,L$ | 基準太陽常數、相對太陽光度因子 | W/m²；無因次 |
| $a_w,a_b,a_u$ | 白雛菊、黑雛菊與裸地覆蓋率；$a_u=1-a_w-a_b$ | 0–1 |
| $\alpha_w,\alpha_b,\alpha_u,\alpha_p$ | 各地表與行星平均反照率 | 0–1 |
| $\sigma$ | Stefan–Boltzmann 常數 | $5.670374\times10^{-8}$ W·m⁻²·K⁻⁴ |
| $\varepsilon$ | Grey 模式的灰體大氣放射率 | 0.1–1.0 |
| $q$ | Lovelock 模式局地微氣候回饋係數 | ℃ |
| $q_{\text{flux}}=S_0L/(4\sigma)$ | Stull／Grey 入射平均輻射係數 | K⁴ |
| $T_r$ | Stull／Grey 水平熱傳輸係數（固定為 0.6） | 無因次 |
| $T_p,T_s,T_w,T_b$ | 行星均溫、表面溫度及白／黑雛菊局地溫度 | °C（輻射平衡使用 K⁴） |
| $\beta(T),\gamma$ | 溫度生長函數、雛菊死亡率 | 0–1；每單位時間 |
| $dt,N$ | 數值積分時間步長與迭代步數 | 時間單位；步 |
""")

# The canvas is a single-point viewer; luminosity sweeps are shown by the two Plotly charts below.
components.html(
    interactive_daisy_0d.get_interactive_daisy0d_html(
        s0=s0, l_val=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
        q_val=q_val, gamma_val=gamma_val, aw_init=aw_init, ab_init=ab_init, itera=itera,
        physics_mode=physics_mode, epsilon=epsilon_val, growth_function=growth_function,
        single_point_only=True
    ),
    height=610,
    scrolling=False
)

sweep_args = dict(
    S0=s0, l_min=0.6, l_max=1.65, num_l=50,
    alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
    q=q_val, gamma=gamma_val, dt=0.1, itera_per_l=itera,
    physics_mode=physics_mode, epsilon=epsilon_val,
    aw_init=aw_init, ab_init=ab_init, growth_function=growth_function
)

with st.spinner("\u6b63\u5728\u8a08\u7b97\u5149\u5ea6\u5e73\u8861\u66f2\u7dda..."):
    df_l = sweep_daisyworld_luminosity(**sweep_args)
    df_l_down = sweep_daisyworld_luminosity(
        **{
            **sweep_args,
            "l_min": 1.65,
            "l_max": 0.6,
            "aw_init": float(df_l["\u767d\u96db\u83ca\u8986\u84cb\u7387"].iloc[-1]),
            "ab_init": float(df_l["\u9ed1\u96db\u83ca\u8986\u84cb\u7387"].iloc[-1]),
        }
    )

sweep_branches = [
    (df_l, "\u5149\u5ea6\u905e\u589e", "solid"),
    (df_l_down, "\u5149\u5ea6\u905e\u6e1b", "dash"),
]
st.caption("\u6383\u63cf\u66f2\u7dda\u4ee5\u8fed\u4ee3\u65b9\u5f0f\u5ef6\u7e8c\u524d\u4e00\u5149\u5ea6\u9ede\u7684\u96db\u83ca\u8986\u84cb\u7387\uff1b\u756b\u5e03\u53ea\u7528\u4f86\u8abf\u6574\u5149\u5ea6\u4e26\u67e5\u770b\u55ae\u9ede\u72c0\u614b\u3002")

tab_sweep, tab_albedo, tab_growth = st.tabs([
    "☀️ 光度平衡曲線",
    "🌍 行星反照率",
    "🧪 溫度生長函數 β(T)"
])

with tab_sweep:
    fig_l_cov = go.Figure()
    for sweep_df, direction, dash in sweep_branches:
        fig_l_cov.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["白雛菊覆蓋率"],
            mode="lines", line=dict(color="#7c3aed", width=2.8, dash=dash),
            name=f"{direction}：白雛菊"
        ))
        fig_l_cov.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["黑雛菊覆蓋率"],
            mode="lines", line=dict(color="#475569", width=2.8, dash=dash),
            name=f"{direction}：黑雛菊"
        ))
        fig_l_cov.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["裸地覆蓋率"],
            mode="lines", line=dict(color="#d97706", width=2.2, dash=dash),
            name=f"{direction}：裸地"
        ))
    fig_l_cov.add_vline(x=l_val, line_dash="dot", line_color="#2563eb", annotation_text=f"側欄 L={l_val:.2f}")
    fig_l_cov.update_layout(get_plotly_layout(
        "各光度平衡覆蓋率曲線 (物種接替消長)",
        "太陽光度 L", "平衡覆蓋率", x_range=[0.6, 1.65], y_range=[0.0, 1.0], height=chart_height
    ))

    fig_l_temp = go.Figure()
    for sweep_df, direction, dash in sweep_branches:
        fig_l_temp.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["調控溫度 (℃)"],
            mode="lines", line=dict(color="#2563eb", width=3.2, dash=dash),
            name=f"{direction}：雛菊調節後 $T_p$"
        ))
    fig_l_temp.add_trace(go.Scatter(
        x=df_l["L"], y=df_l["無生物溫度 (℃)"],
        mode="lines", line=dict(color="#d97706", width=2.4, dash="dot"),
        name="無生物死星基線"
    ))
    fig_l_temp.add_vline(x=l_val, line_dash="dot", line_color="#2563eb", annotation_text=f"側欄 L={l_val:.2f}")
    fig_l_temp.update_layout(get_plotly_layout(
        "🌡️ 蓋亞恆溫調控曲線 (Luminosity vs Tp)",
        "太陽光度 L", "平衡溫度 (℃)", x_range=[0.6, 1.65], height=chart_height
    ))
    _render_chart_pair(
        [fig_l_cov, fig_l_temp],
        ["dw0d_l_cov_chart", "dw0d_l_temp_chart"],
        chart_layout
    )

with tab_albedo:
    fig_l_albedo = go.Figure()
    for sweep_df, direction, dash in sweep_branches:
        fig_l_albedo.add_trace(go.Scatter(
            x=sweep_df["L"], y=sweep_df["行星反照率"],
            mode="lines", line=dict(color="#0f766e", width=3, dash=dash),
            name=f"{direction}：行星反照率"
        ))
    fig_l_albedo.add_hline(
        y=alpha_u, line_dash="dot", line_color="#d97706",
        annotation_text=f"裸地反照率 αᵤ={alpha_u:.2f}"
    )
    fig_l_albedo.add_vline(x=l_val, line_dash="dot", line_color="#2563eb", annotation_text=f"側欄 L={l_val:.2f}")
    fig_l_albedo.update_layout(get_plotly_layout(
        "行星平均反照率隨太陽光度變化",
        "太陽光度 L", "行星平均反照率 αₚ", x_range=[0.6, 1.65],
        y_range=[0.0, 1.0], height=chart_height
    ), autosize=True)
    render_plotly_chart(fig_l_albedo, key="dw0d_l_albedo_chart")

with tab_growth:
    st.subheader(f"{growth_function_label} 雛菊溫度生長率函數 β(T)")
    t_range = np.linspace(0.0, 45.0, 200)
    fig_beta = go.Figure()
    fig_beta.add_trace(go.Scatter(
        x=t_range, y=beta_growth(t_range, growth_function),
        mode="lines", line=dict(color="#2563eb", width=3), name="生長係數 β(T)"
    ))
    fig_beta.add_vline(x=22.5, line_dash="dash", line_color="#7c3aed", annotation_text="最適生長點 22.5°C")
    fig_beta.add_hline(y=gamma_val, line_dash="dot", line_color="#d97706", annotation_text=f"死亡率臨界 γ = {gamma_val:.2f}")
    growth_name = "帽型（倒 V）" if growth_function == "hat" else "二次型"
    fig_beta.update_layout(get_plotly_layout(
        f"{growth_name}生長函數 (最適溫度 22.5°C，可生存區間 5°C ~ 40°C)",
        "溫度 (°C)", "生長率 β", x_range=[0.0, 45.0], y_range=[0.0, 1.05],
        height=chart_height
    ), autosize=True)
    render_plotly_chart(fig_beta, key="dw0d_beta_chart")
