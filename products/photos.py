from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

ALLOWED_FORMATS = ('JPEG', 'PNG', 'WEBP')
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_SIDE_PIXELS = 1920
WEBP_QUALITY = 85


def optimize_photo(upload):
    """Validate an uploaded photo and return a web version without metadata."""
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValidationError(
            'A foto “%(name)s” é grande demais. O limite é 10 MB por foto.',
            code='photo_too_large',
            params={'name': upload.name},
        )

    output = BytesIO()
    try:
        upload.seek(0)
        with Image.open(upload, formats=ALLOWED_FORMATS) as source:
            photo = ImageOps.exif_transpose(source)
            # Keep only the color profile. A CMYK profile is useless after conversion.
            icc_profile = None if photo.mode == 'CMYK' else photo.info.get('icc_profile')
            photo = photo.convert('RGBA' if photo.has_transparency_data else 'RGB')
            photo.thumbnail((MAX_SIDE_PIXELS, MAX_SIDE_PIXELS))
            photo.save(output, 'WEBP', quality=WEBP_QUALITY, icc_profile=icc_profile)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValidationError(
            'O arquivo “%(name)s” não é uma foto JPEG, PNG ou WebP válida.',
            code='invalid_photo',
            params={'name': upload.name},
        ) from error

    return ContentFile(output.getvalue(), name=f'{Path(upload.name).stem}.webp')
