import streamlit as st
import requests
import os
from PIL import Image
import zipfile
from io import BytesIO

st.set_page_config(
    page_title="AI Генератор Комиксов",
    page_icon="",
    layout="wide"
)

st.markdown("""
<style>
    .stButton > button {
        width: 100%;
        background-color: #FF4B4B;
        color: white;
        font-size: 18px;
        font-weight: bold;
        padding: 10px;
    }
    .stButton > button:hover {
        background-color: #FF6B6B;
    }
    .title {
        text-align: center;
        font-size: 48px;
        font-weight: bold;
        margin-bottom: 20px;
    }
    .info-box {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="title">AI Генератор Комиксов</div>', unsafe_allow_html=True)
st.markdown("### Превратите вашу историю в комикс с помощью искусственного интеллекта")

if 'generated_panels' not in st.session_state:
    st.session_state.generated_panels = []
if 'api_connected' not in st.session_state:
    st.session_state.api_connected = False

with st.sidebar:
    st.markdown("## Настройки")

    api_url = st.text_input("URL API", value="http://localhost:8000")

    if st.button("Проверить соединение"):
        try:
            response = requests.get(f"{api_url}/health", timeout=5)
            if response.status_code == 200:
                st.success("API подключен успешно")
                st.session_state.api_connected = True
            else:
                st.error("Не удалось подключиться к API")
        except Exception as e:
            st.error(f"Ошибка подключения: {str(e)}")

    st.markdown("---")
    st.markdown("## Параметры генерации")

    num_panels = st.slider("Количество панелей", 1, 6, 3)
    style = st.selectbox(
        "Стиль комикса",
        ["comic", "modern"],
        format_func=lambda x: "Классический комикс" if x == "comic" else "Современный"
    )

    st.markdown("---")
    st.markdown("## Советы")
    st.info("""
    - Пишите короткие описательные предложения
    - Разделяйте сцены точками
    - Добавляйте эмоции и действия персонажей
    - Будьте конкретны в описании обстановки
    """)

    st.markdown("---")
    st.markdown("## О проекте")
    st.markdown("""
    **Технологии:**
    - Нейросеть Flux.1 Schnell
    - Streamlit для интерфейса
    - FastAPI для бэкенда
    - Hugging Face Inference
    """)

col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### Ваша история")
    user_story = st.text_area(
        "Опишите историю для комикса:",
        height=200,
        placeholder="Пример: Храбрый рыцарь входит в таинственный замок. Из тени появляется дракон. Рыцарь обнажает свой волшебный меч."
    )

    if st.button("Создать комикс", use_container_width=True):
        if not st.session_state.api_connected:
            st.error("Сначала подключитесь к API")
        elif not user_story:
            st.warning("Пожалуйста, напишите историю")
        else:
            with st.spinner("Искусственный интеллект создает ваш комикс..."):
                progress_bar = st.progress(0)

                payload = {
                    "story": user_story,
                    "num_panels": num_panels,
                    "style": style
                }

                try:
                    response = requests.post(
                        f"{api_url}/generate_comic",
                        json=payload,
                        timeout=120
                    )

                    progress_bar.progress(100)

                    if response.status_code == 200:
                        data = response.json()
                        if data['success']:
                            st.success(data['message'])
                            st.session_state.generated_panels = data['panels']
                        else:
                            st.error("Не удалось создать комикс")
                    else:
                        st.error(f"Ошибка API: {response.status_code}")

                except Exception as e:
                    st.error(f"Ошибка: {str(e)}")

with col2:
    st.markdown("### Примеры историй")
    examples = [
        "Космический пират встречает инопланетного дракона на Марсе",
        "Робот-бариста готовит кофе для грустного единорога",
        "Супергерой-таксист спасает город от злого мороженщика"
    ]

    for example in examples:
        if st.button(example, key=example):
            user_story = example
            st.rerun()

if st.session_state.generated_panels:
    st.markdown("---")
    st.markdown("## Ваш комикс")

    view_mode = st.radio("Режим просмотра:", ["Горизонтальный", "Вертикальный"], horizontal=True)

    if view_mode == "Горизонтальный":
        cols = st.columns(len(st.session_state.generated_panels))
        for idx, panel_path in enumerate(st.session_state.generated_panels):
            if os.path.exists(panel_path):
                with cols[idx]:
                    img = Image.open(panel_path)
                    st.image(img, use_column_width=True)
                    st.markdown(f"<div style='text-align: center'>Панель {idx + 1}</div>",
                                unsafe_allow_html=True)
    else:
        for idx, panel_path in enumerate(st.session_state.generated_panels):
            if os.path.exists(panel_path):
                st.markdown(f"### Панель {idx + 1}")
                img = Image.open(panel_path)
                st.image(img, use_column_width=True)

    st.markdown("---")
    st.markdown("### Скачать результаты")

    col1, col2 = st.columns(2)

    with col1:
        for idx, panel_path in enumerate(st.session_state.generated_panels):
            if os.path.exists(panel_path):
                with open(panel_path, "rb") as f:
                    st.download_button(
                        label=f"Скачать панель {idx + 1}",
                        data=f,
                        file_name=f"comic_panel_{idx + 1}.png",
                        mime="image/png",
                        key=f"download_{idx}"
                    )

    with col2:
        if st.button("Скачать все (ZIP архив)"):
            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for idx, panel_path in enumerate(st.session_state.generated_panels):
                    if os.path.exists(panel_path):
                        with open(panel_path, 'rb') as f:
                            zip_file.writestr(f"comic_panel_{idx + 1}.png", f.read())

            zip_buffer.seek(0)
            st.download_button(
                label="Скачать ZIP архив",
                data=zip_buffer,
                file_name="comic_panels.zip",
                mime="application/zip"
            )

    if st.button("Очистить результаты"):
        for panel_path in st.session_state.generated_panels:
            if os.path.exists(panel_path):
                os.remove(panel_path)
        st.session_state.generated_panels = []
        st.rerun()

with st.expander("Как это работает"):
    st.markdown("""
    1. **Обработка текста**: Ваша история разбивается на отдельные сцены
    2. **Генерация изображений**: Нейросеть Flux.1 Schnell создает изображения для каждой сцены
    3. **Автоматический перевод**: Текст переводится для промптов и финального комикса
    4. **Стилизация**: Добавляются рамки, текстовые облачка и элементы комиксов
    5. **Результат**: Скачайте отдельные панели или все вместе в ZIP архиве

    **Примечание**: Время генерации зависит от количества панелей и загрузки сервера.
    """)