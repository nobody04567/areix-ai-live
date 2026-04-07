from dotenv import load_dotenv
import os
from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env", override=True)
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from fastapi import FastAPI, UploadFile, File, HTTPException, Response, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import shutil
import pytesseract
import cv2
import numpy as np
from PIL import Image
from supabase import create_client, Client

SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✅ Supabase Auth Client initialized.")
    except Exception as e:
        print(f"⚠️ Failed to initialize Supabase: {e}")
else:
    print("⚠️ Supabase missing from .env, authentication disabled.")

from services.auto_boq_service import build_auto_boq
from services.footing_service import calculate_footing
from services.slab_service import calculate_slab
from services.boq_services import generate_project_boq
from services.excel_service import generate_boq_excel
from services.pdf_footing_extractor import extract_text_from_pdf, find_footing_sizes
from services.cortex_service import process_query
from services.is_code_service import search_is_codes, find_relevant_codes
from services.drawing_intelligence import process_drawing
from models.footing_model import FootingInput

import platform
app = FastAPI(title="Ariex Cortex API")

if platform.system() == "Windows":
    pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
class AuthRequest(BaseModel):
    email: str
    password: str

class SlabInput(BaseModel):
    length: float = Field(gt=0)
    breadth: float = Field(gt=0)
    thickness: float = Field(gt=0)
    steel_diameter: float = Field(gt=0)
    steel_spacing: float = Field(gt=0)
    rcc_rate: float = Field(ge=0)
    steel_rate: float = Field(ge=0)

class ProjectInput(BaseModel):
    footing: FootingInput
    slab: SlabInput
    project_name: Optional[str] = "My Project"
    building_type: Optional[str] = "G+2"
    col_data: Optional[Dict[str, Any]] = None
    beam_data: Optional[Dict[str, Any]] = None

class HistoryItem(BaseModel):
    role: str
    content: str

class CortexRequest(BaseModel):
    question: str
    history: Optional[List[HistoryItem]] = []

class CortexResponse(BaseModel):
    answer: str
    category: str

def get_user_from_request(request: Request):
    token = request.cookies.get("access_token")
    if not token or not supabase:
        return None
    try:
        res = supabase.auth.get_user(token)
        return res.user if res and res.user else None
    except Exception:
        return None

@app.get("/")
def root():
    return FileResponse(os.path.join(BASE_DIR, "landing.html"))

@app.get("/app")
def app_page(request: Request):
    if not get_user_from_request(request) and supabase:
        return RedirectResponse(url="/login")
    return FileResponse(os.path.join(BASE_DIR, "index.html"))

@app.get("/login")
def login_page():
    return FileResponse(os.path.join(BASE_DIR, "login.html"))

@app.get("/health")
def health():
    return {"status": "online", "engine": "Ariex Cortex v2", "auth_ready": supabase is not None}

@app.post("/auth/login")
def auth_login(data: AuthRequest, response: Response):
    if not supabase:
        raise HTTPException(status_code=500, detail="Supabase not configured.")
    try:
        res = supabase.auth.sign_in_with_password({"email": data.email, "password": data.password})
        if res.session and res.session.access_token:
            response.set_cookie(key="access_token", value=res.session.access_token,
                                httponly=True, max_age=86400, samesite="lax")
        return {"message": "Login successful", "access_token": res.session.access_token if res.session else None}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/auth/signup")
def auth_signup(data: AuthRequest):
    if not supabase:
        raise HTTPException(status_code=500, detail="Supabase not configured.")
    try:
        supabase.auth.sign_up({"email": data.email, "password": data.password})
        return {"message": "User registered successfully."}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/logout")
def auth_logout(response: Response):
    response.delete_cookie(key="access_token", samesite="lax")
    return {"message": "Logged out"}

@app.get("/api/auth/me")
def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="No access token")
    if supabase:
        try:
            res = supabase.auth.get_user(token)
            if res and res.user:
                return {"email": res.user.email, "id": res.user.id}
        except Exception:
            raise HTTPException(status_code=401, detail="Invalid token")
    return {"email": "Demo User"}

# ── 🧠 CORTEX ─────────────────────────────────────────────────────────────
@app.post("/cortex/query", response_model=CortexResponse)
def cortex_query(data: CortexRequest):
    history = [{"role": h.role, "content": h.content} for h in data.history]
    result  = process_query(data.question, history)
    return {"answer": result["answer"], "category": result["category"]}

# ── 🏗️ DRAWING INTELLIGENCE ───────────────────────────────────────────────
@app.post("/cortex/analyze-drawing")
async def analyze_drawing(file: UploadFile = File(...)):
    allowed = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400,
                            detail=f"Unsupported file type '{ext}'. Upload PNG or JPG.")
    upload_folder = os.path.join(BASE_DIR, "drawings")
    os.makedirs(upload_folder, exist_ok=True)
    save_path = os.path.join(upload_folder, file.filename)
    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    result = process_drawing(save_path)
    return {"answer": result.get("answer", "Analysis complete"),
            "category": result.get("category", "full_boq"),
            "boq_data": result.get("boq_data", {})}

# ── 📋 IS CODE SEARCH ────────────────────────────────────────────────────
@app.get("/is-codes/search")
def is_code_search(q: str):
    return {"query": q, "results": search_is_codes(q), "count": len(search_is_codes(q))}

@app.get("/is-codes/for-topic")
def is_codes_for_topic(topic: str):
    citations = find_relevant_codes(topic, max_codes=5)
    return {"topic": topic, "citations": citations}

# ── BOQ ENDPOINTS ─────────────────────────────────────────────────────────
@app.post("/calculate_full_footing")
def calculate_full_footing_endpoint(data: FootingInput):
    result = calculate_footing(data)
    return {"project_summary": {"number_of_footings": data.number_of_footings,
                                 "total_cost": round(result["total_cost"], 2)}}

@app.post("/calculate_slab")
def slab_endpoint(data: SlabInput):
    result = calculate_slab(data)
    return {"volume_m3": round(result["volume"], 2), "steel_kg": round(result["steel_weight"], 2),
            "concrete_cost": round(result["concrete_amount"], 2), "steel_cost": round(result["steel_amount"], 2),
            "total_cost": round(result["total_cost"], 2)}

@app.post("/calculate_project_boq")
def calculate_project_boq_endpoint(data: ProjectInput):
    return generate_project_boq(data)

last_excel_path = None

@app.post("/generate_boq_excel")
def generate_boq_excel_endpoint(data: ProjectInput):
    global last_excel_path
    result = generate_project_boq(data)
    full_total = result["grand_total"]
    if data.col_data:
        col = data.col_data
        full_total += (col.get("colRCC",0)*col.get("cRccRate",0) +
                       col.get("colSteel",0)*col.get("cSteelRate",0) +
                       col.get("colFW",0)*col.get("cFwRate",0))
    if data.beam_data:
        beam = data.beam_data
        full_total += (beam.get("beamRCC",0)*beam.get("bRccRate",0) +
                       beam.get("beamSteel",0)*beam.get("bSteelRate",0) +
                       beam.get("beamFW",0)*beam.get("bFwRate",0))
    last_excel_path = generate_boq_excel(result["boq"], round(full_total, 2),
                                          project_name=data.project_name, building_type=data.building_type,
                                          col_data=data.col_data, beam_data=data.beam_data)
    return {"status": "ready"}

@app.get("/download_latest_excel")
def download_latest_excel():
    global last_excel_path
    if not last_excel_path or not os.path.exists(last_excel_path):
        return {"error": "No Excel file generated yet."}
    return FileResponse(path=last_excel_path, filename="project_boq.xlsx",
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.post("/upload_drawing")
def upload_drawing(file: UploadFile = File(...)):
    upload_folder = os.path.join(BASE_DIR, "drawings")
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"message": "uploaded", "file": file.filename}

@app.get("/detect_footing_sizes")
def detect_footing_sizes_api():
    drawing_folder = os.path.join(BASE_DIR, "drawings")
    if not os.path.exists(drawing_folder): return {"message": "No drawings"}
    files = os.listdir(drawing_folder)
    if not files: return {"message": "Empty folder"}
    latest = os.path.join(drawing_folder, files[-1])
    img = cv2.imread(latest)
    if img is None:
        pil_img = Image.open(latest).convert("RGB")
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray)
    return {"sizes": find_footing_sizes(text), "text": text}

@app.post("/auto_boq_from_drawing")
def auto_boq_from_drawing(file: UploadFile = File(...)):
    upload_folder = os.path.join(BASE_DIR, "drawings")
    os.makedirs(upload_folder, exist_ok=True)
    path = os.path.join(upload_folder, file.filename)
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    sizes  = find_footing_sizes(pytesseract.image_to_string(cv2.imread(path)))
    params = {"number_of_footings":1,"excavation_depth":1.5,"pcc_thickness":0.1,
              "steel_diameter":12,"steel_spacing":0.15,"excavation_rate":300,
              "pcc_rate":4500,"rcc_rate":7000,"steel_rate":70}
    return {"boq": build_auto_boq(sizes, calculate_footing, params)}