"""
Flask Backend for Mood-to-Chai / Snack Recommender

Routes:
  /          → Main quiz page
  /api/recommend → POST: submit answers, get recommendation
  /api/leaderboard → GET: top campus cravings
  /api/stats  → GET: quiz stats
  /api/log    → POST: log a craving result
"""

from flask import Flask, render_template, request, jsonify
from tree import DecisionTree, TreeNode
from database import init_db, log_craving, get_leaderboard, get_total_count, get_mood_distribution

app = Flask(__name__)

# ============================================================
# BUILD THE DECISION TREE — Pure DSA, built from scratch
# ============================================================

def build_decision_tree() -> DecisionTree:
    """
    Constructs the full binary decision tree for the Mood-to-Coffee quiz.
    
    Tree structure (8 paths → 8 unique food combos):
    
                         ❓ Are you debugging at 2 AM?
                        /                           \\
                   YES /                             \\ NO
                    /                                 \\
              ❓ Hungry?                          ❓ Is it a chill day?
              /     \\                            /            \\
          YES /       \\ NO                  YES /              \\ NO
            /         \\                    /                  \\
        ❓ Spicy?    🍝 Maggi             ❓ Thirsty?        🧋 Bubble Tea
        /   \\        (Cold Coffee +     /     \\              (Chill Day Special)
      YES     NO                   YES       NO
       /       \\                   /           \\
    🌶️ Samosa  🥟 Momos         ☕ Cutting     🧊 Cold Brew
    (Chai)    (Masala Chai)      Chai          (Iced)
    
    Each path from root → leaf is a unique personality → food combo.
    """

    # Level 2 (leaves) — bottom of tree
    node_samosa_chai = TreeNode(food="🌶️ Spicy Samosa + Cutting Chai")
    node_momos_masala = TreeNode(food="🥟 Masala Momos + Masala Chai")
    node_maggi_coffee = TreeNode(food="🍝 Maggi + Cold Coffee")
    node_bubble_tea = TreeNode(food="🧋 Bubble Tea + Biscuit (Chill Day Special)")

    # Level 1
    node_spicy = TreeNode(question="Are you craving something spicy?")
    node_spicy.add_left(node_samosa_chai)    # Yes → spicy
    node_spicy.add_right(node_momos_masala)  # No → non-spicy

    node_thirsty = TreeNode(question="Are you feeling thirsty?")
    node_thirsty.add_left(TreeNode(food="☕ Cutting Chai + Bhaji"))
    node_thirsty.add_right(TreeNode(food="🧊 Cold Brew + Paratha"))

    # Level 0 (root)
    root = TreeNode(question="🌙 Are you debugging at 2 AM?")
    root.add_left(node_spicy)        # Yes → hungry night owl
    root.add_right(node_thirsty)     # No → chill daytime mode

    return DecisionTree(root)


# Build the tree once at startup
decision_tree = build_decision_tree()


# ============================================================
# QUIZ QUESTIONS DEFINITION
# ============================================================

QUIZ_QUESTIONS = [
    {
        "id": 1,
        "question": "🌙 Are you debugging at 2 AM?",
        "yes_next": 2,
        "no_next": 3,
    },
    {
        "id": 2,
        "question": "🍽️ Are you actually hungry?",
        "yes_next": 4,
        "no_next": None,  # Leaf → fallback
    },
    {
        "id": 3,
        "question": "☀️ Is it a chill, lazy day?",
        "yes_next": None,  # Leaf → chill combo
        "no_next": 5,
    },
    {
        "id": 4,
        "question": "🌶️ Do you want something spicy?",
        "yes_next": None,  # Leaf → samosa chai
        "no_next": None,   # Leaf → momos masala chai
    },
    {
        "id": 5,
        "question": "💧 Are you feeling thirsty?",
        "yes_next": None,  # Leaf → cutting chai
        "no_next": None,   # Leaf → cold brew
    },
]

# Map leaf answers to food combos
LEAF_COMBOS = {
    # Path: Q1=Yes, Q2=No → Momos
    (True, False): "🥟 Masala Momos + Masala Chai",
    # Path: Q1=Yes, Q2=Yes, Q3=Yes → Samosa Chai
    (True, True, True): "🌶️ Spicy Samosa + Cutting Chai",
    # Path: Q1=Yes, Q2=Yes, Q3=No → Cold Coffee + Maggi
    (True, True, False): "🍝 Maggi + Cold Coffee",
    # Path: Q1=No, Q2=Yes (chill day) → Bubble Tea
    (False, None): "🧋 Bubble Tea + Biscuit (Chill Day Special)",
    # Path: Q1=No, Q2=No, Q3=Yes → Cutting Chai
    (False, False, True): "☕ Cutting Chai + Bhaji",
    # Path: Q1=No, Q2=No, Q3=No → Cold Brew
    (False, False, False): "🧊 Cold Brew + Paratha",
}


def get_answer_key(answers: list) -> tuple:
    """
    Convert a list of boolean answers into a lookup key for LEAF_COMBOS.
    
    Handles variable-length paths through the tree.
    """
    if len(answers) == 0:
        return (False, None)  # Default chill combo
    
    if answers[0]:  # Q1 = Yes (debugging at 2 AM)
        if len(answers) >= 2:
            if answers[1]:  # Q2 = Yes (hungry)
                if len(answers) >= 3 and answers[2] is not None:
                    return (True, True, answers[2])  # Q3 = spicy?
                return (True, True, False)
            else:  # Q2 = No (not hungry)
                return (True, False)
    
    # Q1 = No (not debugging at 2 AM)
    if len(answers) >= 2:
        if not answers[1]:  # Q2 = No (not chill day)
            if len(answers) >= 3 and answers[2] is not None:
                return (False, False, answers[2])
            return (False, False, False)
        return (False, None)  # Q2 = Yes → chill day
    
    return (False, None)


def get_recommendation(answers: list) -> str:
    """
    Get a food recommendation based on quiz answers.
    
    Uses the decision tree's recommend method (DSA).
    Also cross-references with LEAF_COMBOS for the full combo name.
    """
    # Use the tree's navigation
    bool_answers = ["yes" if a else "no" for a in answers]
    tree_result = decision_tree.recommend(bool_answers)
    
    # Get the mapped combo
    key = get_answer_key(answers)
    combo = LEAF_COMBOS.get(key, tree_result)
    
    return combo


def get_mood_from_answers(answers: list) -> str:
    """Determine the mood category from answers."""
    if not answers or not answers[0]:
        return "Chill / Lazy"
    if len(answers) <= 2 and not answers[1]:
        return "Not Hungry Night Owl"
    return "Hungry Night Owl"


# ============================================================
# ROUTES
# ============================================================

@app.route("/")
def index():
    """Serve the main quiz page."""
    all_combos = decision_tree.get_all_combos()
    return render_template("index.html", 
                           questions=QUIZ_QUESTIONS,
                           all_combos=all_combos)


@app.route("/api/recommend", methods=["POST"])
def recommend():
    """
    Handle quiz submission.
    
    Expects JSON: { "answers": [true/false, ...], "mood": "string" }
    Returns JSON: { "combo": "food recommendation", "path": [...] }
    """
    data = request.get_json()
    answers = data.get("answers", [])
    mood = data.get("mood", get_mood_from_answers(answers))
    
    combo = get_recommendation(answers)
    
    # Log to database
    log_craving(combo, mood)
    
    return jsonify({
        "combo": combo,
        "path": [QUIZ_QUESTIONS[i]["question"] for i in range(len(answers)) if i < len(QUIZ_QUESTIONS)],
        "answers": ["Yes" if a else "No" for a in answers],
        "mood": mood,
        "total_cravings": get_total_count()
    })


@app.route("/api/leaderboard", methods=["GET"])
def leaderboard():
    """Return the top cravings leaderboard."""
    limit = request.args.get("limit", 10, type=int)
    data = get_leaderboard(limit)
    return jsonify(data)


@app.route("/api/stats", methods=["GET"])
def stats():
    """Return overall quiz statistics."""
    return jsonify({
        "total_cravings": get_total_count(),
        "mood_distribution": get_mood_distribution(),
        "tree_height": decision_tree.tree_height(),
        "possible_combos": len(decision_tree.get_all_combos())
    })


@app.route("/api/log", methods=["POST"])
def log():
    """Manually log a craving (for testing or manual entry)."""
    data = request.get_json()
    log_craving(
        combo=data.get("combo", "Unknown"),
        mood=data.get("mood", "unknown"),
        campus=data.get("campus", "General")
    )
    return jsonify({"status": "logged", "combo": data.get("combo")})


if __name__ == "__main__":
    init_db()  # Initialize the database on startup
    print("🍵 Mood-to-Coffee Recommender starting...")
    print(f"🌳 Decision tree height: {decision_tree.tree_height()}")
    print(f"🍽️ Possible combos: {len(decision_tree.get_all_combos())}")
    print("📊 Leaderboard: http://localhost:8000/api/leaderboard")
    app.run(debug=True, port=8000)