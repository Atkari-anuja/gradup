"""Neo-brutalist styling and components for the student side."""
import time
from html import escape

import streamlit as st

TAGLINE = "Your Grades. Your Growth. Your Future."
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&display=swap');
.stApp {background:#FFD9E6; color:#111;}
.stApp, .stApp button, .stApp input, .stApp label {font-family:'Space Grotesk',Arial,sans-serif;}
.stApp h1, .stApp h2, .stApp h3 {color:#111; font-weight:700;}
header[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1040px; padding-top:3.5rem;}
[data-testid="stSidebar"] {background:#FFE14D; border-right:4px solid #111;}
.stDownloadButton button, .stButton button, .stFormSubmitButton button {background:#fff; color:#111;
  border:3px solid #111; border-radius:4px; box-shadow:4px 4px 0 #111; font-weight:700;
  transition:transform .12s, box-shadow .12s;}
.stButton button:hover, .stFormSubmitButton button:hover {background:#BDE3FF; color:#111;
  border-color:#111; transform:translate(-2px,-2px); box-shadow:6px 6px 0 #111;}
.stButton button:active {transform:translate(3px,3px); box-shadow:1px 1px 0 #111;}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"]
  {background:#FF7BAC; color:#111;}
.st-key-admin_role button {background:#BDE3FF !important;}
.st-key-admin_role button:hover {background:#8FCBFF !important;}
.st-key-cta button {min-height:6rem; background:#FFE14D !important; box-shadow:8px 8px 0 #111;}
.st-key-cta button p {font-size:1.8rem; font-weight:700;}
[data-testid="stForm"], [data-testid="stExpander"], [data-testid="stPlotlyChart"],
[data-testid="stFileUploader"] {background:#fff; border:3px solid #111; border-radius:8px;
  box-shadow:6px 6px 0 #111; padding:.8rem; box-sizing:border-box;}
[data-testid="stPlotlyChart"] {padding:0; overflow:hidden;}
[data-baseweb="input"], [data-baseweb="select"] > div {border:2px solid #111 !important;
  border-radius:4px !important; background:#fff;}
.card {border:3px solid #111; border-radius:10px; box-shadow:6px 6px 0 #111; color:#111;
  background:#fff; padding:1.1rem; margin-bottom:1rem; min-height:8rem; transition:transform .15s;}
.card:hover {transform:translate(-2px,-2px) rotate(-.4deg);}
.card h3 {font-size:1.05rem; margin:0; padding:0;} .card .big {font-size:2.2rem; font-weight:700;}
.pink {background:#FFB3CD;} .yellow {background:#FFE14D;} .blue {background:#BDE3FF;}
.brand {text-align:center; margin-bottom:1.5rem;}
.brand b {display:inline-block; font-size:clamp(2.6rem,9vw,4.5rem); background:#FFE14D;
  border:4px solid #111; box-shadow:8px 8px 0 #111; padding:0 1.2rem; transform:rotate(-1.5deg);}
.brand p {font-weight:700; margin-top:1rem;}
.avatar {font-size:6rem; text-align:center;}
.splash {position:fixed; inset:0; z-index:999999; background:#FFD9E6; display:flex;
  flex-direction:column; align-items:center; justify-content:center; padding:1rem;
  animation:fade 2.6s ease both;}
.loader {width:220px; height:22px; background:#fff; border:3px solid #111;
  box-shadow:4px 4px 0 #111;}
.loader i {display:block; height:100%; background:#4DB5FF; animation:load 2.3s ease both;}
@keyframes load {from {width:0} to {width:100%}}
@keyframes fade {0% {opacity:0} 10%,88% {opacity:1} 100% {opacity:0}}
@media (prefers-reduced-motion: reduce) {* {animation:none !important; transition:none !important;}}
</style>
"""


def apply_neo() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def brand() -> None:
    st.markdown(f'<div class="brand"><b>GradUP 🎓</b><p>{TAGLINE}</p></div>',
                unsafe_allow_html=True)


def splash() -> None:
    """Show the opening animation, then clear it."""
    holder = st.empty()
    holder.markdown(f'<div class="splash"><div class="brand"><b>GradUP 🎓</b><p>{TAGLINE}</p>'
                    '</div><div class="loader"><i></i></div></div>', unsafe_allow_html=True)
    time.sleep(2.5)
    holder.empty()


def tile(title: str, big: str = "", text: str = "", colour: str = "") -> None:
    st.markdown(f'<div class="card {colour}"><h3>{escape(title)}</h3>'
                f'<div class="big">{escape(big)}</div><div>{escape(text)}</div></div>',
                unsafe_allow_html=True)
