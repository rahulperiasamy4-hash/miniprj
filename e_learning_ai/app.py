from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Subject, Course, Content, Quiz, QuizQuestion, Enrollment, QuizResult, Recommendation, init_db
from recommendation import recommend_level
import os

BASE_DIR = os.path.dirname(__file__)
DATABASE_PATH = os.path.join(BASE_DIR, 'e_learning.db')

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config['SECRET_KEY'] = 'dev-secret-change-me'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DATABASE_PATH
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    init_db(app)
    # Auto-create default admin and a demo teacher if missing
    with app.app_context():
        try:
            if not User.query.filter_by(email='ADMIN').first():
                admin = User(name='ADMIN', email='ADMIN', password=generate_password_hash('123@123'), role='ADMIN')
                db.session.add(admin)
            # create a demo teacher if missing
            if not User.query.filter_by(email='demo@teacher.com').first():
                teacher = User(name='Demo Teacher', email='demo@teacher.com', password=generate_password_hash('password'), role='TEACHER')
                db.session.add(teacher)
            db.session.commit()
        except Exception:
            db.session.rollback()

    @app.route('/')
    def index():
        return redirect(url_for('dashboard'))

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            password = request.form.get('password')
            # Determine role by email domain
            em = (email or '').lower()
            if em.endswith('@student.com'):
                role = 'STUDENT'
            elif em.endswith('@teacher.com'):
                role = 'TEACHER'
            else:
                flash('Registration restricted: use an @student.com or @teacher.com email')
                return redirect(url_for('register'))
            if User.query.filter_by(email=email).first():
                flash('Email already registered')
                return redirect(url_for('register'))
            hashed = generate_password_hash(password)
            user = User(name=name, email=email, password=hashed, role=role)
            db.session.add(user)
            db.session.commit()
            flash('Registered successfully. Please login.')
            return redirect(url_for('login'))
        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form.get('email')
            password = request.form.get('password')
            user = User.query.filter_by(email=email).first()
            if not user or not check_password_hash(user.password, password):
                flash('Invalid credentials')
                return redirect(url_for('login'))
            session['user_id'] = user.id
            session['role'] = user.role
            flash('Logged in')
            return redirect(url_for('dashboard'))
        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.clear()
        return redirect(url_for('login'))

    def login_required(fn):
        from functools import wraps
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            return fn(*args, **kwargs)
        return wrapper

    def admin_required(fn):
        from functools import wraps
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get('role') != 'ADMIN':
                flash('Admin access required')
                return redirect(url_for('dashboard'))
            return fn(*args, **kwargs)
        return wrapper

    def teacher_required(fn):
        from functools import wraps
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get('role') not in ('TEACHER', 'ADMIN'):
                flash('Teacher access required')
                return redirect(url_for('dashboard'))
            return fn(*args, **kwargs)
        return wrapper

    @app.route('/dashboard')
    @login_required
    def dashboard():
        # Redirect users to role-specific dashboards
        role = session.get('role', 'STUDENT')
        if role == 'ADMIN':
            return redirect(url_for('admin_index'))
        if role == 'TEACHER':
            return redirect(url_for('teacher_dashboard'))
        return redirect(url_for('student_dashboard'))

    @app.route('/student/dashboard')
    @login_required
    def student_dashboard():
        user = User.query.get(session['user_id'])
        enrollments = Enrollment.query.filter_by(user_id=user.id).all()
        courses = Course.query.all()
        # Fetch latest recommendation from last quiz if exists
        last_result = QuizResult.query.filter_by(user_id=user.id).order_by(QuizResult.taken_at.desc()).first()
        recommended_level = None
        if last_result:
            recommended_level = recommend_level(last_result.score)
        return render_template('dashboard.html', user=user, enrollments=enrollments, courses=courses, recommendation=recommended_level)

    @app.route('/courses')
    @login_required
    def courses():
        all_courses = Course.query.all()
        return render_template('courses.html', courses=all_courses)

    @app.route('/enroll/<int:course_id>')
    @login_required
    def enroll(course_id):
        user_id = session['user_id']
        if Enrollment.query.filter_by(user_id=user_id, course_id=course_id).first():
            flash('Already enrolled')
            return redirect(url_for('courses'))
        enrollment = Enrollment(user_id=user_id, course_id=course_id)
        db.session.add(enrollment)
        db.session.commit()
        flash('Enrolled successfully')
        return redirect(url_for('dashboard'))

    # Simple in-code questions keyed by course title
    QUESTIONS = {
        'Intro to AI': [
            {'q': 'AI stands for?', 'options': ['Artificial Intelligence', 'Allied Information', 'Automated Input'], 'a': 0},
            {'q': 'A rule-based system is?', 'options': ['Data-driven', 'Logic-driven', 'Random'], 'a': 1}
        ],
        'Python Basics': [
            {'q': 'Which keyword defines a function?', 'options': ['func', 'def', 'function'], 'a': 1}
        ]
    }

    @app.route('/quiz/<int:course_id>', methods=['GET', 'POST'])
    @login_required
    def quiz(course_id):
        course = Course.query.get_or_404(course_id)
        # find quiz for the course (take first)
        quiz = Quiz.query.filter_by(course_id=course.id).first()
        if not quiz:
            flash('No quiz available for this course')
            return redirect(url_for('courses'))
        questions = quiz.questions
        if request.method == 'POST':
            total = len(questions)
            correct = 0
            for q in questions:
                ans = request.form.get(f'q_{q.id}')
                if ans and ans.upper() == (q.correct_option or '').upper():
                    correct += 1
            score = (correct / total * 100) if total > 0 else 0
            # determine attempt number
            previous = QuizResult.query.filter_by(user_id=session['user_id'], quiz_id=quiz.id).count()
            attempt = previous + 1
            # store result
            result = QuizResult(user_id=session['user_id'], quiz_id=quiz.id, score=score, attempt_number=attempt)
            db.session.add(result)
            db.session.flush()
            # create recommendation
            level = recommend_level(score)
            reason = f'Quiz {quiz.title} score {score:.1f}'
            rec = Recommendation(user_id=session['user_id'], course_level=level, reason=reason, source_quiz_result_id=result.id)
            db.session.add(rec)
            db.session.commit()
            flash(f'Quiz submitted. Score: {score:.1f}% — Recommendation: {level}')
            return redirect(url_for('dashboard'))
        return render_template('quiz.html', course=course, questions=[{
            'id': q.id, 'q': q.question_text, 'options': [q.option_a, q.option_b, q.option_c, q.option_d]
        } for q in questions])

    @app.route('/recommendations')
    @login_required
    def recommendations():
        user_id = session['user_id']
        last = QuizResult.query.filter_by(user_id=user_id).order_by(QuizResult.taken_at.desc()).first()
        level = recommend_level(last.score) if last else 'Beginner'
        # fetch latest stored recommendation if any
        stored = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.created_at.desc()).first()
        return render_template('recommend.html', level=(stored.course_level if stored else level), score=(last.score if last else None))

    # ----- Admin routes -----
    @app.route('/admin')
    @login_required
    @admin_required
    def admin_index():
        return render_template('admin_dashboard.html')

    @app.route('/admin/users')
    @login_required
    @admin_required
    def admin_users():
        users = User.query.all()
        return render_template('admin_users.html', users=users)

    @app.route('/admin/subjects', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_subjects():
        if request.method == 'POST':
            title = request.form.get('title')
            desc = request.form.get('description')
            s = Subject(title=title, description=desc)
            db.session.add(s)
            db.session.commit()
            flash('Subject created')
            return redirect(url_for('admin_subjects'))
        subjects = Subject.query.all()
        return render_template('admin_subjects.html', subjects=subjects)

    @app.route('/admin/courses', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_courses():
        if request.method == 'POST':
            title = request.form.get('title')
            desc = request.form.get('description')
            level = request.form.get('level')
            subject_id = int(request.form.get('subject_id') or 0)
            c = Course(title=title, description=desc, level=level, subject_id=subject_id)
            db.session.add(c)
            db.session.commit()
            flash('Course created')
            return redirect(url_for('admin_courses'))
        subjects = Subject.query.all()
        courses = Course.query.all()
        return render_template('admin_courses.html', subjects=subjects, courses=courses)

    @app.route('/admin/courses/<int:course_id>/contents', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_contents(course_id):
        course = Course.query.get_or_404(course_id)
        if request.method == 'POST':
            title = request.form.get('title')
            text = request.form.get('content_text')
            url = request.form.get('content_url')
            cont = Content(course_id=course.id, title=title, content_text=text, content_url=url)
            db.session.add(cont)
            db.session.commit()
            flash('Content added')
            return redirect(url_for('admin_contents', course_id=course.id))
        return render_template('admin_contents.html', course=course)

    @app.route('/admin/quizzes', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_quizzes():
        if request.method == 'POST':
            course_id = int(request.form.get('course_id'))
            title = request.form.get('title')
            q = Quiz(course_id=course_id, title=title)
            db.session.add(q)
            db.session.commit()
            flash('Quiz created')
            return redirect(url_for('admin_quizzes'))
        quizzes = Quiz.query.all()
        courses = Course.query.all()
        return render_template('admin_quizzes.html', quizzes=quizzes, courses=courses)

    @app.route('/admin/quiz/<int:quiz_id>/questions', methods=['GET', 'POST'])
    @login_required
    @admin_required
    def admin_quiz_questions(quiz_id):
        quiz = Quiz.query.get_or_404(quiz_id)
        if request.method == 'POST':
            qtext = request.form.get('question_text')
            a = request.form.get('option_a')
            b = request.form.get('option_b')
            copt = request.form.get('option_c')
            d = request.form.get('option_d')
            correct = request.form.get('correct_option')
            qq = QuizQuestion(quiz_id=quiz.id, question_text=qtext, option_a=a, option_b=b, option_c=copt, option_d=d, correct_option=correct)
            db.session.add(qq)
            db.session.commit()
            flash('Question added')
            return redirect(url_for('admin_quiz_questions', quiz_id=quiz.id))
        return render_template('admin_quiz_questions.html', quiz=quiz)

    @app.route('/admin/results')
    @login_required
    @admin_required
    def admin_results():
        results = QuizResult.query.order_by(QuizResult.taken_at.desc()).all()
        return render_template('admin_results.html', results=results)

    # Teacher routes
    @app.route('/teacher/dashboard')
    @login_required
    @teacher_required
    def teacher_dashboard():
        courses = Course.query.all()
        return render_template('teacher_dashboard.html', courses=courses)

    @app.route('/teacher/courses/<int:course_id>/add_content', methods=['GET', 'POST'])
    @login_required
    @teacher_required
    def teacher_add_content(course_id):
        course = Course.query.get_or_404(course_id)
        if request.method == 'POST':
            title = request.form.get('title')
            text = request.form.get('content_text')
            url = request.form.get('content_url')
            cont = Content(course_id=course.id, title=title, content_text=text, content_url=url)
            db.session.add(cont)
            db.session.commit()
            flash('Content added')
            return redirect(url_for('teacher_dashboard'))
        return render_template('admin_contents.html', course=course)

    @app.route('/teacher/courses/<int:course_id>/create_quiz', methods=['GET', 'POST'])
    @login_required
    @teacher_required
    def teacher_create_quiz(course_id):
        course = Course.query.get_or_404(course_id)
        if request.method == 'POST':
            title = request.form.get('title')
            q = Quiz(course_id=course.id, title=title)
            db.session.add(q)
            db.session.commit()
            flash('Quiz created')
            return redirect(url_for('teacher_dashboard'))
        return render_template('admin_quizzes.html', quizzes=[q for q in course.quizzes], courses=[course])

    @app.route('/teacher/results')
    @login_required
    @teacher_required
    def teacher_results():
        # Show results for courses (teacher can view all results)
        results = QuizResult.query.order_by(QuizResult.taken_at.desc()).all()
        return render_template('admin_results.html', results=results)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
