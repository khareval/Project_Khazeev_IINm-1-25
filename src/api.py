from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import requests
import io
import asyncio
import os
from datetime import datetime
from deep_translator import GoogleTranslator

from .config import config
from .utils import create_panel, save_panel, cleanup_temp_files, clear_vram

app = FastAPI(
    title="Генератор Комиксов API",
    description="API для создания комиксов из текста с помощью искусственного интеллекта",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

headers = {"Authorization": f"Bearer {config.HUGGINGFACE_TOKEN}"}
translator = GoogleTranslator(source='auto', target='en')
ru_translator = GoogleTranslator(source='en', target='ru')


class ComicRequest(BaseModel):
    story: str = Field(..., min_length=10, description="Текст истории для создания комикса")
    num_panels: int = Field(default=3, ge=config.MIN_PANELS, le=config.MAX_PANELS)
    style: str = Field(default="comic", pattern="^(comic|modern)$")


class ComicResponse(BaseModel):
    success: bool
    message: str
    panels: Optional[List[str]] = None
    request_id: str


async def query_flux(prompt: str, retries: int = config.MAX_RETRIES):
    for attempt in range(retries):
        try:
            response = requests.post(
                config.API_URL,
                headers=headers,
                json={"inputs": prompt},
                timeout=config.REQUEST_TIMEOUT
            )

            if response.status_code == 200:
                return response.content
            elif response.status_code == 503:
                await asyncio.sleep(15 * (attempt + 1))
            else:
                print(f"Ошибка API {response.status_code}: {response.text}")

        except requests.exceptions.Timeout:
            print(f"Таймаут при попытке {attempt + 1}")
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса: {e}")

        await asyncio.sleep(2 * (attempt + 1))

    return None


@app.get("/")
async def root():
    return {
        "name": "Генератор Комиксов API",
        "version": "1.0.0",
        "status": "работает",
        "endpoints": ["/generate_comic", "/download/{filename}"]
    }


@app.get("/health")
async def health_check():
    return {"status": "здоров", "timestamp": datetime.now().isoformat()}


@app.post("/generate_comic", response_model=ComicResponse)
async def generate_comic(request: ComicRequest):
    config.ensure_temp_dir()

    scenes = [s.strip() for s in request.story.split('.') if len(s.strip()) > 5]
    scenes = scenes[:request.num_panels]

    if not scenes:
        raise HTTPException(
            status_code=400,
            detail="Недостаточно текста. Пожалуйста, напишите хотя бы одно完整 предложение."
        )

    if len(scenes) < request.num_panels:
        request.num_panels = len(scenes)

    comic_style = (
        "яркий стиль комиксов, четкие линии, поп-арт, высокое качество"
        if request.style == "comic"
        else "кинематографичный, детализированный, реалистичный, высокое качество, 4k"
    )

    panels = []
    request_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    try:
        for i, scene in enumerate(scenes):
            en_desc = translator.translate(scene)
            full_prompt = f"{en_desc}, {comic_style}"

            img_data = await query_flux(full_prompt)

            if img_data:
                ru_text = ru_translator.translate(scene)
                panel_img = create_panel(
                    io.BytesIO(img_data),
                    ru_text,
                    i + 1,
                    request.style
                )

                panel_path = save_panel(panel_img, i + 1, config.TEMP_DIR)
                panels.append(panel_path)

            clear_vram()
            await asyncio.sleep(0.5)

        if panels:
            return ComicResponse(
                success=True,
                message=f"Успешно сгенерировано {len(panels)} панелей комикса",
                panels=panels,
                request_id=request_id
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Не удалось сгенерировать ни одной панели комикса"
            )

    except Exception as e:
        cleanup_temp_files(config.TEMP_DIR)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(config.TEMP_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(
            file_path,
            media_type='image/png',
            filename=filename
        )
    raise HTTPException(status_code=404, detail="Файл не найден")