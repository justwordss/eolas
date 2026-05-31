import os

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from extensions import db
from models import Course, Topic, Material, Test, TestResult, Recommendation
from services.testing import check_test_answers
from services.adaptation import generate_recommendation
from services.images import process_uploaded_image, delete_file_if_exists


student_bp = Blueprint("student", __name__, url_prefix="/student")


@student_bp.route("/dashboard")
@login_required
def dashboard():
    results = (
        TestResult.query
        .filter_by(user_id=current_user.id)
        .order_by(TestResult.completed_at.desc())
        .limit(5)
        .all()
    )

    recommendations = (
        Recommendation.query
        .filter_by(user_id=current_user.id)
        .order_by(Recommendation.created_at.desc())
        .limit(5)
        .all()
    )

    started_courses_count = (
        Course.query
        .join(Topic, Topic.course_id == Course.id)
        .join(Test, Test.topic_id == Topic.id)
        .join(TestResult, TestResult.test_id == Test.id)
        .filter(TestResult.user_id == current_user.id)
        .distinct()
        .count()
    )

    return render_template(
        "student/dashboard.html",
        results=results,
        recommendations=recommendations,
        started_courses_count=started_courses_count,
    )


@student_bp.route("/courses")
@login_required
def courses():
    courses_list = (
        Course.query
        .filter_by(is_active=True)
        .order_by(Course.created_at.desc())
        .all()
    )

    return render_template(
        "student/courses.html",
        courses=courses_list
    )


@student_bp.route("/courses/<int:course_id>")
@login_required
def course_detail(course_id):
    course = Course.query.get_or_404(course_id)

    if not course.is_active:
        return render_template("student/course_unavailable.html", course=course)

    topics = (
        Topic.query
        .filter_by(course_id=course.id)
        .order_by(Topic.order_number.asc())
        .all()
    )

    return render_template(
        "student/course_detail.html",
        course=course,
        topics=topics
    )


@student_bp.route("/topics/<int:topic_id>")
@login_required
def topic_detail(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    materials = (
        Material.query
        .filter_by(topic_id=topic.id)
        .order_by(Material.created_at.asc())
        .all()
    )

    tests = (
        Test.query
        .filter_by(topic_id=topic.id)
        .order_by(Test.created_at.asc())
        .all()
    )

    return render_template(
        "student/topic.html",
        topic=topic,
        materials=materials,
        tests=tests
    )


@student_bp.route("/tests/<int:test_id>", methods=["GET", "POST"])
@login_required
def take_test(test_id):
    test = Test.query.get_or_404(test_id)
    topic = test.topic

    last_result = (
        TestResult.query
        .filter_by(user_id=current_user.id, test_id=test.id)
        .order_by(TestResult.completed_at.desc())
        .first()
    )

    cooldown_minutes = current_app.config.get("TEST_RETAKE_COOLDOWN_MINUTES", 5)

    if last_result:
        next_attempt_time = last_result.completed_at + timedelta(minutes=cooldown_minutes)

        if datetime.utcnow() < next_attempt_time:
            flash(
                f"Повторное прохождение этого теста будет доступно через "
                f"{cooldown_minutes} минут после последней попытки.",
                "info"
            )
            return redirect(url_for("student.test_result", result_id=last_result.id))

    questions = test.questions

    if request.method == "POST":
        if not questions:
            flash("В этом тесте пока нет вопросов.", "danger")
            return redirect(url_for("student.topic_detail", topic_id=topic.id))

        # Повторная проверка нужна именно в POST,
        # чтобы нельзя было открыть форму заранее и быстро отправить её несколько раз.
        last_result = (
            TestResult.query
            .filter_by(user_id=current_user.id, test_id=test.id)
            .order_by(TestResult.completed_at.desc())
            .first()
        )

        if last_result:
            next_attempt_time = last_result.completed_at + timedelta(minutes=cooldown_minutes)

            if datetime.utcnow() < next_attempt_time:
                flash(
                    f"Слишком частое прохождение теста. Повторная попытка будет доступна позже.",
                    "danger"
                )
                return redirect(url_for("student.test_result", result_id=last_result.id))

        correct_answers, total_questions, score_percent = check_test_answers(
            test=test,
            submitted_answers=request.form
        )

        recommendation_data = generate_recommendation(
            score_percent=score_percent,
            current_topic=topic,
            current_test=test
        )

        test_result = TestResult(
            user_id=current_user.id,
            test_id=test.id,
            correct_answers=correct_answers,
            total_questions=total_questions,
            score_percent=score_percent,
            mastery_level=recommendation_data["mastery_level"]
        )

        db.session.add(test_result)
        db.session.flush()

        recommended_test = recommendation_data.get("recommended_test")

        recommendation = Recommendation(
            user_id=current_user.id,
            test_result_id=test_result.id,
            recommendation_type=recommendation_data["recommendation_type"],
            recommendation_text=recommendation_data["recommendation_text"],
            recommended_topic_id=recommendation_data["recommended_topic"].id if recommendation_data.get("recommended_topic") else None,
            recommended_test_id=recommended_test.id if recommended_test else None
        )

        db.session.add(recommendation)
        db.session.commit()

        flash("Тест завершён. Результат сохранён.", "success")
        return redirect(url_for("student.test_result", result_id=test_result.id))

    return render_template(
        "student/test.html",
        test=test,
        topic=topic,
        questions=questions
    )


@student_bp.route("/results/<int:result_id>")
@login_required
def test_result(result_id):
    result = TestResult.query.get_or_404(result_id)

    if result.user_id != current_user.id and current_user.role not in ["admin", "teacher"]:
        flash("У вас нет доступа к этому результату.", "danger")
        return redirect(url_for("student.dashboard"))

    recommendation = Recommendation.query.filter_by(test_result_id=result.id).first()

    return render_template(
        "student/result.html",
        result=result,
        recommendation=recommendation
    )

@student_bp.route("/my-courses")
@login_required
def my_courses():
    courses_list = (
        Course.query
        .join(Topic, Topic.course_id == Course.id)
        .join(Test, Test.topic_id == Topic.id)
        .join(TestResult, TestResult.test_id == Test.id)
        .filter(TestResult.user_id == current_user.id)
        .distinct()
        .order_by(Course.created_at.desc())
        .all()
    )

    return render_template(
        "student/my_courses.html",
        courses=courses_list
    )


@student_bp.route("/recommendations/<int:recommendation_id>/hide", methods=["POST"])
@login_required
def hide_recommendation(recommendation_id):
    recommendation = Recommendation.query.get_or_404(recommendation_id)

    if recommendation.user_id != current_user.id:
        flash("У вас нет доступа к этой рекомендации.", "danger")
        return redirect(url_for("student.dashboard"))

    db.session.delete(recommendation)
    db.session.commit()

    flash("Рекомендация удалена.", "success")
    return redirect(url_for("student.dashboard"))


@student_bp.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    full_name = request.form.get("full_name", "").strip()
    avatar = request.files.get("avatar")

    if not full_name:
        flash("Имя пользователя не может быть пустым.", "danger")
        return redirect(url_for("student.dashboard"))

    if len(full_name) > 150:
        flash("Имя пользователя не должно превышать 150 символов.", "danger")
        return redirect(url_for("student.dashboard"))

    current_user.full_name = full_name

    if avatar and avatar.filename:
        try:
            new_avatar_filename = process_uploaded_image(
                uploaded_file=avatar,
                upload_folder=current_app.config["UPLOAD_FOLDER"],
                target_size=current_app.config["AVATAR_SIZE"],
                filename_prefix=f"user_{current_user.id}",
                output_format=current_app.config["IMAGE_OUTPUT_FORMAT"],
                output_extension=current_app.config["IMAGE_OUTPUT_EXTENSION"]
            )
        except ValueError as error:
            flash(str(error), "danger")
            return redirect(url_for("student.dashboard"))

        delete_file_if_exists(
            current_app.config["UPLOAD_FOLDER"],
            current_user.avatar_filename
        )

        current_user.avatar_filename = new_avatar_filename

    db.session.commit()

    flash("Профиль успешно обновлён.", "success")
    return redirect(url_for("student.dashboard"))