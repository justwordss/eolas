from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(60), unique=True, nullable=False)
    login = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    avatar_filename = db.Column(db.String(255), nullable=True)

    test_results = db.relationship("TestResult", backref="user", lazy=True)
    recommendations = db.relationship("Recommendation", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    difficulty_level = db.Column(db.String(30))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    cover_filename = db.Column(db.String(255), nullable=True)

    topics = db.relationship("Topic", backref="course", lazy=True, cascade="all, delete-orphan")


class Topic(db.Model):
    __tablename__ = "topics"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    order_number = db.Column(db.Integer, nullable=False)
    difficulty_level = db.Column(db.String(30))

    materials = db.relationship("Material", backref="topic", lazy=True, cascade="all, delete-orphan")
    tests = db.relationship("Test", backref="topic", lazy=True, cascade="all, delete-orphan")


class Material(db.Model):
    __tablename__ = "materials"

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    difficulty_level = db.Column(db.String(30))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)


class Test(db.Model):
    __tablename__ = "tests"

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    passing_score = db.Column(db.Integer, default=60)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    questions = db.relationship("Question", backref="test", lazy=True, cascade="all, delete-orphan")
    results = db.relationship("TestResult", backref="test", lazy=True)


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey("tests.id"), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    order_number = db.Column(db.Integer, nullable=False)

    question_type = db.Column(db.String(20), nullable=False, default="choice")
    correct_text_answer = db.Column(db.String(255), nullable=True)
    image_filename = db.Column(db.String(255), nullable=True)

    options = db.relationship("AnswerOption", backref="question", lazy=True, cascade="all, delete-orphan")


class AnswerOption(db.Model):
    __tablename__ = "answer_options"

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    option_text = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, default=False)


class TestResult(db.Model):
    __tablename__ = "test_results"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey("tests.id"), nullable=False)
    correct_answers = db.Column(db.Integer, nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    score_percent = db.Column(db.Float, nullable=False)
    mastery_level = db.Column(db.String(30), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

    recommendation = db.relationship("Recommendation", backref="test_result", lazy=True, uselist=False)


class Recommendation(db.Model):
    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    test_result_id = db.Column(db.Integer, db.ForeignKey("test_results.id"), nullable=False)
    recommendation_type = db.Column(db.String(50), nullable=False)
    recommendation_text = db.Column(db.Text, nullable=False)
    recommended_topic_id = db.Column(db.Integer, db.ForeignKey("topics.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    recommended_test_id = db.Column(db.Integer, db.ForeignKey("tests.id"), nullable=True)
    