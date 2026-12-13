import uuid
from io import BytesIO
from pathlib import Path
from fastapi import UploadFile, HTTPException
from PIL import Image
from ..config import settings

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
WEB_NATIVE_FORMATS = {
    'JPEG': '.jpg',
    'JPG': '.jpg',
    'PNG': '.png',
    'WEBP': '.webp',
    'GIF': '.gif',
    'AVIF': '.avif',
}


def save_image_bytes(content: bytes, user_id: int, ext: str = '.jpg') -> str:
    """
    Validates raw image bytes across any Pillow-supported format and saves
    a browser-compatible image file partitioned by user_id.
    """
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds the 10 MB limit."
        )

    try:
        with Image.open(BytesIO(content)) as im:
            im.load()
            fmt = (im.format or '').upper()
            ext_out = WEB_NATIVE_FORMATS.get(fmt)
            out_bytes = content

            if not ext_out:
                has_alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
                buf = BytesIO()
                if has_alpha:
                    im.convert('RGBA').save(buf, format='PNG')
                    ext_out = '.png'
                else:
                    im.convert('RGB').save(buf, format='JPEG', quality=92)
                    ext_out = '.jpg'
                out_bytes = buf.getvalue()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted file. Please provide a valid image."
        )

    user_upload_dir = Path(settings.upload_dir) / str(user_id)
    user_upload_dir.mkdir(parents=True, exist_ok=True)

    unique_name = f"{uuid.uuid4().hex}{ext_out}"
    target_path = user_upload_dir / unique_name

    with open(target_path, 'wb') as f:
        f.write(out_bytes)

    return f"uploads/{user_id}/{unique_name}"


def save_uploaded_image(file: UploadFile, user_id: int) -> str:
    """
    Saves an uploaded image file of any valid image format partitioned by user_id.
    Returns relative path (e.g. 'uploads/1/uuid.jpg') for database storage.
    """
    filename = file.filename or 'upload.jpg'
    ext = Path(filename).suffix.lower() or '.jpg'
    file.file.seek(0)
    content = file.file.read()
    return save_image_bytes(content, user_id=user_id, ext=ext)
