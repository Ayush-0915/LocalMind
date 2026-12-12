import json
from pathlib import Path
from collections import Counter

documents = [
    {
        "id": "DOC001",
        "title": "Supervised Learning",
        "text": "Supervised learning is a machine learning approach in which a model is trained using labeled examples. Each training example contains input features and a known target output. Classification and regression are common supervised learning tasks."
    },
    {
        "id": "DOC002",
        "title": "Unsupervised Learning",
        "text": "Unsupervised learning discovers patterns in data without predefined target labels. Clustering groups similar data points, while dimensionality reduction transforms data into a smaller set of informative features. K-means is a common clustering algorithm."
    },
    {
        "id": "DOC003",
        "title": "Overfitting and Underfitting",
        "text": "Overfitting occurs when a model learns training data too closely, including noise, and performs poorly on unseen data. Underfitting occurs when a model is too simple to capture important patterns. A separate validation set helps identify both problems."
    },
    {
        "id": "DOC004",
        "title": "Regularization",
        "text": "Regularization reduces overfitting by adding a penalty for model complexity to the training objective. L1 regularization can encourage sparse coefficients, while L2 regularization discourages excessively large coefficients. The regularization strength controls the penalty."
    },
    {
        "id": "DOC005",
        "title": "Gradient Descent",
        "text": "Gradient descent is an optimization algorithm that minimizes a loss function by iteratively updating model parameters in the direction opposite to the gradient. The learning rate determines the size of each update and strongly influences convergence."
    },
    {
        "id": "DOC006",
        "title": "Backpropagation",
        "text": "Backpropagation computes gradients of a neural network loss with respect to its parameters using the chain rule of calculus. Gradients are propagated backward from the output layer toward earlier layers. An optimizer such as gradient descent uses these gradients to update weights."
    },
    {
        "id": "DOC007",
        "title": "Convolutional Neural Networks",
        "text": "Convolutional neural networks are designed to process grid-like data such as images. Convolutional filters detect local patterns including edges and textures. Pooling operations can reduce spatial dimensions, while deeper layers learn increasingly complex visual features."
    },
    {
        "id": "DOC008",
        "title": "Recurrent Neural Networks",
        "text": "Recurrent neural networks process sequential data by maintaining a hidden state that carries information from earlier time steps. They have been used for text, speech and time-series tasks. LSTM and GRU architectures help address limitations of basic recurrent networks."
    },
    {
        "id": "DOC009",
        "title": "Precision, Recall and F1 Score",
        "text": "Precision is the proportion of predicted positive cases that are actually positive. Recall is the proportion of actual positive cases correctly identified. The F1 score is the harmonic mean of precision and recall and is useful when both metrics matter."
    },
    {
        "id": "DOC010",
        "title": "Database Normalization",
        "text": "Database normalization organizes relational tables to reduce data redundancy and prevent insertion, update and deletion anomalies. First Normal Form requires atomic values, while Second Normal Form removes partial dependencies and Third Normal Form removes transitive dependencies."
    }
]

query_sets = [
    ("DOC001", "What is supervised learning?", "सुपरवाइज्ड लर्निंग क्या होती है?", "Supervised learning kya hoti hai?", "What is supervised learning?"),
    ("DOC002", "How does unsupervised learning find patterns?", "अनसुपरवाइज्ड लर्निंग डेटा में पैटर्न कैसे खोजती है?", "Unsupervised learning data mein patterns kaise find karti hai?", "How does unsupervised learning find patterns in data?"),
    ("DOC003", "Why does overfitting reduce performance on new data?", "ओवरफिटिंग से नए डेटा पर मॉडल का प्रदर्शन क्यों खराब होता है?", "Overfitting ki wajah se new data par model ki performance kam kyun hoti hai?", "Why does overfitting reduce a model's performance on unseen data?"),
    ("DOC004", "How does regularization prevent overfitting?", "रेगुलराइजेशन ओवरफिटिंग को कैसे कम करता है?", "Regularization overfitting ko kaise reduce karta hai?", "How does regularization reduce overfitting?"),
    ("DOC005", "What is the role of the learning rate in gradient descent?", "ग्रेडिएंट डिसेंट में लर्निंग रेट की क्या भूमिका है?", "Gradient descent mein learning rate ka kya role hai?", "What role does the learning rate play in gradient descent?"),
    ("DOC006", "How does backpropagation calculate neural network gradients?", "बैकप्रोपेगेशन न्यूरल नेटवर्क में ग्रेडिएंट कैसे निकालता है?", "Backpropagation neural network mein gradients kaise calculate karta hai?", "How does backpropagation calculate gradients in a neural network?"),
    ("DOC007", "Why are convolutional neural networks useful for images?", "इमेज प्रोसेसिंग के लिए CNN उपयोगी क्यों होते हैं?", "Image processing ke liye CNN useful kyun hote hain?", "Why are CNNs useful for image processing?"),
    ("DOC008", "How do recurrent neural networks process sequences?", "रिकरेंट न्यूरल नेटवर्क सीक्वेंस डेटा को कैसे प्रोसेस करते हैं?", "RNN sequence data ko kaise process karta hai?", "How do recurrent neural networks process sequential data?"),
    ("DOC009", "What is the difference between precision and recall?", "प्रिसीजन और रिकॉल में क्या अंतर है?", "Precision aur recall mein kya difference hai?", "What is the difference between precision and recall?"),
    ("DOC010", "Why is database normalization used?", "डेटाबेस नॉर्मलाइजेशन का उपयोग क्यों किया जाता है?", "Database normalization use kyun karte hain?", "Why do we use database normalization?")
]

queries = []
for index, (doc_id, english, hindi, hinglish, reference) in enumerate(query_sets, start=1):
    queries.extend([
        {
            "id": f"Q{index:02d}_EN",
            "language": "english",
            "query": english,
            "reference_english": english,
            "relevant_doc_ids": [doc_id]
        },
        {
            "id": f"Q{index:02d}_HI",
            "language": "hindi",
            "query": hindi,
            "reference_english": reference,
            "relevant_doc_ids": [doc_id]
        },
        {
            "id": f"Q{index:02d}_HINGLISH",
            "language": "hinglish",
            "query": hinglish,
            "reference_english": reference,
            "relevant_doc_ids": [doc_id]
        }
    ])

doc_ids = [d["id"] for d in documents]
query_ids = [q["id"] for q in queries]

assert len(documents) == 10
assert len(queries) == 30
assert len(set(doc_ids)) == len(doc_ids), "Duplicate document IDs"
assert len(set(query_ids)) == len(query_ids), "Duplicate query IDs"
assert all(
    rid in set(doc_ids)
    for q in queries
    for rid in q["relevant_doc_ids"]
), "Query references an unknown document"

language_counts = Counter(q["language"] for q in queries)

dataset = {
    "dataset_name": "LocalMind Bilingual Retrieval Benchmark",
    "version": "1.0",
    "description": "English academic passages queried in English, Hindi and Hinglish.",
    "document_language": "english",
    "query_languages": ["english", "hindi", "hinglish"],
    "document_count": len(documents),
    "query_count": len(queries),
    "documents": documents,
    "queries": queries
}

output = Path("phase5/benchmark_data/bilingual_retrieval_v1.json")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    json.dumps(dataset, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

# Read back and validate the saved file.
loaded = json.loads(output.read_text(encoding="utf-8"))

print("\n========== DATASET VALIDATION ==========")
print(f"Dataset: {loaded['dataset_name']}")
print(f"Version: {loaded['version']}")
print(f"Documents: {len(loaded['documents'])}")
print(f"Queries: {len(loaded['queries'])}")
print(f"Language distribution: {dict(language_counts)}")
print(f"Unique document IDs: {len(set(doc_ids))}")
print(f"Unique query IDs: {len(set(query_ids))}")
print("Ground-truth references: VALID")
print(f"Saved: {output}")
print("STATUS: PASS")
