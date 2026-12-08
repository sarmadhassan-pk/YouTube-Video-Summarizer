
import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

# Page configuration
st.set_page_config(
    page_title="YouTube Video Summarizer",
    page_icon="🎥",
    layout="wide"
)

st.title("🎥 YouTube Video Summarizer")
st.write("Summarize videos and ask questions using AI.")

# Sidebar configuration
st.sidebar.header("⚙️ Configuration")

api_key = st.sidebar.text_input(
    "Enter your Groq API Key",
    type="password",
    placeholder="Paste your Groq API key here"
)

st.sidebar.caption("Get your free API key from console.groq.com")

# Session state
if "transcript" not in st.session_state:
    st.session_state.transcript = ""

if "summary" not in st.session_state:
    st.session_state.summary = ""

if "messages" not in st.session_state:
    st.session_state.messages = []


# Extract YouTube video ID
def get_video_id(url):
    pattern = (
        r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|"
        r"youtu\.be/)([a-zA-Z0-9_-]{11})"
    )

    match = re.search(pattern, url)

    if match:
        return match.group(1)

    return None


# Get YouTube transcript
def get_transcript(video_id):
    youtube_api = YouTubeTranscriptApi()
    transcript_data = youtube_api.fetch(video_id)

    return " ".join(
        snippet.text for snippet in transcript_data
    )


# Generate AI response
def ask_groq(messages):
    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.3
    )

    return response.choices[0].message.content


# Input section
st.subheader("📹 Add Your Video")

input_type = st.radio(
    "Choose input type:",
    ["YouTube URL", "Paste Transcript"],
    horizontal=True
)

if input_type == "YouTube URL":
    video_url = st.text_input(
        "Paste YouTube Video Link",
        placeholder="https://www.youtube.com/watch?v=..."
    )
    pasted_transcript = ""
else:
    pasted_transcript = st.text_area(
        "Paste your video transcript here",
        height=200
    )
    video_url = ""

# Process video
if st.button("✨ Generate Summary", type="primary"):

    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")

    else:
        try:
            with st.spinner("Processing your video..."):

                if input_type == "YouTube URL":

                    video_id = get_video_id(video_url)

                    if not video_id:
                        st.error("Please enter a valid YouTube URL.")
                        st.stop()

                    transcript = get_transcript(video_id)

                else:
                    transcript = pasted_transcript.strip()

                if not transcript:
                    st.error("No transcript found. Please try again.")
                    st.stop()

                st.session_state.transcript = transcript[:30000]

                st.session_state.messages = []

                # Generate summary
                prompt = f"""
                You are an expert video summarizer.

                Summarize the following video transcript.

                Use these three sections:

                ## Overview
                Give a short overview of the video.

                ## Key Points
                List the most important points in bullet format.

                ## Conclusion
                Explain the main takeaway.

                Keep the summary clear, simple and informative.

                Transcript:
                {st.session_state.transcript}
                """

                summary = ask_groq([
                    {
                        "role": "user",
                        "content": prompt
                    }
                ])

                st.session_state.summary = summary

        except Exception as e:
            st.error(f"Something went wrong: {e}")


# Display summary
if st.session_state.summary:

    st.divider()

    st.subheader("📝 Video Summary")

    st.markdown(st.session_state.summary)

    st.divider()

    # Follow-up questions
    st.subheader("💬 Ask Questions About This Video")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_question = st.chat_input(
        "Ask anything about this video..."
    )

    if user_question:

        st.session_state.messages.append({
            "role": "user",
            "content": user_question
        })

        with st.chat_message("user"):
            st.markdown(user_question)

        with st.chat_message("assistant"):

            with st.spinner("Thinking..."):

                try:
                    chat_messages = [
                        {
                            "role": "system",
                            "content": (
                                "Answer questions using only the "
                                "following video transcript. "
                                "If the answer is not in the transcript, "
                                "say so clearly.\n\n"
                                "VIDEO TRANSCRIPT:\n"
                                + st.session_state.transcript
                            )
                        }
                    ]

                    chat_messages += st.session_state.messages

                    answer = ask_groq(chat_messages)

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as e:
                    st.error(f"Error: {e}")
                    st.session_state.messages.pop()

