import os
from uuid import uuid4

from PIL import Image, ImageOps


ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def process_uploaded_image(
    uploaded_file,
    upload_folder,
    target_size,
    filename_prefix,
    output_format="PNG",
    output_extension="png"
):

    if uploaded_file is None or uploaded_file.filename == "":
        return None

    original_filename = uploaded_file.filename.lower()
    _, extension = os.path.splitext(original_filename)

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Допустимые форматы изображения: PNG, JPG, JPEG, WEBP.")

    os.makedirs(upload_folder, exist_ok=True)

    final_filename = f"{filename_prefix}_{uuid4().hex}.{output_extension}"
    final_path = os.path.join(upload_folder, final_filename)

    try:
        with Image.open(uploaded_file) as image:
            image = ImageOps.exif_transpose(image)

            if output_format.upper() == "PNG":
                image = image.convert("RGBA")
            else:
                image = image.convert("RGB")

            image = crop_to_aspect_ratio(image, target_size)
            image = image.resize(target_size, Image.Resampling.LANCZOS)

            image.save(final_path, output_format.upper())

    except Exception:
        if os.path.exists(final_path):
            os.remove(final_path)

        raise ValueError("Не удалось обработать изображение. Загрузите корректный файл изображения.")

    return final_filename


def crop_to_aspect_ratio(image, target_size):

    target_width, target_height = target_size
    target_ratio = target_width / target_height

    width, height = image.size
    current_ratio = width / height

    if current_ratio > target_ratio:
        # Изображение слишком широкое — обрезаем по бокам
        new_width = int(height * target_ratio)
        left = (width - new_width) // 2
        right = left + new_width
        top = 0
        bottom = height
    else:
        # Изображение слишком высокое — обрезаем сверху и снизу
        new_height = int(width / target_ratio)
        top = (height - new_height) // 2
        bottom = top + new_height
        left = 0
        right = width

    return image.crop((left, top, right, bottom))


def delete_file_if_exists(folder, filename):
    if not filename:
        return

    path = os.path.join(folder, filename)

    if os.path.exists(path):
        os.remove(path)

def process_question_image(
    uploaded_file,
    upload_folder,
    max_size,
    filename_prefix="question",
    output_format="PNG",
    output_extension="png"
):
    if uploaded_file is None or uploaded_file.filename == "":
        return None

    original_filename = uploaded_file.filename.lower()
    _, extension = os.path.splitext(original_filename)

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Допустимые форматы изображения: PNG, JPG, JPEG, WEBP.")

    os.makedirs(upload_folder, exist_ok=True)

    final_filename = f"{filename_prefix}_{uuid4().hex}.{output_extension}"
    final_path = os.path.join(upload_folder, final_filename)

    try:
        with Image.open(uploaded_file) as image:
            image = ImageOps.exif_transpose(image)

            if output_format.upper() == "PNG":
                image = image.convert("RGBA")
            else:
                image = image.convert("RGB")

            image.thumbnail(max_size, Image.Resampling.LANCZOS)

            image.save(final_path, output_format.upper())

    except Exception:
        if os.path.exists(final_path):
            os.remove(final_path)

        raise ValueError("Не удалось обработать изображение вопроса.")

    return final_filename