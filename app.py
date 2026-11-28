import random
import time
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="IELTS Speaking AI Coach",
    page_icon="🎙️",
    layout="wide"
)

MODEL_NAME = "gemini-3.8-flash"

QUESTION_BANK = {
    "Part 1": [
        "Do you work or are you a student? What do you enjoy most about it?",
        "What do you usually do in your free time on weekends?",
        "Do you prefer living in a big city or in the countryside? Why?",
        "How often do you use public transportation in your hometown?",
        "What kind of music do you like listening to when you want to relax?",
        "Do you like cooking, or do you prefer eating out?",
        "How do you usually stay organized with your daily schedule?",
        "Is there a sport or physical activity you enjoy doing regularly?"
    ],
    "Part 2": [
        """Describe a skill that took you a long time to learn.
You should say:
- What the skill was
- When and how you learned it
- Why it took a long time to learn
And explain how you felt when you finally mastered it.""",
        """Describe a time when you solved a difficult problem at work or school.
You should say:
- What the problem was
- How you approached it
- Who helped you (if anyone)
And explain what you learned from that experience.""",
        """Describe a place you visited recently that left a strong impression on you.
You should say:
- Where it is
- Who you went with
- What you did there
And explain why it was memorable.""",
        """Describe a piece of technology you find very useful in your daily life.
You should say:
- What it is
- How often you use it
- What features make it helpful
And explain how your life would be different without it."""
    ],
    "Part 3": [
        "Why do some people find it harder to learn new skills as they get older?",
        "How has technology changed the way people communicate compared to 20 years ago?",
        "Do you think practical experience is more valuable than university degrees in modern workplaces?",
        "What can governments do to encourage more people to use public transport?",
        "Should schools focus more on teaching teamwork or individual problem-solving?",
        "How does tourism affect local culture and the environment in popular destinations?"
    ]
}

if "current_part" not in st.session_state:
    st.session_state.current_part = "Part 1"
if "current_question" not in st.session_state:
    st.session_state.current_question = random.choice(QUESTION_BANK["Part 1"])
if "evaluation_result" not in st.session_state:
    st.session_state.evaluation_result = None

# Đọc API Key cấu hình sẵn trên Streamlit Cloud (nếu có)
default_api_key = ""
try:
    default_api_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    default_api_key = ""


def generate_ai_question(api_key: str, part: str, custom_topic: str) -> str:
    client = genai.Client(api_key=api_key)
    topic_note = (
        f"chủ đề '{custom_topic}'"
        if custom_topic.strip()
        else "một chủ đề ngẫu nhiên thường gặp trong đề thi thật gần đây"
    )
    prompt = (
        f"Bạn là giám khảo IELTS. Hãy tạo DUY NHẤT 1 câu hỏi IELTS Speaking {part} bằng tiếng Anh về {topic_note}. "
        "Nếu là Part 2, hãy trình bày đúng định dạng Cue Card (Describe... You should say: 3 gạch đầu dòng và 1 dòng And explain...). "
        "Chỉ trả về nội dung câu hỏi tiếng Anh, không thêm lời chào hay giải thích."
    )

    last_error = None
    for attempt in range(3):
