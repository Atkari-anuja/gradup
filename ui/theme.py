"""Shared styling and small HTML components."""
from html import escape

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Manrope:wght@400;600;700&display=swap');
html, body, .stApp, button, input, label {font-family: 'Manrope', sans-serif;}
h1, h2, h3, .brand {font-family: 'Fraunces', Georgia, serif !important; color: #1E1B4B;}
.block-container {max-width: 1040px; padding-top: 3.5rem;}
.stButton button, .stFormSubmitButton button {border-radius: 10px; font-weight: 700;
  transition: transform .15s;}
.stButton button:hover, .stFormSubmitButton button:hover {transform: translateY(-2px);}
.card {background:#fff; border:1px solid #E4E5F0; border-radius:20px; padding:1.4rem;
  margin-bottom:.8rem; min-height:9rem; transition:transform .2s, box-shadow .2s;}
.card:hover {transform:translateY(-4px); box-shadow:0 14px 30px #1e1b4b1a;}
.card h3 {margin:.2rem 0;} .card .big {font:600 2.6rem 'Fraunces',serif; color:#0F766E;}
.grade {background:linear-gradient(135deg,#1E1B4B,#0F766E); color:#fff; border-radius:24px;
  padding:2rem; text-align:center; animation:rise .6s ease both;}
.grade b {display:block; font:600 5rem 'Fraunces',serif;}
.splash {position:fixed; inset:0; z-index:999999; background:#1E1B4B; color:#fff;
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  text-align:center; padding:1rem; animation:fade 2.6s ease both;}
.splash .brand {color:#fff !important; font-size:clamp(3rem,12vw,6rem);}
.splash .brand span {color:#F2C14E;}
.loader {width:200px; height:4px; background:#ffffff26; border-radius:4px; margin-top:2rem;
  overflow:hidden;}
.loader i {display:block; height:100%; background:#F2C14E; animation:load 2.3s ease both;}
@keyframes load {from {width:0} to {width:100%}}
@keyframes fade {0% {opacity:0} 15%,85% {opacity:1} 100% {opacity:0}}
@keyframes rise {from {opacity:0; transform:translateY(12px)} to {opacity:1}}
@media (prefers-reduced-motion: reduce) {*, *::before {animation:none !important;
  transition:none !important;}}
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def splash_html() -> str:
    return ('<div class="splash"><div class="brand">Grad<span>UP</span></div>'
            '<p>Your Grades. Your Growth. Your Future.</p>'
            '<div class="loader"><i></i></div></div>')


def card(title: str, text: str = "", big: str = "") -> None:
    big_html = f'<div class="big">{escape(big)}</div>' if big else ""
    st.markdown(f'<div class="card"><h3>{escape(title)}</h3>{big_html}<div>{escape(text)}</div>'
                '</div>', unsafe_allow_html=True)


def grade_card(score: float, letter: str, category: str) -> None:
    st.markdown(f'<div class="grade">Predicted score (not an actual CGPA)<b>{letter}</b>'
                f'{score:.2f} out of 10<br>{escape(category)}</div>', unsafe_allow_html=True)


def go(page: str) -> None:
    """Switch page and redraw."""
    st.session_state["page"] = page
    st.rerun()


def logout() -> None:
    st.session_state.clear()
    st.session_state.update(splash_done=True, page="role")
    st.rerun()
