from flask import Flask, render_template, request, session, jsonify
import random
import time

import logging
# from recommender.recommender import generate_hybrid_recommendations
from recommender.recommend import load_artifacts, generate_hybrid_recommendations, attach_metadata

# load models & data ONCE at startup (global)
svd_model, user_behavior_df, sim_df, articles_df = load_artifacts()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

import firebase_admin
from firebase_admin import credentials, auth, firestore

# Load environment variables if needed
from dotenv import load_dotenv
import mysql.connector
import os

load_dotenv()

# Create MySQL connection in Python
db_connection = mysql.connector.connect(
    host=os.getenv('DB_HOST'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME'),
    port=os.getenv('DB_PORT', 3306)
)

db_cursor = db_connection.cursor(dictionary=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your_secret_key')

# Server-side storage of chat messages
chat_messages = []

# Home route to render the HTML page
@app.route('/')
def home():
    # Assign unique user ID for each session
    if 'user_id' not in session:
        session['user_id'] = f'User{random.randint(1000, 9999)}'
    return render_template('index.html', user_id=session['user_id'])

# Home route to render the HTML page
@app.route('/article')
def article():
    # Assign unique user ID for each session
    return render_template('article.html')

# API to get the latest chat messages
@app.route('/get_messages', methods=['GET'])
def get_messages():
    return jsonify(chat_messages)

# API to send a new message
@app.route('/send_message', methods=['POST'])
def send_message():
    user_message = request.form.get('message')
    user_id = session.get('user_id', 'Anonymous')  # Get user ID from session
    if user_message:
        message_data = {
            'user': user_id,
            'message': user_message,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        chat_messages.append(message_data)
    return '', 204  # Return success but no content

""" NEW CODE """

# Initialize Firebase Admin SDK
cred = credentials.Certificate('firebase/firebase_admin.json')  # Path to your Firebase Admin SDK JSON file
firebase_admin.initialize_app(cred)  # Initialize Firebase Admin SDK with the provided credentials
db = firestore.client()  # Create a Firestore client to interact with Firestore

# sign-in HTML template
@app.route('/signin')
def signin():
    return render_template('signin.html')  # Render and return te sign-in template

# Route to verify Firebase Auth token
@app.route('/verify-token', methods=['POST'])  # Only accepts POST requests
def verify_token():
    id_token = request.json.get('idToken')  # Extract the ID token from the JSON request body
    try:
        decoded_token = auth.verify_id_token(id_token)  # Verify the ID token and decode it
        uid = decoded_token['uid']  # Extract the user ID from the decoded token

        return jsonify({'uid': uid}), 200  # Return the user ID as a JSON response with a 200 status code
    except Exception as e:
        return jsonify({'error': str(e)}), 401  # Return an error message if token verification fails with a 401 status code

# first article HTML template
@app.route('/article1')
def article1():
    return render_template('article1.html')  # Render and return first article template

# second article HTML template
@app.route('/article2')
def article2():
    return render_template('article2.html')  # Render and return second article template

# second article HTML template
@app.route('/articleHome')
def articlehome():
    return render_template('article_home.html')  # Render and return second article template

# Route to handle track-time POST request
@app.route('/track-user', methods=['POST'])
def track_time():
    data = request.get_json()  # Get JSON data from the request body
    user_id = data.get('userId')  # Extract 'userId' from the request data
    article_id = data.get('articleId')  # Extract 'articleId' from the request data
    time_spent = data.get('timeSpent')  # Extract 'timeSpent' from the request data (in seconds)
    last_visited = data.get('lastVisited')  # Extract 'lastVisited' from the request data (timestamp)

    try:
        # Check if the user has already visited the article
        check_query = "SELECT times_clicked FROM BEHAVIOR WHERE user_id = %s AND article_id = %s"
        db_cursor.execute(check_query, (user_id, article_id))
        result = db_cursor.fetchone()

        if result:
            # If the user has visited before, increment times_clicked
            current_times_clicked = result['times_clicked']
            new_times_clicked = current_times_clicked + 1

            update_query = """
                UPDATE BEHAVIOR 
                SET time_spent = time_spent + %s,
                    times_clicked = %s,
                    last_visited = %s
                WHERE user_id = %s AND article_id = %s
            """
            db_cursor.execute(update_query, (time_spent, new_times_clicked, last_visited, user_id, article_id))

        else:
            # If the user has not visited the article before, insert a new record
            insert_query = """
                INSERT INTO BEHAVIOR (user_id, article_id, time_spent, times_clicked, last_visited) 
                VALUES (%s, %s, %s, %s, %s)
            """
            db_cursor.execute(insert_query, (user_id, article_id, time_spent, 1, last_visited))

        db_connection.commit()  # Commit the transaction
        return jsonify({'message': 'Time spent and click count tracked successfully'}), 200
    except Exception as e:
        print(f"Error tracking time spent: {e}")
        return jsonify({'error': str(e)}), 500

# Define the recommendation endpoint
@app.route('/recommend', methods=['GET'])
def recommend():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400

    try:
        top = generate_hybrid_recommendations(
            user_id,
            svd_model,
            user_behavior_df,
            sim_df,
            alpha=0.7,
            n_recommendations=5
        )
        # OPTIONAL: add titles if available
        enriched = attach_metadata(top, articles_df)
        return jsonify(enriched), 200
    except Exception as e:
        logging.error(f"Error generating recommendations: {str(e)}")
        return jsonify({"error": str(e)}), 500



""" END NEW CODE """

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
