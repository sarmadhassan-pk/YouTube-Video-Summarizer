import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi
from google.colab import userdata
import re

# Page configuration
st.set_page_config(
    page_title="YouTube Video Summarizer",
    page_icon="🎥",
    layout="wide"
)

st.title("🎥 YouTube Video Summarizer")
st.write("Summarize YouTube videos and ask questions about them.")

# Get API key from Colab Secrets
try:
    api_key = userdata.get("GROQ_API_KEY")
    client = Groq(api_key=api_key)
except Exception:
    st.error("Please add GROQ_API_KEY in Google Colab Secrets.")
    st.stop()

MODEL = "openai/gpt-oss-120b"

# Extract YouTube video ID
def get_video_id(url):
    pattern = r"(?:v=|youtu\.be/|shorts/)([a-zA-Z0-9_-]{11})"
    match = re.search(pattern, url)
    return match.group(1) if match else None

# Extract YouTube transcript
def get_transcript(video_id):
    transcript = YouTubeTranscriptApi().fetch(video_id)
    return " ".join([item.text for item in transcript])

# Initialize session state
if "transcript" not in st.session_state:
    st.session_state.transcript = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Video input
st.subheader("1. Add Your Video")

input_type = st.radio(
    "Choose input type:",
    ["YouTube Link", "Paste Transcript"],
    horizontal=True
)

if input_type == "YouTube Link":
    video_url = st.text_input("Paste YouTube URL")

    if st.button("Get Transcript"):
        video_id = get_video_id(video_url)

        if video_id:
            try:
                with st.spinner("Getting transcript..."):
                    st.session_state.transcript = get_transcript(video_id)
                    st.session_state.chat_history = []
                st.success("Transcript loaded successfully!")
            except Exception as e:
                st.error(f"Could not get transcript: {e}")
        else:
            st.error("Please enter a valid YouTube URL.")

else:
    pasted_text = st.text_area(
        "Paste your video transcript here:",
        height=200
    )

    if st.button("Load Transcript"):
        if pasted_text.strip():
            st.session_state.transcript = pasted_text
            st.session_state.chat_history = []
            st.success("Transcript loaded successfully!")
        else:
            st.warning("Please paste a transcript first.")

# Generate summary
if st.session_state.transcript:
    st.divider()
    st.subheader("2. Video Summary")

    if st.button("Generate Summary"):
        try:
            with st.spinner("Generating summary..."):
                response = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": """
                            You are an expert video summarizer.
                            Summarize the transcript clearly using:
                            1. Overview
                            2. Key Points
                            3. Conclusion
                            Use simple language and clear headings.
                            """
                        },
                        {
                            "role": "user",
                            "content": st.session_state.transcript
                        }
                    ],
                    temperature=0.3
                )

                st.session_state.summary = response.choices[0].message.content

            st.success("Summary generated!")

        except Exception as e:
            st.error(f"Summary error: {e}")

    if "summary" in st.session_state:
        st.markdown(st.session_state.summary)

    # Follow-up questions
    st.divider()
    st.subheader("3. Ask Questions About the Video")

    question = st.text_input(
        "Ask anything about this video:",
        key="user_question"
    )

    if st.button("Ask AI"):
        if question.strip():
            try:
                messages = [
                    {
                        "role": "system",
                        "content": (
                            "Answer questions using only the video transcript. "
                            "If the answer is not available, say so."
                        )
                    },
                    {
                        "role": "user",
                        "content": (
                            "Video transcript:\n"
                            + st.session_state.transcript
                        )
                    }
                ]

                messages.extend(st.session_state.chat_history)
                messages.append({
                    "role": "user",
                    "content": question
                })

                with st.spinner("Thinking..."):
                    response = client.chat.completions.create(
                        model=MODEL,
                        messages=messages,
                        temperature=0.3
                    )

                answer = response.choices[0].message.content

                st.session_state.chat_history.extend([
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": answer}
                ])

                st.markdown("**Your question:** " + question)
                st.markdown("**AI Answer:** " + answer)

            except Exception as e:
                st.error(f"Chat error: {e}")
        else:
            st.warning("Please enter a question.")
