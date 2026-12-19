from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_IMAGE_SIZE = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

MAX_VIDEO_SIZE = 100 * 1024 * 1024
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "m4v"}


def _read_header(uploaded_file, size=16):
    position = uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
    try:
        return uploaded_file.read(size)
    finally:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(position)


def validate_uploaded_image(image):
    if image.size > MAX_IMAGE_SIZE:
        raise serializers.ValidationError("Фото должно быть меньше 8 МБ.")
    extension = image.name.rsplit(".", 1)[-1].lower() if "." in image.name else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise serializers.ValidationError("Поддерживаются JPG, PNG и WebP.")
    try:
        position = image.tell() if hasattr(image, "tell") else 0
        with Image.open(image) as picture:
            width, height = picture.size
            if width * height > MAX_IMAGE_PIXELS:
                raise serializers.ValidationError(
                    "Разрешение изображения слишком большое."
                )
            picture.verify()
            image_format = picture.format
        if hasattr(image, "seek"):
            image.seek(position)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError):
        raise serializers.ValidationError(
            "Файл повреждён или не является изображением JPG, PNG или WebP."
        )
    if image_format not in ALLOWED_FORMATS:
        raise serializers.ValidationError("Поддерживаются только настоящие изображения JPG, PNG и WebP.")
    return image


def validate_uploaded_video(video):
    if video.size > MAX_VIDEO_SIZE:
        raise serializers.ValidationError("Видео должно быть меньше 100 МБ.")
    extension = video.name.rsplit(".", 1)[-1].lower() if "." in video.name else ""
    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise serializers.ValidationError("Поддерживаются видео MP4, WebM и MOV.")
    try:
        header = _read_header(video)
    except (OSError, ValueError):
        raise serializers.ValidationError("Не удалось прочитать видеофайл.")
    is_iso_video = (
        extension in {"mp4", "mov", "m4v"}
        and len(header) >= 8
        and header[4:8] == b"ftyp"
    )
    is_webm = extension == "webm" and header.startswith(b"\x1a\x45\xdf\xa3")
    if not (is_iso_video or is_webm):
        raise serializers.ValidationError(
            "Файл повреждён или не является видео MP4, WebM или MOV."
        )
    return video
