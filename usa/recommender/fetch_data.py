import mysql.connector
import pandas as pd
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

# Define an empty list to store user article data
data = []

# Query to fetch data from the MySQL database
# Modify the query as per your table and column structure
query = "SELECT * FROM BEHAVIOR"
db_cursor.execute(query)

# Fetch all rows from the result
rows = db_cursor.fetchall()

# Loop through the rows and append them to the data list
for row in rows:
    data.append({
        'user_id': row.get('user_id'),
        'article_id': row.get('article_id'),
        'time_spent': row.get('time_spent', 0),  # Default to 0 if time_spent not present
        'times_clicked': row.get('times_clicked', 0),  # Default to 0 if times_clicked not present
        'last_visited': row.get('last_visited', 'N/A')  # Default to 'N/A' if last_visited not present
    })

# Convert the list to a DataFrame
df = pd.DataFrame(data)

# Reorder the columns for better clarity (adjust as per your table structure)
df = df[['user_id', 'article_id', 'time_spent', 'times_clicked', 'last_visited']]

# Display the DataFrame
print(df)

# Save the DataFrame to a CSV file
df.to_csv('inputs/input_user_data.csv', index=False)

# Close the cursor and connection
db_cursor.close()
db_connection.close()
