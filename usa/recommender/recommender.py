import pandas as pd
from surprise import Dataset, Reader, SVD
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Load Pre-Trained SVD Model (from MIND dataset)
with open('models/pretrained_svd_model.pkl', 'rb') as f:
    svd_model = pickle.load(f)
logging.info("Pre-trained SVD model loaded successfully.")

# Load User Behavior Data
user_behavior_df = pd.read_csv('inputs/user_behavior.csv')
logging.info("User behavior data loaded successfully.")

# debating if should change the format depends on the people working on web scraping
# Rename 'article_id' to 'news_id' for consistency with MIND dataset
user_behavior_df.rename(columns={'article_id': 'news_id'}, inplace=True)

# Normalize interaction data: Convert 'time_spent' to 'clicked' (binary interaction, 1 for click, 0 otherwise)
user_behavior_df['clicked'] = user_behavior_df['time_spent'].apply(lambda x: 1 if x > 0 else 0)

# user_behavior_df['last_visited_at'] = pd.to_datetime(user_behavior_df['last_visited_at'], format='%m/%d/%Y %I:%M:%S %p')
# user_behavior_df = user_behavior_df.sort_values(by=['user_id', 'last_visited_at'])

# # Initialize impression_id
# user_behavior_df['impression_id'] = 0

# time_threshold = pd.Timedelta(hours=24)  # Define a 24-hour session threshold

# user_behavior_df['impression_id'] = (
#     user_behavior_df
#     .groupby('user_id')['last_visited_at']
#     .diff()
#     .gt(time_threshold)  # Greater than threshold returns True when gap exceeds threshold
#     .cumsum()  # Cumulative sum to assign unique session ids
# )
# would need to account for having duplicate impression_ids from MIND's dataset

# Preprocess the data for collaborative filtering
reader = Reader(rating_scale=(0, 1))
interaction_data = Dataset.load_from_df(user_behavior_df[['user_id', 'news_id', 'clicked']], reader)

# Fine-tune the model using the optimized parameters
trainset = interaction_data.build_full_trainset()
# svd_model = SVD()  # Use the best parameters found via GridSearchCV n_factors=50, lr_all=0.005, reg_all=0.2
svd_model.fit(trainset)

# Save the fine-tuned model
with open('models/fine_tuned_svd_model.pkl', 'wb') as f:
    pickle.dump(svd_model, f)
logging.info("Fine-tuned SVD model saved successfully.")

# Content-based filtering: Preprocess the news data (if content similarity is needed)
# Load articles dataset in the new format
articles_df = pd.read_csv('inputs/scraper_articles.csv')

# Initialize and fit the TF-IDF Vectorizer 
tfidf = TfidfVectorizer(stop_words='english', max_df=0.9, min_df=2, ngram_range=(1, 3))
tfidf_matrix = tfidf.fit_transform(articles_df['content'])

# Calculate cosine similarity for content-based filtering
content_similarity = cosine_similarity(tfidf_matrix, tfidf_matrix)
# print("Content Similarity:\n",content_similarity)

# Create a similarity DataFrame indexed by article_id
sim_df = pd.DataFrame(content_similarity, index=articles_df['article_id'], columns=articles_df['article_id'])

# Print out cosine similarities for articles
# print("Cosine similarity matrix sample:")
# print(sim_df.head())  # Check the first few rows of the similarity matrix

# Log the success of the matrix calculation
logging.info("Content similarity matrix calculated successfully.")

# Save CBF models
with open('models/tfidf_vectorizer.pkl', 'wb') as f:
    pickle.dump(tfidf, f)

with open('models/sim_df.pkl', 'wb') as f:
    pickle.dump(sim_df, f)

logging.info("CBF artifacts saved: models/tfidf_vectorizer.pkl and models/sim_df.pkl")


# Set parameters for recommender system
alpha = 0.7  # Weight for hybrid recommendations
n_recommendations = 5 # Number of recommendations to generate

'''
def generate_hybrid_recommendations(user_id):
    # Get all articles in the dataset for recommendation
    all_articles = user_behavior_df['news_id'].unique()

    # Collaborative filtering predictions for all articles
    collab_predictions = {article_id: svd_model.predict(user_id, article_id).est for article_id in all_articles}
    # print("Collab Predictions:\n",collab_predictions)
    # Get articles that the user has interacted with in the past
    user_interacted_articles = user_behavior_df[user_behavior_df['user_id'] == user_id]['news_id'].unique()

    # Content-based filtering: Calculate similarity scores for articles similar to those the user has interacted with
    content_scores = {}
    for article_id in user_interacted_articles:
        if article_id in sim_df.index:
            similar_articles = sim_df[article_id]
            for sim_article_id, score in similar_articles.items():
                if sim_article_id not in user_interacted_articles:
                    content_scores[sim_article_id] = content_scores.get(sim_article_id, 0) + score

    # Prepare lists for scaling
    collab_scores = list(collab_predictions.values())
    # print("Collab Scores:\n",collab_scores)
    scaler = MinMaxScaler()

    # Scaling collaborative scores
    scaled_collab_scores = scaler.fit_transform([[s] for s in collab_scores])
    scaled_collab_scores = {article_id: scaled_collab_scores[i][0] for i, article_id in enumerate(collab_predictions)}
    # print("Collab scores: ",scaled_collab_scores)

    # Scaling content scores
    if content_scores:
        scaled_content_scores = scaler.fit_transform([[content_scores.get(article_id, 0)] for article_id in collab_predictions])
        scaled_content_scores = {article_id: scaled_content_scores[i][0] for i, article_id in enumerate(collab_predictions)}
    else:
        scaled_content_scores = {article_id: 0 for article_id in collab_predictions}

    # Combine collaborative and content scores into hybrid scores using alpha weighting
    hybrid_scores = {}
    for article_id in collab_predictions:
        hybrid_scores[article_id] = (1 - alpha) * scaled_collab_scores[article_id] + alpha * scaled_content_scores[article_id]

    # Get top n recommendations based on hybrid scores
    top_n = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:n_recommendations]

    # Prepare a list to hold article IDs, estimated ratings, and their tags
    recommended_articles = [(article_id, score) for article_id, score in top_n]

    return recommended_articles

# Generate recommendations
recommendations_user1 = generate_hybrid_recommendations('user_1')
recommendations_user2 = generate_hybrid_recommendations('user_2')

# Print the recommendations
print("user_1 recommendations")
for rec in recommendations_user1:
    print(f"Recommended Article ID: {rec[0]}, Score: {rec[1]}")
print("user_2 recommendations")
for rec in recommendations_user2:
    print(f"Recommended Article ID: {rec[0]}, Score: {rec[1]}")
'''

# Expose generate_hybrid_recommendations function for app.py usage
if __name__ == '__main__':
    logging.info("Recommender module ready for use.")