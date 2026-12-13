# StudyBuddy

**A private, locally run AI study assistant for learning with your own notes.**

StudyBuddy is a Streamlit app that connects only to [Ollama](https://ollama.com/) running on your computer. Ask questions, explore concepts, work through problems, summarize notes, or generate a quiz using a locally installed language model. No hosted app or online model service is used.

## Features

- **Five study modes:** Ask a Doubt, Explain Concept, Summarize Notes, Solve Problem, and Generate Quiz.
- **Chat with notes and photos:** Upload PDF, TXT, or Markdown notes for local text search, or attach JPG, PNG, and WebP photos to a prompt. Photo understanding requires a vision-capable Ollama model. Photos are sent only for that reply and are not saved in chat history; each photo can be up to 10 MB.
- **Choose your local model:** Select from chat-capable Ollama models installed on your computer.
- **Compare models:** Run the same five-question benchmark against selected models and review answer time, generation speed, memory use, and a simple keyword score.
- **Chat history:** Reopen or delete saved conversations from the sidebar.
- **Offline operation:** Model requests go only to Ollama on `127.0.0.1`; the app does not configure a cloud AI API.

## Requirements

- Python 3.10 or later
- [Ollama](https://ollama.com/download) installed and running
- At least one Ollama chat model downloaded (the examples below use `qwen3.5:4b`)

Model storage and performance depend on the model you choose and your computer's available memory.

## Setup

Clone the repository and open a terminal in the project directory:

```bash
git clone https://github.com/Ayush-0915/LocalMind.git
cd LocalMind
```

Create and activate a virtual environment:

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows, Ollama Desktop usually starts its local server automatically. If it is not already running, start it in a terminal and keep that terminal open:

```powershell
ollama serve
```

Install the Python dependencies and download the model:

```powershell
python -m pip install -r requirements.txt
ollama pull qwen3.5:4b
```

If you want to compare multiple models, download additional models with `ollama pull <model-name>`.

## Start StudyBuddy

With Ollama running, open a second terminal in the project folder, activate the virtual environment, and run StudyBuddy:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`). Select an installed model in the sidebar, choose a study mode, and ask a question. Upload notes or photos using the attachment button in the chat input.

To compare models, open **Compare**, choose installed models, and select **Run benchmark**. A run can take several minutes, depending on the models and hardware.

## Login screen

On the first launch, choose **Create account** to register an email and password. Then sign in with those credentials. New accounts are saved locally, duplicate email addresses are rejected, and an incorrect email/password combination cannot open the app. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, never as plaintext. Use a password at least 8 characters long.

Each account gets a separate chat-history folder. Signing out clears the active account from the app session. Existing chats from before account support are copied to the first account created; other accounts cannot see them.

This project is configured for local use on the same computer (`127.0.0.1`). The account system is not a substitute for production authentication or protection against other users with direct access to the computer and its files.

## Notes and limitations

- PDF support extracts embedded text. Scanned or handwritten PDFs are not OCR-processed.
- Notes are searched locally using keyword relevance. Search quality depends on the words used in your question and notes.
- The benchmark's keyword score is a basic indicator, not a measure of answer correctness or overall quality. Review model responses yourself.
- Local models can make mistakes. Verify important answers, calculations, and references against trusted sources.
- First-time setup requires downloading Python packages and Ollama models. Once installed, the app's model requests are sent only to the local Ollama service.
- There is no password-reset flow yet. Keep your account password safe.

## Local data

- Account credentials (salted password hashes) are stored in `data/accounts.sqlite3`.
- Conversation history is stored under `chats/<account-id>/`.
- Model benchmark results are stored in `benchmark.json`.
- These runtime data files are excluded from Git by `.gitignore`. Back up `data/` and `chats/` if you need to preserve accounts and conversations.

## Built with

- [Python](https://www.python.org/)
- [Streamlit](https://streamlit.io/)
- [Ollama](https://ollama.com/)
- [Requests](https://requests.readthedocs.io/)
- [pypdf](https://pypdf.readthedocs.io/)

## Author

**Ayush Singh** — B.Tech AI & ML Engineering, Sage University, Indore

- [GitHub](https://github.com/Ayush-0915)
- [LinkedIn](https://www.linkedin.com/in/ayush-singh-0915ap/)
