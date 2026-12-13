# StudyBuddy: offline study assistant

## Setup (internet needed only once)
1. Install Python 3.10+ and Ollama (https://ollama.com/download).
2. Download a model:
   - 8 GB RAM or more: `ollama pull qwen3.5:4b`
   - Weaker laptop: `ollama pull qwen3.5:2b`
3. In this folder: `pip install -r requirements.txt`

## Run (works without internet)
    streamlit run app.py

Open http://localhost:8501, pick a mode, and upload your notes.

## Limits
- Small models make mistakes, especially in maths. Check answers against your textbook.
- Scanned or handwritten PDFs are not read (needs OCR).
- Notes search matches keywords, so use the same terms as your notes.

## Roadmap
1. Test with 30-50 real questions from your syllabus and note the wrong answers.
2. Add OCR and semantic (embedding) search.
3. Finance and healthcare modes, each with its own trusted documents. Healthcare should
   give general information only, with no diagnosis or dosing, and point to a doctor.
4. Fine-tune (LoRA) only if prompts and notes are not enough.
