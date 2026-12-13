# StudyBuddy

> **Study smarter, not harder.** Your personal AI study space, running locally on your computer.

StudyBuddy is a Streamlit app for asking questions, working through problems, and revising with your own notes. It connects to a language model running locally through [Ollama](https://ollama.com/). No hosted app or online AI service is involved.

## What you can do

- **Pick a study mode:** Ask a Doubt, Explain Concept, Summarize Notes, Solve Problem, or Generate Quiz.
- **Bring your own materials:** Search PDF, TXT, and Markdown notes, or attach photos to a prompt.
- **Choose your model:** Switch between chat-capable Ollama models installed on your computer.
- **Keep your chats organized:** Reopen or delete conversations from the sidebar. Each account has its own chat history.
- **Compare models:** Run the built-in five-question benchmark and compare response time, speed, memory, and a basic keyword score.

Photo uploads support JPG, JPEG, PNG, and WebP files up to 10 MB each. They require a vision-capable model, are sent only to your local Ollama service for that reply, and are not saved in chat history.

## Requirements

- Python 3.10 or later
- [Ollama](https://ollama.com/download)
- A chat-capable Ollama model (the setup below uses `qwen3.5:4b`)

Model speed and memory use depend on your computer and the model you choose.

## Get started

### 1. Get the project

```powershell
git clone https://github.com/Ayush-0915/LocalMind.git
cd LocalMind
```

### 2. Create a Python environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Start Ollama and download a model

Ollama Desktop may already be running. If it is not, open a terminal and start the local Ollama server:

```text
ollama serve
```

Keep it running. In another terminal, download the example model:

```text
ollama pull qwen3.5:4b
```

You can download other models with `ollama pull <model-name>`. The model must be installed locally before you can select it in StudyBuddy.

### 4. Launch StudyBuddy

Open a terminal in the project folder, activate the virtual environment if needed, and run:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

**macOS / Linux**

```bash
source .venv/bin/activate
streamlit run app.py
```

Open the local address Streamlit prints (usually [http://localhost:8501](http://localhost:8501)). Sign in or create an account, choose a model and study mode, then start chatting.

## Privacy and local data

- Model requests go to Ollama at `127.0.0.1`; StudyBuddy does not connect to a hosted AI API.
- After setup, prompts and uploaded photos are processed by the local model on your computer.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not plaintext.
- Account data is stored in `data/accounts.sqlite3`; each account's conversations are stored under `chats/<account-id>/`.
- Benchmark results are stored in `benchmark.json`.
- These runtime files are excluded from Git. Back up `data/` and `chats/` if you want to keep them.

Initial setup needs internet access to install Python packages and download Ollama models. Once those are installed, you can use the app and model locally.

## A few things to know

- Scanned or handwritten PDFs are not OCR-processed; PDF support extracts embedded text.
- Notes are searched locally with keyword relevance, so search quality depends on the words in your question and notes.
- The benchmark keyword score is only a basic comparison, not a measure of answer correctness.
- Local AI models can make mistakes. Double-check important answers, calculations, and references.
- Photo understanding requires a vision-capable Ollama model.
- There is no password-reset flow yet. Keep your password safe.
- This is a local-use project, not a production authentication system. Other people with access to your computer may also access its files.

## Run the tests

```powershell
python -m unittest discover -s tests -v
```

## Built with

- [Python](https://www.python.org/)
- [Streamlit](https://streamlit.io/)
- [Ollama](https://ollama.com/)
- [Requests](https://requests.readthedocs.io/)
- [pypdf](https://pypdf.readthedocs.io/)

## About the developer

**Ayush Singh** — B.Tech AI & ML Engineering, Sage University, Indore

- [GitHub](https://github.com/Ayush-0915)
- [LinkedIn](https://www.linkedin.com/in/ayush-singh-0915ap/)
