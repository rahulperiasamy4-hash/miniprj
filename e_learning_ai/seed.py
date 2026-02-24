from app import create_app
from models import db, User, Subject, Course, Content, Quiz, QuizQuestion, Enrollment, QuizResult, Recommendation
from werkzeug.security import generate_password_hash

app = create_app()


def seed():
    with app.app_context():
        # Admin
        if not User.query.filter_by(email='admin@test.com').first():
            admin = User(name='Admin', email='admin@test.com', password=generate_password_hash('password'), role='ADMIN')
            db.session.add(admin)

        # Demo student
        if not User.query.filter_by(email='student@test.com').first():
            student = User(name='Demo Student', email='student@test.com', password=generate_password_hash('password'), role='STUDENT')
            db.session.add(student)

        # Subject and Courses
        subj = Subject.query.filter_by(title='Computer Science').first()
        if not subj:
            subj = Subject(title='Computer Science', description='Computer Science subject')
            db.session.add(subj)
            db.session.flush()

        c1 = Course.query.filter_by(title='Intro to AI').first()
        if not c1:
            c1 = Course(title='Intro to AI', description='Basics of AI', level='Beginner', subject_id=subj.id)
            db.session.add(c1)

        c2 = Course.query.filter_by(title='Python Basics').first()
        if not c2:
            c2 = Course(title='Python Basics', description='Learn Python', level='Beginner', subject_id=subj.id)
            db.session.add(c2)

        db.session.flush()

        # Content
        if not Content.query.filter_by(title='AI Overview').first():
            cont = Content(course_id=c1.id, title='AI Overview', content_text='Introduction to AI concepts')
            db.session.add(cont)

        # Quiz for Intro to AI
        quiz = Quiz.query.filter_by(title='AI Intro Quiz').first()
        if not quiz:
            quiz = Quiz(course_id=c1.id, title='AI Intro Quiz', time_limit_seconds=600)
            db.session.add(quiz)
            db.session.flush()
            q1 = QuizQuestion(quiz_id=quiz.id, question_text='AI stands for?', option_a='Artificial Intelligence', option_b='Allied Information', option_c='Automated Input', option_d='', correct_option='A')
            q2 = QuizQuestion(quiz_id=quiz.id, question_text='A rule-based system is?', option_a='Data-driven', option_b='Logic-driven', option_c='Random', option_d='', correct_option='B')
            db.session.add_all([q1, q2])

        # Enroll demo student in Intro to AI
        student = User.query.filter_by(email='student@test.com').first()
        if student and not Enrollment.query.filter_by(user_id=student.id, course_id=c1.id).first():
            en = Enrollment(user_id=student.id, course_id=c1.id)
            db.session.add(en)

        db.session.commit()

        # Create a sample quiz result for demo student
        quiz = Quiz.query.filter_by(title='AI Intro Quiz').first()
        if student and quiz and not QuizResult.query.filter_by(user_id=student.id, quiz_id=quiz.id).first():
            # give a medium score to generate an Intermediate recommendation
            result = QuizResult(user_id=student.id, quiz_id=quiz.id, score=65.0, attempt_number=1)
            db.session.add(result)
            db.session.flush()
            rec = Recommendation(user_id=student.id, course_level='Intermediate', reason='Based on AI Intro Quiz score 65', source_quiz_result_id=result.id)
            db.session.add(rec)
            db.session.commit()

        print('Seeding complete')


if __name__ == '__main__':
    seed()
