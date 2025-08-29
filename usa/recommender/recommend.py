# recommend.py  —  load artifacts and generate recommendations (no training)
import os
import pickle
import pandas as pd
from surprise import SVD
from sklearn.preprocessing import MinMaxScaler
import logging

# Config
MODELS_DIR = "models"
INPUTS_DIR = "inputs"
FINE_TUNED = os.path.join(MODELS_DIR, "fine_tuned_svd_model.pkl")
PRETRAINED = os.path.join(MODELS_DIR, "pretrained_svd_model.pkl")
SIM_DF_PATH = os.path.join(MODELS_DIR, "sim_df.pkl")              # from recommender.py export
TFIDF_VEC_PATH = os.path.join(MODELS_DIR, "tfidf_vectorizer.pkl") # optional at runtime
USER_BEHAVIOR_CSV = os.path.join(INPUTS_DIR, "user_behavior.csv")
ARTICLES_CSV = os.path.join(INPUTS_DIR, "scraper_articles.csv")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_artifacts():
    # CF model: prefer fine-tuned, else pretrained
    model_path = FINE_TUNED if os.path.exists(FINE_TUNED) else PRETRAINED
    with open(model_path, 'rb') as f:
        svd_model = pickle.load(f)
    logging.info(f"Loaded SVD model: {model_path}")

    # User behavior
    user_behavior_df = pd.read_csv(USER_BEHAVIOR_CSV)
    # Normalize ID column if needed
    if 'news_id' not in user_behavior_df.columns and 'article_id' in user_behavior_df.columns:
        user_behavior_df = user_behavior_df.rename(columns={'article_id': 'news_id'})
    if 'clicked' not in user_behavior_df.columns and 'time_spent' in user_behavior_df.columns:
        user_behavior_df['clicked'] = user_behavior_df['time_spent'].apply(lambda x: 1 if x > 0 else 0)

    # Content similarity matrix (article_id x article_id)
    with open(SIM_DF_PATH, 'rb') as f:
        sim_df = pickle.load(f)
    logging.info(f"Loaded content similarity matrix: {SIM_DF_PATH} (shape={sim_df.shape})")

    # Article metadata (optional, for titles/content mapping)
    articles_df = pd.read_csv(ARTICLES_CSV)

    return svd_model, user_behavior_df, sim_df, articles_df

def generate_hybrid_recommendations(user_id, svd_model, user_behavior_df, sim_df,
                                    alpha=0.7, n_recommendations=5):
    # Candidate pool = all articles seen in logs
    all_articles = user_behavior_df['news_id'].dropna().unique()

    # CF predictions for all candidates
    collab_predictions = {}
    for aid in all_articles:
        try:
            collab_predictions[aid] = svd_model.predict(user_id, aid).est
        except Exception:
            # Surprise can error if user/item totally unknown; give fallback 0
            collab_predictions[aid] = 0.0

    # Collect user's interacted items
    user_interacted = user_behavior_df.loc[user_behavior_df['user_id'] == user_id, 'news_id'].unique()

    # CBF aggregation from article-to-article similarity
    content_scores = {}
    for aid in user_interacted:
        if aid in sim_df.index:
            # For this clicked article, add similarities to all others
            for sim_aid, score in sim_df[aid].items():
                if sim_aid not in user_interacted:
                    content_scores[sim_aid] = content_scores.get(sim_aid, 0.0) + float(score)

    # Scale scores to 0..1
    scaler = MinMaxScaler()
    collab_vals = list(collab_predictions.values())
    scaled_collab = scaler.fit_transform([[s] for s in collab_vals])
    scaled_collab = {aid: scaled_collab[i][0] for i, aid in enumerate(collab_predictions)}

    if content_scores:
        # use the same candidate order for alignment
        ordered = [content_scores.get(aid, 0.0) for aid in collab_predictions]
        scaled_content_vec = scaler.fit_transform([[s] for s in ordered])
        scaled_content = {aid: scaled_content_vec[i][0] for i, aid in enumerate(collab_predictions)}
    else:
        scaled_content = {aid: 0.0 for aid in collab_predictions}

    # Hybrid
    hybrid_scores = {
        aid: (1 - alpha) * scaled_collab[aid] + alpha * scaled_content[aid]
        for aid in collab_predictions
    }

    # Top-N
    top = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:n_recommendations]
    return top  # list of (article_id, score)

def attach_metadata(top_list, articles_df):
    # Optional helper to return titles/content with IDs
    if 'article_id' not in articles_df.columns:
        # If your CSV uses 'news_id' instead, rename to article_id for join
        if 'news_id' in articles_df.columns:
            articles_df = articles_df.rename(columns={'news_id': 'article_id'})
        else:
            return [{'article_id': aid, 'score': float(score)} for aid, score in top_list]

    meta = articles_df[['article_id', 'title']].drop_duplicates() if 'title' in articles_df.columns else articles_df[['article_id']].drop_duplicates()
    meta = meta.set_index('article_id')
    out = []
    for aid, score in top_list:
        row = {'article_id': aid, 'score': float(score)}
        if aid in meta.index and 'title' in meta.columns:
            row['title'] = meta.loc[aid, 'title']
        out.append(row)
    return out

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate recommendations (no training).")
    parser.add_argument("--user_id", required=True, help="User ID to recommend for, e.g., user_1")
    parser.add_argument("--alpha", type=float, default=0.7)
    parser.add_argument("--topk", type=int, default=5)
    args = parser.parse_args()

    svd_model, user_behavior_df, sim_df, articles_df = load_artifacts()
    top = generate_hybrid_recommendations(args.user_id, svd_model, user_behavior_df, sim_df,
                                          alpha=args.alpha, n_recommendations=args.topk)
    enriched = attach_metadata(top, articles_df)

    print(f"Recommendations for {args.user_id}:")
    for rec in enriched:
        if 'title' in rec:
            print(f"- {rec['article_id']}  {rec['score']:.3f}  |  {rec['title']}")
        else:
            print(f"- {rec['article_id']}  {rec['score']:.3f}")
