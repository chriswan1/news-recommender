### Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd "Tomorrow's AI"
   ```

2. **Set up environment variables:**
   ```bash
   # Copy the example environment file
   cp env.example .env
   
   # Edit .env with your actual values
   nano .env
   ```

3. **Install dependencies:**
   ```bash
   # Install Node.js dependencies
   npm install
   
   # Install Python dependencies
   pip install -r usa/requirements.txt
   ```

4. **Set up Firebase:**
   - Create a Firebase project
   - Download your service account key
   - Save it as `usa/firebase/firebase_admin.json` (this file is gitignored)

5. **Configure database:**
   - Set up your MySQL database
   - Update the database credentials in your `.env` file

### Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# Database Configuration
DB_HOST=localhost
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=your_database_name
DB_PORT=3306

# Flask Configuration
SECRET_KEY=your_secret_key_here
FLASK_ENV=development
FLASK_DEBUG=True

# Firebase Configuration
FIREBASE_PROJECT_ID=your_firebase_project_id
FIREBASE_PRIVATE_KEY_ID=your_private_key_id
FIREBASE_PRIVATE_KEY=your_private_key
FIREBASE_CLIENT_EMAIL=your_client_email
FIREBASE_CLIENT_ID=your_client_id
```

### Running the Application

```bash
# Navigate to the USA directory
cd usa

# Run the Flask application
python app.py
```

### Security Checklist

- [ ] Firebase credentials are not committed to git
- [ ] Environment variables are properly set
- [ ] Database credentials are secure
- [ ] API keys are not hardcoded
- [ ] Large data files are excluded from version control
- [ ] Dependencies are properly managed

### File Structure

```
Tomorrow's AI/
├── .gitignore          # Git ignore rules
├── env.example         # Example environment variables
├── README.md           # This file
├── package.json        # Node.js dependencies
├── scraper.py          # Web scraper
└── usa/               # Main application
    ├── app.py         # Flask application
    ├── firebase/      # Firebase configuration (gitignored)
    ├── recommender/   # Recommendation system
    ├── templates/     # HTML templates
    ├── static/        # Static files
    └── requirements.txt # Python dependencies
```

### Contributing

1. Never commit sensitive files
2. Always use environment variables for configuration
3. Keep data files out of version control
4. Update this README when adding new dependencies or configuration
