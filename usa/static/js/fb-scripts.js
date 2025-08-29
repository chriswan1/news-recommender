// Import Firebase modules needed for the app
import { createUserWithEmailAndPassword, signInWithEmailAndPassword } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-auth.js';
import { doc, setDoc, updateDoc, increment } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-firestore.js';
import { db, auth } from './firebase.js'; // Import Firestore and Auth instances from your custom firebase.js file
import { onAuthStateChanged } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-auth.js';

// Variables to track time spent on articles
let articleStartTime; // Variable to store the start time when the user begins viewing an article
let articleId; // Variable to store the current article's ID

// Handle user sign-up
document.getElementById('signup-form')?.addEventListener('submit', (e) => {
    e.preventDefault(); // Prevent default form submission behavior
    const email = document.getElementById('email').value; // Get the email input value
    const password = document.getElementById('password').value; // Get the password input value

    // Create a new user with email and password
    createUserWithEmailAndPassword(auth, email, password)
        .then((userCredential) => {
            const user = userCredential.user; // Get user information from the response
            console.log("User signed up successfully:", user);
            // Store user details in Firestore under a 'users' collection with the user's UID as the document ID
            return setDoc(doc(db, "users", user.uid), {
                email: user.email,
                password: "spaghetti", // Placeholder for password (should be hashed before storing in real apps)
                createdAt: new Date(), // Store the account creation timestamp
            }).then(() => user); // Continue with the user object
        })
        .then((user) => user.getIdToken()) // Get the ID token for the user
        .then((idToken) => {
            console.log("ID Token retrieved:", idToken);
            // Send ID token to the backend for verification
            return fetch('/verify-token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ idToken }) // Convert the ID token to JSON for transmission
            });
        })
        .then(response => response.json()) // Parse backend response to JSON
        .then(data => {
            console.log("Backend response:", data); // Log the backend response
        })
        .catch((error) => {
            console.error('Error during sign-up or integration:', error.message); // Log any errors that occur
        });
});

// Handle user sign-in
document.getElementById('signin-form')?.addEventListener('submit', (e) => {
    e.preventDefault(); // Prevent default form submission behavior
    const email = document.getElementById('signin-email').value; // Get the email input value
    const password = document.getElementById('signin-password').value; // Get the password input value

    // Sign in the user with email and password
    signInWithEmailAndPassword(auth, email, password)
        .then((userCredential) => {
            const user = userCredential.user; // Get user information from the response
            console.log("User signed in successfully:", user);
            console.log("Current user:", auth.currentUser); // Log the current authenticated user

            // If the user is authenticated
            if (auth.currentUser) {
                const userId = auth.currentUser.uid; // Get the user ID from the authenticated user
                console.log(`User ID: ${userId}`); // Log the user ID
            }
        })
        .catch((error) => {
            console.error('Error during sign-in:', error.message); // Log any errors that occur during sign-in
        });
});

// Function to track time spent on articles using sendBeacon
function trackUserBehavior() {
    if (window.userId) { // Use globally stored user ID from auth
        if (articleStartTime) {
            const timeSpent = Math.floor((Date.now() - articleStartTime) / 1000); // Time in seconds
            const payload = {
                userId: window.userId, // Globally stored user ID
                articleId: articleId,
                timeSpent: timeSpent,
                visitCount: 1,
                lastVisitedAt: new Date().toISOString().slice(0, 19).replace('T', ' ')
            };

            // Use fetch to send the data to the backend
            fetch('/track-user', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(response => response.json())
                .then(data => {
                    console.log('User behavior tracked successfully:', data);
                }).catch(error => {
                    console.error('Error tracking user behavior:', error);
                });
        }
    }
}


// Consolidated DOMContentLoaded event listener
// Ensures scripts execute only after HTML document is fully parsed and loaded
document.addEventListener('DOMContentLoaded', () => {
    const bodyElement = document.body; // Reference the body element
    articleId = bodyElement.getAttribute('data-id'); // Get the article ID from the data attribute in the HTML body tag
    console.log("Loaded user ID:", auth.currentUser); // Log the current authenticated user (can be null if not logged in)
    console.log("Loaded article ID:", articleId); // Log the current article ID

    if (articleId) { // Only set up tracking if on an article page
        articleStartTime = Date.now(); // Start tracking time when the page is loaded
        console.log("Timer started at:", articleStartTime);

        // Stop tracking when the user leaves the article
        window.addEventListener('beforeunload', () => { // beforeunload triggers right before the user leaves the page
            console.log("Before unload event triggered.");
            trackUserBehavior(); // Call the function to track time spent before leaving the page
        });
    }
});

// Set up an auth state observer and get user data
onAuthStateChanged(auth, (user) => {
    if (user) {
        console.log('User is signed in:', user.uid); // Log if the user is signed in
        window.userId = user.uid; // Store userId globally for use in other parts of the script
    } else {
        console.log('No user is signed in.'); // Log if no user is signed in
        window.userId = null; // Clear userId if not signed in
    }
});
