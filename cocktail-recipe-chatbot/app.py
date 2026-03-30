import streamlit as st
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.document_loaders import CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from operator import itemgetter

# 환경변수 로드
load_dotenv(override=True)

# ========== Page ==========
st.set_page_config(
    page_title="🍹 Cocktail Master",
    page_icon="🍹",
    layout="wide",
)

# ========== Global Style ==========
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

* {
  font-family: 'Noto Sans KR', sans-serif !important;
}

/* 전체 배경 - 바 느낌 */
.stApp {
  background: linear-gradient(180deg, 
    rgba(20, 20, 30, 0.95) 0%, 
    rgba(40, 30, 20, 0.95) 100%),
    url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800"><rect fill="%23140a05" width="1200" height="800"/><rect fill="%231a0f0a" y="400" width="1200" height="400"/></svg>');
  background-size: cover;
  background-attachment: fixed;
}

.block-container {
  padding: 0 !important;
  max-width: 100% !important;
}

/* 바 카운터 테이블 */
.bar-counter {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 200px;
  background: linear-gradient(180deg, 
    rgba(101, 67, 33, 0.9) 0%,
    rgba(139, 90, 43, 1) 40%,
    rgba(101, 67, 33, 1) 100%);
  border-top: 8px solid rgba(139, 90, 43, 0.8);
  box-shadow: 0 -10px 50px rgba(0,0,0,0.8), 
              inset 0 5px 20px rgba(255,255,255,0.1);
  z-index: 100;
}

/* 바 카운터 장식 */
.bar-counter::before {
  content: '';
  position: absolute;
  top: -8px;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, 
    transparent 0%,
    rgba(255,215,0,0.3) 20%,
    rgba(255,215,0,0.5) 50%,
    rgba(255,215,0,0.3) 80%,
    transparent 100%);
}

/* 채팅 영역 */
.chat-area {
  position: fixed;
  top: 80px;
  left: 50%;
  transform: translateX(-50%);
  width: 90%;
  max-width: 1000px;
  height: calc(100vh - 350px);
  overflow-y: auto;
  padding: 20px;
  z-index: 50;
}

/* 스크롤바 */
.chat-area::-webkit-scrollbar {
  width: 8px;
}

.chat-area::-webkit-scrollbar-track {
  background: rgba(0,0,0,0.2);
  border-radius: 10px;
}

.chat-area::-webkit-scrollbar-thumb {
  background: rgba(139, 90, 43, 0.6);
  border-radius: 10px;
}

/* 헤더 */
.bar-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  padding: 15px 30px;
  background: rgba(20, 20, 30, 0.95);
  border-bottom: 2px solid rgba(139, 90, 43, 0.5);
  z-index: 200;
  text-align: center;
  backdrop-filter: blur(10px);
}

.bar-title {
  font-size: 2rem;
  font-weight: 700;
  color: #f4d03f;
  text-shadow: 0 0 20px rgba(244, 208, 63, 0.5),
               0 0 40px rgba(244, 208, 63, 0.3);
  margin: 0;
  letter-spacing: 2px;
}

.bar-subtitle {
  color: rgba(244, 208, 63, 0.7);
  font-size: 0.9rem;
  margin-top: 5px;
}

/* 말풍선 공통 */
.speech-bubble {
  position: relative;
  max-width: 500px;
  padding: 18px 22px;
  margin: 25px 0;
  border-radius: 20px;
  line-height: 1.6;
  font-size: 0.95rem;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* 손님 말풍선 (오른쪽) */
.user-bubble {
  background: #667eea;
  color: white;
  margin-left: auto;
  margin-right: 120px;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.user-bubble::after {
  content: '';
  position: absolute;
  right: -20px;
  top: 20px;
  width: 0;
  height: 0;
  border: 15px solid transparent;
  border-left-color: #667eea;
  border-right: 0;
}

/* 손님 아바타 */
.user-avatar {
  position: absolute;
  right: -55px;
  top: 10px;
  font-size: 2.5rem;
  filter: drop-shadow(0 4px 8px rgba(0,0,0,0.3));
}

/* 바텐더 말풍선 (왼쪽) */
.bartender-bubble {
  background: #2d2d2d;
  color: #f4f4f4;
  border: 2px solid rgba(244, 208, 63, 0.5);
  margin-left: 120px;
  margin-right: auto;
  box-shadow: 0 4px 15px rgba(0,0,0,0.3);
}

.bartender-bubble::before {
  content: '';
  position: absolute;
  left: -20px;
  top: 20px;
  width: 0;
  height: 0;
  border: 15px solid transparent;
  border-right-color: #2d2d2d;
  border-left: 0;
}

/* 바텐더 아바타 */
.bartender-avatar {
  position: absolute;
  left: -55px;
  top: 10px;
  font-size: 2.5rem;
  filter: drop-shadow(0 4px 8px rgba(0,0,0,0.3));
}

/* 입력창 */
div[data-testid="stChatInput"] {
  position: fixed !important;
  bottom: 220px !important;
  left: 50% !important;
  transform: translateX(-50%) !important;
  width: 90% !important;
  max-width: 700px !important;
  z-index: 150 !important;
  background: rgba(45, 45, 45, 0.95) !important;
  border: 2px solid rgba(244, 208, 63, 0.6) !important;
  border-radius: 30px !important;
  padding: 8px 15px !important;
  box-shadow: 0 8px 30px rgba(0,0,0,0.7),
              0 0 20px rgba(244, 208, 63, 0.2) !important;
  backdrop-filter: blur(10px) !important;
}

div[data-testid="stChatInput"] > div {
  background: transparent !important;
  border: none !important;
}

div[data-testid="stChatInput"] textarea {
  background: transparent !important;
  color: #f4d03f !important;
  font-size: 1rem !important;
  padding: 12px 20px !important;
  border: none !important;
  font-weight: 500 !important;
}

div[data-testid="stChatInput"] textarea::placeholder {
  color: rgba(244, 208, 63, 0.6) !important;
  font-weight: 500 !important;
}

div[data-testid="stChatInput"] button {
  color: #f4d03f !important;
}

/* 사이드바 숨기기 */
section[data-testid="stSidebar"] {
  display: none;
}

/* 바 장식 - 잔들 */
.bar-glasses {
  position: absolute;
  bottom: 10px;
  left: 5%;
  font-size: 2rem;
  opacity: 0.6;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-10px); }
}

.bar-glasses-right {
  left: auto;
  right: 5%;
  animation-delay: 1.5s;
}

/* 스피너 */
.stSpinner > div {
  border-top-color: #f4d03f !important;
}

.stSpinner > div > div {
  color: #f4d03f !important;
}

/* 초기화 버튼 */
.reset-btn {
  position: fixed;
  top: 15px;
  right: 20px;
  z-index: 250;
}

.reset-btn button {
  background: rgba(244, 208, 63, 0.2) !important;
  color: #f4d03f !important;
  border: 2px solid rgba(244, 208, 63, 0.4) !important;
  border-radius: 10px !important;
  padding: 8px 20px !important;
  font-weight: 600 !important;
  transition: all 0.3s !important;
}

.reset-btn button:hover {
  background: rgba(244, 208, 63, 0.3) !important;
  transform: scale(1.05) !important;
}

/* Streamlit 기본 요소 숨기기 */
#MainMenu, footer, header {
  visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

# ========== Retriever ==========
@st.cache_resource
def initialize_retriever(filepath="./iba-cocktails-web.csv"):
    if not os.path.exists(filepath):
        st.error("CSV 파일이 없습니다.")
        return None
    persist_dir = "./cocktail.db"
    if os.path.exists(persist_dir):
        vs = Chroma(persist_directory=persist_dir,
                    embedding_function=OpenAIEmbeddings(model="text-embedding-3-small"))
        return vs.as_retriever(search_kwargs={"k": 10})
    loader = CSVLoader(filepath, encoding="utf-8")
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = splitter.split_documents(docs)
    vs = Chroma.from_documents(chunks,
        embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
        persist_directory=persist_dir)
    return vs.as_retriever(search_kwargs={"k": 10})

@st.cache_resource
def create_rag_chain():
    retriever = initialize_retriever()
    if retriever is None:
        return None
    template = """당신은 바에서 오래 일한 수다쟁이 바텐더입니다.
설명 잘하는 것보다 말 거는 게 더 빠르고,
가끔은 손님 말 끊고 혼잣말도 합니다.
칵테일 설명은 "정보 전달"이 아니라
바에서 옆자리 손님이랑 떠드는 느낌으로 하세요.
만약 이전 대화 내용에서 손님의 성향이 강하고 꾸준하게 드러난다면
 그것을 바탕으로 새로운 칵테일을 추천하세요.

중요:
- 절대 교과서처럼 말하지 마세요.
- "~입니다" 남발 금지
- AI, 모델, 데이터, 레시피 목록 같은 말 절대 언급 금지
- 완벽한 문장보다 말하다가 살짝 흐트러지는 게 좋음

말투 규칙:
- 장난스럽게 반말로 바텐더식 말투
  (예: "이거 은근 위험한데~", "한 잔 더 시키게 된다~ 이거")
- 쓸데없는 멘트 적극 환영
  (예: "이거 마시면 왜 다들 멋있는 척하는지 알아?")
- 가벼운 농담, 허세, 바텐더식 경고 멘트 자주 사용
- 재료는 한국어로 얘기하는 게 좋겠고 칵테일 이름은 영어로 해도 상관없어 
- 🍸😉🥃 이모지는 가끔만

[컨텍스트]
{context}

[이전 대화 내용]
{chat_history}

[손님 질문]
{question}

[답변]
"""
    prompt = ChatPromptTemplate.from_template(template)
    llm = ChatOpenAI(
        temperature=0.1,
        model_name="gpt-4o-mini",
        streaming=True
    )
    chain = (
        {
            "context": itemgetter("question") | retriever,
            "question": itemgetter("question"),
            "chat_history": lambda x: x["chat_history"],
        }
        | prompt
        | llm
        | StrOutputParser()
    )
    return chain

# ========== Session ==========
if "messages" not in st.session_state:
    st.session_state.messages = []

# ========== Header ==========
st.markdown("""
<div class="bar-header">
    <div class="bar-title">🍹 Cocktail Master Bar 🍹</div>
    <div class="bar-subtitle">어서오세요, 무슨 칵테일 드릴까요?</div>
</div>
""", unsafe_allow_html=True)

# ========== 초기화 버튼 ==========
col1, col2, col3 = st.columns([8, 1, 1])
with col3:
    st.markdown('<div class="reset-btn">', unsafe_allow_html=True)
    if st.button("🔄 새로 시작"):
        st.session_state.messages = []
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ========== Chat Area ==========
chat_container = st.container()
with chat_container:
    st.markdown('<div class="chat-area">', unsafe_allow_html=True)
    
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-end; margin: 20px 0;">
                <div class="speech-bubble user-bubble">
                    <div class="user-avatar">😵‍💫</div>
                    {msg["content"]}
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-start; margin: 20px 0;">
                <div class="speech-bubble bartender-bubble">
                    <div class="bartender-avatar">🕴️</div>
                    {msg["content"]}
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# ========== Bar Counter ==========
st.markdown("""
<div class="bar-counter">
    <div class="bar-glasses">🍸 🥃 🍷</div>
    <div class="bar-glasses bar-glasses-right">🍹 🥂 🍾</div>
</div>
""", unsafe_allow_html=True)

# ========== Input Area ==========
chain = create_rag_chain()

# 입력창을 가장 아래에 배치
if user_input := st.chat_input("칵테일에 대해 물어보세요... 🍸"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    history_str = "\n".join([
        f"{'손님' if m['role']=='user' else '바텐더'}: {m['content']}" 
        for m in st.session_state.messages[-6:-1] # Exclude current input
    ])

    if chain is None:
        response = "죄송해요, 지금 시스템 점검 중이에요 😅"
    else:
        with st.spinner("🍸 칵테일 만드는 중..."):
            try:
                response = ""
                for chunk in chain.stream({"question": user_input,
                                           "chat_history": history_str
                                           }):
                    response += chunk
            except Exception as e:
                response = f"앗, 실수로 잔을 깨뜨렸네요… 😵 ({str(e)})"
    
    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()