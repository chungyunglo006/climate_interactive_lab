"""Interactive 0D Daisyworld canvas for comparing initial-condition strategies."""

import importlib

import streamlit as st
import streamlit.components.v1 as components

import utils.interactive_daisy_0d as interactive_daisy_0d
from utils.ui import apply_custom_styles, render_hero

interactive_daisy_0d = importlib.reload(interactive_daisy_0d)


st.set_page_config(
    page_title="0D 雙雛菊初始條件動態比較 | 氣候互動實驗室",
    page_icon="🌼",
    layout="wide",
)

apply_custom_styles()
render_hero(
    title="0D 雙雛菊初始條件動態比較",
    subtitle=(
        "使用經典雛菊世界的互動演變畫布，在同一組模型與參數設定中切換初始條件策略，"
        "直接觀察兩種動態演化軌跡。"
    ),
    badges=["0D Daisyworld", "互動演變畫布", "固定初值", "平衡態延續"],
)

st.caption(
    "畫布保留經典 0D 雛菊世界的物理、生態、初始覆蓋率與數值步長設定，"
    "並提供播放／暫停、參數來回演變、圖表、實驗點紀錄及匯出工具。"
    "在畫布上方可切換固定初值或前次平衡覆蓋率延續；切換時會保留其他參數設定。"
)

components.html(
    interactive_daisy_0d.get_interactive_daisy0d_html(),
    height=2600,
    scrolling=False,
)
