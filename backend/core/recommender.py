import os
import threading

import joblib
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE, 'project_suggestion_model.pkl')
CSV_PATH = os.path.join(BASE, 'project_dataset.csv')

_lock = threading.Lock()
_assets = None


def get_assets():
    """Load the TF-IDF model, dataset and dataset vectors once per process."""
    global _assets
    if _assets is None:
        with _lock:
            if _assets is None:
                tfidf, _model = joblib.load(MODEL_PATH)
                df = pd.read_csv(CSV_PATH)
                combined = df['skills'] + ' ' + df['interests'] + ' ' + df['difficulty']
                _assets = (tfidf, df, tfidf.transform(combined))
    return _assets


def top_titles(input_text, n=5):
    tfidf, df, vectors = get_assets()
    scores = (vectors * tfidf.transform([input_text]).T).toarray().flatten()
    top = scores.argsort()[-n:][::-1]
    return df.iloc[top]['project_title'].tolist()
