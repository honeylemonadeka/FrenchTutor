from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime, timedelta
import json
import os
from collections import defaultdict

app = Flask(__name__)

# ============================================
# DATABASE SETUP
# ============================================
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    # Main results table
    c.execute('''
        CREATE TABLE IF NOT EXISTS exam_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT,
            score INTEGER,
            level TEXT,
            timestamp TEXT,
            session_id TEXT,
            question_answers TEXT,
            weak_areas TEXT
        )
    ''')
    
    # Analytics table for aggregated data
    c.execute('''
        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            total_tests INTEGER,
            avg_score REAL,
            beginner_count INTEGER,
            intermediate_count INTEGER,
            advanced_count INTEGER,
            most_common_weak_area TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# ============================================
# QUESTION BANK
# ============================================
QUESTIONS = [
    {
        "question": "Quel est le pluriel de 'cheval' ?",
        "options": ["A. chevals", "B. chevaux", "C. chevaus", "D. chevalx"],
        "answer": 1,
        "topic": "Vocabulary (plurals)"
    },
    {
        "question": "Complétez : 'Je ______ à la gare.'",
        "options": ["A. vais", "B. va", "C. allons", "D. vas"],
        "answer": 0,
        "topic": "Verb conjugation (aller)"
    },
    {
        "question": "Quelle est la traduction de 'I would like' ?",
        "options": ["A. Je veux", "B. Je voudrais", "C. Je devrais", "D. Je pourrais"],
        "answer": 1,
        "topic": "Expressing desires (conditional)"
    },
    {
        "question": "Le contraire de 'grand' est :",
        "options": ["A. petit", "B. mince", "C. court", "D. étroit"],
        "answer": 0,
        "topic": "Vocabulary (opposites)"
    },
    {
        "question": "Quel temps est utilisé dans 'J'ai mangé' ?",
        "options": ["A. Présent", "B. Passé composé", "C. Imparfait", "D. Futur proche"],
        "answer": 1,
        "topic": "Verb tenses (passé composé)"
    },
    {
        "question": "Choisissez le bon article : '______ livre est intéressant.'",
        "options": ["A. La", "B. Le", "C. Les", "D. Un"],
        "answer": 1,
        "topic": "Articles and gender"
    },
    {
        "question": "Comment dit-on 'sister' en français ?",
        "options": ["A. frère", "B. mère", "C. sœur", "D. tante"],
        "answer": 2,
        "topic": "Vocabulary (family)"
    },
    {
        "question": "Quelle phrase est correcte ?",
        "options": [
            "A. Elle a 30 ans.",
            "B. Elle est 30 ans.",
            "C. Elle fait 30 ans.",
            "D. Elle va 30 ans."
        ],
        "answer": 0,
        "topic": "Expressing age (avoir vs être)"
    },
    {
        "question": "Complétez : 'Nous ______ en France.'",
        "options": ["A. sommes", "B. sont", "C. avons", "D. étions"],
        "answer": 0,
        "topic": "Verb conjugation (être)"
    },
    {
        "question": "Quelle est la couleur du ciel ?",
        "options": ["A. rouge", "B. vert", "C. bleu", "D. jaune"],
        "answer": 2,
        "topic": "Vocabulary (colors)"
    }
]

ANSWER_KEY = [q["answer"] for q in QUESTIONS]

# ============================================
# STUDY PLANS
# ============================================
STUDY_PLANS = {
    "Beginner": {
        "daily": [
            "Practice 15 minutes of Duolingo (French section)",
            "Listen to 'Coffee Break French' podcast (episodes 1-10)",
            "Learn 5 new vocabulary words using Anki flashcards",
            "Watch 1 episode of 'Extra French' (YouTube series for beginners)"
        ],
        "resources": [
            "Duolingo French Course",
            "YouTube: 'Learn French with Alexa' (Beginner playlist)",
            "Book: 'Easy French Step-by-Step' by Myrna Bell Rochester",
            "Website: FrenchPod101 (free trial available)"
        ],
        "grammar_topics": [
            "Present tense of -er verbs",
            "Definite and indefinite articles (le, la, les, un, une, des)",
            "Basic sentence structure (Subject + Verb + Object)",
            "Common irregular verbs (être, avoir, aller, faire)",
            "Negation (ne...pas)"
        ],
        "vocabulary_lists": [
            "Greetings and introductions (bonjour, salut, au revoir)",
            "Family members (père, mère, frère, sœur)",
            "Daily activities (manger, dormir, travailler)",
            "Food and drink (pain, eau, café, vin)",
            "Numbers 1-100"
        ]
    },
    "Intermediate": {
        "daily": [
            "Read one French news article (Le Monde, RFI) with a dictionary",
            "Write 5 sentences using passé composé and imparfait",
            "Listen to 20 minutes of 'InnerFrench' podcast",
            "Practice with 10 flashcards from a B1-level Anki deck"
        ],
        "resources": [
            "Kwiziq French (grammar quizzes)",
            "YouTube: 'Français avec Pierre' (Intermediate)",
            "Book: 'Practice Makes Perfect: Intermediate French Grammar'",
            "Podcast: 'Journal en français facile' (RFI)"
        ],
        "grammar_topics": [
            "Passé composé vs. imparfait (past tenses)",
            "Future tense (futur simple and futur proche)",
            "Direct and indirect object pronouns (me, te, lui, nous, vous, leur)",
            "Relative pronouns (qui, que, dont, lequel)",
            "The conditional mood (je voudrais, j'aimerais)",
            "Prepositions (à, de, pour, avec, sans)"
        ],
        "vocabulary_lists": [
            "Travel and transportation (aéroport, train, voiture)",
            "Work and professions (médecin, professeur, ingénieur)",
            "Health and body (malade, médecin, hôpital)",
            "Opinion and argumentation phrases (à mon avis, je pense que)",
            "Describing emotions (content, triste, fatigué)"
        ]
    },
    "Advanced": {
        "daily": [
            "Watch 20 minutes of French news (France 24, TF1) without subtitles",
            "Write a 200-word opinion piece on a current event",
            "Practice subjunctive with 10 new sentences",
            "Read 3 pages of a French novel or literary text"
        ],
        "resources": [
            "TV5MONDE 'Apprendre le français' (Advanced)",
            "Podcast: 'Le Journal en français facile' (advanced episodes)",
            "Book: 'Grammaire Progressive du Français - Niveau Avancé'",
            "Website: ThoughtCo French Grammar (advanced topics)"
        ],
        "grammar_topics": [
            "Subjunctive mood (présent and passé)",
            "Conditional and past conditional",
            "Advanced relative clauses (dont, duquel, auquel)",
            "Literary tenses (passé simple, plus-que-parfait)",
            "Discourse markers and connectors (cependant, néanmoins, en effet)",
            "Advanced prepositions and their nuances"
        ],
        "vocabulary_lists": [
            "Politics and economics (élection, gouvernement, économie)",
            "Science and technology (ordinateur, internet, recherche)",
            "Arts and literature (peinture, roman, poésie)",
            "Academic writing phrases (en conclusion, par conséquent)",
            "Advanced idiomatic expressions (avoir du chien, tomber dans les pommes)"
        ]
    }
}

# ============================================
# HELPERS
# ============================================
def get_level(score):
    if score <= 3:
        return "Beginner"
    elif score <= 7:
        return "Intermediate"
    else:
        return "Advanced"

def get_weak_areas(user_answers):
    """Identify weak areas based on missed question topics."""
    weak_topics = []
    for i, (user_ans, correct) in enumerate(zip(user_answers, ANSWER_KEY)):
        if user_ans != correct:
            weak_topics.append(QUESTIONS[i]["topic"])
    return list(set(weak_topics))

def get_study_plan(level, weak_areas):
    plan = STUDY_PLANS.get(level, STUDY_PLANS["Beginner"]).copy()
    
    if weak_areas:
        weak_note = "🎯 Focus your extra attention on: " + ", ".join(weak_areas)
        plan["personalized_note"] = weak_note
    else:
        plan["personalized_note"] = "🌟 Excellent work across all areas! Keep advancing with the general plan above."
    
    return plan

def save_result(name, score, level, user_answers, weak_areas, session_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute(
        """INSERT INTO exam_results 
           (user_name, score, level, timestamp, session_id, question_answers, weak_areas) 
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (name, score, level, datetime.now().isoformat(), 
         session_id, json.dumps(user_answers), json.dumps(weak_areas))
    )
    conn.commit()
    conn.close()

# ============================================
# ANALYTICS FUNCTIONS
# ============================================
def generate_analytics():
    """Generate daily analytics from exam results."""
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    today = datetime.now().date().isoformat()
    
    c.execute(
        "SELECT score, level, weak_areas FROM exam_results WHERE date(timestamp) = ?",
        (today,)
    )
    results = c.fetchall()
    
    if not results:
        return
    
    total_tests = len(results)
    scores = [r[0] for r in results]
    avg_score = sum(scores) / len(scores)
    
    level_counts = defaultdict(int)
    weak_area_counts = defaultdict(int)
    
    for _, level, weak_areas_json in results:
        level_counts[level] += 1
        weak_areas = json.loads(weak_areas_json) if weak_areas_json else []
        for area in weak_areas:
            weak_area_counts[area] += 1
    
    most_common_weak = max(weak_area_counts.items(), key=lambda x: x[1])[0] if weak_area_counts else "None"
    
    c.execute(
        """INSERT OR REPLACE INTO analytics 
           (date, total_tests, avg_score, beginner_count, intermediate_count, advanced_count, most_common_weak_area)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (today, total_tests, avg_score, 
         level_counts.get("Beginner", 0), 
         level_counts.get("Intermediate", 0), 
         level_counts.get("Advanced", 0),
         most_common_weak)
    )
    conn.commit()
    conn.close()

# ============================================
# ROUTES
# ============================================
@app.route('/')
def index():
    return render_template('exam.html', questions=QUESTIONS)

@app.route('/exam', methods=['POST'])
def exam():
    import uuid
    session_id = str(uuid.uuid4())
    
    user_name = request.form.get('user_name', 'Anonymous')
    
    # Collect answers
    user_answers = []
    for i in range(len(QUESTIONS)):
        ans = request.form.get(f'q{i}')
        if ans is not None and ans.isdigit():
            user_answers.append(int(ans))
        else:
            user_answers.append(-1)
    
    # Score
    correct_count = sum(1 for ua, ca in zip(user_answers, ANSWER_KEY) if ua == ca)
    
    # Level
    level = get_level(correct_count)
    
    # Weak areas
    weak_areas = get_weak_areas(user_answers)
    
    # Study plan
    study_plan = get_study_plan(level, weak_areas)
    
    # Save result
    save_result(user_name, correct_count, level, user_answers, weak_areas, session_id)
    
    # Generate analytics
    generate_analytics()
    
    return render_template(
        'results.html',
        score=correct_count,
        total=len(QUESTIONS),
        level=level,
        weak_areas=weak_areas,
        study_plan=study_plan,
        user_name=user_name
    )

@app.route('/history')
def history():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT user_name, score, level, timestamp FROM exam_results ORDER BY timestamp DESC LIMIT 50")
    results = c.fetchall()
    conn.close()
    return render_template('history.html', results=results)

@app.route('/clear_history', methods=['POST'])
def clear_history():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("DELETE FROM exam_results")
    c.execute("DELETE FROM analytics")
    conn.commit()
    conn.close()
    return redirect(url_for('history'))

@app.route('/api/stats')
def api_stats():
    """API endpoint for statistics."""
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*), AVG(score), MAX(score), MIN(score) FROM exam_results")
    total, avg_score, max_score, min_score = c.fetchone()
    
    c.execute("SELECT level, COUNT(*) FROM exam_results GROUP BY level")
    level_dist = {level: count for level, count in c.fetchall()}
    
    c.execute("SELECT weak_areas FROM exam_results WHERE weak_areas != '[]'")
    weak_areas_data = c.fetchall()
    weak_counts = defaultdict(int)
    for row in weak_areas_data:
        areas = json.loads(row[0]) if row[0] else []
        for area in areas:
            weak_counts[area] += 1
    
    top_weak_areas = sorted(weak_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    c.execute("SELECT * FROM analytics ORDER BY date DESC LIMIT 7")
    daily_analytics = c.fetchall()
    
    conn.close()
    
    return jsonify({
        'total_tests': total or 0,
        'avg_score': round(avg_score, 2) if avg_score else 0,
        'max_score': max_score or 0,
        'min_score': min_score or 0,
        'level_distribution': level_dist,
        'top_weak_areas': top_weak_areas,
        'daily_analytics': daily_analytics
    })

@app.route('/dashboard')
def dashboard():
    """Analytics dashboard."""
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*), AVG(score) FROM exam_results")
    total_tests, avg_score = c.fetchone()
    
    c.execute("SELECT level, COUNT(*) FROM exam_results GROUP BY level")
    level_data = c.fetchall()
    
    c.execute("SELECT user_name, score, level, timestamp FROM exam_results ORDER BY timestamp DESC LIMIT 10")
    recent_results = c.fetchall()
    
    c.execute("SELECT weak_areas FROM exam_results")
    all_weak = c.fetchall()
    weak_counts = defaultdict(int)
    for row in all_weak:
        if row[0]:
            areas = json.loads(row[0])
            for area in areas:
                weak_counts[area] += 1
    top_weak = sorted(weak_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    conn.close()
    
    return render_template('dashboard.html', 
                         total_tests=total_tests or 0,
                         avg_score=round(avg_score, 2) if avg_score else 0,
                         level_data=level_data,
                         recent_results=recent_results,
                         top_weak=top_weak)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)