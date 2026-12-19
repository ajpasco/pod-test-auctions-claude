from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.fields import says

_WRONG_FILE = "Use JPEG, PNG or HEIC files up to 10 MB."


class PhotoIn(BaseModel):
    """A file the seller wants to upload. The stored file is checked again."""

    content_type: Annotated[
        Literal["image/jpeg", "image/png", "image/heic"], says(_WRONG_FILE)
    ]
    size_bytes: Annotated[int, Field(ge=1, le=10 * 1024 * 1024), says(_WRONG_FILE)]


class PhotoCopiesOut(BaseModel):
    """The addresses of a photo's copies, 400, 800 and 1,600 pixels wide."""

    small_url: str
    medium_url: str
    large_url: str


class PhotoOut(BaseModel):
    """A photo as its seller sees it. `copies` is there once `state` is `ready`."""

    id: int
    state: Literal["checking", "ready", "refused"]
    copies: PhotoCopiesOut | None


class PhotoUploadOut(BaseModel):
    """Where the browser sends the file, with PUT and the content type it named."""

    photo: PhotoOut
    upload_url: str


class PhotosOut(BaseModel):
    photos: list[PhotoOut]
