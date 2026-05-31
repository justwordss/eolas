from models import Topic, Test


def define_mastery_level(score_percent):
    if score_percent < 60:
        return "Низкий"
    elif score_percent < 80:
        return "Средний"
    else:
        return "Высокий"


def find_next_topic(current_topic):
    return (
        Topic.query
        .filter(
            Topic.course_id == current_topic.course_id,
            Topic.order_number > current_topic.order_number
        )
        .order_by(Topic.order_number.asc())
        .first()
    )


def find_next_test(current_test):
    return (
        Test.query
        .filter(
            Test.topic_id == current_test.topic_id,
            Test.id > current_test.id
        )
        .order_by(Test.id.asc())
        .first()
    )


def generate_recommendation(score_percent, current_topic, current_test=None):
    mastery_level = define_mastery_level(score_percent)

    if mastery_level == "Низкий":
        return {
            "mastery_level": mastery_level,
            "recommendation_type": "repeat",
            "recommended_topic": current_topic,
            "recommended_test": current_test,
            "recommendation_text": (
                "Рекомендуется повторить текущую тему и ещё раз изучить учебный материал."
            )
        }

    if mastery_level == "Средний":
        return {
            "mastery_level": mastery_level,
            "recommendation_type": "practice",
            "recommended_topic": current_topic,
            "recommended_test": current_test,
            "recommendation_text": (
                "Материал усвоен частично. Рекомендуется повторить сложные моменты "
                "и пройти тест повторно."
            )
        }

    if current_test is not None:
        next_test = find_next_test(current_test)

        if next_test:
            return {
                "mastery_level": mastery_level,
                "recommendation_type": "next_test",
                "recommended_topic": current_topic,
                "recommended_test": next_test,
                "recommendation_text": (
                    "Тема успешно усвоена по текущему тесту. Рекомендуется перейти к следующему тесту этой темы."
                )
            }

    next_topic = find_next_topic(current_topic)

    if next_topic:
        return {
            "mastery_level": mastery_level,
            "recommendation_type": "next_topic",
            "recommended_topic": next_topic,
            "recommended_test": None,
            "recommendation_text": (
                "Все тесты текущей темы успешно пройдены. Рекомендуется перейти к следующей теме курса."
            )
        }

    return {
        "mastery_level": mastery_level,
        "recommendation_type": "course_completed",
        "recommended_topic": current_topic,
        "recommended_test": None,
        "recommendation_text": (
            "Поздравляем! Все темы курса успешно пройдены."
        )
    }