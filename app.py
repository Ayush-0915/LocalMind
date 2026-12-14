"""StudyBuddy: offline study assistant (Streamlit + Ollama)."""
import base64
import html
import json
import shutil
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

from auth import (
    AccountAlreadyExistsError,
    account_chats_directory,
    authenticate_user,
    create_account,
    initialize_auth_db,
)
from rag import NotesIndex, read_file

# ===== Your details: paste your links between the quotes =====
MY_NAME = "Ayush Singh"
MY_ROLE = "B.Tech AI & ML Engineering, Sage University, Indore"
GITHUB = "https://github.com/Ayush-0915"
LINKEDIN = "https://www.linkedin.com/in/ayush-singh-0915ap/"
PORTFOLIO = ""  # e.g. "https://your-site.com"

OLLAMA = "http://127.0.0.1:11434"
SCORES = Path(__file__).parent / "comparisons.json"
CHATS_ROOT = Path(__file__).parent / "chats"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024

BASE = ("You are StudyBuddy, a patient tutor for college students. Use simple language and "
        "reply in the language the student writes in. If you are not sure, say so. Never invent "
        "facts, formulas or references.")

MODES = {
    "Ask a Doubt": ("Answer in 3-5 short lines. If the topic has named parts, list all of them. "
                    "If the student asks for marks or more detail, answer at that length."),
    "Explain Concept": "Explain the concept step by step in simple words with one example.",
    "Summarize Notes": "Summarise the notes or text into short headings and key points.",
    "Solve Problem": ("Solve step by step, explaining why each step is done. For assignments, "
                      "help the student understand so they can do it themselves."),
    "Generate Quiz": "Make 5 multiple choice questions on the topic, with the answer key at the end.",
}
ICONS = {"Ask a Doubt": ":material/help:", "Explain Concept": ":material/menu_book:",
         "Summarize Notes": ":material/description:", "Solve Problem": ":material/code:",
         "Generate Quiz": ":material/trophy:"}
STARTERS = {
    "Ask a Doubt": ["What is the OSI model?", "What is overfitting?",
                    "Stack vs queue?", "What is normalization in DBMS?"],
    "Explain Concept": ["Explain recursion", "Explain TCP vs UDP",
                        "Explain normalization", "Explain gradient descent"],
    "Summarize Notes": ["Summarise my notes", "List the key points",
                        "List the important definitions", "What should I revise first?"],
    "Solve Problem": ["How do I approach binary search?", "Solve a recurrence relation",
                      "Draw an ER diagram for a library", "Find the time complexity of bubble sort"],
    "Generate Quiz": ["Quiz me on computer networks", "Quiz me on DBMS",
                      "Quiz me on operating systems", "Quiz me on machine learning"],
}

# Dotted cream paper background (change this one line to change the page background)
BACKGROUND = "radial-gradient(#D8CFBB 1.2px, #FFF7E8 1.2px)"

# Palette: ink #111, cream #FFF7E8, lime #C6FF3D, pink #FF5BA7, soft pink #FFD6EC, yellow #FFF176
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

/* Inter is applied to text elements only. Never to span/[class*="st-"], because Streamlit's
   icons are spans that need their own icon font. */
html, body, .stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp li,
.stApp label, .stApp a, .stApp button, .stApp input, .stApp textarea,
.stApp [data-baseweb="select"] div, .stApp [data-testid="stCaptionContainer"],
.brand, .hero, .profile, .card, .tag, .name, .role, .section, .chip, .login-copy,
.login-brand, .login-heading, .login-subheading, .login-disclaimer, .login-points {
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;}
.stApp {background: __BG__; background-size: 22px 22px; color: #111;}
[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1150px; padding-top: 2.5rem; padding-bottom: 7rem;}
.stApp h1, .stApp h2, .stApp h3, .stMain p, .stMain li, .stMain label, .stMain span {color: #111;}
.stApp h1, .stApp h2, .stApp h3 {font-weight: 800; letter-spacing: -.02em;}
.stMain em {color: #FF3D95; font-style: normal;}
.stMain a {color: #111;}

/* ---------- hero ---------- */
.hero {position: relative; overflow: hidden; border: 3px solid #111; border-radius: 22px;
       padding: 1.8rem 2.2rem; margin-bottom: 1.6rem; background: #C6FF3D;
       box-shadow: 8px 8px 0 #111; transform: rotate(-.6deg);}
.hero h1 {font-size: 3.4rem; font-weight: 900; letter-spacing: -.04em; margin: 0; padding: 0;
       color: #111;}
.hero h1 b {color: #111;}
.hero p {margin: .4rem 0 1rem; font-weight: 600; font-size: 1.05rem; color: #111;}
.chip {display: inline-block; margin: 0 .5rem .4rem 0; padding: .3rem .85rem; border-radius: 99px;
       border: 2px solid #111; background: #fff; color: #111; font-size: .82rem; font-weight: 700;
       box-shadow: 2px 2px 0 #111;}
.art {position: absolute; right: 1.2rem; bottom: 0; width: 210px;}
@media (max-width: 1100px) {.art {display: none;}}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {background: #FFF1CC; border-right: 3px solid #111;}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span
       {color: #111;}
.brand {font-size: 1.4rem; font-weight: 900; color: #111; letter-spacing: -.02em;}
.brand small {display: block; font-size: .8rem; font-weight: 600; color: #444;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {width: 100%; padding: .35rem .6rem;
       border-radius: 10px; border: 2px solid transparent; font-weight: 600;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
       background: #C6FF3D; border: 2px solid #111; box-shadow: 3px 3px 0 #111;}

/* ---------- buttons ---------- */
.stApp button[data-testid="stBaseButton-secondary"] {background: #fff; color: #111;
       border: 2px solid #111; border-radius: 12px; font-weight: 700; box-shadow: 3px 3px 0 #111;
       transition: transform .08s, box-shadow .08s;}
.stApp button[data-testid="stBaseButton-secondary"] p {color: #111; font-weight: 700;}
.stApp button[data-testid="stBaseButton-primary"] {background: #FF5BA7; color: #111;
       border: 2px solid #111; border-radius: 12px; font-weight: 800; box-shadow: 3px 3px 0 #111;
       transition: transform .08s, box-shadow .08s;}
.stApp button[data-testid="stBaseButton-primary"] p {color: #111; font-weight: 800;}
.stApp button[data-testid="stBaseButton-secondary"]:hover,
.stApp button[data-testid="stBaseButton-primary"]:hover {transform: translate(-1px, -1px);
       box-shadow: 5px 5px 0 #111; border-color: #111; color: #111;}
.stApp button[data-testid="stBaseButton-secondary"]:active,
.stApp button[data-testid="stBaseButton-primary"]:active {transform: translate(3px, 3px);
       box-shadow: 0 0 0 #111;}
.stApp button[data-testid="stBaseButton-tertiary"] {color: #111; font-weight: 600;
       border-radius: 10px;}
.stApp button[data-testid="stBaseButton-tertiary"]:hover {background: #FFF176; color: #111;}
.stApp a[data-testid^="stBaseLinkButton"] {background: #FF5BA7; border: 2px solid #111;
       color: #111; border-radius: 12px; box-shadow: 3px 3px 0 #111; font-weight: 800;}
.stApp a[data-testid^="stBaseLinkButton"] p {color: #111;}
.stApp a[data-testid^="stBaseLinkButton"]:hover {transform: translate(-1px, -1px);
       box-shadow: 5px 5px 0 #111;}

/* ---------- chat ---------- */
[data-testid="stChatMessage"] {background: #fff; border: 2px solid #111; border-radius: 16px;
       padding: 1rem 1.2rem; box-shadow: 4px 4px 0 #111; margin-bottom: .6rem;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background: #FFF176;}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span {color: #111;}
[data-testid="stChatMessage"] code {background: #FFD6EC; color: #111; border-radius: 6px;}
[data-testid="stBottom"] {z-index: 1000; background: transparent;}
[data-testid="stBottom"] > div {background: #FFF7E8; padding-bottom: .5rem;}
[data-testid="stChatInput"] {position: relative; z-index: 1001; background: #FFF7E8;}
[data-testid="stChatInput"] > div {background: #fff; border: 3px solid #111; border-radius: 16px;
       min-height: 4.2rem; box-shadow: 5px 5px 0 #111;}
[data-testid="stChatInput"] button[aria-label="Upload files"] {
       color: #111; background: #C6FF3D; border: 2px solid #111; border-radius: 10px;}
[data-testid="stChatInput"] button[aria-label="Upload files"]:hover {background: #FFF176;}
[data-testid="stChatInput"] textarea {color: #111; font-weight: 500;}
[data-testid="stChatInput"] textarea::placeholder {color: #666; opacity: 1;}

/* ---------- misc widgets ---------- */
[data-testid="stExpander"] details {background: #fff; border: 2px solid #111; border-radius: 14px;
       box-shadow: 3px 3px 0 #111;}
[data-testid="stExpander"] summary {font-weight: 700;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color: #111;}
[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {background: #fff;
       border: 2px solid #111; border-radius: 14px; box-shadow: 3px 3px 0 #111;}
[data-baseweb="select"] > div {background: #fff; border: 2px solid #111; border-radius: 10px;
       color: #111;}
[data-baseweb="select"] * {color: #111;}
[data-testid="stMetric"] {background: #FFD6EC; border: 2px solid #111; border-radius: 14px;
       padding: .8rem 1rem; box-shadow: 4px 4px 0 #111;}
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {color: #111;}
[data-testid="stDataFrame"] {border: 2px solid #111; border-radius: 12px;}
[data-testid="stTabs"] button[role="tab"] {font-weight: 700; color: #111;}
[data-testid="stAlert"] {border: 2px solid #111; border-radius: 14px; color: #111;}
.stProgress > div > div {background: #fff; border: 2px solid #111;}

/* ---------- fixes: sidebar spacing, dropdowns, avatars, send button ---------- */
[data-testid="stSidebarHeader"] {padding: .5rem 1rem 0; height: auto; min-height: 0;}
[data-testid="stSidebarUserContent"] {padding-top: .5rem;}
[data-testid="stSidebar"] a {color: #111;}
[data-testid="stSelectbox"] [data-baseweb="select"] > div {background: #fff !important;
       border: 2px solid #111 !important; border-radius: 10px !important;}
[data-testid="stSelectbox"] [data-baseweb="select"] * {color: #111 !important;}
[data-testid="stSelectbox"] svg, [data-testid="stMultiSelect"] svg {fill: #111 !important;}
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {background: #fff !important;
       border: 2px solid #111 !important; border-radius: 10px !important;}
[data-baseweb="tag"] {background: #C6FF3D !important; border: 2px solid #111;
       border-radius: 8px !important;}
[data-baseweb="tag"] * {color: #111 !important;}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li {background: #fff; color: #111;}
[data-baseweb="popover"] li:hover {background: #FFF176;}
[data-testid^="stChatMessageAvatar"] {background: #C6FF3D !important; border: 2px solid #111;
       border-radius: 10px !important;}
[data-testid^="stChatMessageAvatar"] * {color: #111 !important;}
[data-testid="stChatMessage"]:has([aria-label*="user" i]) {background: #FFF176;}
[data-testid="stChatMessage"]:has([data-testid*="User"]) {background: #FFF176;}
[data-testid="stChatInputSubmitButton"] {background: #FF5BA7 !important; border: 2px solid #111;
       border-radius: 10px; color: #111 !important;}
[data-testid="stChatInputSubmitButton"] svg {fill: #111 !important;}

/* ---------- about page ---------- */
.profile {display: flex; gap: 2.5rem; align-items: flex-start; padding: 2rem; border-radius: 22px;
       border: 3px solid #111; background: #FFD6EC; box-shadow: 8px 8px 0 #111;
       margin-bottom: 1.8rem;}
.frame {box-sizing: border-box; flex: 0 0 230px; width: 230px; height: 230px;
       display: flex; align-items: center; justify-content: center; padding: 12px;
       border-radius: 24px; border: 3px solid #111; background: #C6FF3D;
       box-shadow: 5px 5px 0 #111;}
.face {box-sizing: border-box; display: block; width: 200px; height: 200px;
       object-fit: cover; object-position: 50% 28%; border-radius: 16px;
       border: 3px solid #111;}
.initials {display: flex; align-items: center; justify-content: center; font-size: 4rem;
       font-weight: 900; color: #111; background: #FFF176;}
.bio {flex: 1; min-width: 0;}
.tag {display: inline-block; border: 2px solid #111; border-radius: 99px; padding: .2rem .9rem;
       font-size: .85rem; font-weight: 800; background: #fff; box-shadow: 2px 2px 0 #111;}
.tag.right {float: right; background: #FFF176;}
.name {font-size: 2.8rem; font-weight: 900; color: #111; line-height: 1.3; letter-spacing: -.03em;}
.role {margin-bottom: .8rem; font-weight: 600;}
.links {display: flex; flex-wrap: wrap; gap: 1rem;}
.stApp a.link {flex: 1; min-width: 170px; display: flex; gap: .8rem; align-items: center;
       padding: .8rem 1.2rem; border-radius: 14px; border: 2px solid #111; color: #111;
       text-decoration: none; font-weight: 800; background: #fff; box-shadow: 4px 4px 0 #111;
       transition: transform .08s, box-shadow .08s;}
.stApp a.link span {margin-left: auto;}
.stApp a.link:hover {background: #C6FF3D; transform: translate(-1px, -1px);
       box-shadow: 6px 6px 0 #111;}
.section {font-size: 1.7rem; font-weight: 900; letter-spacing: -.02em; margin-bottom: 1rem;}
.cards {display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1.2rem;}
.card {display: flex; gap: 1rem; padding: 1.2rem; border-radius: 18px; border: 3px solid #111;
       background: #fff; box-shadow: 5px 5px 0 #111;}
.card:nth-child(1) {background: #FFF176;}
.card:nth-child(2) {background: #FFD6EC;}
.card:nth-child(3) {background: #C6FF3D;}
.card i {font-style: normal; font-size: 1.7rem; background: #fff; border: 2px solid #111;
       border-radius: 14px; padding: .4rem .7rem; align-self: flex-start;}
.card h4 {margin: 0; padding: 0; color: #111; font-weight: 800;}
.stMain .card p {margin: .3rem 0 0; font-size: .9rem; font-weight: 500;}

/* ---------- login ---------- */
.login-brand {font-size: 1.3rem; font-weight: 900; color: #111; margin-bottom: 2rem;}
.login-brand span {color: #FF3D95;}
.login-copy {padding: 2rem 0;}
.login-copy h1 {font-size: clamp(2.5rem, 5vw, 4rem); font-weight: 900; line-height: 1.05;
       letter-spacing: -.04em; color: #111;}
.login-copy p {max-width: 32rem; color: #333; font-weight: 500;}
.login-points {margin-top: 1.8rem; color: #111; font-weight: 700;}
.login-points div {margin: .8rem 0;}
.login-heading {font-size: 1.8rem; font-weight: 900; color: #111; margin-bottom: .3rem;}
.login-subheading {color: #444; font-weight: 500; margin-bottom: 1.2rem;}
[data-testid="stForm"] {padding: 1.4rem; border: 3px solid #111; border-radius: 18px;
       background: #FFF176; box-shadow: 6px 6px 0 #111;}
[data-testid="stForm"] label {color: #111; font-weight: 700;}
[data-testid="stForm"] input {background: #fff; color: #111; border-radius: 8px;}
[data-testid="stTextInput"] [data-baseweb="input"] {border: 2px solid #111; border-radius: 10px;
       background: #fff;}
[data-testid="stTextInput"] [data-baseweb="base-input"] {background: #fff; border-radius: 8px;}
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within {border-color: #FF5BA7;
       box-shadow: 3px 3px 0 #111;}
[data-testid="stTextInput"] button {background: transparent; border: none; box-shadow: none;
       color: #111;}
/* hide the "Press Enter to submit form" hint */
[data-testid="InputInstructions"] {display: none;}
/* form submit buttons use their own test ids */
.stApp button[data-testid="stBaseButton-primaryFormSubmit"] {background: #FF5BA7; color: #111;
       border: 2px solid #111; border-radius: 12px; font-weight: 800; box-shadow: 3px 3px 0 #111;}
.stApp button[data-testid="stBaseButton-primaryFormSubmit"] p {color: #111; font-weight: 800;}
.stApp button[data-testid="stBaseButton-primaryFormSubmit"]:hover {transform: translate(-1px, -1px);
       box-shadow: 5px 5px 0 #111; border-color: #111; color: #111;}
.login-disclaimer {font-size: .82rem; color: #444; text-align: center; margin-top: .8rem;}

@media (max-width: 900px) {
    .profile {flex-direction: column; align-items: stretch;}
    .frame {align-self: center;}
    .tag.right {float: none;}
}
</style>
"""


def clear_login_fields():
    for key in ("demo_login_email", "demo_login_password", "login_email", "login_password",
                "signup_email", "signup_password", "signup_password_confirm"):
        if key in st.session_state:
            st.session_state[key] = ""


def submit_login():
    email = st.session_state.get("login_email", "")
    password = st.session_state.get("login_password", "")
    account = authenticate_user(email, password)
    if account is None:
        st.session_state.login_error = "Email or password is incorrect."
        st.session_state.login_password = ""
        return

    st.session_state.user_id = account.id
    st.session_state.account_email = account.email
    st.session_state.page = "chat"
    st.session_state.pop("login_error", None)
    st.session_state.pop("registration_error", None)
    st.session_state.pop("registration_success", None)
    for key in ("chat_id", "messages", "attached"):
        st.session_state.pop(key, None)
    clear_login_fields()


def import_legacy_chats(user_id):
    legacy_chats = list(CHATS_ROOT.glob("*.json"))
    if not legacy_chats:
        return 0
    destination = account_chats_directory(CHATS_ROOT, user_id)
    destination.mkdir(parents=True, exist_ok=True)
    for chat in legacy_chats:
        shutil.copy2(chat, destination / chat.name)
    return len(legacy_chats)


def submit_registration():
    email = st.session_state.get("signup_email", "")
    password = st.session_state.get("signup_password", "")
    confirmation = st.session_state.get("signup_password_confirm", "")
    st.session_state.pop("registration_success", None)

    if password != confirmation:
        st.session_state.registration_error = "The passwords do not match."
    else:
        try:
            account = create_account(email, password)
        except AccountAlreadyExistsError:
            st.session_state.registration_error = (
                "An account with this email already exists. Sign in instead."
            )
        except ValueError as error:
            st.session_state.registration_error = str(error)
        else:
            migrated = import_legacy_chats(account.id) if account.is_first_account else 0
            st.session_state.pop("registration_error", None)
            st.session_state.registration_success = "Account created."
            if migrated:
                st.session_state.registration_success += (
                    f" {migrated} existing chat(s) were assigned to this first account."
                )
            st.session_state.registration_success += " Sign in with your new credentials."
    for key in ("signup_password", "signup_password_confirm"):
        if key in st.session_state:
            st.session_state[key] = ""


def logout():
    for key in ("user_id", "account_email", "chat_id", "messages", "attached",
                "login_error", "registration_error", "registration_success"):
        st.session_state.pop(key, None)
    clear_login_fields()
    st.session_state.page = "login"


def login_page():
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.markdown('<div class="login-brand">🧠 Study<span>Buddy</span> ⚡</div>',
                    unsafe_allow_html=True)
        st.markdown(
            '<div class="login-copy"><h1>Your personal space to learn and grow.</h1>'
            '<p>Pick up where you left off, explore a new topic, and make every study session count.</p>'
            '<div class="login-points"><div>✦ Learn at your own pace</div>'
            '<div>✦ Keep a private chat history for your account</div>'
            '<div>✦ Study with your own notes</div></div></div>',
            unsafe_allow_html=True)
    with right:
        st.markdown('<div class="login-heading">Welcome back</div>'
                    '<div class="login-subheading">Sign in or create your StudyBuddy account.</div>',
                    unsafe_allow_html=True)
        sign_in, register = st.tabs(["Sign in", "Create account"])
        with sign_in:
            if st.session_state.get("login_error"):
                st.error(st.session_state.login_error)
            with st.form("sign_in_form"):
                st.text_input("Email address", placeholder="you@example.com", key="login_email")
                st.text_input("Password", type="password", placeholder="Enter your password",
                              key="login_password")
                st.form_submit_button("Sign in", type="primary", width="stretch",
                                      on_click=submit_login)
        with register:
            if st.session_state.get("registration_error"):
                st.error(st.session_state.registration_error)
            if st.session_state.get("registration_success"):
                st.success(st.session_state.registration_success)
            with st.form("create_account_form"):
                st.text_input("Email address", placeholder="you@example.com", key="signup_email")
                st.text_input("Password", type="password", placeholder="At least 8 characters",
                              key="signup_password")
                st.text_input("Confirm password", type="password",
                              placeholder="Re-enter your password",
                              key="signup_password_confirm")
                st.form_submit_button("Create account", type="primary", width="stretch",
                                      on_click=submit_registration)
        st.markdown(
            '<div class="login-disclaimer">Passwords are stored as salted hashes. '
            'Each account has a separate chat history on this computer.</div>',
            unsafe_allow_html=True)


st.set_page_config(page_title="StudyBuddy", page_icon="🧠", layout="wide")
initialize_auth_db()
st.markdown(CSS.replace("__BG__", BACKGROUND), unsafe_allow_html=True)
if not st.session_state.get("user_id"):
    st.session_state.page = "login"
    login_page()
    st.stop()
page = st.session_state.setdefault("page", "chat")

ART = ('<svg class="art" viewBox="0 0 220 180" aria-hidden="true">'
       '<path d="M190 170 V60 L150 28" stroke="#111" stroke-width="5" fill="none"/>'
       '<ellipse cx="190" cy="172" rx="24" ry="6" fill="#111"/>'
       '<path d="M118 44 L152 14 L172 40 Z" fill="#FF5BA7" stroke="#111" stroke-width="3"/>'
       '<ellipse cx="145" cy="44" rx="27" ry="9" transform="rotate(-24 145 44)" fill="#FFF176" '
       'stroke="#111" stroke-width="3"/>'
       '<rect x="60" y="148" width="110" height="24" rx="4" fill="#FF5BA7" stroke="#111" stroke-width="3"/>'
       '<rect x="70" y="124" width="96" height="24" rx="4" fill="#fff" stroke="#111" stroke-width="3"/>'
       '<rect x="64" y="100" width="100" height="24" rx="4" fill="#FFF176" stroke="#111" stroke-width="3"/>'
       '<path d="M16 140 h34 l-5 32 h-24 Z" fill="#fff" stroke="#111" stroke-width="3"/>'
       '<path d="M33 140 C30 110 8 112 6 98 C28 96 36 116 33 140 C36 104 52 92 62 96 '
       'C60 116 42 116 33 140" fill="#7BD93A" stroke="#111" stroke-width="3"/></svg>')
st.markdown('<div class="hero">' + ART + '<h1>Study<b>Buddy</b> ⚡</h1>'
            '<p>Your private, offline AI study partner.</p>'
            '<span class="chip">💻 Runs Locally</span><span class="chip">🔒 100% Private</span>'
            '<span class="chip">📡 Works Offline</span><span class="chip">⚡ Multi-Model</span></div>',
            unsafe_allow_html=True)


def system_panel(name):
    """Memory the model is using right now, as reported by Ollama."""
    try:
        loaded = requests.get(f"{OLLAMA}/api/ps", timeout=3).json().get("models", [])
    except (requests.RequestException, ValueError):
        loaded = []
    for m in loaded:
        if m["name"] == name:
            vram = m.get("size_vram", 0)
            st.caption(f"RAM {(m.get('size', 0) - vram) / 1e9:.1f} GB  |  VRAM {vram / 1e9:.1f} GB")
            return
    st.caption("Model loads on your first question")


@st.cache_data(ttl=10)
def installed_models():
    try:
        r = requests.get(f"{OLLAMA}/api/tags", timeout=3)
        r.raise_for_status()
        return [m["name"] for m in r.json()["models"]
                if "embed" not in m["name"]]  # embedding models cannot chat
    except requests.RequestException:
        return None


models = installed_models()
if not models:
    st.error("Ollama is not running or has no model. Start Ollama, run "
             "`ollama pull qwen3.5:4b`, then refresh this page.")
    st.stop()

def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def account_chats():
    user_id = st.session_state.get("user_id")
    if not isinstance(user_id, str) or not user_id:
        raise RuntimeError("You must sign in before accessing chat history.")
    path = account_chats_directory(CHATS_ROOT, user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_chat(chat_id):
    try:
        return json.loads((account_chats() / f"{chat_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save_chat(chat_id, chat):
    (account_chats() / f"{chat_id}.json").write_text(
        json.dumps(chat, ensure_ascii=False, indent=2), encoding="utf-8")


def chat_title(chat_id):
    chat = load_chat(chat_id)
    return chat[0]["content"][:35] if chat else "New chat"


def new_id():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def open_chat(chat_id):
    st.session_state.chat_id = chat_id
    st.session_state.messages = load_chat(chat_id)


def delete_chat():
    (account_chats() / f"{st.session_state.chat_id}.json").unlink(missing_ok=True)
    open_chat(new_id())


BENCH = Path(__file__).parent / "benchmark.json"
# (question, words a correct answer should contain)
TESTS = [
    ("Name the seven layers of the OSI model.",
     ["physical", "data link", "network", "transport", "session", "presentation", "application"]),
    ("What is 17 * 23? Give the result.", ["391"]),
    ("Which follows LIFO and which follows FIFO: stack or queue?", ["stack", "queue", "lifo", "fifo"]),
    ("What are the ACID properties in DBMS?", ["atomicity", "consistency", "isolation", "durability"]),
    ("What is overfitting in machine learning? Answer in 3 lines.", ["training", "data"]),
]


def unload(name):
    requests.post(f"{OLLAMA}/api/generate", json={"model": name, "keep_alive": 0}, timeout=60)


def benchmark(name, info, progress):
    unload(name)
    runs, ram, load = [], 0.0, 0.0
    for n, (question, words) in enumerate(TESTS):
        progress.progress(n / len(TESTS), text=f"{name}: question {n + 1} of {len(TESTS)}")
        r = requests.post(f"{OLLAMA}/api/chat", timeout=900, json={
            "model": name, "stream": False, "think": False,
            "messages": [{"role": "user", "content": question}],
            "options": {"temperature": 0, "num_predict": 300}})
        r.raise_for_status()
        d = r.json()
        answer = d["message"]["content"]
        if n == 0:
            load = d.get("load_duration", 0) / 1e9
            for m in requests.get(f"{OLLAMA}/api/ps", timeout=10).json().get("models", []):
                if m["name"] == name:
                    ram = m.get("size", 0) / 1e9
        runs.append({"question": question, "answer": answer,
                     "found": sum(w in answer.lower() for w in words) / len(words),
                     "seconds": (d.get("total_duration", 0) - d.get("load_duration", 0)) / 1e9,
                     "tokens": d.get("eval_count", 0),
                     "gen": d.get("eval_duration", 0) / 1e9})
    unload(name)  # free RAM before the next model
    gen = sum(x["gen"] for x in runs)
    details = info.get("details", {})
    return {"row": {
        "Model": name,
        "Parameters": details.get("parameter_size", "?"),
        "Quantization": details.get("quantization_level", "?"),
        "Disk (GB)": round(info.get("size", 0) / 1e9, 1),
        "RAM used (GB)": round(ram, 1),
        "Load time (s)": round(load, 1),
        "Avg answer time (s)": round(sum(x["seconds"] for x in runs) / len(runs), 1),
        "Speed (tokens/s)": round(sum(x["tokens"] for x in runs) / gen, 1) if gen else 0,
        "Keyword score (%)": round(100 * sum(x["found"] for x in runs) / len(runs)),
    }, "answers": runs}


def compare_page(models):
    st.subheader("model face-off 🥊")
    st.caption(f"Each model gets the same {len(TESTS)} questions. Everything is measured on this "
               "laptop. Close heavy apps first; it can take several minutes.")
    chosen = st.multiselect("Models to compare", models, default=models[:3])
    if len(models) < 3:
        st.info("To compare 3 models, run `ollama pull llama3.2:3b` and refresh.")
    results = load_json(BENCH) or {}
    if st.button("▶ Run benchmark", type="primary") and chosen:
        tags = requests.get(f"{OLLAMA}/api/tags", timeout=10).json()["models"]
        info = {m["name"]: m for m in tags}
        progress = st.progress(0.0)
        for name in chosen:
            try:
                results[name] = benchmark(name, info.get(name, {}), progress)
                save_json(BENCH, results)
            except (requests.RequestException, KeyError) as e:
                st.error(f"{name}: {e}")
        progress.empty()
    table = [v["row"] for k, v in results.items() if k in models]
    if not table:
        st.info("No results yet. Click Run benchmark.")
        return

    st.dataframe(table, hide_index=True, width="stretch")
    fastest = max(table, key=lambda r: r["Speed (tokens/s)"])["Model"]
    accurate = max(table, key=lambda r: r["Keyword score (%)"])["Model"]
    lightest = min(table, key=lambda r: r["RAM used (GB)"])["Model"]
    for col, label, value in zip(st.columns(3), ["⚡ Fastest", "🎯 Top score", "🪶 Least RAM"],
                                 [fastest, accurate, lightest]):
        col.metric(label, value)
    for field in ["Avg answer time (s)", "Speed (tokens/s)", "RAM used (GB)", "Keyword score (%)"]:
        st.markdown(f"**{field}**")
        st.bar_chart(table, x="Model", y=field, height=220, color="#FF5BA7")
    st.caption("Keyword score only checks that expected words appear. Read the answers to "
               "judge real quality.")
    for name, result in results.items():
        if name in models:
            with st.expander(f"Answers from {name}"):
                for run in result["answers"]:
                    st.markdown(f"**{run['question']}** ({run['seconds']:.1f} s)")
                    st.markdown(run["answer"])


def about_page():
    photo = next((f for f in (Path(__file__).parent / n for n in ("ayushhhh.jpeg", "photo.jpg", "photo.jpeg", "photo.png"))
                  if f.exists()), None)
    if photo:
        kind = "png" if photo.suffix == ".png" else "jpeg"
        data = base64.b64encode(photo.read_bytes()).decode()
        face = f'<img class="face" src="data:image/{kind};base64,{data}" alt="{MY_NAME}">'
    else:
        face = '<div class="face initials">' + "".join(w[0] for w in MY_NAME.split()) + '</div>'
    first, _, last = MY_NAME.partition(" ")
    links = "".join(
        f'<a class="link" href="{url}" target="_blank"><b>{mark}</b>{label}<span>↗</span></a>'
        for mark, label, url in [("&lt;/&gt;", "GitHub", GITHUB), ("in", "LinkedIn", LINKEDIN),
                                 ("🌐", "Portfolio", PORTFOLIO)] if url)
    names = html.escape(", ".join(installed_models() or []))
    cards = "".join(
        f'<div class="card"><i>{icon}</i><div><h4>{title}</h4><p>{text}</p></div></div>'
        for icon, title, text in [
            ("💻", "Offline &amp; Local", "Runs completely on your laptop using Ollama."),
            ("🛡️", "Privacy First", "Your data stays on your device. No cloud, no tracking."),
            ("🧩", "Multiple Models", f"Installed now: {names}.")])
    st.markdown(
        f'<div class="profile"><div class="frame">{face}</div><div class="bio">'
        '<span class="tag">👤 About Me</span><span class="tag right">&lt;/&gt; Developer &amp; Builder</span>'
        f'<div class="name">{first} <em>{last}</em></div>'
        f'<div class="role">🎓 {html.escape(MY_ROLE)}</div>'
        '<p>I built <em>StudyBuddy</em>, an offline AI study assistant that runs open-source LLMs '
        'locally using Ollama and Streamlit. It helps students learn concepts, summarise notes, '
        'solve problems and prepare for exams, privately on a laptop without internet or paid '
        f'APIs.</p><div class="links">{links}</div></div></div>'
        '<div class="section">✨ Project <em>Highlights</em></div>'
        f'<div class="cards">{cards}</div>', unsafe_allow_html=True)


if "chat_id" not in st.session_state:
    saved = sorted((f.stem for f in account_chats().glob("*.json")), reverse=True)
    open_chat(saved[0] if saved else new_id())

def go(name):
    st.session_state.page = name


with st.sidebar:
    st.markdown('<div class="brand">🧠 StudyBuddy<small>Offline study assistant • 🟢 Local</small></div>',
                unsafe_allow_html=True)
    for col, key, label, icon in zip(st.columns(2), ["chat", "compare"], ["Chat", "Compare"],
                                     [":material/chat_bubble:", ":material/bar_chart:"]):
        col.button(label, key=f"nav_{key}", icon=icon, on_click=go, args=(key,), width="stretch",
                   type="primary" if page == key else "secondary")
    st.caption(f"Signed in as {html.escape(st.session_state.account_email)}")
    st.button("Log out", key="logout", on_click=logout, width="stretch")


def about_button():
    st.sidebar.button("About StudyBuddy", key="nav_about", icon=":material/info:",
                      on_click=go, args=("about",), width="stretch")


if page == "compare":
    about_button()
    compare_page(models)
    st.stop()
if page == "about":
    about_button()
    about_page()
    st.stop()

with st.sidebar:
    st.button("New Chat", icon=":material/add:", on_click=lambda: open_chat(new_id()),
              type="primary", width="stretch")
    mode = st.radio("Study Modes", list(MODES), format_func=lambda m: f"{ICONS[m]} {m}")
    saved = sorted((f.stem for f in account_chats().glob("*.json")), reverse=True)
    if saved:
        st.caption("Chat History")
        for chat_id in saved[:8]:
            current = chat_id == st.session_state.chat_id
            st.button(chat_title(chat_id), key=chat_id, icon=":material/forum:",
                      on_click=open_chat, args=(chat_id,), width="stretch",
                      type="secondary" if current else "tertiary")
        if st.session_state.chat_id in saved:
            st.button("Delete this chat", icon=":material/delete:", on_click=delete_chat,
                      width="stretch")
    with st.container(border=True):
        st.caption("Model & System")
        model = st.selectbox("Model", models, label_visibility="collapsed")
        system_panel(model)
about_button()

index = None

messages = st.session_state.messages
AVATARS = {"user": ":material/person:", "assistant": ":material/neurology:"}
for m in messages:
    with st.chat_message(m["role"], avatar=AVATARS[m["role"]]):
        st.markdown(m["content"])
        if m.get("notes"):
            st.caption("Notes searched: " + m["notes"])


def stream(payload):
    with requests.post(f"{OLLAMA}/api/chat", json=payload, stream=True, timeout=600) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                data = json.loads(line)
                if "error" in data:
                    raise RuntimeError(data["error"])
                yield data.get("message", {}).get("content", "")


sent = st.chat_input("Ask a doubt, attach notes or a photo...",
                     accept_file="multiple",
                     file_type=["pdf", "txt", "md", "jpg", "jpeg", "png", "webp"])
typed = None
uploaded_images = []
if sent:
    attached = st.session_state.setdefault("attached", {})
    for f in sent.files:
        if Path(f.name).suffix.lower() in IMAGE_EXTENSIONS:
            image_data = f.getvalue()
            if len(image_data) > MAX_IMAGE_SIZE:
                st.error(f"{f.name} is too large. Images must be 10 MB or smaller.")
                st.stop()
            uploaded_images.append((f.name, image_data))
        else:
            f.seek(0)
            attached[f.name] = read_file(f.name, f)
    if sent.text:
        typed = sent.text
    elif uploaded_images and attached:
        typed = "Summarise the attached notes and describe the attached photo(s)."
    elif uploaded_images:
        typed = "Describe the attached photo(s)."
    elif sent.files:
        typed = "Summarise the attached notes."
attached_docs = [d for docs in st.session_state.get("attached", {}).values() for d in docs]
if attached_docs:
    index = NotesIndex(attached_docs)
    st.caption("📎 Attached: " + ", ".join(st.session_state.attached))
picked = None
welcome = st.empty()
if not messages and not typed:
    with welcome.container():
        st.subheader("What are we studying today?")
        for i, (col, text) in enumerate(zip(st.columns(2) * 2, STARTERS[mode])):
            if col.button(text, key=f"starter{i}", width="stretch"):
                picked = text
if question := typed or picked:
    welcome.empty()
    display_question = question
    if uploaded_images:
        photo_names = ", ".join(name for name, _ in uploaded_images)
        display_question += f"\n\n📷 Attached photo(s): {photo_names}"
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(display_question)
        for name, image_data in uploaded_images:
            st.image(image_data, caption=name, width=220)
        if uploaded_images:
            st.caption("Photos are sent to your local model for this reply and are not saved in chat history.")
    system = f"{BASE}\n\nTask: {MODES[mode]}"
    hits = []
    if index and index.chunks:
        # Short files go in whole; long ones are searched, falling back to the opening pages
        hits = (index.chunks if len(index.chunks) <= 12
                else index.search(question) or index.chunks[:4])
    if hits:
        notes = "\n\n".join(f"[{label}]\n{text}" for label, text in hits)
        system += ("\n\nThe text below was extracted from the files the student uploaded, so you can "
                   "read them. Use these notes first and cite the [label]. If they do not cover the "
                   f"question, say so before using general knowledge.\n\n{notes}")
    user_turn = {"role": "user", "content": question}
    if uploaded_images:
        user_turn["images"] = [
            base64.b64encode(image_data).decode("ascii")
            for _, image_data in uploaded_images
        ]
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *[{"role": m["role"], "content": m["content"]} for m in messages[-6:]],
                     user_turn],
        "stream": True,
        "think": False,
        "options": {"temperature": 0.3, "num_ctx": 8192},
    }
    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        try:
            answer = st.write_stream(stream(payload))
        except (requests.RequestException, RuntimeError) as e:
            st.error(f"Model error: {e}")
            if uploaded_images:
                st.info("Photo understanding requires a vision-capable Ollama model.")
            st.stop()
    messages += [{"role": "user", "content": display_question}, {"role": "assistant", "content": answer,
                  "notes": "; ".join(dict.fromkeys(l for l, _ in hits))}]
    save_chat(st.session_state.chat_id, messages)
    st.rerun()  # refresh the saved-chats list