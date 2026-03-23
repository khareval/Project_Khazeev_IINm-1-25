import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN", os.getenv("HF_TOKEN"))
    API_URL = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"

    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", 8000))
    STREAMLIT_PORT = int(os.getenv("STREAMLIT_PORT", 8501))

    MAX_PANELS = 6
    MIN_PANELS = 1
    DEFAULT_PANELS = 3
    REQUEST_TIMEOUT = 45
    MAX_RETRIES = 3

    TEMP_DIR = "temp_images"

    @classmethod
    def ensure_temp_dir(cls):
        if not os.path.exists(cls.TEMP_DIR):
            os.makedirs(cls.TEMP_DIR)


config = Config()