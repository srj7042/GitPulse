import io
import zipfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/extension", tags=["extension"])

EXTENSION_DIR = Path(__file__).resolve().parents[3] / "extension"


@router.get("/download")
def download_extension_zip():
    if not EXTENSION_DIR.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Extension directory not found",
        )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(EXTENSION_DIR.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(EXTENSION_DIR)
                zf.write(file_path, arcname=str(rel))
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="gitpulse-extension.zip"',
        },
    )
