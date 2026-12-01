"""Explicit navigation for the currently enabled 0D experiment pages."""

import streamlit as st

st.set_page_config(
    page_title="氣候與生態互動實驗室 | Climate Sim Lab",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

pages = {
    "實驗總覽": [
        st.Page("home.py", title="實驗總覽", icon="🏠", default=True),
    ],
    "0D 實驗": [
        st.Page("pages/1_🌍_0D_能量平衡模型.py", title="0D 能量平衡模型", icon="🌍", url_path="1_🌍_0D_能量平衡模型"),
        st.Page("pages/3_🌼_0D_經典雛菊世界.py", title="0D 經典雛菊世界", icon="🌼", url_path="3_🌼_0D_經典雛菊世界"),
        st.Page("pages/4_⚪_0D_灰雛菊世界.py", title="0D 灰雛菊世界", icon="⚪", url_path="4_⚪_0D_灰雛菊世界"),
    ],
}

# 1D pages 2/5/6 and the 1D media export page are omitted; source files remain.
st.navigation(pages).run()
