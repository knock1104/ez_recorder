import json
from datetime import datetime
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="실시간 수업 Recording app", page_icon="🎙️", layout="wide")

UPLOAD_DIR = Path("recordings")
UPLOAD_DIR.mkdir(exist_ok=True)

TEACHER_PASSWORD = "0001"
ADMIN_PASSWORD = "0002"


# 로그인 상태 초기화
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "role" not in st.session_state:
    st.session_state.role = None


def logout():
    st.session_state.logged_in = False
    st.session_state.role = None
    st.rerun()


def save_audio(audio_bytes, name, role, student_name, student_code, book, lesson_note):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = name.replace(" ", "_")
    filename = "{role}_{ts}_{safe_name}".format(role=role, ts=ts, safe_name=safe_name)
    audio_path = UPLOAD_DIR / filename

    with open(audio_path, "wb") as f:
        f.write(audio_bytes)

    metadata = {
        "saved_at": ts,
        "role": role,
        "student_name": student_name,
        "student_code": student_code,
        "book": book,
        "lesson_note": lesson_note,
        "audio_file": filename,
    }

    metadata_path = UPLOAD_DIR / (filename + ".json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    return audio_path


def list_teacher_files():
    files = []
    for f in UPLOAD_DIR.iterdir():
        if f.is_file() and f.name.startswith("teacher_") and not f.name.endswith(".json"):
            files.append(f)
    return sorted(files, reverse=True)


def load_metadata(audio_path):
    metadata_path = Path(str(audio_path) + ".json")
    if metadata_path.exists():
        with open(metadata_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "student_name": "",
        "student_code": "",
        "book": "",
        "lesson_note": "",
        "saved_at": "",
        "audio_file": audio_path.name,
    }


# 로그인 화면
if not st.session_state.logged_in:

    st.title("실시간 수업 Recording app")
    st.markdown("수업 녹음을 업로드하고 관리자가 확인할 수 있는 프로토타입 앱입니다.")

    role = st.radio("접속 유형", ["강사", "관리자"])
    pw = st.text_input("비밀번호", type="password")

    if st.button("로그인"):

        if role == "강사" and pw == TEACHER_PASSWORD:
            st.session_state.logged_in = True
            st.session_state.role = "강사"
            st.rerun()

        elif role == "관리자" and pw == ADMIN_PASSWORD:
            st.session_state.logged_in = True
            st.session_state.role = "관리자"
            st.rerun()

        else:
            st.error("비밀번호가 올바르지 않습니다.")

    st.stop()


# 공통 헤더
st.title("실시간 수업 Recording app")

col1, col2 = st.columns([8, 2])
with col1:
    st.caption("현재 로그인: {role}".format(role=st.session_state.role))
with col2:
    if st.button("로그아웃"):
        logout()


# ======================
# 강사 화면
# ======================
if st.session_state.role == "강사":

    st.subheader("강사 녹음 / 업로드")

    st.markdown("### 수업 정보 입력")
    student_name = st.text_input("학생 이름")
    student_code = st.text_input("학생 식별 코드")
    book = st.selectbox("교재 선택", ["수학의 정석", "쎈 수학", "개념원리 수학"])
    lesson_note = st.text_area("수업 내용 및 진도", placeholder="오늘 수업 내용과 진도를 간단히 기록하세요")

    tab1, tab2 = st.tabs(["마이크 녹음", "파일 업로드"])

    # 마이크 녹음
    with tab1:

        audio = st.audio_input("수업 녹음을 시작하세요")

        if audio is not None:

            st.audio(audio)

            audio_bytes = audio.getvalue()
            filename = "recording.wav"

            if st.button("녹음 저장"):
                if not student_name or not student_code or not lesson_note:
                    st.warning("학생 이름, 학생 식별 코드, 수업 내용 및 진도를 입력해 주세요.")
                else:
                    path = save_audio(
                        audio_bytes,
                        filename,
                        "teacher",
                        student_name,
                        student_code,
                        book,
                        lesson_note,
                    )
                    st.success("저장 완료: {name}".format(name=path.name))

            st.download_button(
                "녹음 파일 다운로드",
                data=audio_bytes,
                file_name=filename,
                mime="audio/wav"
            )

    # 파일 업로드
    with tab2:

        uploaded = st.file_uploader(
            "오디오 파일 업로드",
            type=["wav", "mp3", "m4a", "mp4"]
        )

        if uploaded is not None:

            data = uploaded.read()
            st.audio(data)

            if st.button("업로드 저장"):
                if not student_name or not student_code or not lesson_note:
                    st.warning("학생 이름, 학생 식별 코드, 수업 내용 및 진도를 입력해 주세요.")
                else:
                    path = save_audio(
                        data,
                        uploaded.name,
                        "teacher",
                        student_name,
                        student_code,
                        book,
                        lesson_note,
                    )
                    st.success("저장 완료: {name}".format(name=path.name))

    st.markdown("---")
    st.subheader("내가 저장한 녹음")

    files = list_teacher_files()

    if not files:
        st.info("저장된 파일이 없습니다.")

    for file in files:
        metadata = load_metadata(file)

        with open(file, "rb") as f:
            data = f.read()

        with st.container(border=True):
            st.write("**학생 이름:** {value}".format(value=metadata.get("student_name", "")))
            st.write("**학생 식별 코드:** {value}".format(value=metadata.get("student_code", "")))
            st.write("**교재:** {value}".format(value=metadata.get("book", "")))
            st.write("**수업 내용 및 진도:** {value}".format(value=metadata.get("lesson_note", "")))
            st.write("**파일명:** {value}".format(value=file.name))
            st.audio(data)
            st.download_button(
                "다운로드",
                data=data,
                file_name=file.name,
                key="teacher_download_{name}".format(name=file.name)
            )


# ======================
# 관리자 화면
# ======================
elif st.session_state.role == "관리자":

    st.subheader("관리자 녹음 파일 확인")

    files = list_teacher_files()

    if not files:
        st.info("강사가 업로드한 파일이 없습니다.")

    for file in files:
        metadata = load_metadata(file)

        with open(file, "rb") as f:
            data = f.read()

        with st.container(border=True):
            st.write("**학생 이름:** {value}".format(value=metadata.get("student_name", "")))
            st.write("**학생 식별 코드:** {value}".format(value=metadata.get("student_code", "")))
            st.write("**교재:** {value}".format(value=metadata.get("book", "")))
            st.write("**수업 내용 및 진도:** {value}".format(value=metadata.get("lesson_note", "")))
            st.write("**파일명:** {value}".format(value=file.name))
            st.audio(data)
            st.download_button(
                "파일 다운로드",
                data=data,
                file_name=file.name,
                key="admin_download_{name}".format(name=file.name)
            )
