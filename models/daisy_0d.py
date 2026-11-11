"""
0D Daisyworld Model Module (Classic & Grey Daisies).
Implements:
- Watson & Lovelock (1983) Classic 2-species (Black & White) Daisyworld
- 3-species Grey Daisyworld (neutral albedo competition)
- Three physics modes:
    "lovelock" : equivalent airless (S0=917), Tp^4 = S0*L*(1-ap)/sigma
    "stull"    : Wisconsin 1-layer opaque greenhouse (eps=1, S0=1368), Ts^4 = 2*Te^4
    "grey"     : semi-transparent single-layer grey atmosphere (eps configurable, default 0.62),
                 Ts^4 = S0*L*(1-ap) / [4*sigma*(1 - eps/2)]
- Solar luminosity / solar constant sweep for climate regulation (homeostasis) curves
"""

import numpy as np
import pandas as pd


def beta_growth(T):
    """Parabolic temperature growth function beta(T) with optimum at 22.5 degC."""
    if isinstance(T, (np.ndarray, list)):
        return np.maximum(0.0, 1.0 - 0.003265 * ((22.5 - np.array(T)) ** 2))
    else:
        return max(0.0, 1.0 - 0.003265 * ((22.5 - float(T)) ** 2))


def run_daisyworld(S0=917.0, L=1.0, alpha_w=0.75, alpha_b=0.25, alpha_u=0.5,
                   q=20.0, gamma=0.3, aw_init=0.01, ab_init=0.01, dt=0.1, itera=150,
                   physics_mode="lovelock", epsilon=0.62):
    """
    經典雙物種雛菊世界模擬器
    physics_mode:
        "lovelock" — 等效無大氣 (S0=917)
        "stull"    — 單層不透明溫室 (epsilon=1, S0=1368)
        "grey"     — 半透明灰體大氣 (epsilon 可調，預設 0.62，S0=1368)
                     輻射平衡：Ts^4 = S0*L*(1-ap) / [4*sigma*(1 - epsilon/2)]
    epsilon: 灰體大氣放射率，僅在 physics_mode="grey" 時有效 (0 < epsilon <= 1)
    """
    sigma = 5.670374e-8
    is_stull = (physics_mode == "stull")
    is_grey  = (physics_mode == "grey")
    t_list, aw_list, ab_list, au_list, Tp_list, Tw_list, Tb_list, alpha_p_list = [], [], [], [], [], [], [], []
    aw, ab = float(aw_init), float(ab_init)

    for step in range(itera + 1):
        au = max(0.0, min(1.0, 1.0 - aw - ab))
        alpha_p = aw * alpha_w + ab * alpha_b + au * alpha_u

        if is_stull:
            # Wisconsin Stull (2000) 單層不透明溫室 (epsilon=1, Ts^4 = 2*Te^4)
            q_flux = (S0 * L) / (4.0 * sigma)
            Te4 = q_flux * (1.0 - alpha_p)
            Ts4 = 2.0 * Te4
            Tp_C = (Ts4 ** 0.25) - 273.15
            Tr = 0.6  # 水平熱傳輸係數
            Tw4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_w) + Ts4)
            Tb4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_b) + Ts4)
            Tw = (Tw4 ** 0.25) - 273.15
            Tb = (Tb4 ** 0.25) - 273.15
        elif is_grey:
            # 半透明灰體大氣 (Petty 2006 / Pierrehumbert 2010 單層灰體)
            # 輻射平衡：S0*L*(1-ap)/4 = sigma*Ts^4*(1 - epsilon/2)
            eps = max(1e-6, min(1.0, float(epsilon)))
            q_flux = (S0 * L) / (4.0 * sigma)
            Ts4 = q_flux * (1.0 - alpha_p) / (1.0 - eps / 2.0)
            Tp_C = (max(1.0, Ts4) ** 0.25) - 273.15
            Tr = 0.6  # 水平熱傳輸係數
            Tw4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_w) + Ts4)
            Tb4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_b) + Ts4)
            Tw = (Tw4 ** 0.25) - 273.15
            Tb = (Tb4 ** 0.25) - 273.15
        else:
            # Lovelock (1983) 等效無大氣
            Tp_K = ((S0 * L * (1.0 - alpha_p)) / sigma) ** 0.25
            Tp_C = Tp_K - 273.15
            Tw = Tp_C + q * (alpha_p - alpha_w)
            Tb = Tp_C + q * (alpha_p - alpha_b)

        beta_w, beta_b = beta_growth(Tw), beta_growth(Tb)

        t_list.append(step * dt)
        aw_list.append(aw)
        ab_list.append(ab)
        au_list.append(au)
        Tp_list.append(Tp_C)
        Tw_list.append(Tw)
        Tb_list.append(Tb)
        alpha_p_list.append(alpha_p)

        daw = aw * (au * beta_w - gamma)
        dab = ab * (au * beta_b - gamma)

        aw = max(0.001, min(0.99, aw + dt * daw))
        ab = max(0.001, min(0.99, ab + dt * dab))
        if aw + ab > 0.99:
            scale = 0.99 / (aw + ab)
            aw *= scale
            ab *= scale

    # Baseline abiotic planet temperature for comparison
    if is_stull:
        q_dead = (S0 * L) / (4.0 * sigma)
        T_nobio_C = ((2.0 * q_dead * (1.0 - alpha_u)) ** 0.25) - 273.15
    elif is_grey:
        eps = max(1e-6, min(1.0, float(epsilon)))
        q_dead = (S0 * L) / (4.0 * sigma)
        Ts4_dead = q_dead * (1.0 - alpha_u) / (1.0 - eps / 2.0)
        T_nobio_C = (max(1.0, Ts4_dead) ** 0.25) - 273.15
    else:
        T_nobio_C = (((S0 * L * (1.0 - alpha_u)) / sigma) ** 0.25) - 273.15

    df = pd.DataFrame({
        "迭代步": range(itera + 1), "時間": t_list,
        "白雛菊覆蓋率": aw_list, "黑雛菊覆蓋率": ab_list, "裸地覆蓋率": au_list,
        "行星平均溫度 (℃)": Tp_list, "白雛菊溫度 (℃)": Tw_list, "黑雛菊溫度 (℃)": Tb_list,
        "行星反照率": alpha_p_list
    })

    return df, T_nobio_C


def run_daisyworld_with_grey(S0=917.0, L=1.0, alpha_w=0.75, alpha_b=0.25, alpha_g=0.50, alpha_u=0.5,
                             q=20.0, gamma=0.3, aw_init=0.01, ab_init=0.01, ag_init=0.01, dt=0.1, itera=150,
                             physics_mode="lovelock", epsilon=0.62):
    """
    加入灰雛菊因子的三物種雛菊世界模擬器
    physics_mode:
        "lovelock" — 等效無大氣 (S0=917)
        "stull"    — 單層不透明溫室 (epsilon=1, S0=1368)
        "grey"     — 半透明灰體大氣 (epsilon 可調，預設 0.62，S0=1368)
    epsilon: 灰體大氣放射率，僅在 physics_mode="grey" 時有效
    """
    sigma = 5.670374e-8
    is_stull = (physics_mode == "stull")
    is_grey  = (physics_mode == "grey")
    t_list, aw_list, ab_list, ag_list, au_list, Tp_list, Tw_list, Tb_list, Tg_list, alpha_p_list = [], [], [], [], [], [], [], [], [], []
    aw, ab, ag = float(aw_init), float(ab_init), float(ag_init)

    for step in range(itera + 1):
        au = max(0.0, min(1.0, 1.0 - aw - ab - ag))
        alpha_p = aw * alpha_w + ab * alpha_b + ag * alpha_g + au * alpha_u

        if is_stull:
            q_flux = (S0 * L) / (4.0 * sigma)
            Te4 = q_flux * (1.0 - alpha_p)
            Ts4 = 2.0 * Te4
            Tp_C = (Ts4 ** 0.25) - 273.15
            Tr = 0.6
            Tw4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_w) + Ts4)
            Tb4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_b) + Ts4)
            Tg4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_g) + Ts4)
            Tw = (Tw4 ** 0.25) - 273.15
            Tb = (Tb4 ** 0.25) - 273.15
            Tg = (Tg4 ** 0.25) - 273.15
        elif is_grey:
            # 半透明灰體大氣
            eps = max(1e-6, min(1.0, float(epsilon)))
            q_flux = (S0 * L) / (4.0 * sigma)
            Ts4 = q_flux * (1.0 - alpha_p) / (1.0 - eps / 2.0)
            Tp_C = (max(1.0, Ts4) ** 0.25) - 273.15
            Tr = 0.6
            Tw4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_w) + Ts4)
            Tb4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_b) + Ts4)
            Tg4 = max(1e5, (1.0 - Tr) * q_flux * (alpha_p - alpha_g) + Ts4)
            Tw = (Tw4 ** 0.25) - 273.15
            Tb = (Tb4 ** 0.25) - 273.15
            Tg = (Tg4 ** 0.25) - 273.15
        else:
            Tp_K = ((S0 * L * (1.0 - alpha_p)) / sigma) ** 0.25
            Tp_C = Tp_K - 273.15
            Tw = Tp_C + q * (alpha_p - alpha_w)
            Tb = Tp_C + q * (alpha_p - alpha_b)
            Tg = Tp_C + q * (alpha_p - alpha_g)

        beta_w, beta_b, beta_g = beta_growth(Tw), beta_growth(Tb), beta_growth(Tg)

        t_list.append(step * dt)
        aw_list.append(aw)
        ab_list.append(ab)
        ag_list.append(ag)
        au_list.append(au)
        Tp_list.append(Tp_C)
        Tw_list.append(Tw)
        Tb_list.append(Tb)
        Tg_list.append(Tg)
        alpha_p_list.append(alpha_p)

        daw = aw * (au * beta_w - gamma)
        dab = ab * (au * beta_b - gamma)
        dag = ag * (au * beta_g - gamma)

        aw = max(0.001, min(0.99, aw + dt * daw))
        ab = max(0.001, min(0.99, ab + dt * dab))
        ag = max(0.001, min(0.99, ag + dt * dag))

        if aw + ab + ag > 0.99:
            scale = 0.99 / (aw + ab + ag)
            aw *= scale
            ab *= scale
            ag *= scale

    if is_stull:
        q_dead = (S0 * L) / (4.0 * sigma)
        T_nobio_C = ((2.0 * q_dead * (1.0 - alpha_u)) ** 0.25) - 273.15
    elif is_grey:
        eps = max(1e-6, min(1.0, float(epsilon)))
        q_dead = (S0 * L) / (4.0 * sigma)
        Ts4_dead = q_dead * (1.0 - alpha_u) / (1.0 - eps / 2.0)
        T_nobio_C = (max(1.0, Ts4_dead) ** 0.25) - 273.15
    else:
        T_nobio_C = (((S0 * L * (1.0 - alpha_u)) / sigma) ** 0.25) - 273.15

    df = pd.DataFrame({
        "迭代步": range(itera + 1), "時間": t_list,
        "白雛菊覆蓋率": aw_list, "黑雛菊覆蓋率": ab_list, "灰雛菊覆蓋率": ag_list, "裸地覆蓋率": au_list,
        "行星平均溫度 (℃)": Tp_list, "白雛菊溫度 (℃)": Tw_list, "黑雛菊溫度 (℃)": Tb_list, "灰雛菊溫度 (℃)": Tg_list,
        "行星反照率": alpha_p_list
    })

    return df, T_nobio_C


def sweep_daisyworld_luminosity(S0=917.0, l_min=0.6, l_max=1.6, num_l=60,
                                alpha_w=0.75, alpha_b=0.25, alpha_u=0.5,
                                q=20.0, gamma=0.3, dt=0.1, itera_per_l=150,
                                physics_mode="lovelock", epsilon=0.62,
                                aw_init=0.01, ab_init=0.01,
                                initialization_mode="continuation"):
    """
    Sweeps luminosity L to generate classic Daisyworld temperature regulation curve.
    initialization_mode:
        "fixed"        — each luminosity starts from the same aw_init / ab_init.
        "continuation" — each luminosity starts from the previous point's final coverage.
    epsilon: 灰體大氣放射率，僅在 physics_mode="grey" 時有效
    """
    if initialization_mode not in ("fixed", "continuation"):
        raise ValueError("initialization_mode must be 'fixed' or 'continuation'")

    sigma = 5.670374e-8
    is_stull = (physics_mode == "stull")
    is_grey  = (physics_mode == "grey")
    l_vals = np.linspace(l_min, l_max, num_l)

    aw_eq, ab_eq, au_eq, tp_eq, tw_eq, tb_eq, alpha_p_eq, t_nobio_eq = [], [], [], [], [], [], [], []

    curr_aw = aw_init
    curr_ab = ab_init

    for l_val in l_vals:
        point_aw = curr_aw if initialization_mode == "continuation" else aw_init
        point_ab = curr_ab if initialization_mode == "continuation" else ab_init
        df, _ = run_daisyworld(S0=S0, L=l_val, alpha_w=alpha_w, alpha_b=alpha_b, alpha_u=alpha_u,
                               q=q, gamma=gamma, aw_init=point_aw, ab_init=point_ab,
                               dt=dt, itera=itera_per_l, physics_mode=physics_mode, epsilon=epsilon)
        last_aw = df["白雛菊覆蓋率"].iloc[-1]
        last_ab = df["黑雛菊覆蓋率"].iloc[-1]
        last_au = df["裸地覆蓋率"].iloc[-1]
        last_tp = df["行星平均溫度 (℃)"].iloc[-1]
        last_tw = df["白雛菊溫度 (℃)"].iloc[-1]
        last_tb = df["黑雛菊溫度 (℃)"].iloc[-1]
        last_alpha_p = df["行星反照率"].iloc[-1]

        aw_eq.append(last_aw)
        ab_eq.append(last_ab)
        au_eq.append(last_au)
        tp_eq.append(last_tp)
        tw_eq.append(last_tw)
        tb_eq.append(last_tb)
        alpha_p_eq.append(last_alpha_p)

        if is_stull:
            q_dead = (S0 * l_val) / (4.0 * sigma)
            t_dead = ((2.0 * q_dead * (1.0 - alpha_u)) ** 0.25) - 273.15
        elif is_grey:
            eps = max(1e-6, min(1.0, float(epsilon)))
            q_dead = (S0 * l_val) / (4.0 * sigma)
            Ts4_dead = q_dead * (1.0 - alpha_u) / (1.0 - eps / 2.0)
            t_dead = (max(1.0, Ts4_dead) ** 0.25) - 273.15
        else:
            t_dead = (((S0 * l_val * (1.0 - alpha_u)) / sigma) ** 0.25) - 273.15
        t_nobio_eq.append(t_dead)

        if initialization_mode == "continuation":
            curr_aw = max(0.001, last_aw)
            curr_ab = max(0.001, last_ab)

    return pd.DataFrame({
        "L": l_vals,
        "白雛菊覆蓋率": aw_eq,
        "黑雛菊覆蓋率": ab_eq,
        "裸地覆蓋率": au_eq,
        "調控溫度 (℃)": tp_eq,
        "白雛菊局地溫度 (℃)": tw_eq,
        "黑雛菊局地溫度 (℃)": tb_eq,
        "行星反照率": alpha_p_eq,
        "白雛菊生長函數": beta_growth(np.asarray(tw_eq)),
        "黑雛菊生長函數": beta_growth(np.asarray(tb_eq)),
        "無生物溫度 (℃)": t_nobio_eq
    })


def sweep_daisyworld_grey_luminosity(S0=917.0, l_min=0.6, l_max=1.6, num_l=60,
                                     alpha_w=0.75, alpha_b=0.25, alpha_g=0.50, alpha_u=0.5,
                                     q=20.0, gamma=0.3, dt=0.1, itera_per_l=150,
                                     physics_mode="lovelock", epsilon=0.62):
    """
    Sweeps luminosity L for 3-species Grey Daisyworld.
    epsilon: 灰體大氣放射率，僅在 physics_mode="grey" 時有效
    """
    sigma = 5.670374e-8
    is_stull = (physics_mode == "stull")
    is_grey  = (physics_mode == "grey")
    l_vals = np.linspace(l_min, l_max, num_l)

    aw_eq, ab_eq, ag_eq, au_eq, tp_eq, t_nobio_eq = [], [], [], [], [], []

    curr_aw, curr_ab, curr_ag = 0.01, 0.01, 0.01

    for l_val in l_vals:
        df, _ = run_daisyworld_with_grey(S0=S0, L=l_val, alpha_w=alpha_w, alpha_b=alpha_b,
                                         alpha_g=alpha_g, alpha_u=alpha_u, q=q, gamma=gamma,
                                         aw_init=curr_aw, ab_init=curr_ab, ag_init=curr_ag,
                                         dt=dt, itera=itera_per_l, physics_mode=physics_mode,
                                         epsilon=epsilon)
        last_aw = df["白雛菊覆蓋率"].iloc[-1]
        last_ab = df["黑雛菊覆蓋率"].iloc[-1]
        last_ag = df["灰雛菊覆蓋率"].iloc[-1]
        last_au = df["裸地覆蓋率"].iloc[-1]
        last_tp = df["行星平均溫度 (℃)"].iloc[-1]

        aw_eq.append(last_aw)
        ab_eq.append(last_ab)
        ag_eq.append(last_ag)
        au_eq.append(last_au)
        tp_eq.append(last_tp)

        if is_stull:
            q_dead = (S0 * l_val) / (4.0 * sigma)
            t_dead = ((2.0 * q_dead * (1.0 - alpha_u)) ** 0.25) - 273.15
        elif is_grey:
            eps = max(1e-6, min(1.0, float(epsilon)))
            q_dead = (S0 * l_val) / (4.0 * sigma)
            Ts4_dead = q_dead * (1.0 - alpha_u) / (1.0 - eps / 2.0)
            t_dead = (max(1.0, Ts4_dead) ** 0.25) - 273.15
        else:
            t_dead = (((S0 * l_val * (1.0 - alpha_u)) / sigma) ** 0.25) - 273.15
        t_nobio_eq.append(t_dead)

        curr_aw = max(0.01, last_aw)
        curr_ab = max(0.01, last_ab)
        curr_ag = max(0.01, last_ag)

    return pd.DataFrame({
        "L": l_vals,
        "白雛菊覆蓋率": aw_eq,
        "黑雛菊覆蓋率": ab_eq,
        "灰雛菊覆蓋率": ag_eq,
        "裸地覆蓋率": au_eq,
        "調控溫度 (℃)": tp_eq,
        "無生物溫度 (℃)": t_nobio_eq
    })
