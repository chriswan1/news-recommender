import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from surprise import Reader, Dataset, SVD
import pickle

# Load the MIND news data (articles) with correct column names
news_df = pd.read_csv('inputs/news.tsv', sep='\t', names=['news_id', 'category', 'subcategory', 'title', 'abstract', 'url', 'entity_url', 'content'], header=None)

# Check if the columns are aligned correctly
# print(news_df.head())

# Load the MIND behaviors data (impressions and clicks)
behaviors_df = pd.read_csv('inputs/behaviors.tsv', sep='\t', names=['impression_id', 'user_id', 'time', 'history', 'impressions'])

# Preprocess the behaviors data
# Extract news_ids and click flags (whether the user clicked on the article)
def extract_news_ids(impressions):
    return [imp.split('-')[0] for imp in impressions.split(' ')]

def extract_click_flags(impressions):
    return [int(imp.split('-')[1]) for imp in impressions.split(' ')]

# Apply the extraction to create new columns
behaviors_df['news_id'] = behaviors_df['impressions'].apply(extract_news_ids)
behaviors_df['clicked'] = behaviors_df['impressions'].apply(extract_click_flags)

# Expand the DataFrame by exploding the list of news_ids and clicked values into separate rows
behaviors_df = behaviors_df.explode(['news_id', 'clicked'])

# Prepare the interaction data for collaborative filtering using user_id
interaction_data = behaviors_df[['user_id', 'news_id', 'clicked']]

# Process the news data for Content-Based Filtering (CBF)
# Fill NaN values in title and abstract with empty strings
news_df['title'] = news_df['title'].fillna('')
news_df['abstract'] = news_df['abstract'].fillna('')

# Combine title and abstract to create content feature
news_df['content'] = news_df['title'] + ' ' + news_df['abstract']

# Initialize the TF-IDF Vectorizer
tfidf = TfidfVectorizer(stop_words='english', max_df=0.8, ngram_range=(1, 2))

# Fit and transform the content to get the TF-IDF matrix
tfidf_matrix = tfidf.fit_transform(news_df['content'])

# Compute the cosine similarity matrix for content-based filtering
content_sim_matrix = cosine_similarity(tfidf_matrix)

# Create a mapping of news_id to index in the TF-IDF matrix
news_index = pd.Series(news_df.index, index=news_df['news_id']).drop_duplicates()

# Collaborative Filtering using SVD
# Use the 'clicked' flag as the rating
reader = Reader(rating_scale=(0, 1))
data = Dataset.load_from_df(interaction_data[['user_id', 'news_id', 'clicked']], reader)

# Build the training set and train the SVD model
trainset = data.build_full_trainset()
svd_model = SVD()
svd_model.fit(trainset)

# Combine CBF and CF into a hybrid recommender
def hybrid_recommendations(user_id, interaction_data, svd_model, content_sim_matrix, news_index, top_n=10):
    # Get all articles the user has interacted with
    user_interactions = interaction_data[interaction_data['user_id'] == user_id]
    clicked_articles = user_interactions[user_interactions['clicked'] == 1]['news_id'].values

    # Collaborative Filtering: Predict ratings for all articles using SVD
    all_article_ids = news_df['news_id'].values
    cf_scores = {news_id: svd_model.predict(user_id, news_id).est for news_id in all_article_ids}

    # Content-Based Filtering: Compute the similarity scores for clicked articles
    cbf_scores = {}
    for article in clicked_articles:
        if article in news_index:
            # Get the index of the clicked article
            article_idx = news_index[article]
            # Get similarity scores for this article
            sim_scores = content_sim_matrix[article_idx]
            # Update the CBF scores for each article based on its similarity
            for i, score in enumerate(sim_scores):
                news_id = news_df['news_id'].iloc[i]
                if news_id not in cbf_scores:
                    cbf_scores[news_id] = 0
                cbf_scores[news_id] += score

    # Normalize CBF scores to match the scale of collaborative filtering (0 to 1)
    max_cbf_score = max(cbf_scores.values()) if cbf_scores else 1
    cbf_scores = {k: v / max_cbf_score for k, v in cbf_scores.items()}

    # Combine CF and CBF scores (hybrid)
    final_scores = {}
    for news_id in all_article_ids:
        cf_score = cf_scores.get(news_id, 0)
        cbf_score = cbf_scores.get(news_id, 0)
        # Combine the two scores - may need to update the weights
        final_scores[news_id] = 0.5 * cf_score + 0.5 * cbf_score

    # Sort the articles by the final score and return the top N recommendations
    recommended_articles = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
    recommended_news_ids = [x[0] for x in recommended_articles]
    
    # Return the top N recommended articles with their titles
    return news_df[news_df['news_id'].isin(recommended_news_ids)][['news_id', 'title']]

# # For testing:
# # Get top 10 recommendations for a user_id
user_id = 'U13740'  # Replace with a valid user_id
top_recommendations = hybrid_recommendations(user_id, interaction_data, svd_model, content_sim_matrix, news_index)
print(top_recommendations)

# Save the pre-trained models
# Save the trained SVD model (collaborative filtering)
with open('models/pretrained_svd_model.pkl', 'wb') as f:
    pickle.dump(svd_model, f)