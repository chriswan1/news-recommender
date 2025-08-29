// firebase.js
import { initializeApp } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-app.js';
import { getAuth } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-auth.js';
import { getFirestore } from 'https://www.gstatic.com/firebasejs/9.0.0/firebase-firestore.js';

// Firebase configuration details
const firebaseConfig = {
    apiKey: "AIzaSyDPaHN6EdRx9DdV4SAQFHRFDFrMV8UPsfU",
    authDomain: "usaglobal-user-db.firebaseapp.com",
    databaseURL: "https://usaglobal-user-db-default-rtdb.firebaseio.com/",
    projectId: "usaglobal-user-db",
    storageBucket: "usaglobal-user-db.appspot.com",
    messagingSenderId: "459013463832",
    appId: "1:459013463832:web:8ae026c78fd180d713c86d",
    measurementId: "G-JQ3RQ29V53"
};

// Initialize Firebase app
const app = initializeApp(firebaseConfig);
const auth = getAuth(app); // Get authentication instance
const db = getFirestore(app); // Initialize Firestore database

// Export instances
export { app, auth, db };
