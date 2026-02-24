# AI-Based Personalized E-Learning System (mini-project)

Simple Flask mini-project with a rule-based recommendation engine.

Setup

```powershell
# Windows PowerShell - setup and test
cd "C:\Users\muthu\OneDrive\Documents\project source code\e_learning_ai"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
python app.py
```

Testing (pytest)
```powershell
# Ensure the Flask app is not running
cd "C:\Users\muthu\OneDrive\Documents\project source code\e_learning_ai"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest tests/smoke_test.py -q
```

Features

- Register / Login (session)
- View courses and enroll
- Take simple quizzes (server-graded)
- Rule-based recommendations shown on dashboard

Demo credentials

- ADMIN / 123@123 (predefined admin)
- student demo: student@test.com / password
- teacher demo: demo@teacher.com / password
