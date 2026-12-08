# Uttarakhand Tourism Recommendation System Using Machine Learning

**Course / Level**: Bachelor of Computer Applications (BCA) - 3rd Year Final Project  
**Domain**: Web Development & Applied Machine Learning  
**Dataset**: Curated Uttarakhand Tourism Dataset (`tourism.csv`)  

---

## 1. Project Overview & Architecture

This project is an end-to-end web-based travel recommendation platform tailored specifically to **Uttarakhand (Devbhoomi)**. It assists tourists in discovering the most suitable destinations based on multidimensional constraints and personal interest ratings, utilizing standard Machine Learning algorithms implemented in Python Scikit-Learn.

### Exact End-to-End Pipeline
```
User Preference 
       ↓
Preprocessing & Feature Scaling (MinMaxScaler)
       ↓
Cosine Similarity Calculation
       ↓
Multi-Attribute Weighted Scoring
       ↓
Ranking & Top-N Selection
       ↓
Destination Details & Precise Activity Locations (Google Maps)
       ↓
Personalized Day-by-Day Itinerary
       ↓
Feedback Loop (Ratings & Reviews Stored in SQLite)
```

---

## 2. Directory Structure

```
Uttarakhand-Tourism-ML/
│
├── app.py              # Flask Backend with Authentication, Admin Panel, Analytics & Routes
├── tourism.csv         # Verified Uttarakhand Destination Dataset with Activity Geocodes
├── model.py            # Machine Learning Engine: Scaling, Cosine Similarity & Ranking
├── requirements.txt    # Python Project Dependencies
│
├── templates/
│   ├── index.html      # Home Landing Page with User Preference Form & ML Overview
│   ├── result.html     # Top ML Recommendations with Match % & Direct Activity Maps
│   ├── details.html    # Full Destination Details, Itinerary & Feedback Submission
│   ├── login.html      # User / Admin Login (Uttarakhand Mountain Backdrop)
│   ├── register.html   # User Registration (Uttarakhand Mountain Backdrop)
│   └── admin.html      # Admin Live Dashboard (Active, Offline, Exits & Logs)
│
├── static/
│   ├── style.css       # Responsive Modern Styling (Bootstrap 5 + Custom Theme)
│   └── images/         # Static Visual Assets
│
└── README.md           # Project Documentation & Viva Guide
```

---

## 3. Machine Learning Methodology

1. **User Preference Vector**:
   - `[nature, adventure, religious, wildlife, snow, peace]` (ratings 1 to 5)
2. **Feature Scaling (MinMaxScaler)**:
   - Normalizes feature attributes to a uniform scale between 0 and 1.
3. **Cosine Similarity Calculation**:
   - Measures the cosine angle between the user preference vector and destination vectors in multi-dimensional space.
4. **Hybrid Multi-Attribute Weighted Ranking**:
   - Final Score = (0.40 * Cosine Similarity) + (0.20 * Budget Score) + (0.15 * Duration Score) + (0.10 * Season Score) + (0.10 * Interest Bonus) + Travel Type Adjustment
5. **Ranking**:
   - Destinations are ranked in descending order, displaying Top-6 matches with percentage match score.

---

## 4. Key Highlights & Requirements Fulfilled

- **Authentic Uttarakhand Imagery**:
  - Replaced arbitrary images with verified high-resolution photographs of Uttarakhand (Kedarnath, Badrinath, Auli, Rishikesh, Chopta, Valley of Flowers, Nainital, etc.).
- **Popular Activities with Location Pin Icons (📍)**:
  - Each activity in the recommendation cards and details view includes a direct Google Maps link pinpointing the exact spot (e.g. *Shivpuri Rafting Point, Rishikesh*, *Auli Ski Slopes*, *Tungnath Temple Trek, Chopta*).
- **User Authentication**:
  - Secure Registration and Login with password hashing (`Werkzeug generate_password_hash`).
  - Scenic Uttarakhand background for both Login and Register pages.
- **Admin Dashboard**:
  - **Live User Metrics**: Total Registered Users, Active (Online) Users, Offline Users, and Count of Users Who Left the Site.
  - Heartbeat polling (`/api/heartbeat`) and exit beacon (`/api/user-left`).
  - View user directory, recommendation request history, and customer reviews.

---

## 5. Default Credentials

- **Admin Account**:
  - Username: `admin`
  - Password: `admin123`
- **Demo User Account**:
  - Username: `tourist`
  - Password: `tourist123`

---

## 6. How to Run the Project

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Start Flask Server**:
   ```bash
   python app.py
   ```
3. **Open in Browser**:
   - Main Site: `http://127.0.0.1:5000/`
   - Admin Dashboard: `http://127.0.0.1:5000/admin`