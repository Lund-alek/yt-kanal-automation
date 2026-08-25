import json
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from . import config

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _get_credentials():
    creds = None
    if config.YOUTUBE_TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(config.YOUTUBE_TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not config.YOUTUBE_CLIENT_SECRET_FILE.exists():
                raise FileNotFoundError(
                    f"Missing OAuth client secret at {config.YOUTUBE_CLIENT_SECRET_FILE}. "
                    "Create one in Google Cloud Console (Desktop app type) and place it there."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(config.YOUTUBE_CLIENT_SECRET_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)
        config.YOUTUBE_TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        config.YOUTUBE_TOKEN_FILE.write_text(creds.to_json())
    return creds


def upload_video(video_path, title, description, tags, thumbnail_path=None, is_short=False):
    creds = _get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    privacy_status = "public" if config.AUTO_PUBLISH else "unlisted"
    full_title = title if not is_short else f"{title} #Shorts"

    body = {
        "snippet": {
            "title": full_title[:100],
            "description": description,
            "tags": tags,
            "categoryId": "27",  # Education
        },
        "status": {"privacyStatus": privacy_status, "selfDeclaredMadeForKids": False},
    }

    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
    video_id = response["id"]

    thumbnail_set = False
    if thumbnail_path and Path(thumbnail_path).exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id, media_body=MediaFileUpload(str(thumbnail_path))
            ).execute()
            thumbnail_set = True
        except HttpError as e:
            print(
                f"Warning: could not set custom thumbnail ({e.status_code}): "
                "the channel likely needs phone verification at youtube.com/features. "
                "The video uploaded fine and got YouTube's auto-generated thumbnail instead."
            )

    return {
        "video_id": video_id,
        "url": f"https://youtu.be/{video_id}",
        "privacy_status": privacy_status,
        "thumbnail_set": thumbnail_set,
    }
