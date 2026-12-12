import json
from pathlib import Path

ROOT = Path("phase5/benchmark_data/actual_pdf_v1")
CHUNK_FILE = ROOT / "chunks/chunks.jsonl"
OUTPUT = ROOT / "evaluation_queries_draft.json"

chunks = [
    json.loads(line)
    for line in CHUNK_FILE.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

# Proposed questions. Relevant chunk IDs are candidates, not yet
# verified ground-truth labels.
queries = [
    ("en01", "English", "What information does a sentiment lexicon store about a word?", ["8717237e5a2ac0a0"]),
    ("en02", "English", "How do dictionary-based and corpus-based approaches generate sentiment lexicons?", ["5bf13316d8d5afc4", "53e27aa85da574d3"]),
    ("en03", "English", "How are words represented as numerical vectors in NLP?", ["db3b09aec8d42248"]),
    ("en04", "English", "Why is comparative opinion mining different from analyzing a product in isolation?", ["ea485c74bb789893"]),
    ("en05", "English", "What are the main forms of comparative expressions in opinion mining?", ["63f2013896315769", "a4e403ce177794f2"]),
    ("en06", "English", "What characteristics make an opinion summary useful to readers?", ["27cf02688a309fa3"]),
    ("en07", "English", "How does aspect-based opinion summarization combine different processing components?", ["8e408c4ca4ed0f89", "5ca40459de1ed268"]),
    ("en08", "English", "What is the difference between extractive and abstractive text summarization?", ["fe0e6f1bc480504d"]),
    ("en09", "English", "What distinguishes a model debate from other debate formats?", ["7846e73bb9550817", "ae3efd56c8308838"]),
    ("en10", "English", "How can an intent miner identify frequently occurring intents from conversations?", ["53dad79fe1b88a5f"]),

    ("hi01", "Hindi", "सेंटिमेंट लेक्सिकॉन किसी शब्द के बारे में कौन-कौन सी जानकारी रखता है?", ["8717237e5a2ac0a0"]),
    ("hi02", "Hindi", "डिक्शनरी आधारित और कॉर्पस आधारित लेक्सिकॉन बनाने के तरीकों में क्या अंतर है?", ["5bf13316d8d5afc4", "53e27aa85da574d3"]),
    ("hi03", "Hindi", "NLP में शब्दों को संख्यात्मक वेक्टर के रूप में कैसे दिखाया जाता है?", ["db3b09aec8d42248"]),
    ("hi04", "Hindi", "किसी उत्पाद की तुलना दूसरे उत्पाद से करना सामान्य राय विश्लेषण से कैसे अलग है?", ["ea485c74bb789893"]),
    ("hi05", "Hindi", "Opinion mining में comparative expressions के मुख्य प्रकार कौन से हैं?", ["63f2013896315769", "a4e403ce177794f2"]),
    ("hi06", "Hindi", "एक उपयोगी opinion summary में कौन-कौन सी विशेषताएँ होनी चाहिए?", ["27cf02688a309fa3"]),
    ("hi07", "Hindi", "Aspect-based opinion summarization में अलग-अलग processing components क्या काम करते हैं?", ["8e408c4ca4ed0f89"]),
    ("hi08", "Hindi", "Extractive और abstractive summarization में मुख्य अंतर क्या है?", ["fe0e6f1bc480504d"]),
    ("hi09", "Hindi", "Model debate का उद्देश्य और इसकी विशेषताएँ क्या हैं?", ["7846e73bb9550817", "ae3efd56c8308838"]),
    ("hi10", "Hindi", "Intent miner बातचीत से बार-बार आने वाले intents कैसे पहचानता है?", ["53dad79fe1b88a5f"]),

    ("hx01", "Hinglish", "Sentiment lexicon mein kisi word ka sentiment aur word type kaise store hota hai?", ["8717237e5a2ac0a0"]),
    ("hx02", "Hinglish", "Dictionary-based aur corpus-based lexicon generation approaches ka basic difference kya hai?", ["5bf13316d8d5afc4", "53e27aa85da574d3"]),
    ("hx03", "Hinglish", "Word embedding NLP mein words ko vector space mein kaise represent karti hai?", ["db3b09aec8d42248"]),
    ("hx04", "Hinglish", "Comparative opinion mining mein products ko individually analyze karne ke bajay compare kyun karte hain?", ["ea485c74bb789893"]),
    ("hx05", "Hinglish", "Comparative sentences mein greater-than aur equal-to relationships kaise express hote hain?", ["63f2013896315769", "a4e403ce177794f2"]),
    ("hx06", "Hinglish", "Opinion summary ko readable aur compare karne mein easy banane ke liye kya qualities chahiye?", ["27cf02688a309fa3"]),
    ("hx07", "Hinglish", "Aspect-based opinion summarization mein aspect identifier aur sentiment detector ka kya role hota hai?", ["8e408c4ca4ed0f89"]),
    ("hx08", "Hinglish", "Extractive summarization aur abstractive summarization kaise different hain?", ["fe0e6f1bc480504d"]),
    ("hx09", "Hinglish", "Model debate mein sirf problem batana enough nahi hota, implementation plan kyun chahiye?", ["7846e73bb9550817", "ae3efd56c8308838"]),
    ("hx10", "Hinglish", "Intent miner historical chat transcripts se top intents aur analytics kaise nikalta hai?", ["53dad79fe1b88a5f"])
]

chunk_ids = {c["chunk_id"] for c in chunks}

records = []
for qid, language, query, candidates in queries:
    assert all(cid in chunk_ids for cid in candidates)
    records.append({
        "query_id": qid,
        "language": language,
        "query": query,
        "candidate_relevant_chunk_ids": candidates,
        "ground_truth_status": "pending_manual_review"
    })

dataset = {
    "dataset_name": "LocalMind Actual PDF Retrieval Evaluation",
    "version": "draft_v1",
    "source": "ESI Unit-3 & 4 Notes.pdf",
    "total_queries": len(records),
    "languages": {
        "English": 10,
        "Hindi": 10,
        "Hinglish": 10
    },
    "label_policy": "Candidate labels require manual verification against full chunk text.",
    "queries": records
}

OUTPUT.write_text(
    json.dumps(dataset, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("Queries:", len(records))
print("Languages:", dataset["languages"])
print("Candidate chunk IDs valid:", True)
print("Ground-truth labels verified: NO")
print("Output:", OUTPUT)
print("STATUS: PASS - DRAFT CREATED")
