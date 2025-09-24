import streamlit as st
import requests
import io
import tempfile
import os
from datetime import datetime

st.set_page_config(page_title="Voice Recorder", page_icon="🎤", layout="centered")

# Backend URL
# BACKEND_URL = "http://172.16.10.6:8001"
BACKEND_URL = "http://localhost:8000"

# Initialize session state
if "user_name" not in st.session_state:
    st.session_state.user_name = None
if "user_logged_in" not in st.session_state:
    st.session_state.user_logged_in = False
if "user_folder_info" not in st.session_state:
    st.session_state.user_folder_info = None


def show_login_screen():
    """Display the user name entry screen"""
    st.title("🎙️ Voice Recorder for LLM Fine-Tuning")
    st.markdown("### Please enter your name to start contributing voice data")

    st.info(
        """
    **Welcome to our voice data collection project!** 
    
    We're building a dataset to fine-tune Whisper AI models. Your voice recordings will help improve 
    speech recognition technology. All recordings will be organized in your personal Google Drive folder.
    """
    )

    # Create a centered container
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("---")

        # Name input form
        with st.form("user_login_form"):
            user_name = st.text_input(
                "Enter your full name:",
                placeholder="Your full name",
                max_chars=50,
                help="This will be used to create your personal folder in Google Drive",
            )

            submitted = st.form_submit_button(
                "Start Recording Session", type="primary", use_container_width=True
            )

            if submitted:
                if user_name and user_name.strip():
                    # Validate name (basic validation)
                    if len(user_name.strip()) >= 2:
                        st.session_state.user_name = user_name.strip()
                        st.session_state.user_logged_in = True
                        st.success(f"Welcome to the project, {user_name}!")
                        st.rerun()
                    else:
                        st.error("Please enter a valid name (at least 2 characters)")
                else:
                    st.error("Please enter your name to continue")

        st.markdown("---")
        st.markdown(
            """
        **What happens next:**
        • A dedicated folder will be created in Google Drive with your name
        • You'll see detailed recording guidelines for optimal AI training data
        • All your recordings will be automatically organized and saved
        """
        )

        st.markdown(
            "**Privacy:** Your recordings are used solely for AI model training purposes."
        )


def get_user_files():
    """Get user's files from their Google Drive folder"""
    try:
        response = requests.get(
            f"{BACKEND_URL}/folders/{st.session_state.user_name}", timeout=10
        )
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except Exception as e:
        print(f"Error getting user files: {e}")
        return None


def show_user_files():
    """Display user's existing files"""
    with st.expander("📁 My Recordings", expanded=False):
        if st.button("🔄 Refresh Files"):
            st.session_state.user_folder_info = get_user_files()

        folder_info = st.session_state.user_folder_info or get_user_files()

        if folder_info and folder_info.get("files"):
            st.markdown(f"**Folder:** {folder_info['folder_name']}")
            st.markdown(f"**Total Files:** {folder_info['total_files']}")
            st.markdown(
                f"[📂 Open Folder in Google Drive]({folder_info['folder_link']})"
            )

            st.markdown("---")

            for i, file in enumerate(folder_info["files"]):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**{file['name']}**")
                    st.caption(
                        f"Created: {file['created_date'][:19].replace('T', ' ')}"
                    )
                with col2:
                    st.markdown(f"[🔗 Open]({file['link']})")

                if i < len(folder_info["files"]) - 1:
                    st.markdown("---")
        else:
            st.info("No recordings found. Start recording to create your first file!")
            if folder_info:
                st.markdown(
                    f"[📂 Open Your Folder]({folder_info.get('folder_link', '#')})"
                )


def show_main_app():
    """Display the main voice recording application"""
    # Header with user info
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("🎙️ Voice Recorder for LLM Fine-Tuning")
        st.markdown(f"Welcome back, **{st.session_state.user_name}**!")

    with col2:
        if st.button("Logout", type="secondary"):
            st.session_state.user_logged_in = False
            st.session_state.user_name = None
            st.session_state.user_folder_info = None
            st.rerun()

    st.markdown(
        "Record your voice for LLM fine-tuning and save it to your personal Google Drive folder"
    )

    # Recording Instructions for LLM Fine-tuning
    st.markdown("---")
    st.markdown("### 📋 Recording Instructions for LLM Fine-Tuning")

    st.info(
        """
    **We are collecting voice recordings to fine-tune a Whisper model. Please follow these guidelines:**
    """
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            """
        **⏱️ Duration & Quality:**
        • Keep recordings under **30 seconds**
        • Speak clearly in a **natural way**
        • Use your **normal speaking pace**
        • Complete full sentences or phrases
        
        **🎯 Content Guidelines:**
        • Speak in a **consistent language**
        • Avoid mixing languages in one recording
        • Use varied vocabulary and sentence structures
        • Include different types of content (questions, statements, etc.)
        """
        )

    with col2:
        st.markdown(
            """
        **🔊 Audio Environment:**
        • Background noise is **allowed** but shouldn't overpower speech
        • Avoid extremely loud background sounds
        • Record in a quiet environment when possible
        • Maintain consistent distance from microphone
        
        **❌ What to Avoid:**
        • Mumbling or unclear pronunciation
        • Speaking too fast or too slow
        • Overlapping speech or interruptions
        • Extremely noisy environments
        """
        )

    with st.expander("💡 Additional Tips for Best Results"):
        st.markdown(
            """
        **For optimal Whisper model training:**
        
        1. **Pronunciation**: Enunciate words clearly without over-articulating
        2. **Consistency**: Use the same recording setup for all your recordings
        3. **Content Variety**: Record different types of speech patterns
        4. **Natural Flow**: Speak as you would in normal conversation
        5. **Pauses**: Include natural pauses between sentences
        6. **Volume**: Maintain consistent speaking volume throughout
        7. **Emotions**: Include varied emotional tones (happy, neutral, serious)
        8. **Accents**: Your natural accent is valuable - don't try to change it
        
        **Technical Notes:**
        • WAV format provides best quality for training
        • Recordings will be automatically organized in your personal folder
        • Each recording should contain meaningful speech content
        """
        )

    # Show user's existing files
    show_user_files()

    # Security notice
    if not st.session_state.get("security_notice_shown", False):
        st.warning(
            """
        **Important for Audio Recording:**
        - Grant microphone permissions when prompted
        - For best results, use Chrome or Firefox
        - If recording doesn't work, try accessing via localhost or HTTPS
        """
        )
        st.session_state.security_notice_shown = True

    # Audio recording section
    st.subheader("🎤 Record New Audio")

    # Troubleshooting info
    with st.expander("🔧 Audio Recording Troubleshooting"):
        st.markdown(
            """
        **If the record button is not responding:**
        
        1. **Check browser permissions**: Look for microphone icon in address bar
        2. **Allow microphone access**: Click "Allow" when prompted
        3. **Try different browser**: Chrome and Firefox work best
        4. **Check microphone**: Ensure your microphone is working
        5. **Refresh page**: Sometimes permissions need a page refresh
        
        **For Whisper Fine-tuning Quality:**
        - Use a **consistent microphone** for all recordings
        - Record in the **same environment** when possible
        - **Test your setup** with a short recording first
        - Ensure your microphone **input levels** are appropriate
        
        **Browser Requirements:**
        - ✅ Chrome: Fully supported (Recommended)
        - ✅ Firefox: Fully supported  
        - ⚠️ Safari: Limited support
        - ✅ Edge: Supported
        """
        )

    st.markdown("---")

    # Audio input with error handling
    try:
        audio_file = st.audio_input("Click to record your voice")

        if audio_file is not None:
            st.success("✅ Audio recorded successfully!")

            # Display audio player
            st.audio(audio_file, format="audio/wav")

            # Get file size info and estimate duration
            audio_bytes = audio_file.getvalue()
            file_size_kb = len(audio_bytes) / 1024

            # Rough duration estimation (this is approximate)
            # For WAV files, duration ≈ file_size / (sample_rate * channels * bit_depth / 8)
            # Assuming 16-bit, mono, 44.1kHz: duration ≈ file_size / 88200
            estimated_duration = len(audio_bytes) / 88200  # Rough estimate in seconds

            # Duration check
            if estimated_duration > 30:
                st.warning(
                    f"⚠️ **Recording appears to be over 30 seconds** (≈{estimated_duration:.1f}s). For best AI training results, please keep recordings under 30 seconds."
                )
                st.info(
                    "💡 **Tip:** Record shorter clips with complete thoughts or sentences for better training data."
                )
            else:
                st.success(
                    f"✅ **Good duration** (≈{estimated_duration:.1f}s) - Perfect for AI training!"
                )

            st.info(
                f"📊 **File details:** {file_size_kb:.1f} KB | Estimated duration: {estimated_duration:.1f} seconds"
            )

            # Generate filename with user name and timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Clean user name for filename (remove special characters)
            clean_name = "".join(
                c
                for c in st.session_state.user_name
                if c.isalnum() or c in (" ", "-", "_")
            ).rstrip()
            clean_name = clean_name.replace(" ", "_")
            default_filename = f"{clean_name}_recording_{timestamp}.wav"

            col1, col2 = st.columns([1, 1])

            with col1:
                # Custom filename input with default
                custom_filename = st.text_input(
                    "Filename:",
                    value=default_filename,
                    help="You can modify the filename if needed",
                )

                # Validate filename
                if custom_filename and not custom_filename.endswith((".wav", ".mp3")):
                    if not custom_filename.endswith("."):
                        custom_filename += ".wav"

                filename = custom_filename if custom_filename else default_filename

            with col2:
                st.write("")
                st.write("")
                upload_button = st.button("📤 Upload to My Folder", type="primary")

            if upload_button:
                try:
                    with st.spinner("Uploading to your Google Drive folder..."):
                        # Prepare form data with user name
                        files = {"file": (filename, audio_file.getvalue(), "audio/wav")}
                        data = {"user_name": st.session_state.user_name}

                        # Upload to backend with timeout
                        response = requests.post(
                            f"{BACKEND_URL}/upload",
                            files=files,
                            data=data,
                            timeout=60,
                        )

                        if response.status_code == 200:
                            try:
                                result = response.json()
                                st.success("Upload successful!")

                                # Display results
                                st.markdown("### ✅ File Uploaded Successfully")

                                col1, col2 = st.columns(2)

                                with col1:
                                    st.markdown("**File Details:**")
                                    st.write(f"• **User:** {result['user_name']}")
                                    st.write(f"• **Filename:** {result['filename']}")
                                    st.write(
                                        f"• **Upload Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                                    )

                                with col2:
                                    st.markdown("**Google Drive Links:**")
                                    st.markdown(
                                        f"🔗 [Open File]({result['file_link']})"
                                    )
                                    st.markdown(
                                        f"📁 [Open Folder]({result['folder_link']})"
                                    )

                                st.markdown("---")
                                st.info(f"📂 **Your folder:** {result['folder_name']}")

                                # Update user folder info
                                st.session_state.user_folder_info = get_user_files()

                            except ValueError as e:
                                st.error(f"Response parsing error: {str(e)}")
                                st.error(f"Raw response: {response.text}")
                        else:
                            try:
                                error_detail = response.json().get(
                                    "detail", "Unknown error"
                                )
                            except ValueError:
                                error_detail = response.text or "No error message"
                            st.error(
                                f"Upload failed (Status {response.status_code}): {error_detail}"
                            )

                except requests.exceptions.Timeout:
                    st.error(
                        "Upload timeout. Try with a smaller file or check your connection."
                    )
                except requests.exceptions.ConnectionError:
                    st.error(
                        "Cannot connect to backend server. Make sure FastAPI server is running on 172.16.10.6:8001"
                    )
                except Exception as e:
                    st.error(f"Unexpected error: {str(e)}")

        else:
            st.info(
                "🎤 **Ready to record!** Click the record button above and follow the LLM fine-tuning guidelines for best results."
            )

            st.markdown(
                """
            **Quick Checklist before recording:**
            - ✅ Microphone permissions granted
            - ✅ Quiet environment (background noise OK, but not overwhelming)  
            - ✅ Ready to speak clearly for under 30 seconds
            - ✅ Have something meaningful to say (complete thoughts/sentences)
            """
            )

    except Exception as e:
        st.error(f"🚨 Audio recording error: {str(e)}")
        st.markdown(
            """
        **Quick Solutions:**
        1. **Refresh the page** and try again
        2. **Clear browser cache** and reload
        3. **Try a different browser** (Chrome recommended)
        4. **Check microphone permissions** in browser settings
        5. **Restart your browser** if issues persist
        
        **For LLM training quality:** Once recording works, remember to follow the 30-second rule and speak clearly!
        """
        )

    # User session info
    st.markdown("---")
    st.markdown("### 📊 Session Information")
    col1, col2 = st.columns(2)

    with col1:
        st.info(f"**Logged in as:** {st.session_state.user_name}")

    with col2:
        st.info(f"**Session started:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # Server status
    st.markdown("---")
    st.markdown("### 🔧 Server Status")
    try:
        health_response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        if health_response.status_code == 200:
            health_data = health_response.json()
            st.success("✅ Backend server is running")
            st.info(
                f"🔗 Google Drive Connected: {health_data.get('google_drive_connected', 'Unknown')}"
            )
        else:
            st.error("❌ Backend server error")
    except requests.exceptions.ConnectionError:
        st.error("❌ Backend server not reachable")
        st.info("Make sure FastAPI server is running on http://172.16.10.6:8001")
    except Exception as e:
        st.error(f"Connection error: {str(e)}")


# Main application logic
def main():
    """Main application entry point"""
    if not st.session_state.user_logged_in:
        show_login_screen()
    else:
        show_main_app()


# Run the application
# if __name__ == "__main__":
#     main()
