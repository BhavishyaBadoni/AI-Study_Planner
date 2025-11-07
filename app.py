"""
StudyMate - AI-Powered Study Planner
Main Flask Application
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_file
from datetime import datetime, timedelta
import sqlite3
import json
import random
from functools import wraps
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
import io

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# Database initialization
def init_db():
    """Initialize SQLite database with all required tables"""
    conn = sqlite3.connect('studymate.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Subjects table
    c.execute('''CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT NOT NULL,
        difficulty TEXT,
        exam_date DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    
    # Chapters table
    c.execute('''CREATE TABLE IF NOT EXISTS chapters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER,
        name TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
    )''')
    
    # Study tasks table
    c.execute('''CREATE TABLE IF NOT EXISTS study_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject_id INTEGER,
        chapter_id INTEGER,
        title TEXT NOT NULL,
        date DATE NOT NULL,
        duration INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (subject_id) REFERENCES subjects(id),
        FOREIGN KEY (chapter_id) REFERENCES chapters(id)
    )''')
    
    # Tests table
    c.execute('''CREATE TABLE IF NOT EXISTS tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject_id INTEGER,
        test_date DATE NOT NULL,
        score INTEGER,
        total_questions INTEGER,
        status TEXT DEFAULT 'scheduled',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
    )''')
    
    # Progress tracking table
    c.execute('''CREATE TABLE IF NOT EXISTS progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date DATE NOT NULL,
        tasks_completed INTEGER DEFAULT 0,
        tasks_total INTEGER DEFAULT 0,
        study_hours REAL DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# Motivational quotes
QUOTES = [
    "Success is the sum of small efforts repeated day in and day out.",
    "The expert in anything was once a beginner.",
    "Study while others are sleeping; work while others are loafing.",
    "Education is the passport to the future.",
    "The beautiful thing about learning is that no one can take it away from you.",
    "Don't watch the clock; do what it does. Keep going.",
    "Your limitation—it's only your imagination.",
    "Push yourself, because no one else is going to do it for you.",
    "Great things never come from comfort zones.",
    "Dream it. Wish it. Do it."
]

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Helper function to get database connection
def get_db():
    conn = sqlite3.connect('studymate.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    """Home page - redirects to login or dashboard"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                          (username, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', 
                        (username, password))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.close()
            return render_template('register.html', error='Username already exists')
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard showing stats and overview"""
    user_id = session['user_id']
    conn = get_db()
    
    # Get today's date
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())
    
    # Calculate streak (consecutive days with completed tasks)
    streak = 0
    check_date = today - timedelta(days=1)
    for _ in range(30):  # Check last 30 days
        progress = conn.execute('''
            SELECT tasks_completed FROM progress 
            WHERE user_id = ? AND date = ?
        ''', (user_id, check_date)).fetchone()
        
        if progress and progress['tasks_completed'] > 0:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    
    # Get weekly progress
    weekly_progress = conn.execute('''
        SELECT 
            COALESCE(SUM(tasks_completed), 0) as completed,
            COALESCE(SUM(tasks_total), 0) as total,
            COALESCE(SUM(study_hours), 0) as hours
        FROM progress 
        WHERE user_id = ? AND date >= ?
    ''', (user_id, week_start)).fetchone()
    
    # Get today's tasks
    today_tasks = conn.execute('''
        SELECT st.*, s.name as subject_name, c.name as chapter_name
        FROM study_tasks st
        JOIN subjects s ON st.subject_id = s.id
        LEFT JOIN chapters c ON st.chapter_id = c.id
        WHERE st.user_id = ? AND st.date = ?
        ORDER BY st.status, st.created_at
    ''', (user_id, today)).fetchall()
    
    # Get upcoming tests
    upcoming_tests = conn.execute('''
        SELECT t.*, s.name as subject_name
        FROM tests t
        JOIN subjects s ON t.subject_id = s.id
        WHERE t.user_id = ? AND t.test_date >= ? AND t.status = 'scheduled'
        ORDER BY t.test_date
        LIMIT 5
    ''', (user_id, today)).fetchall()
    
    # Get recent test scores
    recent_tests = conn.execute('''
        SELECT t.*, s.name as subject_name
        FROM tests t
        JOIN subjects s ON t.subject_id = s.id
        WHERE t.user_id = ? AND t.status = 'completed'
        ORDER BY t.test_date DESC
        LIMIT 5
    ''', (user_id,)).fetchall()
    
    # Get subjects count
    subjects_count = conn.execute('''
        SELECT COUNT(*) as count FROM subjects WHERE user_id = ?
    ''', (user_id,)).fetchone()['count']
    
    conn.close()
    
    # Calculate completion percentage
    completion_percentage = 0
    if weekly_progress['total'] > 0:
        completion_percentage = (weekly_progress['completed'] / weekly_progress['total']) * 100
    
    # Random motivational quote
    quote = random.choice(QUOTES)
    
    return render_template('dashboard.html',
                         streak=streak,
                         completion_percentage=round(completion_percentage, 1),
                         weekly_hours=round(weekly_progress['hours'], 1),
                         subjects_count=subjects_count,
                         today_tasks=today_tasks,
                         upcoming_tests=upcoming_tests,
                         recent_tests=recent_tests,
                         quote=quote)

@app.route('/subjects')
@login_required
def subjects():
    """View and manage subjects"""
    user_id = session['user_id']
    conn = get_db()
    
    subjects_list = conn.execute('''
        SELECT s.*, 
               COUNT(DISTINCT c.id) as total_chapters,
               COUNT(DISTINCT CASE WHEN c.status = 'completed' THEN c.id END) as completed_chapters
        FROM subjects s
        LEFT JOIN chapters c ON s.id = c.subject_id
        WHERE s.user_id = ?
        GROUP BY s.id
        ORDER BY s.exam_date
    ''', (user_id,)).fetchall()
    
    conn.close()
    
    return render_template('subjects.html', subjects=subjects_list)

@app.route('/subjects/add', methods=['POST'])
@login_required
def add_subject():
    """Add a new subject"""
    user_id = session['user_id']
    name = request.form.get('name')
    difficulty = request.form.get('difficulty')
    exam_date = request.form.get('exam_date')
    chapters = request.form.get('chapters', '')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Insert subject
    cursor.execute('''
        INSERT INTO subjects (user_id, name, difficulty, exam_date)
        VALUES (?, ?, ?, ?)
    ''', (user_id, name, difficulty, exam_date))
    subject_id = cursor.lastrowid
    
    # Insert chapters
    if chapters:
        chapter_list = [ch.strip() for ch in chapters.split(',') if ch.strip()]
        for chapter_name in chapter_list:
            cursor.execute('''
                INSERT INTO chapters (subject_id, name)
                VALUES (?, ?)
            ''', (subject_id, chapter_name))
    
    conn.commit()
    conn.close()
    
    # Generate study plan for this subject
    generate_study_plan(user_id)
    
    return redirect(url_for('subjects'))

@app.route('/subjects/<int:subject_id>/delete', methods=['POST'])
@login_required
def delete_subject(subject_id):
    """Delete a subject and its related data"""
    user_id = session['user_id']
    conn = get_db()
    
    # Verify ownership
    subject = conn.execute('SELECT * FROM subjects WHERE id = ? AND user_id = ?', 
                          (subject_id, user_id)).fetchone()
    
    if subject:
        conn.execute('DELETE FROM chapters WHERE subject_id = ?', (subject_id,))
        conn.execute('DELETE FROM study_tasks WHERE subject_id = ?', (subject_id,))
        conn.execute('DELETE FROM tests WHERE subject_id = ?', (subject_id,))
        conn.execute('DELETE FROM subjects WHERE id = ?', (subject_id,))
        conn.commit()
    
    conn.close()
    return redirect(url_for('subjects'))

@app.route('/calendar')
@login_required
def calendar():
    """Calendar view with FullCalendar.js"""
    return render_template('calendar.html')

@app.route('/api/calendar-events')
@login_required
def calendar_events():
    """API endpoint to get calendar events"""
    user_id = session['user_id']
    conn = get_db()
    
    # Get study tasks
    tasks = conn.execute('''
        SELECT st.*, s.name as subject_name
        FROM study_tasks st
        JOIN subjects s ON st.subject_id = s.id
        WHERE st.user_id = ?
    ''', (user_id,)).fetchall()
    
    # Get tests
    tests = conn.execute('''
        SELECT t.*, s.name as subject_name
        FROM tests t
        JOIN subjects s ON t.subject_id = s.id
        WHERE t.user_id = ?
    ''', (user_id,)).fetchall()
    
    conn.close()
    
    events = []
    
    # Add study tasks to events
    for task in tasks:
        color = '#28a745' if task['status'] == 'completed' else '#007bff'
        events.append({
            'id': f"task-{task['id']}",
            'title': f"{task['subject_name']}: {task['title']}",
            'start': task['date'],
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'type': 'task',
                'task_id': task['id'],
                'status': task['status']
            }
        })
    
    # Add tests to events
    for test in tests:
        color = '#28a745' if test['status'] == 'completed' else '#dc3545'
        events.append({
            'id': f"test-{test['id']}",
            'title': f"Test: {test['subject_name']}",
            'start': test['test_date'],
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'type': 'test',
                'test_id': test['id'],
                'status': test['status']
            }
        })
    
    return jsonify(events)

@app.route('/api/task/<int:task_id>/toggle', methods=['POST'])
@login_required
def toggle_task(task_id):
    """Toggle task completion status"""
    user_id = session['user_id']
    conn = get_db()
    
    task = conn.execute('''
        SELECT * FROM study_tasks WHERE id = ? AND user_id = ?
    ''', (task_id, user_id)).fetchone()
    
    if task:
        new_status = 'completed' if task['status'] == 'pending' else 'pending'
        conn.execute('''
            UPDATE study_tasks SET status = ? WHERE id = ?
        ''', (new_status, task_id))
        conn.commit()
        
        # Update daily progress
        update_daily_progress(user_id, task['date'])
    
    conn.close()
    return jsonify({'success': True, 'status': new_status})

@app.route('/tests')
@login_required
def tests():
    """View all tests"""
    user_id = session['user_id']
    conn = get_db()
    
    all_tests = conn.execute('''
        SELECT t.*, s.name as subject_name
        FROM tests t
        JOIN subjects s ON t.subject_id = s.id
        WHERE t.user_id = ?
        ORDER BY t.test_date DESC
    ''', (user_id,)).fetchall()
    
    conn.close()
    
    return render_template('tests.html', tests=all_tests)

@app.route('/tests/<int:test_id>/take')
@login_required
def take_test(test_id):
    """Take a test"""
    user_id = session['user_id']
    conn = get_db()
    
    test = conn.execute('''
        SELECT t.*, s.name as subject_name, s.id as subject_id
        FROM tests t
        JOIN subjects s ON t.subject_id = s.id
        WHERE t.id = ? AND t.user_id = ?
    ''', (test_id, user_id)).fetchone()
    
    if not test:
        conn.close()
        return redirect(url_for('tests'))
    
    # Get chapters for this subject
    chapters = conn.execute('''
        SELECT * FROM chapters WHERE subject_id = ?
    ''', (test['subject_id'],)).fetchall()
    
    conn.close()
    
    # Generate questions (simple MCQ generator)
    questions = generate_test_questions(test['subject_name'], chapters)
    
    return render_template('take_test.html', test=test, questions=questions)

@app.route('/tests/<int:test_id>/submit', methods=['POST'])
@login_required
def submit_test(test_id):
    """Submit test answers"""
    user_id = session['user_id']
    answers = request.json.get('answers', {})
    
    # In a real application, you'd validate against correct answers
    # For now, we'll randomly score it
    total_questions = len(answers)
    correct_answers = random.randint(int(total_questions * 0.5), total_questions)
    score = (correct_answers / total_questions) * 100
    
    conn = get_db()
    conn.execute('''
        UPDATE tests 
        SET score = ?, total_questions = ?, status = 'completed'
        WHERE id = ? AND user_id = ?
    ''', (score, total_questions, test_id, user_id))
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'score': round(score, 1),
        'correct': correct_answers,
        'total': total_questions
    })

@app.route('/generate-plan')
@login_required
def generate_plan_route():
    """Generate study plan for user"""
    user_id = session['user_id']
    generate_study_plan(user_id)
    return redirect(url_for('calendar'))

@app.route('/reports')
@login_required
def reports():
    """View weekly reports"""
    user_id = session['user_id']
    conn = get_db()
    
    # Get weekly data for last 4 weeks
    today = datetime.now().date()
    weeks_data = []
    
    for i in range(4):
        week_start = today - timedelta(days=today.weekday() + (i * 7))
        week_end = week_start + timedelta(days=6)
        
        progress = conn.execute('''
            SELECT 
                COALESCE(SUM(tasks_completed), 0) as completed,
                COALESCE(SUM(tasks_total), 0) as total,
                COALESCE(SUM(study_hours), 0) as hours
            FROM progress 
            WHERE user_id = ? AND date >= ? AND date <= ?
        ''', (user_id, week_start, week_end)).fetchone()
        
        test_avg = conn.execute('''
            SELECT COALESCE(AVG(score), 0) as avg_score
            FROM tests 
            WHERE user_id = ? AND test_date >= ? AND test_date <= ? AND status = 'completed'
        ''', (user_id, week_start, week_end)).fetchone()
        
        completion = 0
        if progress['total'] > 0:
            completion = (progress['completed'] / progress['total']) * 100
        
        weeks_data.append({
            'week_start': week_start.strftime('%b %d'),
            'week_end': week_end.strftime('%b %d'),
            'completion': round(completion, 1),
            'hours': round(progress['hours'], 1),
            'avg_score': round(test_avg['avg_score'], 1)
        })
    
    conn.close()
    
    return render_template('reports.html', weeks_data=weeks_data)

@app.route('/reports/download-pdf')
@login_required
def download_pdf_report():
    """Generate and download PDF report"""
    user_id = session['user_id']
    username = session['username']
    
    # Create PDF in memory
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Title
    c.setFont("Helvetica-Bold", 24)
    c.drawString(inch, height - inch, "StudyMate Weekly Report")
    
    # User info
    c.setFont("Helvetica", 12)
    c.drawString(inch, height - 1.5*inch, f"Student: {username}")
    c.drawString(inch, height - 1.8*inch, f"Report Date: {datetime.now().strftime('%B %d, %Y')}")
    
    # Get weekly stats
    conn = get_db()
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())
    
    progress = conn.execute('''
        SELECT 
            COALESCE(SUM(tasks_completed), 0) as completed,
            COALESCE(SUM(tasks_total), 0) as total,
            COALESCE(SUM(study_hours), 0) as hours
        FROM progress 
        WHERE user_id = ? AND date >= ?
    ''', (user_id, week_start)).fetchone()
    
    test_avg = conn.execute('''
        SELECT COALESCE(AVG(score), 0) as avg_score
        FROM tests 
        WHERE user_id = ? AND test_date >= ? AND status = 'completed'
    ''', (user_id, week_start)).fetchone()
    
    conn.close()
    
    completion = 0
    if progress['total'] > 0:
        completion = (progress['completed'] / progress['total']) * 100
    
    # Stats
    y_position = height - 2.5*inch
    c.setFont("Helvetica-Bold", 14)
    c.drawString(inch, y_position, "This Week's Performance:")
    
    y_position -= 0.4*inch
    c.setFont("Helvetica", 12)
    c.drawString(inch, y_position, f"Study Completion: {round(completion, 1)}%")
    
    y_position -= 0.3*inch
    c.drawString(inch, y_position, f"Total Study Hours: {round(progress['hours'], 1)} hours")
    
    y_position -= 0.3*inch
    c.drawString(inch, y_position, f"Average Test Score: {round(test_avg['avg_score'], 1)}%")
    
    # Motivational quote
    y_position -= 0.6*inch
    c.setFont("Helvetica-Bold", 12)
    c.drawString(inch, y_position, "Motivation for Next Week:")
    
    y_position -= 0.3*inch
    c.setFont("Helvetica-Oblique", 11)
    quote = random.choice(QUOTES)
    c.drawString(inch, y_position, f'"{quote}"')
    
    # Save PDF
    c.save()
    buffer.seek(0)
    
    return send_file(buffer, 
                    as_attachment=True,
                    download_name=f'studymate_report_{datetime.now().strftime("%Y%m%d")}.pdf',
                    mimetype='application/pdf')

# Helper Functions

def generate_study_plan(user_id):
    """AI-powered study plan generator"""
    conn = get_db()
    
    # Get all subjects with chapters
    subjects = conn.execute('''
        SELECT s.*, 
               GROUP_CONCAT(c.id || ':' || c.name || ':' || c.status) as chapters_data
        FROM subjects s
        LEFT JOIN chapters c ON s.id = c.subject_id
        WHERE s.user_id = ?
        GROUP BY s.id
    ''', (user_id,)).fetchall()
    
    # Clear future tasks
    today = datetime.now().date()
    conn.execute('DELETE FROM study_tasks WHERE user_id = ? AND date > ?', 
                (user_id, today))
    
    # Generate tasks for next 14 days
    for day_offset in range(1, 15):
        task_date = today + timedelta(days=day_offset)
        
        # Skip if it's a test day (Sunday by default)
        if task_date.weekday() == 6:  # Sunday
            continue
        
        # Distribute subjects based on exam proximity and difficulty
        for subject in subjects:
            if not subject['chapters_data']:
                continue
            
            # Parse chapters
            chapters_info = []
            for ch_data in subject['chapters_data'].split(','):
                ch_id, ch_name, ch_status = ch_data.split(':')
                if ch_status == 'pending':
                    chapters_info.append({'id': int(ch_id), 'name': ch_name})
            
            if not chapters_info:
                continue
            
            # Calculate priority based on exam date
            exam_date = datetime.strptime(subject['exam_date'], '%Y-%m-%d').date()
            days_until_exam = (exam_date - task_date).days
            
            # Higher priority for closer exams
            if days_until_exam < 7:
                task_count = 2
            elif days_until_exam < 14:
                task_count = 1
            else:
                task_count = 1 if day_offset % 2 == 0 else 0
            
            # Add tasks
            for _ in range(min(task_count, len(chapters_info))):
                chapter = random.choice(chapters_info)
                duration = 60 if subject['difficulty'] == 'hard' else 45
                
                conn.execute('''
                    INSERT INTO study_tasks 
                    (user_id, subject_id, chapter_id, title, date, duration)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, subject['id'], chapter['id'], 
                     f"Study: {chapter['name']}", task_date, duration))
    
    # Generate weekly tests for next 4 Sundays
    for week in range(1, 5):
        test_date = today + timedelta(days=(7 - today.weekday() - 1) + (week * 7))
        
        for subject in subjects:
            # Check if test already exists
            existing = conn.execute('''
                SELECT id FROM tests 
                WHERE user_id = ? AND subject_id = ? AND test_date = ?
            ''', (user_id, subject['id'], test_date)).fetchone()
            
            if not existing:
                conn.execute('''
                    INSERT INTO tests (user_id, subject_id, test_date, total_questions)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, subject['id'], test_date, 10))
    
    conn.commit()
    conn.close()

def update_daily_progress(user_id, date):
    """Update daily progress tracking"""
    conn = get_db()
    
    # Get task stats for the day
    stats = conn.execute('''
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
            COALESCE(SUM(CASE WHEN status = 'completed' THEN duration ELSE 0 END), 0) / 60.0 as hours
        FROM study_tasks
        WHERE user_id = ? AND date = ?
    ''', (user_id, date)).fetchone()
    
    # Update or insert progress
    existing = conn.execute('''
        SELECT id FROM progress WHERE user_id = ? AND date = ?
    ''', (user_id, date)).fetchone()
    
    if existing:
        conn.execute('''
            UPDATE progress 
            SET tasks_completed = ?, tasks_total = ?, study_hours = ?
            WHERE user_id = ? AND date = ?
        ''', (stats['completed'], stats['total'], stats['hours'], user_id, date))
    else:
        conn.execute('''
            INSERT INTO progress (user_id, date, tasks_completed, tasks_total, study_hours)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, date, stats['completed'], stats['total'], stats['hours']))
    
    conn.commit()
    conn.close()

def generate_test_questions(subject_name, chapters):
    """Generate simple MCQ questions for testing"""
    questions = []
    chapter_names = [ch['name'] for ch in chapters] if chapters else ['General']
    
    question_templates = [
        {
            'question': f"What is the main concept in {{chapter}}?",
            'options': ['Concept A', 'Concept B', 'Concept C', 'Concept D'],
            'correct': 0
        },
        {
            'question': f"Which of the following best describes {{chapter}}?",
            'options': ['Description A', 'Description B', 'Description C', 'Description D'],
            'correct': 1
        },
        {
            'question': f"In {{chapter}}, the key principle is:",
            'options': ['Principle A', 'Principle B', 'Principle C', 'Principle D'],
            'correct': 2
        }
    ]
    
    for i in range(10):
        chapter = random.choice(chapter_names)
        template = random.choice(question_templates)
        
        questions.append({
            'id': i + 1,
            'question': template['question'].replace('{{chapter}}', chapter),
            'options': template['options'],
            'correct': template['correct']
        })
    
    return questions

if __name__ == '__main__':
    app.run(debug=True, port=5000)
