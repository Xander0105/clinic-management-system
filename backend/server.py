from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from pathlib import Path
from jose import jwt, JWTError
from passlib.context import CryptContext
import os
import uuid
import logging
from datetime import datetime, timezone
from pymongo import ReturnDocument


# --------------------------------------------------------------------------------------
# Environment & App Setup
# --------------------------------------------------------------------------------------
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

MONGO_URL = os.environ.get('MONGO_URL')
if not MONGO_URL:
    raise RuntimeError("MONGO_URL missing in backend/.env")
DB_NAME = os.environ.get('DB_NAME', 'test_database')

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

app = FastAPI()
api = APIRouter(prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("clinic")

# --------------------------------------------------------------------------------------
# Security / Auth
# --------------------------------------------------------------------------------------
JWT_SECRET = os.environ.get('JWT_SECRET', 'dev-secret-not-for-prod')
JWT_ALG = "HS256"
security = HTTPBearer()

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Literal['doctor', 'receptionist']
    user_id: str
    username: str

class LoginRequest(BaseModel):
    username: str
    password: str

class UserPublic(BaseModel):
    id: str
    username: str
    role: Literal['doctor', 'receptionist']

class UserInDB(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password_hash: str
    role: Literal['doctor', 'receptionist']
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

async def seed_users():
    # Seed one doctor and one receptionist if not present
    for username, role, password in [
        ("dr_smith", "doctor", "doctor123"),
        ("reception_one", "receptionist", "recept123"),
    ]:
        existing = await db.users.find_one({"username": username})
        if not existing:
            await db.users.insert_one(UserInDB(
                username=username,
                password_hash=pwd_context.hash(password),
                role=role  # type: ignore
            ).model_dump())

@app.on_event("startup")
async def on_startup():
    await seed_users()
    # Ensure counters doc exists
    await db.counters.update_one(
        {"key": "token"},
        {"$setOnInsert": {"key": "token", "last_number": 0}},
        upsert=True
    )

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# Auth helpers
async def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)) -> UserPublic:
    token = creds.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        return UserPublic(id=payload["sub"], username=payload["username"], role=payload["role"])  # type: ignore
    except JWTError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from e

def require_role(required: Literal['doctor', 'receptionist']):
    async def role_checker(user: UserPublic = Depends(get_current_user)) -> UserPublic:
        if user.role != required:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return role_checker

# --------------------------------------------------------------------------------------
# Models for Queue/Patients
# --------------------------------------------------------------------------------------
class PatientInput(BaseModel):
    name: str
    phone: Optional[str] = None
    reason: Optional[str] = None

class PatientCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    notes: Optional[str] = None

class Patient(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    phone: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class QueueItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    token_number: int
    status: Literal['queued', 'called', 'done'] = 'queued'
    patient: PatientInput
    patient_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    called_at: Optional[str] = None
    completed_at: Optional[str] = None

class NewPatientResponse(BaseModel):
    token_number: int
    queue_id: str
    patient_id: Optional[str] = None

# --------------------------------------------------------------------------------------
# Utility
# --------------------------------------------------------------------------------------
async def next_token_number() -> int:
    doc = await db.counters.find_one_and_update(
        {"key": "token"},
        {"$inc": {"last_number": 1}},
        return_document=ReturnDocument.AFTER,
        upsert=True,
    )
    return int(doc["last_number"])  # type: ignore

def _compute_totals(items: List['BillItem']) -> tuple[float, float, float]:
    subtotal = sum((float(it.amount) * max(1, int(it.quantity))) for it in items)
    tax = 0.0  # MVP: no tax
    total = subtotal + tax
    return (round(subtotal, 2), round(tax, 2), round(total, 2))

async def upsert_patient_from_input(p: PatientInput) -> Patient:
    now = datetime.now(timezone.utc).isoformat()
    if p.phone:
        existing = await db.patients.find_one({"phone": p.phone})
        if existing:
            # Optionally update name if changed
            if p.name and existing.get("name") != p.name:
                await db.patients.update_one({"id": existing["id"]}, {"$set": {"name": p.name, "updated_at": now}})
                existing["name"] = p.name
            return Patient(**existing)  # type: ignore
    # Create new
    pat = Patient(name=p.name, phone=p.phone)
    await db.patients.insert_one(pat.model_dump())
    return pat

# --------------------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------------------
@api.get("/")
async def root():
    return {"message": "Clinic API up"}

@api.post("/auth/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    user = await db.users.find_one({"username": data.username})
    if not user:
        raise HTTPException(401, "Invalid credentials")
    if not pwd_context.verify(data.password, user["password_hash"]):
        raise HTTPException(401, "Invalid credentials")
    payload = {
        "sub": user["id"],
        "username": user["username"],
        "role": user["role"],
        "iat": int(datetime.now(timezone.utc).timestamp())
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    return TokenResponse(access_token=token, role=user["role"], user_id=user["id"], username=user["username"])  # type: ignore

@api.get("/auth/me", response_model=UserPublic)
async def me(user: UserPublic = Depends(get_current_user)):
    return user

# Receptionist: new patient -> token
@api.post("/queue/new", response_model=NewPatientResponse)
async def create_new_patient(patient: PatientInput, user: UserPublic = Depends(require_role('receptionist'))):  # type: ignore
    # Upsert patient profile
    pat = await upsert_patient_from_input(patient)
    number = await next_token_number()
    item = QueueItem(token_number=number, patient=patient, patient_id=pat.id)
    await db.queue.insert_one(item.model_dump())
    return NewPatientResponse(token_number=number, queue_id=item.id, patient_id=pat.id)

# Get queued list
@api.get("/queue/list", response_model=List[QueueItem])
async def list_queue(user: UserPublic = Depends(get_current_user)):
    docs = await db.queue.find({"status": "queued"}).sort("created_at", 1).to_list(length=200)
    return [QueueItem(**{**d, "patient": d["patient"]}) for d in docs]

# Doctor: call next
@api.post("/queue/next", response_model=Optional[QueueItem])
async def call_next(user: UserPublic = Depends(require_role('doctor'))):  # type: ignore
    doc = await db.queue.find_one({"status": "queued"}, sort=[["created_at", 1]])
    if not doc:
        return None
    called_at = datetime.now(timezone.utc).isoformat()
    await db.queue.update_one({"id": doc["id"]}, {"$set": {"status": "called", "called_at": called_at}})
    updated = await db.queue.find_one({"id": doc["id"]})
    return QueueItem(**updated)  # type: ignore

# Doctor: mark complete
class CompleteRequest(BaseModel):
    queue_id: str

@api.post("/queue/complete", response_model=QueueItem)
async def complete_patient(data: CompleteRequest, user: UserPublic = Depends(require_role('doctor'))):  # type: ignore
    completed_at = datetime.now(timezone.utc).isoformat()
    res = await db.queue.find_one_and_update(
        {"id": data.queue_id},
        {"$set": {"status": "done", "completed_at": completed_at}},
        return_document=True,
    )
    if not res:
        raise HTTPException(404, "Queue item not found")
    return QueueItem(**res)  # type: ignore

# Current called
@api.get("/queue/current", response_model=Optional[QueueItem])
async def current_called(user: UserPublic = Depends(get_current_user)):
    doc = await db.queue.find_one({"status": "called"}, sort=[("called_at", -1)])
    if not doc:
        return None
    return QueueItem(**doc)  # type: ignore

# --------------------------------------------------------------------------------------
# Billing Models & Endpoints (Minimal v1)
# --------------------------------------------------------------------------------------
class BillItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    description: str
    quantity: int = 1
    amount: float  # amount per unit
    line_total: float = 0.0

class AddBillItemRequest(BaseModel):
    queue_id: str
    description: str
    amount: float
    quantity: int = 1

class FinalizeBillRequest(BaseModel):
    queue_id: str

class Bill(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    queue_id: str
    items: List[BillItem] = []
    subtotal: float = 0.0
    tax: float = 0.0
    total: float = 0.0
    status: Literal['open', 'finalized'] = 'open'
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

@api.get("/billing/by-queue/{queue_id}", response_model=Optional[Bill])
async def get_bill_by_queue(queue_id: str, user: UserPublic = Depends(get_current_user)):
    doc = await db.bills.find_one({"queue_id": queue_id})
    if not doc:
        return None
    items = [BillItem(**it) for it in doc.get("items", [])]
    return Bill(
        id=doc.get("id"),
        queue_id=doc["queue_id"],
        items=items,
        subtotal=float(doc.get("subtotal", 0.0)),
        tax=float(doc.get("tax", 0.0)),
        total=float(doc.get("total", 0.0)),
        status=doc.get("status", "open"),
        created_at=doc.get("created_at"),
        updated_at=doc.get("updated_at"),
    )

@api.post("/billing/add-item", response_model=Bill)
async def add_bill_item(data: AddBillItemRequest, user: UserPublic = Depends(get_current_user)):
    # Validate queue exists
    q = await db.queue.find_one({"id": data.queue_id})
    if not q:
        raise HTTPException(404, "Queue item not found")

    bi = BillItem(description=data.description, amount=float(data.amount), quantity=int(max(1, data.quantity)))
    bi.line_total = round(bi.amount * bi.quantity, 2)

    existing = await db.bills.find_one({"queue_id": data.queue_id})
    now = datetime.now(timezone.utc).isoformat()

    if existing:
        if existing.get("status") == "finalized":
            raise HTTPException(400, "Bill already finalized")
        items = [BillItem(**it) for it in existing.get("items", [])] + [bi]
        subtotal, tax, total = _compute_totals(items)
        await db.bills.update_one(
            {"id": existing["id"]},
            {"$set": {
                "items": [it.model_dump() for it in items],
                "subtotal": subtotal,
                "tax": tax,
                "total": total,
                "updated_at": now,
            }}
        )
        updated = await db.bills.find_one({"id": existing["id"]})
        return Bill(**updated)  # type: ignore
    else:
        items = [bi]
        subtotal, tax, total = _compute_totals(items)
        bill = Bill(queue_id=data.queue_id, items=items, subtotal=subtotal, tax=tax, total=total, status='open')
        await db.bills.insert_one(bill.model_dump())
        return bill

@api.post("/billing/finalize", response_model=Bill)
async def finalize_bill(data: FinalizeBillRequest, user: UserPublic = Depends(get_current_user)):
    existing = await db.bills.find_one({"queue_id": data.queue_id})
    if not existing:
        raise HTTPException(404, "Bill not found")
    if existing.get("status") == "finalized":
        return Bill(**existing)  # type: ignore
    now = datetime.now(timezone.utc).isoformat()
    items = [BillItem(**it) for it in existing.get("items", [])]
    subtotal, tax, total = _compute_totals(items)
    res = await db.bills.find_one_and_update(
        {"id": existing["id"]},
        {"$set": {"status": "finalized", "subtotal": subtotal, "tax": tax, "total": total, "updated_at": now}},
        return_document=True,
    )
    return Bill(**res)  # type: ignore

# --------------------------------------------------------------------------------------
# Patient Profiles Endpoints (v1)
# --------------------------------------------------------------------------------------
@api.get("/patients", response_model=List[Patient])
async def list_patients(q: Optional[str] = None, user: UserPublic = Depends(get_current_user)):
    filt = {}
    if q:
        # Case-insensitive partial match on name or phone
        filt = {"$or": [{"name": {"$regex": q, "$options": "i"}}, {"phone": {"$regex": q, "$options": "i"}}]}
    docs = await db.patients.find(filt).sort("updated_at", -1).to_list(length=50)
    return [Patient(**d) for d in docs]

@api.post("/patients/upsert", response_model=Patient)
async def upsert_patient(data: PatientCreate, user: UserPublic = Depends(get_current_user)):
    pi = PatientInput(name=data.name, phone=data.phone)
    pat = await upsert_patient_from_input(pi)
    # Update notes if provided
    if data.notes is not None:
        now = datetime.now(timezone.utc).isoformat()
        await db.patients.update_one({"id": pat.id}, {"$set": {"notes": data.notes, "updated_at": now}})
        pat.notes = data.notes
        pat.updated_at = now
    return pat

@api.get("/patients/{patient_id}", response_model=Patient)
async def get_patient(patient_id: str, user: UserPublic = Depends(get_current_user)):
    doc = await db.patients.find_one({"id": patient_id})
    if not doc:
        raise HTTPException(404, "Patient not found")
    return Patient(**doc)

@api.get("/patients/{patient_id}/history", response_model=List[QueueItem])
async def patient_history(patient_id: str, user: UserPublic = Depends(get_current_user)):
    docs = await db.queue.find({"patient_id": patient_id}).sort("created_at", -1).to_list(length=50)
    return [QueueItem(**d) for d in docs]

# --------------------------------------------------------------------------------------
# Legacy sample routes kept for template continuity
# --------------------------------------------------------------------------------------
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class StatusCheckCreate(BaseModel):
    client_name: str

@api.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_obj = StatusCheck(client_name=input.client_name)
    await db.status_checks.insert_one(status_obj.model_dump())
    return status_obj

@api.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    items = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**i) for i in items]

app.include_router(api)
