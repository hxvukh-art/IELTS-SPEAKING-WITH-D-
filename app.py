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
        try:
            response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
            return response.text.strip()
        except Exception as e:
            last_error = e
            if ("503" in str(e) or "UNAVAILABLE" in str(e)) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise e
    raise last_error


def stream_evaluate_speaking(
    api_key: str,
    part: str,
    question: str,
    audio_bytes: bytes,
    target_band: float,
    feedback_lang: str,
    fast_mode: bool
):
    client = genai.Client(api_key=api_key)
    lang_instruction = (
        "Viết nhận xét bằng Tiếng Việt ngắn gọn, dễ hiểu; giữ nguyên ví dụ sửa lỗi và bài mẫu bằng Tiếng Anh."
        if feedback_lang == "Tiếng Việt"
        else "Write all feedback and upgraded samples in concise English."
    )

    if fast_mode:
        prompt = f"""
Bạn là giám khảo IELTS Speaking. Nghe kỹ file âm thanh trả lời cho câu hỏi {part}: "{question}" (Mục tiêu: Band {target_band}).
Nếu không nghe rõ tiếng nói, hãy báo thí sinh ghi âm lại. {lang_instruction}

Trả lời THẬT NGẮN GỌN, đi thẳng vào trọng tâm gồm đúng 4 mục:
### 1. Điểm ước lượng
- **Overall:** X.X | **Fluency:** X.X | **Vocabulary:** X.X | **Grammar:** X.X | **Pronunciation:** X.X
### 2. Lỗi phát âm & Ngữ pháp cần sửa ngay (3–5 lỗi nặng nhất)
- Chỉ ra từ phát âm sai (kèm IPA ngắn) hoặc câu sai ngữ pháp -> sửa lại cho đúng.
### 3. Điểm yếu lớn nhất kìm hãm lên Band {target_band}
- Tối đa 2 gạch đầu dòng thật cụ thể.
### 4. Phiên bản nâng cấp (Band {target_band}+)
Viết lại ngắn gọn dựa trên ý của thí sinh, **in đậm** 3–5 cụm từ ăn điểm.
"""
    else:
        prompt = f"""
Bạn là giám khảo chấm thi IELTS Speaking chuyên nghiệp theo đúng thang chấm điểm chính thức.
Thí sinh trả lời {part} - Câu hỏi: "{question}" (Mục tiêu: Band {target_band}).
Nghe kỹ đoạn âm thanh (tốc độ, ngắt nghỉ, âm cuối, trọng âm, ngữ điệu). Nếu không nghe rõ tiếng nói, báo thí sinh ghi âm lại.
{lang_instruction}

Trình bày báo cáo theo đúng 6 mục bằng Markdown:
### 1. Ước lượng Band Score
Bảng Markdown (Tiêu chí | Band | Nhận xét ngắn) gồm: Overall Band, Fluency & Coherence, Lexical Resource, Grammatical Range & Accuracy, Pronunciation.
### 2. Transcript (Ghi chép nguyên văn)
Chép chính xác lời thí sinh nói, giữ nguyên lỗi sai và các đoạn ngập ngừng (uh, um).
### 3. Sửa lỗi Phát âm (Pronunciation)
Liệt kê các từ phát âm sai, nuốt âm cuối, sai trọng âm: **Từ gốc** -> **IPA chuẩn** -> **Lỗi & cách sửa**.
### 4. Sửa lỗi Ngữ pháp & Nâng cấp Từ vựng
Bảng Markdown 4 cột: Câu đã nói | Vấn đề | Cách nói chuẩn hơn | Giải thích ngắn.
### 5. Top 3 điểm cần cải thiện ngay để lên Band {target_band}
### 6. Bài mẫu nâng cấp (Band {target_band}+)
Viết lại dựa trên chính ý tưởng của thí sinh, **in đậm** từ vựng/collocations hay và giải nghĩa ngắn bên dưới.
"""

    contents = [
        prompt,
        types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
    ]

    last_error = None
    for attempt in range(3):
        yielded_any = False
        try:
            if fast_mode:
                try:
                    response = client.models.generate_content_stream(
                        model=MODEL_NAME,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            thinking_config=types.ThinkingConfig(thinking_budget=0)
                        )
                    )
                    for chunk in response:
                        if chunk.text:
                            yielded_any = True
                            yield chunk.text
                    return
                except Exception as fast_err:
                    if yielded_any or "503" in str(fast_err) or "UNAVAILABLE" in str(fast_err):
                        raise fast_err

            response = client.models.generate_content_stream(
                model=MODEL_NAME,
                contents=contents
            )
            for chunk in response:
                if chunk.text:
                    yielded_any = True
                    yield chunk.text
            return
        except Exception as e:
            last_error = e
            if (not yielded_any) and ("503" in str(e) or "UNAVAILABLE" in str(e)) and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise e

    raise last_error


# --- THANH CẤU HÌNH BÊN TRÁI ---
with st.sidebar:
    st.header("⚙️ Cấu hình")
    api_label = (
        "Gemini API Key (tùy chọn - web đã có key sẵn)"
        if default_api_key
        else "Gemini API Key"
    )
    user_api_key = st.text_input(
        api_label,
        type="password",
        placeholder="Dán API Key từ Google AI Studio..."
    )
    active_api_key = user_api_key.strip() or default_api_key

    selected_part = st.selectbox("Chọn phần thi:", ["Part 1", "Part 2", "Part 3"])
    if selected_part != st.session_state.current_part:
        st.session_state.current_part = selected_part
        st.session_state.current_question = random.choice(QUESTION_BANK[selected_part])
        st.session_state.evaluation_result = None

    speed_mode = st.radio(
        "Chế độ chấm điểm:",
        ["⚡ Chấm nhanh (khuyên dùng)", "📝 Chấm chi tiết (6 mục)"],
        index=0
    )
    fast_mode = speed_mode.startswith("⚡")

    target_band = st.select_slider(
        "Band mục tiêu:",
        options=[5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5],
        value=7.0
    )

    feedback_lang = st.radio("Ngôn ngữ nhận xét:", ["Tiếng Việt", "English"], horizontal=True)

    st.divider()
    custom_topic = st.text_input("Chủ đề muốn luyện (tùy chọn):", placeholder="VD: Work, Technology, Travel...")
    st.caption("Mẹo: Part 1 nói 20–30 giây, Part 2 nói 1.5–2 phút, Part 3 nói 45–60 giây.")


# --- GIAO DIỆN CHÍNH ---
st.title("🎙️ IELTS Speaking AI Coach")
st.write("Random đề thi thật, ghi âm trực tiếp và nhận phân tích chi tiết theo 4 tiêu chí chấm thi IELTS.")

st.subheader(f"📌 Đề bài ({st.session_state.current_part})")
st.info(st.session_state.current_question)

col1, col2 = st.columns(2)
with col1:
    if st.button("🎲 Random câu hỏi có sẵn", use_container_width=True):
        pool = [q for q in QUESTION_BANK[selected_part] if q != st.session_state.current_question]
        st.session_state.current_question = random.choice(pool if pool else QUESTION_BANK[selected_part])
        st.session_state.evaluation_result = None
        st.rerun()

with col2:
    if st.button("✨ Tạo câu hỏi mới bằng AI", use_container_width=True):
        if not active_api_key:
            st.warning("Vui lòng nhập Gemini API Key ở thanh bên trái trước.")
        else:
            with st.spinner("Đang tạo đề mới..."):
                try:
                    st.session_state.current_question = generate_ai_question(
                        active_api_key, selected_part, custom_topic
                    )
                    st.session_state.evaluation_result = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Lỗi tạo câu hỏi: {e}")

st.divider()

st.subheader("🎤 Ghi âm câu trả lời của bạn")
audio_value = st.audio_input("Nhấn biểu tượng Micro để bắt đầu nói, nhấn lại để dừng:")

just_evaluated = False
if audio_value is not None:
    if st.button("🔍 Chấm điểm & Sửa lỗi", type="primary", use_container_width=True):
        if not active_api_key:
            st.warning("Vui lòng nhập Gemini API Key ở thanh bên trái để AI chấm bài.")
        else:
            st.divider()
            st.subheader("📋 Kết quả đánh giá từ Giám khảo AI")
            try:
                audio_bytes = audio_value.getvalue()
                st.session_state.evaluation_result = st.write_stream(
                    stream_evaluate_speaking(
                        api_key=active_api_key,
                        part=st.session_state.current_part,
                        question=st.session_state.current_question,
                        audio_bytes=audio_bytes,
                        target_band=target_band,
                        feedback_lang=feedback_lang,
                        fast_mode=fast_mode
                    )
                )
                just_evaluated = True
            except Exception as e:
                err_msg = str(e)
                if "503" in err_msg or "UNAVAILABLE" in err_msg:
                    st.warning("Máy chủ AI của Google đang quá tải tạm thời. Bạn đợi 10–15 giây rồi bấm nút chấm lại nhé (không cần ghi âm lại).")
                elif "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                    st.warning("Hệ thống tạm hết lượt chấm miễn phí trong phút/ngày này. Bạn đợi một lát rồi thử lại hoặc nhập API Key cá nhân ở cột bên trái.")
                else:
                    st.error(f"Có lỗi xảy ra khi chấm điểm: {e}")

if st.session_state.evaluation_result and not just_evaluated:
    st.divider()
    st.subheader("📋 Kết quả đánh giá từ Giám khảo AI")
    st.markdown(st.session_state.evaluation_result)