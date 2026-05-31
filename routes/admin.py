import os


from functools import wraps

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user

from extensions import db
from models import User, Course, Topic, Material, Test, Question, AnswerOption, TestResult, Recommendation
from services.images import process_uploaded_image, process_question_image, delete_file_if_exists

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

def save_course_cover(cover_file):
    return process_uploaded_image(
        uploaded_file=cover_file,
        upload_folder=current_app.config["COURSE_COVER_FOLDER"],
        target_size=current_app.config["COURSE_COVER_SIZE"],
        filename_prefix="course",
        output_format=current_app.config["IMAGE_OUTPUT_FORMAT"],
        output_extension=current_app.config["IMAGE_OUTPUT_EXTENSION"]
    )

def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Необходимо войти в систему.", "danger")
            return redirect(url_for("auth.login"))

        if current_user.role not in ["admin", "teacher"]:
            flash("У вас нет прав доступа к этой странице.", "danger")
            return redirect(url_for("student.dashboard"))

        return func(*args, **kwargs)

    return wrapper

def only_admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Необходимо войти в систему.", "danger")
            return redirect(url_for("auth.login"))

        if current_user.role != "admin":
            flash("У вас нет прав доступа к управлению пользователями.", "danger")
            return redirect(url_for("admin.dashboard"))

        return func(*args, **kwargs)

    return wrapper

@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    courses_count = Course.query.count()
    topics_count = Topic.query.count()
    materials_count = Material.query.count()
    users_count = User.query.count()

    return render_template(
        "admin/dashboard.html",
        courses_count=courses_count,
        topics_count=topics_count,
        materials_count=materials_count,
        users_count=users_count
    )

@admin_bp.route("/courses")
@login_required
@admin_required
def courses():
    courses_list = Course.query.order_by(Course.created_at.desc()).all()
    return render_template("admin/courses.html", courses=courses_list)


@admin_bp.route("/courses/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_course():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        difficulty_level = request.form.get("difficulty_level", "").strip()
        is_active = True if request.form.get("is_active") == "on" else False
        cover = request.files.get("cover")

        if not title:
            flash("Название курса обязательно.", "danger")
            return redirect(url_for("admin.create_course"))

        course = Course(
            title=title,
            description=description,
            difficulty_level=difficulty_level,
            is_active=is_active
        )

        db.session.add(course)
        db.session.commit()

        flash("Курс успешно создан.", "success")
        return redirect(url_for("admin.courses"))

    return render_template("admin/course_form.html", course=None, course_cover_size=current_app.config["COURSE_COVER_SIZE"])


@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)

    if request.method == "POST":
        course.title = request.form.get("title", "").strip()
        course.description = request.form.get("description", "").strip()
        course.difficulty_level = request.form.get("difficulty_level", "").strip()
        course.is_active = True if request.form.get("is_active") == "on" else False
        cover = request.files.get("cover")

        if not course.title:
            flash("Название курса обязательно.", "danger")
            return redirect(url_for("admin.edit_course", course_id=course.id))

        if cover and cover.filename:
            try:
                new_cover_filename = save_course_cover(cover)
            except ValueError as error:
                flash(str(error), "danger")
                return redirect(url_for("admin.edit_course", course_id=course.id))

            delete_file_if_exists(
            current_app.config["COURSE_COVER_FOLDER"],
            course.cover_filename)

            course.cover_filename = new_cover_filename

        db.session.commit()

        flash("Курс успешно обновлён.", "success")
        return redirect(url_for("admin.courses"))

    return render_template("admin/course_form.html", course=course, course_cover_size=current_app.config["COURSE_COVER_SIZE"])


@admin_bp.route("/courses/<int:course_id>/topics")
@login_required
@admin_required
def topics(course_id):
    course = Course.query.get_or_404(course_id)
    topics_list = Topic.query.filter_by(course_id=course.id).order_by(Topic.order_number.asc()).all()

    return render_template(
        "admin/topics.html",
        course=course,
        topics=topics_list
    )


@admin_bp.route("/courses/<int:course_id>/topics/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_topic(course_id):
    course = Course.query.get_or_404(course_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        order_number = request.form.get("order_number", "").strip()
        difficulty_level = request.form.get("difficulty_level", "").strip()

        if not title or not order_number:
            flash("Название темы и порядковый номер обязательны.", "danger")
            return redirect(url_for("admin.create_topic", course_id=course.id))

        try:
            order_number = int(order_number)
        except ValueError:
            flash("Порядковый номер должен быть числом.", "danger")
            return redirect(url_for("admin.create_topic", course_id=course.id))

        topic = Topic(
            course_id=course.id,
            title=title,
            description=description,
            order_number=order_number,
            difficulty_level=difficulty_level
        )

        db.session.add(topic)
        db.session.commit()

        flash("Тема успешно создана.", "success")
        return redirect(url_for("admin.topics", course_id=course.id))

    return render_template("admin/topic_form.html", course=course, topic=None)


@admin_bp.route("/topics/<int:topic_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_topic(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    course = topic.course

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        order_number = request.form.get("order_number", "").strip()
        difficulty_level = request.form.get("difficulty_level", "").strip()

        if not title or not order_number:
            flash("Название темы и порядковый номер обязательны.", "danger")
            return redirect(url_for("admin.edit_topic", topic_id=topic.id))

        try:
            topic.order_number = int(order_number)
        except ValueError:
            flash("Порядковый номер должен быть числом.", "danger")
            return redirect(url_for("admin.edit_topic", topic_id=topic.id))

        topic.title = title
        topic.description = description
        topic.difficulty_level = difficulty_level

        db.session.commit()

        flash("Тема успешно обновлена.", "success")
        return redirect(url_for("admin.topics", course_id=course.id))

    return render_template("admin/topic_form.html", course=course, topic=topic)


@admin_bp.route("/topics/<int:topic_id>/materials")
@login_required
@admin_required
def materials(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    materials_list = Material.query.filter_by(topic_id=topic.id).order_by(Material.created_at.desc()).all()

    return render_template(
        "admin/materials.html",
        topic=topic,
        materials=materials_list
    )


@admin_bp.route("/topics/<int:topic_id>/materials/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_material(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        difficulty_level = request.form.get("difficulty_level", "").strip()

        if not title or not content:
            flash("Название и содержание материала обязательны.", "danger")
            return redirect(url_for("admin.create_material", topic_id=topic.id))

        material = Material(
            topic_id=topic.id,
            title=title,
            content=content,
            difficulty_level=difficulty_level
        )

        db.session.add(material)
        db.session.commit()

        flash("Учебный материал успешно добавлен.", "success")
        return redirect(url_for("admin.materials", topic_id=topic.id))

    return render_template("admin/material_form.html", topic=topic, material=None)


@admin_bp.route("/materials/<int:material_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_material(material_id):
    material = Material.query.get_or_404(material_id)
    topic = material.topic

    if request.method == "POST":
        material.title = request.form.get("title", "").strip()
        material.content = request.form.get("content", "").strip()
        material.difficulty_level = request.form.get("difficulty_level", "").strip()

        if not material.title or not material.content:
            flash("Название и содержание материала обязательны.", "danger")
            return redirect(url_for("admin.edit_material", material_id=material.id))

        db.session.commit()

        flash("Материал успешно обновлён.", "success")
        return redirect(url_for("admin.materials", topic_id=topic.id))

    return render_template("admin/material_form.html", topic=topic, material=material)

@admin_bp.route("/topics/<int:topic_id>/tests")
@login_required
@admin_required
def tests(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    tests_list = (
        Test.query
        .filter_by(topic_id=topic.id)
        .order_by(Test.created_at.desc())
        .all()
    )

    return render_template(
        "admin/tests.html",
        topic=topic,
        tests=tests_list
    )


@admin_bp.route("/topics/<int:topic_id>/tests/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_test(topic_id):
    topic = Topic.query.get_or_404(topic_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        passing_score = request.form.get("passing_score", "60").strip()

        if not title:
            flash("Название теста обязательно.", "danger")
            return redirect(url_for("admin.create_test", topic_id=topic.id))

        try:
            passing_score = int(passing_score)
        except ValueError:
            flash("Проходной балл должен быть числом.", "danger")
            return redirect(url_for("admin.create_test", topic_id=topic.id))

        if passing_score < 0 or passing_score > 100:
            flash("Проходной балл должен быть от 0 до 100.", "danger")
            return redirect(url_for("admin.create_test", topic_id=topic.id))

        test = Test(
            topic_id=topic.id,
            title=title,
            description=description,
            passing_score=passing_score
        )

        db.session.add(test)
        db.session.commit()

        flash("Тест успешно создан.", "success")
        return redirect(url_for("admin.tests", topic_id=topic.id))

    return render_template("admin/test_form.html", topic=topic, test=None)


@admin_bp.route("/tests/<int:test_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_test(test_id):
    test = Test.query.get_or_404(test_id)
    topic = test.topic

    if request.method == "POST":
        test.title = request.form.get("title", "").strip()
        test.description = request.form.get("description", "").strip()
        passing_score = request.form.get("passing_score", "60").strip()

        if not test.title:
            flash("Название теста обязательно.", "danger")
            return redirect(url_for("admin.edit_test", test_id=test.id))

        try:
            test.passing_score = int(passing_score)
        except ValueError:
            flash("Проходной балл должен быть числом.", "danger")
            return redirect(url_for("admin.edit_test", test_id=test.id))

        if test.passing_score < 0 or test.passing_score > 100:
            flash("Проходной балл должен быть от 0 до 100.", "danger")
            return redirect(url_for("admin.edit_test", test_id=test.id))

        db.session.commit()

        flash("Тест успешно обновлён.", "success")
        return redirect(url_for("admin.tests", topic_id=topic.id))

    return render_template("admin/test_form.html", topic=topic, test=test)


@admin_bp.route("/tests/<int:test_id>/questions")
@login_required
@admin_required
def questions(test_id):
    test = Test.query.get_or_404(test_id)

    questions_list = (
        Question.query
        .filter_by(test_id=test.id)
        .order_by(Question.order_number.asc())
        .all()
    )

    return render_template(
        "admin/questions.html",
        test=test,
        questions=questions_list
    )


@admin_bp.route("/tests/<int:test_id>/questions/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_question(test_id):
    test = Test.query.get_or_404(test_id)

    if request.method == "POST":
        question_text = request.form.get("question_text", "").strip()
        order_number = request.form.get("order_number", "").strip()
        question_type = request.form.get("question_type", "choice")
        option_count = request.form.get("option_count", "4")
        correct_options = request.form.getlist("correct_options")
        correct_text_answer = request.form.get("correct_text_answer", "").strip()
        image = request.files.get("image")

        if not question_text or not order_number:
            flash("Текст вопроса и порядковый номер обязательны.", "danger")
            return redirect(url_for("admin.create_question", test_id=test.id))

        try:
            order_number = int(order_number)
        except ValueError:
            flash("Порядковый номер должен быть числом.", "danger")
            return redirect(url_for("admin.create_question", test_id=test.id))

        if question_type not in ["choice", "text"]:
            flash("Некорректный тип вопроса.", "danger")
            return redirect(url_for("admin.create_question", test_id=test.id))

        try:
            option_count = int(option_count)
        except ValueError:
            option_count = 4

        if option_count < 2:
            option_count = 2

        if option_count > 6:
            option_count = 6

        options = []

        if question_type == "choice":
            for index in range(1, option_count + 1):
                option_text = request.form.get(f"option_{index}", "").strip()

                if option_text:
                    options.append((index, option_text))

            if len(options) < 2:
                flash("Для вопроса с вариантами нужно заполнить минимум два варианта ответа.", "danger")
                return redirect(url_for("admin.create_question", test_id=test.id))

            filled_option_indexes = {str(index) for index, _ in options}
            selected_correct_indexes = set(correct_options)

            if not selected_correct_indexes:
                flash("Отметьте хотя бы один правильный вариант ответа.", "danger")
                return redirect(url_for("admin.create_question", test_id=test.id))

            if not selected_correct_indexes.issubset(filled_option_indexes):
                flash("Нельзя отмечать правильным пустой вариант ответа.", "danger")
                return redirect(url_for("admin.create_question", test_id=test.id))

        if question_type == "text":
            if not correct_text_answer:
                flash("Для текстового вопроса необходимо указать правильный ответ.", "danger")
                return redirect(url_for("admin.create_question", test_id=test.id))

        image_filename = None

        if image and image.filename:
            try:
                image_filename = process_question_image(
                    uploaded_file=image,
                    upload_folder=current_app.config["QUESTION_IMAGE_FOLDER"],
                    max_size=current_app.config["QUESTION_IMAGE_MAX_SIZE"],
                    filename_prefix="question",
                    output_format=current_app.config["IMAGE_OUTPUT_FORMAT"],
                    output_extension=current_app.config["IMAGE_OUTPUT_EXTENSION"]
                )
            except ValueError as error:
                flash(str(error), "danger")
                return redirect(url_for("admin.create_question", test_id=test.id))

        question = Question(
            test_id=test.id,
            question_text=question_text,
            order_number=order_number,
            question_type=question_type,
            correct_text_answer=correct_text_answer if question_type == "text" else None,
            image_filename=image_filename
        )

        db.session.add(question)
        db.session.flush()

        if question_type == "choice":
            for index, option_text in options:
                answer_option = AnswerOption(
                    question_id=question.id,
                    option_text=option_text,
                    is_correct=str(index) in correct_options
                )
                db.session.add(answer_option)

        db.session.commit()

        flash("Вопрос успешно добавлен.", "success")
        return redirect(url_for("admin.questions", test_id=test.id))

    return render_template("admin/question_form.html", test=test)


@admin_bp.route("/questions/<int:question_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_question(question_id):
    question = Question.query.get_or_404(question_id)
    test_id = question.test.id

    if question.image_filename:
        image_path = os.path.join(
            current_app.config["QUESTION_IMAGE_FOLDER"],
            question.image_filename
        )

        if os.path.exists(image_path):
            os.remove(image_path)

    db.session.delete(question)
    db.session.commit()

    flash("Вопрос удалён.", "success")
    return redirect(url_for("admin.questions", test_id=test_id))


@admin_bp.route("/tests/<int:test_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_test(test_id):
    test = Test.query.get_or_404(test_id)
    topic_id = test.topic.id

    for question in test.questions:
        if question.image_filename:
            image_path = os.path.join(
                current_app.config["QUESTION_IMAGE_FOLDER"],
                question.image_filename
            )

            if os.path.exists(image_path):
                os.remove(image_path)

    test_results = TestResult.query.filter_by(test_id=test.id).all()

    for result in test_results:
        Recommendation.query.filter_by(test_result_id=result.id).delete()

    TestResult.query.filter_by(test_id=test.id).delete()

    db.session.delete(test)
    db.session.commit()

    flash("Тест успешно удалён.", "success")
    return redirect(url_for("admin.tests", topic_id=topic_id))

@admin_bp.route("/users")
@login_required
@only_admin_required
def users():
    search_query = request.args.get("q", "").strip()

    if search_query:
        users_list = (
            User.query
            .filter(
                (User.login == search_query) | (User.email == search_query)
            )
            .order_by(User.created_at.desc())
            .all()
        )
        is_search = True
    else:
        users_list = (
            User.query
            .order_by(User.created_at.desc())
            .limit(10)
            .all()
        )
        is_search = False

    return render_template(
        "admin/users.html",
        users=users_list,
        search_query=search_query,
        is_search=is_search
    )


@admin_bp.route("/users/save-changes", methods=["POST"])
@login_required
@only_admin_required
def save_user_changes():
    allowed_roles = ["student", "teacher", "admin"]
    updated_count = 0
    deleted_count = 0

    delete_ids = request.form.getlist("delete_users")

    # Сначала проверяем, не пытается ли администратор удалить сам себя
    if str(current_user.id) in delete_ids:
        flash("Нельзя удалить собственную учётную запись.", "danger")
        return redirect(url_for("admin.users"))

    # Обновление ролей
    for field_name, new_role in request.form.items():
        if not field_name.startswith("role_"):
            continue

        try:
            user_id = int(field_name.replace("role_", ""))
        except ValueError:
            continue

        if new_role not in allowed_roles:
            continue

        user = User.query.get(user_id)

        if user is None:
            continue

        # Если пользователь отмечен на удаление, роль обновлять не нужно
        if str(user.id) in delete_ids:
            continue

        if user.id == current_user.id and new_role != "admin":
            flash("Нельзя убрать роль администратора у собственной учётной записи.", "danger")
            return redirect(url_for("admin.users"))

        if user.role != new_role:
            user.role = new_role
            updated_count += 1

    # Физическое удаление пользователей, отмеченных в форме
    for user_id in delete_ids:
        try:
            user_id = int(user_id)
        except ValueError:
            continue

        user = User.query.get(user_id)

        if user is None:
            continue

        if user.id == current_user.id:
            continue

        user_results = TestResult.query.filter_by(user_id=user.id).all()

        for result in user_results:
            Recommendation.query.filter_by(test_result_id=result.id).delete()

        Recommendation.query.filter_by(user_id=user.id).delete()
        TestResult.query.filter_by(user_id=user.id).delete()

        db.session.delete(user)
        deleted_count += 1

    db.session.commit()

    messages = []

    if updated_count > 0:
        messages.append(f"изменено ролей: {updated_count}")

    if deleted_count > 0:
        messages.append(f"удалено пользователей: {deleted_count}")

    if messages:
        flash("Изменения сохранены: " + ", ".join(messages) + ".", "success")
    else:
        flash("Изменений не обнаружено.", "info")

    return redirect(url_for("admin.users"))

