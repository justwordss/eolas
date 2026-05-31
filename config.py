import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = "sqlite:///adaptive_platform.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join("static", "uploads", "avatars")
    QUESTION_IMAGE_FOLDER = os.path.join("static", "uploads", "questions")
    COURSE_COVER_FOLDER = os.path.join("static", "uploads", "courses")
    TEST_RETAKE_COOLDOWN_MINUTES = 1

    IMAGE_OUTPUT_FORMAT = "PNG"
    IMAGE_OUTPUT_EXTENSION = "png"

    AVATAR_SIZE = (512, 512)
    COURSE_COVER_SIZE = (800, 450)
    QUESTION_IMAGE_MAX_SIZE = (900, 600)

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024