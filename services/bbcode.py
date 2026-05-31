import html
import re
from markupsafe import Markup


ALLOWED_IMAGE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")


def render_bbcode_to_html(text):
    """
    Преобразует BBCode в безопасный HTML.

    Важно:
    1. Сначала экранируем весь пользовательский текст.
    2. Потом заменяем разрешённые BBCode-теги на HTML.
    """

    if not text:
        return Markup("")

    safe_text = html.escape(text)

    # Блочные теги
    safe_text = re.sub(
        r"\[h2\](.*?)\[/h2\]",
        r"<h2>\1</h2>",
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[h3\](.*?)\[/h3\]",
        r"<h3>\1</h3>",
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[quote\](.*?)\[/quote\]",
        r'<blockquote class="blockquote border-start ps-3 text-muted">\1</blockquote>',
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[code\](.*?)\[/code\]",
        lambda match: f'<pre class="bg-light border rounded p-3"><code>{match.group(1)}</code></pre>',
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[codef\](.*?)\[/codef\]",
        lambda match: f'<code>{match.group(1)}</code>',
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    # Строчные теги
    safe_text = re.sub(
        r"\[b\](.*?)\[/b\]",
        r"<strong>\1</strong>",
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[i\](.*?)\[/i\]",
        r"<em>\1</em>",
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[u\](.*?)\[/u\]",
        r"<u>\1</u>",
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    safe_text = re.sub(
        r"\[color=(.*?)\](.*?)\[/color\]",
        replace_color,
        safe_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    # Перенос строки
    safe_text = re.sub(
        r"\[br\]",
        r"<br>",
        safe_text,
        flags=re.IGNORECASE
    )

    # Изображения
    safe_text = replace_figures(safe_text)
    safe_text = replace_images(safe_text)
    safe_text = replace_galleries(safe_text)

    # Обычные переносы строк превращаем в <br>
    safe_text = safe_text.replace("\n", "<br>")

    return Markup(safe_text)


def replace_images(text):
    def image_replacer(match):
        image_url = match.group(1).strip()

        if not is_allowed_image_url(image_url):
            return ""

        return (
            f'<div class="material-image-wrapper">'
            f'<img src="{image_url}" '
            f'alt="Изображение материала" '
            f'class="material-image">'
            f'</div>'
        )

    return re.sub(
        r"\[img\](.*?)\[/img\]",
        image_replacer,
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

def is_allowed_image_url(url):
    """
    Проверяет, что ссылка на изображение безопасна для вставки.
    Разрешаются только http/https ссылки на популярные форматы изображений.
    """

    if not url.startswith(("http://", "https://")):
        return False

    lowered_url = url.lower()

    allowed_extensions = (
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif"
    )

    return lowered_url.endswith(allowed_extensions)

def is_allowed_color(value):
    value = value.strip().lower()

    allowed_names = {
        "red", "green", "blue", "black", "white", "gray", "grey",
        "yellow", "orange", "purple", "pink", "brown"
    }

    if value in allowed_names:
        return True

    hex_pattern = r"^#[0-9a-f]{6}$"
    return re.match(hex_pattern, value) is not None

def replace_color(match):
    color = match.group(1).strip()
    content = match.group(2)

    if not is_allowed_color(color):
        return content

    return f'<span style="color: {color};">{content}</span>'

def replace_figures(text):
    def figure_replacer(match):
        image_url = match.group(1).strip()
        caption = match.group(2).strip()

        if not is_allowed_image_url(image_url):
            return ""

        return (
            f'<figure class="bb-figure">'
            f'<img src="{image_url}" alt="{caption}" class="bb-figure-image">'
            f'<figcaption class="bb-figure-caption">{caption}</figcaption>'
            f'</figure>'
        )

    return re.sub(
        r"\[figure=(.*?)\](.*?)\[/figure\]",
        figure_replacer,
        text,
        flags=re.IGNORECASE | re.DOTALL
    )


def replace_galleries(text):
    return re.sub(
        r"\[gallery\](.*?)\[/gallery\]",
        r'<div class="bb-gallery">\1</div>',
        text,
        flags=re.IGNORECASE | re.DOTALL
    )