"""FastAPI CRUD: предметы пользователя, HTML-страница и загрузка изображений."""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}

app = FastAPI(title="FastAPI CRUD")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# ---------- Pydantic-модели ----------
class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    description: str = ""


class Item(ItemCreate):
    id: int


class User(BaseModel):
    id: int
    name: str
    email: str
    items: List[Item] = Field(default_factory=list)


# ---------- Хранилище в памяти ----------
class ItemStore:
    """Простое хранилище предметов; данные живут до перезапуска сервера."""

    def __init__(self, items: List[Item]):
        self.items = items
        self._next_id = max((item.id for item in items), default=0) + 1

    def _find(self, item_id: int) -> Optional[int]:
        return next((i for i, item in enumerate(self.items) if item.id == item_id), None)

    def get(self, item_id: int) -> Optional[Item]:
        index = self._find(item_id)
        return self.items[index] if index is not None else None

    def add(self, data: ItemCreate) -> Item:
        item = Item(id=self._next_id, **data.model_dump())
        self.items.append(item)
        self._next_id += 1
        return item

    def replace(self, item_id: int, data: ItemCreate) -> Optional[Item]:
        index = self._find(item_id)
        if index is None:
            return None
        self.items[index] = Item(id=item_id, **data.model_dump())
        return self.items[index]

    def remove(self, item_id: int) -> bool:
        index = self._find(item_id)
        if index is None:
            return False
        del self.items[index]
        return True


# Учебные данные
user = User(
    id=1,
    name="Алексей",
    email="alex@example.com",
    items=[
        Item(id=1, name="Ноутбук", price=65000, description="Учебный пример"),
        Item(id=2, name="Мышь", price=1500, description="Беспроводная мышь"),
    ],
)
store = ItemStore(user.items)  # тот же список, что и у пользователя


def not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Предмет не найден")


# ---------- HTML ----------
@app.get("/")
async def home(request: Request):
    """Главная страница: передаём пользователя и его предметы в Jinja2."""
    return templates.TemplateResponse(
        request, "index.html", {"user": user, "items": user.items}
    )


@app.post("/items")
async def create_item_from_form(
    name: str = Form(...),
    price: float = Form(...),
    description: str = Form(""),
):
    """CREATE через HTML-форму."""
    store.add(ItemCreate(name=name, price=price, description=description))
    return RedirectResponse(url="/", status_code=303)


@app.post("/items/{item_id}/delete")
async def delete_item_from_page(item_id: int):
    """Удаление предмета кнопкой на странице."""
    store.remove(item_id)
    return RedirectResponse(url="/", status_code=303)


# ---------- JSON API ----------
@app.get("/api/items", response_model=List[Item])
async def list_items():
    return user.items


@app.get("/api/items/{item_id}", response_model=Item)
async def read_item(item_id: int):
    item = store.get(item_id)
    if item is None:
        raise not_found()
    return item


@app.post("/api/items", response_model=Item, status_code=201)
async def create_item(item_data: ItemCreate):
    return store.add(item_data)


@app.put("/api/items/{item_id}", response_model=Item)
async def update_item(item_id: int, item_data: ItemCreate):
    updated = store.replace(item_id, item_data)
    if updated is None:
        raise not_found()
    return updated


@app.delete("/api/items/{item_id}")
async def delete_item(item_id: int):
    if not store.remove(item_id):
        raise not_found()
    return {"message": "Предмет удалён"}


# ---------- Загрузка файлов ----------
@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Принимает PNG/JPG и сохраняет в папку uploads."""
    safe_name = Path(file.filename or "").name
    if Path(safe_name).suffix.lower() not in ALLOWED_IMAGE_SUFFIXES:
        raise HTTPException(status_code=400, detail="Разрешены только файлы PNG и JPG")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Файл пустой")

    (UPLOAD_DIR / safe_name).write_bytes(content)
    return RedirectResponse(url="/", status_code=303)
