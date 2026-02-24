import pytest
from app import create_app
from models import db, User, Course, Quiz, QuizQuestion, QuizResult, Recommendation
from seed import seed


@pytest.fixture(scope='module')
def test_app():
    # Seed DB and create app
    seed()
    app = create_app()
    app.config['TESTING'] = True
    return app


def test_full_user_flow(test_app):
    client = test_app.test_client()

    # Register a test student
    resp = client.post('/register', data={'name': 'TUser', 'email': 'tuser@student.com', 'password': 'pass'}, follow_redirects=True)
    assert resp.status_code == 200

    # Login as the student
    resp = client.post('/login', data={'email': 'tuser@student.com', 'password': 'pass'}, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Logged in' in resp.data or b'Dashboard' in resp.data

    # Find a course to enroll
    with test_app.app_context():
        course = Course.query.first()
        assert course is not None
        # ensure there's a quiz for the course
        quiz = Quiz.query.filter_by(course_id=course.id).first()
        assert quiz is not None
        questions = QuizQuestion.query.filter_by(quiz_id=quiz.id).all()
        assert len(questions) > 0

    # Enroll (GET route)
    resp = client.get(f'/enroll/{course.id}', follow_redirects=True)
    assert resp.status_code == 200

    # Take quiz: submit correct answers
    form = {}
    with test_app.app_context():
        qs = QuizQuestion.query.filter_by(quiz_id=quiz.id).all()
        for q in qs:
            # submit the correct option
            form[f'q_{q.id}'] = q.correct_option or 'A'

    resp = client.post(f'/quiz/{course.id}', data=form, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Quiz submitted' in resp.data

    # After submission, a recommendation should exist
    with test_app.app_context():
        user = User.query.filter_by(email='tuser@student.com').first()
        assert user is not None
        rec = Recommendation.query.filter_by(user_id=user.id).order_by(Recommendation.created_at.desc()).first()
        assert rec is not None
        assert rec.course_level in ('Beginner', 'Intermediate', 'Advanced')
