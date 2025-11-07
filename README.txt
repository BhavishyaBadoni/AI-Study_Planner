# StudyMate - AI-Powered Study Planner

## 📚 Project Overview

StudyMate is a comprehensive study management application that helps students organize their subjects, plan study schedules, track progress, and take automated weekly tests. The application uses intelligent algorithms to create personalized study plans based on exam dates, subject difficulty, and user progress.

## ✨ Features

### 1. User Authentication
- Simple login/register system
- Session-based authentication
- Multi-user support

### 2. Subject & Exam Management
- Add subjects with difficulty levels
- Set exam dates for each subject
- Add multiple chapters per subject
- Track chapter completion status
- Visual progress indicators

### 3. AI-Powered Study Planner
- Automatically generates 14-day study plans
- Distributes study time based on:
  - Exam proximity (subjects with closer exams get priority)
  - Subject difficulty (harder subjects get more time)
  - Chapter completion status (focuses on pending chapters)
- Smart task allocation avoiding test days

### 4. Interactive Calendar
- FullCalendar.js integration
- View study tasks and tests on calendar
- Click events to see details
- Mark tasks as complete directly from calendar
- Color-coded events (blue=tasks, red=tests)

### 5. Progress Tracking
- Daily task completion tracking
- Study streak counter
- Weekly completion percentage
- Total study hours logged
- Visual progress bars and statistics

### 6. Automated Test Series
- Weekly tests scheduled automatically (Sundays by default)
- 10 MCQ questions per test
- Random question generation
- Instant scoring and results
- Test history with performance analytics

### 7. Comprehensive Dashboard
- Today's task list with quick complete/pending toggle
- Upcoming tests overview
- Recent test scores
- Weekly statistics (streak, completion %, hours)
- Daily motivational quotes

### 8. Progress Reports
- Weekly performance analysis
- Completion rate trends
- Study hours tracking
- Test score averages
- Strengths and improvement areas identification
- Downloadable PDF reports
- Study tips and recommendations

### 9. Reminders & Notifications
- In-app task reminders
- Upcoming test notifications
- Study streak maintenance alerts

## 🛠️ Tech Stack

### Backend
- **Flask**: Python web framework
- **SQLite**: Lightweight database
- **ReportLab**: PDF generation

### Frontend
- **HTML5/CSS3**: Structure and styling
- **Bootstrap 5**: Responsive UI framework
- **FullCalendar.js**: Interactive calendar
- **Bootstrap Icons**: Icon library
- **jQuery**: DOM manipulation

### AI Logic
- Rule-based scheduling algorithm
- Priority-based task distribution
- Adaptive plan generation based on user progress

## 📁 Project Structure

```
studymate/
│
├── app.py                      # Main Flask application
├── studymate.db               # SQLite database (created automatically)
├── requirements.txt           # Python dependencies
├── README.md                  # This file
│
├── templates/                 # HTML templates
│   ├── base.html             # Base template with sidebar
│   ├── login.html            # Login page
│   ├── register.html         # Registration page
│   ├── dashboard.html        # Main dashboard
│   ├── subjects.html         # Subject management
│   ├── calendar.html         # Calendar view
│   ├── tests.html            # Tests overview
│   ├── take_test.html        # Test interface
│   └── reports.html          # Progress reports
│
└── static/                    # Static files (if needed)
    ├── css/
    ├── js/
    └── images/
```

## 🚀 Installation & Setup

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Step 1: Clone or Download the Project
```bash
# If using git
git clone <repository-url>
cd studymate

# Or download and extract the ZIP file
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run the Application
```bash
python app.py
```

The application will start on `http://127.0.0.1:5000/`

### Step 5: Access the Application
1. Open your web browser
2. Navigate to `http://127.0.0.1:5000/`
3. Register a new account
4. Start adding subjects and planning your studies!

## 📖 How to Use

### Getting Started

1. **Register an Account**
   - Click "Register Now" on the login page
   - Create a username and password
   - Login with your credentials

2. **Add Your Subjects**
   - Go to "Subjects" in the sidebar
   - Click "Add Subject"
   - Fill in subject details:
     - Subject name (e.g., Mathematics, Physics)
     - Difficulty level (Easy/Medium/Hard)
     - Exam date
     - Chapter names (comma-separated)
   - Click "Add Subject"

3. **Generate Study Plan**
   - The system automatically generates a study plan when you add subjects
   - You can regenerate the plan anytime from Dashboard or Calendar
   - The plan distributes tasks over the next 14 days

4. **Track Your Progress**
   - Mark tasks as complete from the Dashboard or Calendar
   - Your streak and statistics update automatically
   - Progress bars show your completion percentage

5. **Take Tests**
   - Tests are automatically scheduled weekly (Sundays)
   - Go to "Tests" to see scheduled tests
   - Click "Take Test" to start
   - Answer all questions and submit
   - See your instant results and score

6. **View Reports**
   - Check "Reports" for weekly performance analysis
   - Download PDF reports for record-keeping
   - Review strengths and improvement areas
   - Get personalized study recommendations

## 🎯 Key Algorithms

### Study Plan Generation Algorithm

```python
Priority Calculation:
- Days until exam < 7: Priority = HIGH (2 tasks/day)
- Days until exam < 14: Priority = MEDIUM (1 task/day)
- Days until exam >= 14: Priority = LOW (1 task/alternate day)

Task Duration:
- Hard subjects: 60 minutes
- Medium subjects: 45 minutes
- Easy subjects: 45 minutes
```

### Progress Tracking

```python
Daily Progress = (Completed Tasks / Total Tasks) × 100
Weekly Progress = Sum of daily progress / 7 days
Study Hours = Sum of completed task durations / 60
```

### Streak Calculation

```python
Streak = Consecutive days with at least 1 completed task
Resets to 0 if any day has 0 completed tasks
```

## 🔧 Configuration

### Database Schema

The application uses SQLite with the following tables:

- **users**: User accounts
- **subjects**: Subject information
- **chapters**: Chapter details per subject
- **study_tasks**: Daily study tasks
- **tests**: Scheduled and completed tests
- **progress**: Daily progress tracking

### Customization Options

**Change Test Day:**
Edit in `app.py`, line in `generate_study_plan()`:
```python
if task_date.weekday() == 6:  # 6 = Sunday, 0 = Monday, etc.
```

**Change Task Duration:**
Edit in `app.py`, `generate_study_plan()`:
```python
duration = 60 if subject['difficulty'] == 'hard' else 45
```

**Add More Questions per Test:**
Edit in `app.py`, test creation:
```python
conn.execute('... total_questions = 10 ...')  # Change 10 to desired number
```

## 🎨 UI Features

- **Responsive Design**: Works on desktop, tablet, and mobile
- **Color-Coded Stats**: Visual indicators for performance
- **Interactive Calendar**: Click and drag functionality
- **Real-time Updates**: Instant feedback on actions
- **Progress Bars**: Visual representation of completion
- **Badge System**: Status indicators for tasks and tests

## 🐛 Troubleshooting

### Database Issues
If you encounter database errors:
```bash
# Delete the database file
rm studymate.db

# Restart the application (it will recreate the database)
python app.py
```

### Port Already in Use
If port 5000 is busy:
```python
# Edit app.py, last line
app.run(debug=True, port=5001)  # Change to any available port
```

### Missing Dependencies
```bash
# Reinstall all dependencies
pip install -r requirements.txt --force-reinstall
```

## 📈 Future Enhancements

- [ ] OpenAI API integration for smarter planning
- [ ] Email/SMS notifications
- [ ] Mobile app version
- [ ] Collaborative study groups
- [ ] Advanced analytics and charts
- [ ] Study material upload and storage
- [ ] Flashcard system
- [ ] Pomodoro timer integration
- [ ] Dark mode theme
- [ ] Export data to CSV/Excel

## 🤝 Contributing

This is a college project, but suggestions and improvements are welcome! Feel free to:
- Report bugs
- Suggest features
- Improve documentation
- Optimize code

## 📝 License

This project is created for educational purposes. Feel free to use and modify for your college submissions or personal learning.

## 👨‍💻 Author

Created as a college project demonstrating:
- Full-stack web development
- Database design and management
- Algorithm implementation
- UI/UX design
- Project documentation

## 🙏 Acknowledgments

- Bootstrap for the UI framework
- FullCalendar.js for calendar functionality
- Flask documentation and community
- ReportLab for PDF generation

## 📞 Support

For questions or issues:
1. Check the troubleshooting section
2. Review the code comments
3. Consult Flask and Bootstrap documentation

---

**Good luck with your studies! 📚✨**

Remember: Consistent effort is the key to success. Use StudyMate to stay organized and achieve your academic goals!
