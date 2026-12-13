"""StudyBuddy: offline study assistant (Streamlit + Ollama)."""
import json
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st

from rag import NotesIndex, read_file

# ===== Change this one line to change the background colour =====
BACKGROUND = "linear-gradient(160deg, #E8E4FF, #E3F2FF)"

OLLAMA = "http://127.0.0.1:11434"
CHATS = Path(__file__).parent / "chats"  # saved only on this computer
CHATS.mkdir(exist_ok=True)

BASE = ("You are StudyBuddy, a patient tutor for college students. Use simple language and "
        "reply in the language the student writes in. If you are not sure, say so. Never invent "
        "facts, formulas or references.")

MODES = {
    "Ask a doubt": ("Answer in 3-5 short lines. No examples unless the student asks. "
                    "If the topic has named parts, layers or types, list all of their names. "
                    "If the student asks for marks or a longer answer, ignore the line limit: "
                    "2 marks = 3-4 lines; 5 marks = definition, 5-7 points and a short "
                    "conclusion; 10 marks = detailed answer with headings and a diagram."),
    "Assignment help": ("Help the student do the assignment themselves: explain the approach, "
                        "give an outline and work a similar example. Check their attempt if given."),
    "Exam notes": ("Give revision notes: definition, key points, formulas, one example, "
                   "and common mistakes."),
    "Practice paper": ("Make a practice question paper on the topic with 2-mark, 5-mark and "
                       "10-mark questions. Put a short answer key at the end."),
}

ICONS = {"Ask a doubt": "💡", "Assignment help": "📝", "Exam notes": "📖", "Practice paper": "🎯"}
STARTERS = {
    "Ask a doubt": ["What is the OSI model?", "What is overfitting?",
                    "Stack vs queue?", "What is normalization in DBMS?"],
    "Assignment help": ["How do I approach a binary search program?",
                        "Outline an assignment on cloud computing",
                        "How do I draw an ER diagram for a library?",
                        "Explain how to solve a recurrence relation"],
    "Exam notes": ["Revision notes on the OSI model", "Revision notes on deadlock",
                   "Revision notes on SQL joins", "Revision notes on linear regression"],
    "Practice paper": ["Practice paper on computer networks", "Practice paper on DBMS",
                       "Practice paper on operating systems", "Practice paper on machine learning"],
}

CSS = """
<style>
.stApp, [data-testid="stBottom"] > div {background: __BG__; background-attachment: fixed;}
[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 850px; padding-top: 2.5rem;}
.hero {background: linear-gradient(120deg, #6D5EF5, #9B5CF6 55%, #EC6EAD); color: #fff;
       padding: 1.5rem 1.8rem; border-radius: 20px; margin-bottom: 1.2rem;
       box-shadow: 0 12px 30px rgba(109, 94, 245, .25);}
.hero h1 {color: #fff; font-size: 1.9rem; margin: 0; padding: 0;}
.hero p {margin: .3rem 0 0; opacity: .92;}
[data-testid="stChatMessage"] {background: #fff; border: 1px solid #E7E5F5; border-radius: 18px;
       padding: 1rem 1.2rem; box-shadow: 0 2px 10px rgba(30, 27, 58, .05);}
[data-testid="stChatMessage"] p {line-height: 1.7;}
.stMain .stButton button {min-height: 4.2rem; background: #fff; border: 1px solid #E0DDF5;}
.stMain .stButton button:hover {border-color: #6D5EF5; transform: translateY(-2px);
       box-shadow: 0 6px 16px rgba(109, 94, 245, .18);}
</style>
"""

st.set_page_config(page_title="StudyBuddy", page_icon="📚", layout="centered")
st.markdown(CSS.replace("__BG__", BACKGROUND), unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>📚 StudyBuddy</h1>'
            '<p>Your private study partner. Runs offline on your laptop.</p></div>',
            unsafe_allow_html=True)


@st.cache_data(ttl=10)
def installed_models():
    try:
        r = requests.get(f"{OLLAMA}/api/tags", timeout=3)
        r.raise_for_status()
        return [m["name"] for m in r.json()["models"]]
    except requests.RequestException:
        return None


def load_chat(chat_id):
    try:
        return json.loads((CHATS / f"{chat_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save_chat(chat_id, chat):
    (CHATS / f"{chat_id}.json").write_text(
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
    (CHATS / f"{st.session_state.chat_id}.json").unlink(missing_ok=True)
    open_chat(new_id())


def stream(payload):
    with requests.post(f"{OLLAMA}/api/chat", json=payload, stream=True, timeout=600) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                data = json.loads(line)
                if "error" in data:
                    raise RuntimeError(data["error"])
                yield data.get("message", {}).get("content", "")


models = installed_models()
if not models:
    st.error("Ollama is not running or has no model. Start Ollama, run "
             "`ollama pull qwen3.5:4b`, then refresh this page.")
    st.stop()

if "chat_id" not in st.session_state:
    saved = sorted((f.stem for f in CHATS.glob("*.json")), reverse=True)
    open_chat(saved[0] if saved else new_id())

with st.sidebar:
    st.button("➕ New chat", on_click=lambda: open_chat(new_id()), type="primary",
              width="stretch")
    mode = st.radio("Study mode", list(MODES), format_func=lambda m: f"{ICONS[m]}  {m}")
    files = st.file_uploader("Your notes / syllabus / old papers",
                             type=["pdf", "txt", "md"], accept_multiple_files=True)
    saved = sorted((f.stem for f in CHATS.glob("*.json")), reverse=True)
    if saved:
        st.caption("Saved chats")
        for chat_id in saved:
            current = chat_id == st.session_state.chat_id
            st.button(chat_title(chat_id), key=chat_id, on_click=open_chat, args=(chat_id,),
                      type="secondary" if current else "tertiary", width="stretch")
        if st.session_state.chat_id in saved:
            st.button("🗑️ Delete this chat", on_click=delete_chat, width="stretch")
    with st.expander("⚙️ Settings"):
        model = st.selectbox("Model", models)

index = None
if files:
    docs = []
    for f in files:
        f.seek(0)
        docs += read_file(f.name, f)
    index = NotesIndex(docs)
    if index.chunks:
        st.sidebar.success(f"{len(index.chunks)} note sections loaded")
    else:
        st.sidebar.warning("No text found. Scanned PDFs are not supported yet.")

messages = st.session_state.messages
AVATARS = {"user": "🧑‍🎓", "assistant": "🤖"}
for m in messages:
    with st.chat_message(m["role"], avatar=AVATARS[m["role"]]):
        st.markdown(m["content"])
        if m.get("notes"):
            st.caption("Notes searched: " + m["notes"])

typed = st.chat_input(f"{ICONS[mode]} {mode}: type your question or topic")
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
    st.chat_message("user", avatar=AVATARS["user"]).markdown(question)
    system = f"{BASE}\n\nTask: {MODES[mode]}"
    hits = []
    if index and index.chunks:
        # Short files go in whole; long ones are searched, falling back to the opening pages
        hits = (index.chunks if len(index.chunks) <= 12
                else index.search(question) or index.chunks[:4])
    if hits:
        notes = "\n\n".join(f"[{label}]\n{text}" for label, text in hits)
        system += ("\n\nThe text below was extracted from the files the student uploaded, so you "
                   "can read them. Use these notes first and cite the [label]. If they do not "
                   f"cover the question, say so before using general knowledge.\n\n{notes}")
    history = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *history,
                     {"role": "user", "content": question}],
        "stream": True,
        "think": False,
        "options": {"temperature": 0.3, "num_ctx": 8192},
    }
    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        try:
            answer = st.write_stream(stream(payload))
        except (requests.RequestException, RuntimeError) as e:
            st.error(f"Model error: {e}")
            st.stop()
    messages += [{"role": "user", "content": question},
                 {"role": "assistant", "content": answer,
                  "notes": "; ".join(dict.fromkeys(l for l, _ in hits))}]
    save_chat(st.session_state.chat_id, messages)
    st.rerun()  # refresh the saved-chats list