from model import TourismRecommender, FeedbackLearner
import os

r = TourismRecommender('tourism.csv')

checks = {
    "model.py imports OK":             True,
    "30 destinations loaded":          len(r.df) == 30,
    "FeedbackLearner wired in":        hasattr(r, 'feedback_learner'),
    "retrain_model() exists":          callable(getattr(r, 'retrain_model', None)),
    "ml_model_info() exists":          callable(getattr(r, 'ml_model_info', None)),
    "recommend() works":               len(r.recommend({'budget':7000,'days':3,'travelType':'solo','season':'summer','interest':'nature','nature':4,'adventure':3,'snow':2,'religious':2,'wildlife':1,'peace':3}, top_n=3)) == 3,
    "search_destinations() works":     len(r.search_destinations('Kedarnath')) > 0,
    "get_destination_by_id() works":   r.get_destination_by_id(13) is not None,  # Haridwar (new)
    "get_destination_by_id(30) works": r.get_destination_by_id(30) is not None,  # Ramgarh (last new)
}

all_pass = True
for name, result in checks.items():
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    print(f"[{status}] {name}")

print()

# Check app.py routes exist
import ast, sys
with open('app.py', 'r', encoding='utf-8') as f:
    src = f.read()

route_checks = {
    "/admin/user/delete":        "/admin/user/delete" in src,
    "/admin/user/ban":           "/admin/user/ban" in src,
    "/admin/user/promote":       "/admin/user/promote" in src,
    "/admin/user/reset-password":"/admin/user/reset-password" in src,
    "/admin/feedback/delete":    "/admin/feedback/delete" in src,
    "/admin/ml/retrain":         "/admin/ml/retrain" in src,
    "/admin/analytics/reset":    "/admin/analytics/reset" in src,
    "admin_required decorator":  "def admin_required" in src,
    "is_banned check in login":  "is_banned" in src,
    "retrain after feedback":    "recommender.retrain_model()" in src,
}

for name, result in route_checks.items():
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    print(f"[{status}] app.py: {name}")

print()

# Check CSS fix
with open('static/style.css', 'r', encoding='utf-8') as f:
    css = f.read()

css_checks = {
    ":root block properly closed": ":root {\n    --primary-color" in css and "}\n\n*, *::before" in css,
    "overflow-x: hidden on html":  "html {" in css and "overflow-x: hidden" in css,
    "body overflow-x hidden":       "overflow-x: hidden" in css,
}
for name, result in css_checks.items():
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    print(f"[{status}] CSS: {name}")

print()

# Check admin.html
with open('templates/admin.html', 'r', encoding='utf-8') as f:
    html = f.read()

html_checks = {
    "Sidebar navigation":              "class=\"sidebar\"" in html,
    "Tab: User Management":            "tab-users" in html,
    "Tab: Feedbacks":                  "tab-feedbacks" in html,
    "Tab: Logs":                       "tab-logs" in html,
    "Tab: ML Model":                   "tab-ml" in html,
    "Tab: Destination Stats":          "tab-destinations" in html,
    "Ban/Unban button":                "admin_ban_user" in html,
    "Delete user button":              "admin_delete_user" in html,
    "Promote/Demote button":           "admin_promote_user" in html,
    "Reset password modal":            "resetPwdModal" in html,
    "Delete feedback button":          "admin_delete_feedback" in html,
    "ML retrain button":               "admin_retrain_ml" in html,
    "ML status badge":                 "ml-status-badge" in html,
    "Analytics reset button":          "admin_reset_analytics" in html,
    "overflow-x hidden on html+body":  "overflow-x: hidden" in html,
}
for name, result in html_checks.items():
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    print(f"[{status}] admin.html: {name}")

print()
print("=" * 48)
print("ALL CHECKS PASSED" if all_pass else "SOME CHECKS FAILED — review above")
