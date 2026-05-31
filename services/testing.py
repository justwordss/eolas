from models import Question, AnswerOption


def normalize_text_answer(value):
    return value.strip().lower().replace("ё", "е")


def check_test_answers(test, submitted_answers):
    questions = (
        Question.query
        .filter_by(test_id=test.id)
        .order_by(Question.order_number.asc())
        .all()
    )

    total_questions = len(questions)
    correct_answers = 0

    if total_questions == 0:
        return 0, 0, 0

    for question in questions:
        if question.question_type == "choice":
            selected_option_ids = submitted_answers.getlist(f"question_{question.id}")

            selected_ids = set()

            for option_id in selected_option_ids:
                try:
                    selected_ids.add(int(option_id))
                except ValueError:
                    continue

            correct_ids = {
                option.id
                for option in question.options
                if option.is_correct
            }

            if selected_ids and selected_ids == correct_ids:
                correct_answers += 1

        elif question.question_type == "text":
            user_answer = submitted_answers.get(f"question_{question.id}", "")
            correct_answer = question.correct_text_answer or ""

            if normalize_text_answer(user_answer) == normalize_text_answer(correct_answer):
                correct_answers += 1

    score_percent = round((correct_answers / total_questions) * 100, 2)

    return correct_answers, total_questions, score_percent