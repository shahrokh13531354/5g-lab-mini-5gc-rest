from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import uuid

app = FastAPI(title="UPF (Mini 5GC REST)")

UPF_SESSIONS: Dict[str, Dict[str, Any]] = {}

class UpfSessionReq(BaseModel):
    supi: str
    pdu_session_id: str
    ue_ip: str
    dnn: str
    qos: dict | None = None

class UpfModifyReq(BaseModel):
    qos: dict

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/nupf/sessions")
def nupf_create(req: UpfSessionReq):
    upf_session_id = str(uuid.uuid4())
    UPF_SESSIONS[upf_session_id] = req.model_dump()
    return {"upf_session_id": upf_session_id, "result": "UPF_SESSION_CREATED", "qos": req.qos}

@app.patch("/nupf/sessions/{upf_session_id}")
def nupf_modify(upf_session_id: str, req: UpfModifyReq):
    if upf_session_id not in UPF_SESSIONS:
        raise HTTPException(404, "Unknown UPF session")
    UPF_SESSIONS[upf_session_id]["qos"] = req.qos
    return {"result": "UPF_SESSION_MODIFIED", "upf_session_id": upf_session_id, "qos": req.qos}

@app.delete("/nupf/sessions/{upf_session_id}")
def nupf_delete(upf_session_id: str):
    if upf_session_id not in UPF_SESSIONS:
        raise HTTPException(404, "Unknown UPF session")
    del UPF_SESSIONS[upf_session_id]
    return {"result": "UPF_SESSION_DELETED", "upf_session_id": upf_session_id}
