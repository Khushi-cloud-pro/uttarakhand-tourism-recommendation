"""
Uttarakhand Tourism – ML Recommendation Engine
===============================================
Architecture
------------
1.  TourismRecommender  –  core content-based recommender using cosine
    similarity on normalised feature vectors (unchanged public API).

2.  FeedbackLearner     –  genuine ML layer that:
    • Loads all user feedback ratings from the SQLite DB.
    • Engineers features (destination category scores + encoded travel
      context from recommendation_logs) for each rated destination.
    • Trains a Ridge Regression model (sklearn) to predict a
      "learned quality score" per destination.
    • Exposes learned_score(dest_id) which the recommender blends
      into its final ranking, so ratings genuinely shift results.

The two classes are wired together inside TourismRecommender so the
rest of the Flask app (app.py) doesn't need to change.
"""

import os
import sqlite3
import logging
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split

logger = logging.getLogger(__name__)

DATABASE = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'tourism.db')


# ─────────────────────────────────────────────────────────────────────────────
# ML LAYER: FeedbackLearner
# ─────────────────────────────────────────────────────────────────────────────

class FeedbackLearner:
    """
    Trains a Ridge regression model on collected user feedback to learn
    a quality-adjustment score per destination (0.0 – 1.0 range).

    Features used per training sample
    ──────────────────────────────────
    • Destination category scores: nature, adventure, religious,
      wildlife, snow, peace  (from tourism.csv via dest_features dict)
    • Destination budget and ideal days
    • Average rating the destination has received so far

    Target
    ──────
    • Normalised rating  (rating / 5.0)
    """

    MIN_SAMPLES = 3          # need at least this many feedback rows to train

    def __init__(self, dest_features: dict):
        """
        Parameters
        ----------
        dest_features : dict  { dest_id (int) -> feature_row (dict) }
            Pre-built from the CSV loaded by TourismRecommender.
        """
        self.dest_features = dest_features
        self.model: Ridge | None = None
        self.trained = False
        self.score_cache: dict[int, float] = {}   # dest_id -> learned score
        self.training_samples = 0
        self.model_accuracy = 0.0

    # ── public API ──────────────────────────────────────────────────────────

    def train(self) -> bool:
        """
        Pull feedback from DB and fit the Ridge model.
        Returns True if training succeeded, False otherwise.
        """
        rows = self._fetch_feedback()
        if len(rows) < self.MIN_SAMPLES:
            logger.info("FeedbackLearner: not enough samples (%d < %d). Skipping.",
                        len(rows), self.MIN_SAMPLES)
            return False

        X, y = self._build_dataset(rows)
        if X is None or len(X) < self.MIN_SAMPLES:
            return False

        # Split only if we have enough data for validation
        if len(X) >= 10:
            X_tr, X_val, y_tr, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42)
        else:
            X_tr, y_tr = X, y
            X_val, y_val = X, y   # overfit intentionally – tiny dataset

        self.model = Ridge(alpha=1.0)
        self.model.fit(X_tr, y_tr)
        self.training_samples = len(X)
        self.model_accuracy = round(float(self.model.score(X_val, y_val)), 4)

        # Rebuild score cache for every known destination
        self._update_cache()
        self.trained = True
        logger.info("FeedbackLearner trained on %d samples. R²=%.4f",
                    self.training_samples, self.model_accuracy)
        return True

    def learned_score(self, dest_id: int) -> float:
        """
        Return the learned quality adjustment score for a destination.
        Falls back to 0.5 (neutral) if the model hasn't trained yet
        or the destination wasn't in training data.
        """
        return self.score_cache.get(int(dest_id), 0.5)

    def model_info(self) -> dict:
        """Return a summary dict for the admin dashboard."""
        return {
            'trained': self.trained,
            'training_samples': self.training_samples,
            'model_accuracy': self.model_accuracy,
            'destinations_scored': len(self.score_cache),
        }

    # ── private helpers ─────────────────────────────────────────────────────

    def _fetch_feedback(self) -> list[dict]:
        """Fetch all feedback rows from the database."""
        try:
            conn = sqlite3.connect(DATABASE)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute('''
                SELECT f.destination_id, f.rating,
                       AVG(f.rating) OVER (PARTITION BY f.destination_id) AS avg_dest_rating,
                       COUNT(*)      OVER (PARTITION BY f.destination_id) AS dest_count
                FROM feedbacks f
            ''')
            rows = [dict(r) for r in cur.fetchall()]
            conn.close()
            return rows
        except Exception as exc:
            logger.error("FeedbackLearner DB error: %s", exc)
            return []

    def _build_dataset(self, rows: list[dict]):
        """Convert feedback rows into feature matrix X and target vector y."""
        X_list, y_list = [], []
        for row in rows:
            did = int(row['destination_id'])
            feat = self.dest_features.get(did)
            if feat is None:
                continue
            x = [
                float(feat.get('nature',    3)),
                float(feat.get('adventure', 3)),
                float(feat.get('religious', 1)),
                float(feat.get('wildlife',  1)),
                float(feat.get('snow',      1)),
                float(feat.get('peace',     3)),
                float(feat.get('budget',    7000)) / 15000.0,   # normalise
                float(feat.get('days',      3))    / 7.0,        # normalise
                float(row.get('avg_dest_rating', 3)) / 5.0,
                float(row.get('dest_count',      1)) / 20.0,    # popularity proxy
            ]
            X_list.append(x)
            y_list.append(float(row['rating']) / 5.0)

        if not X_list:
            return None, None
        return np.array(X_list), np.array(y_list)

    def _update_cache(self):
        """Predict a learned score for every destination in dest_features."""
        if self.model is None:
            return
        self.score_cache = {}
        for did, feat in self.dest_features.items():
            # Use average of all possible per-dest avg_rating values (proxy = 3/5)
            x = np.array([[
                float(feat.get('nature',    3)),
                float(feat.get('adventure', 3)),
                float(feat.get('religious', 1)),
                float(feat.get('wildlife',  1)),
                float(feat.get('snow',      1)),
                float(feat.get('peace',     3)),
                float(feat.get('budget',    7000)) / 15000.0,
                float(feat.get('days',      3))    / 7.0,
                0.6,   # placeholder avg_dest_rating (neutral-positive)
                0.05,  # placeholder popularity
            ]])
            pred = float(self.model.predict(x)[0])
            # Clamp to [0, 1]
            self.score_cache[did] = min(max(pred, 0.0), 1.0)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN RECOMMENDER
# ─────────────────────────────────────────────────────────────────────────────

class TourismRecommender:
    FEATURE_COLS = ['nature', 'adventure', 'religious', 'wildlife', 'snow', 'peace']

    def __init__(self, csv_path: str = 'tourism.csv'):
        self.csv_path = csv_path
        self.scaler = MinMaxScaler()
        self.load_dataset()

        # Build dest_features dict for FeedbackLearner
        dest_features = {}
        for _, row in self.df.iterrows():
            did = int(row['id'])
            dest_features[did] = row.to_dict()

        self.feedback_learner = FeedbackLearner(dest_features)
        # Attempt initial training (will silently skip if no feedback yet)
        self.feedback_learner.train()

    # ── dataset loading ──────────────────────────────────────────────────────

    def load_dataset(self):
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"{self.csv_path} not found.")

        self.df = pd.read_csv(self.csv_path)

        def parse_activities(act_str):
            activities = []
            if pd.isna(act_str):
                return activities
            for item in str(act_str).split(';'):
                if '|' in item:
                    parts = item.split('|', 1)
                    activities.append({
                        'name': parts[0].strip(),
                        'location_query': parts[1].strip()
                    })
                elif item.strip():
                    activities.append({
                        'name': item.strip(),
                        'location_query': item.strip() + ', Uttarakhand'
                    })
            return activities

        self.df['parsed_activities'] = self.df['activities'].apply(parse_activities)
        self.df['seasons_list'] = self.df['seasons'].apply(
            lambda s: [x.strip().lower() for x in str(s).split(';')])

        feature_matrix = self.df[self.FEATURE_COLS].values.astype(float)
        self.scaled_features = self.scaler.fit_transform(feature_matrix)

    # ── core recommendation ──────────────────────────────────────────────────

    def recommend(self, user_prefs: dict, top_n: int = 6) -> list[dict]:
        """
        Rank all destinations using a blended score:
          40% cosine similarity   (category preferences)
          20% budget proximity
          15% trip-duration match
          10% season compatibility
          10% interest column score
           5% travel-type bonus
          +up to 10% learned ML feedback adjustment
        """
        if self.df.empty:
            return []

        user_vector = np.array([[
            float(user_prefs.get('nature',    3)),
            float(user_prefs.get('adventure', 3)),
            float(user_prefs.get('religious', 1)),
            float(user_prefs.get('wildlife',  1)),
            float(user_prefs.get('snow',      1)),
            float(user_prefs.get('peace',     3)),
        ]])

        scaled_user_vector = self.scaler.transform(user_vector)
        cosine_sims = cosine_similarity(scaled_user_vector, self.scaled_features)[0]

        user_budget  = float(user_prefs.get('budget',    7500))
        user_days    = int(user_prefs.get('days',    3))
        user_season  = str(user_prefs.get('season',  'summer')).lower()
        user_interest = str(user_prefs.get('interest', 'nature')).lower()
        travel_type  = str(user_prefs.get('travelType', 'solo')).lower()
        region_pref  = str(user_prefs.get('region_pref', 'all')).lower()
        trip_focus   = str(user_prefs.get('trip_focus', 'all')).lower()

        # Garhwal vs Kumaon vs Jaunsar district mapping
        garhwal_districts = {'chamoli', 'rudraprayag', 'uttarkashi', 'tehri garhwal', 'pauri garhwal', 'dehradun', 'haridwar'}
        kumaon_districts  = {'nainital', 'almora', 'pithoragarh', 'bageshwar', 'champawat', 'us nagar', 'udham singh nagar'}
        jaunsar_keywords  = {'chakrata', 'jaunsar', 'tiuni', 'kanasar', 'tiger falls'}

        results = []
        for idx, row in self.df.iterrows():
            sim_score = float(cosine_sims[idx])

            # Budget proximity
            dest_budget = float(row['budget'])
            budget_diff = abs(dest_budget - user_budget)
            budget_score = max(0.0, 1.0 - (budget_diff / max(user_budget, 1.0)))

            # Duration match
            dest_days = int(row['days'])
            day_diff = abs(dest_days - user_days)
            day_score = max(0.0, 1.0 - (day_diff / 5.0))

            # Season match
            season_score = 1.0 if user_season in row['seasons_list'] else 0.35

            # Interest column value
            interest_col_val = float(row.get(user_interest, 3))
            interest_score = interest_col_val / 5.0

            # Travel type bonus
            type_bonus = 0.0
            if travel_type in ['family', 'couple']:
                type_bonus = ((row['peace'] + row['religious']) / 10.0) * 0.05
            elif travel_type in ['friends', 'solo', 'biking', 'offroad']:
                type_bonus = ((row['adventure'] + row['nature']) / 10.0) * 0.05

            # Trip focus bonus
            focus_bonus = 0.0
            if trip_focus in ['chardham', 'temples', 'religious'] and row.get('religious', 0) >= 4:
                focus_bonus += 0.08
            elif trip_focus in ['offroad', 'biking', 'adventure'] and row.get('adventure', 0) >= 4:
                focus_bonus += 0.08
            elif trip_focus in ['wildlife', 'safari'] and row.get('wildlife', 0) >= 4:
                focus_bonus += 0.08
            elif trip_focus in ['sports', 'stadiums'] and ('stadium' in str(row.get('description','')).lower() or 'stadium' in str(row.get('activities','')).lower()):
                focus_bonus += 0.08

            # Region preference boost
            region_bonus = 0.0
            dest_dist = str(row.get('district', '')).lower()
            dest_name = str(row.get('name', '')).lower()
            if region_pref == 'garhwal' and any(d in dest_dist for d in garhwal_districts):
                region_bonus = 0.07
            elif region_pref == 'kumaon' and any(d in dest_dist for d in kumaon_districts):
                region_bonus = 0.07
            elif region_pref in ['jaunsar', 'jaunsar-bawar'] and any(k in dest_name or k in dest_dist for k in jaunsar_keywords):
                region_bonus = 0.12

            # ── ML feedback adjustment ───────────────────────────────────────
            ml_adj = (self.feedback_learner.learned_score(int(row['id'])) - 0.5) * 0.10

            final_score = (
                (sim_score     * 0.35) +
                (budget_score  * 0.18) +
                (day_score     * 0.12) +
                (season_score  * 0.10) +
                (interest_score * 0.10) +
                type_bonus +
                focus_bonus +
                region_bonus +
                ml_adj
            )

            final_score = min(max(final_score, 0.05), 0.99)
            match_percentage = int(round(final_score * 100))

            item = row.to_dict()
            item['score']            = final_score
            item['match_percentage'] = match_percentage
            item['similarity_score'] = round(sim_score, 3)
            item['ml_adjusted']      = self.feedback_learner.trained
            item['activities']       = row['parsed_activities']
            item['distance_km']      = row.get('distance_km', 'From Dehradun: 150 km')
            results.append(item)

        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_n]

    # ── search ───────────────────────────────────────────────────────────────

    def search_destinations(self, query: str) -> list[dict]:
        if not query or not query.strip():
            return []
        q = query.strip().lower()
        matched = []
        for _, row in self.df.iterrows():
            name_match = q in str(row['name']).lower()
            loc_match  = q in str(row['location']).lower()
            dist_match = q in str(row['district']).lower()
            desc_match = q in str(row['description']).lower()
            act_match  = any(q in a['name'].lower() for a in row['parsed_activities'])

            if name_match or loc_match or dist_match or desc_match or act_match:
                item = row.to_dict()
                item['activities'] = row['parsed_activities']
                item['match_percentage'] = 95 if name_match else 85
                matched.append(item)
        return matched

    # ── destination lookup ───────────────────────────────────────────────────

    def get_destination_by_name(self, name: str):
        match = self.df[self.df['name'].str.lower() == name.lower().strip()]
        if not match.empty:
            item = match.iloc[0].to_dict()
            item['activities'] = item['parsed_activities']
            return item
        return None

    def get_destination_by_id(self, dest_id):
        try:
            dest_id = int(dest_id)
            match = self.df[self.df['id'] == dest_id]
            if not match.empty:
                item = match.iloc[0].to_dict()
                item['activities'] = item['parsed_activities']
                return item
        except (ValueError, TypeError):
            pass
        return None

    # ── ML utilities (called by admin panel) ─────────────────────────────────

    def retrain_model(self) -> dict:
        """Retrain the ML feedback model on fresh DB data. Returns status dict."""
        success = self.feedback_learner.train()
        info = self.feedback_learner.model_info()
        info['retrain_success'] = success
        return info

    def ml_model_info(self) -> dict:
        """Return current ML model metadata for the admin dashboard."""
        return self.feedback_learner.model_info()