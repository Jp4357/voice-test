import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydrive2.auth import GoogleAuth
from pydrive2.drive import GoogleDrive

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://172.16.10.6:8080",
        "http://localhost:8080",
        "http://localhost:8501",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# Google Drive setup
def initialize_google_drive():
    try:
        gauth = GoogleAuth("settings.yaml")

        # Try to load saved credentials
        gauth.LoadCredentialsFile("credentials.json")

        if gauth.credentials is None:
            print("No valid credentials found. Opening browser for authentication...")
            gauth.LocalWebserverAuth()
        elif gauth.access_token_expired:
            print("Refreshing expired credentials...")
            gauth.Refresh()
        else:
            gauth.Authorize()

        # Save credentials for next run
        gauth.SaveCredentialsFile("credentials.json")

        return GoogleDrive(gauth)

    except Exception as e:
        print(f"Authentication error: {e}")
        return None


try:
    drive = initialize_google_drive()
    if drive:
        print("Google Drive initialized successfully!")
    else:
        print("Google Drive initialization failed!")
except Exception as e:
    print(f"Error initializing Google Drive: {e}")
    drive = None


def find_or_create_user_folder(user_name):
    """Find existing user folder or create new one"""
    try:
        # Clean user name for folder name
        clean_name = "".join(
            c for c in user_name if c.isalnum() or c in (" ", "-", "_")
        ).strip()
        folder_name = f"VoiceRecordings_{clean_name}"

        print(f"Looking for folder: {folder_name}")

        # Search for existing folder
        folder_list = drive.ListFile(
            {
                "q": f"title='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            }
        ).GetList()

        if folder_list:
            # Folder exists
            folder_id = folder_list[0]["id"]
            print(f"Found existing folder with ID: {folder_id}")
            return folder_id, folder_name
        else:
            # Create new folder
            print(f"Creating new folder: {folder_name}")
            folder_metadata = {
                "title": folder_name,
                "mimeType": "application/vnd.google-apps.folder",
            }
            folder = drive.CreateFile(folder_metadata)
            folder.Upload()

            folder_id = folder["id"]
            print(f"Created new folder with ID: {folder_id}")
            return folder_id, folder_name

    except Exception as e:
        print(f"Error handling user folder: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to create/find user folder: {str(e)}"
        )


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "google_drive_connected": drive is not None,
        "message": "Backend is running with user folder support",
        "server_info": "Running on http://172.16.10.6:8001",
    }


@app.get("/test")
async def test_endpoint():
    return {"message": "Test successful", "server": "172.16.10.6:8001"}


@app.post("/upload")
async def upload_audio(file: UploadFile = File(...), user_name: str = Form(...)):
    print(f"Received upload request for: {file.filename} from user: {user_name}")

    # Check if Google Drive is available
    if drive is None:
        print("Google Drive not initialized")
        raise HTTPException(
            status_code=500, detail="Google Drive not initialized. Check server logs."
        )

    # Validate user name
    if not user_name or not user_name.strip():
        raise HTTPException(status_code=400, detail="User name is required")

    # Validate file type
    if not file.filename.lower().endswith((".mp3", ".wav", ".webm")):
        print(f"Invalid file type: {file.filename}")
        raise HTTPException(
            status_code=400, detail="Only MP3, WAV, and WEBM files allowed"
        )

    try:
        # Read file content into memory first
        print("Reading file content...")
        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Empty file uploaded")

        print(f"File size: {len(content)} bytes")

        # Find or create user folder
        folder_id, folder_name = find_or_create_user_folder(user_name.strip())

        # Use system temp directory
        temp_dir = tempfile.gettempdir()
        print(f"Using temp directory: {temp_dir}")

        # Create temp file
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=os.path.splitext(file.filename)[1], dir=temp_dir
        ) as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name

        print(f"Temp file created: {temp_path}")
        print(f"Uploading to Google Drive folder: {folder_name}")

        # Upload to Google Drive in user's folder
        gfile = drive.CreateFile(
            {
                "title": file.filename,
                "parents": [{"id": folder_id}],  # Upload to user's folder
            }
        )
        gfile.SetContentFile(temp_path)
        gfile.Upload()

        print(f"Upload successful, file ID: {gfile['id']}")

        # Make shareable
        gfile.InsertPermission({"type": "anyone", "value": "anyone", "role": "reader"})

        print("Permissions set, returning response...")

        # Get folder link
        folder_link = f"https://drive.google.com/drive/folders/{folder_id}"
        file_link = f"https://drive.google.com/file/d/{gfile['id']}/view"

        response_data = {
            "message": "Upload successful",
            "filename": file.filename,
            "user_name": user_name.strip(),
            "folder_name": folder_name,
            "folder_link": folder_link,
            "file_link": file_link,
            "drive_link": file_link,  # For backward compatibility
            "file_id": gfile["id"],
            "folder_id": folder_id,
        }

        print(f"Response: {response_data}")
        return response_data

    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

    finally:
        # Clean up temp file
        try:
            if "temp_path" in locals():
                os.unlink(temp_path)
                print("Temp file cleaned up")
        except Exception as e:
            print(f"Failed to clean temp file: {e}")


@app.get("/folders/{user_name}")
async def get_user_files(user_name: str):
    """Get list of files for a specific user"""
    if drive is None:
        raise HTTPException(status_code=500, detail="Google Drive not initialized")

    try:
        # Find user folder
        clean_name = "".join(
            c for c in user_name if c.isalnum() or c in (" ", "-", "_")
        ).strip()
        folder_name = f"VoiceRecordings_{clean_name}"

        folder_list = drive.ListFile(
            {
                "q": f"title='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            }
        ).GetList()

        if not folder_list:
            return {"message": "No folder found for user", "files": []}

        folder_id = folder_list[0]["id"]

        # Get files in user folder
        file_list = drive.ListFile(
            {"q": f"'{folder_id}' in parents and trashed=false"}
        ).GetList()

        files = []
        for file in file_list:
            files.append(
                {
                    "name": file["title"],
                    "id": file["id"],
                    "link": f"https://drive.google.com/file/d/{file['id']}/view",
                    "created_date": file.get("createdDate", "Unknown"),
                    "modified_date": file.get("modifiedDate", "Unknown"),
                }
            )

        return {
            "user_name": user_name,
            "folder_name": folder_name,
            "folder_id": folder_id,
            "folder_link": f"https://drive.google.com/drive/folders/{folder_id}",
            "files": files,
            "total_files": len(files),
        }

    except Exception as e:
        print(f"Error getting user files: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get user files: {str(e)}"
        )


# if __name__ == "__main__":
#     import uvicorn

#     uvicorn.run(app, host="0.0.0.0", port=8000, workers=4)
