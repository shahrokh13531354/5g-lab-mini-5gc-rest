from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Dict, Any
import uuid

from common import post, delete, patch, mk_headers, new_trace_id

app = FastAPI(title="AMF (Mini 5GC REST)")

UE_CTX: Dict[str, Dict[str, Any]] = {}
REG_CTX: Dict[str, Dict[str, Any]] = {}

def get_trace_id(request: Request) -> str:
    return request.headers.get("x-trace-id") or new_trace_id()

class RegistrationReq(BaseModel):
    supi: str
    serving_network: str = "5G:mnc001.mcc001.3gppnetwork.org"
    snssai: str = "1-010203"
    dnn: str = "internet"

class ServiceReq(BaseModel):
    reg_id: str

class PduCloseReq(BaseModel):
    reg_id: str

class PduModifyReq(BaseModel):
    reg_id: str
    five_qi: int | None = None
    max_ul_mbps: int | None = None
    max_dl_mbps: int | None = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/n1/registrations")
def n1_registration(req: RegistrationReq, request: Request):
    trace_id = get_trace_id(request)
    h = mk_headers(trace_id)

    auth = post("UDM_URL", "/nudm/auth", {"supi": req.supi, "serving_network": req.serving_network}, headers=h)
    if auth.get("auth_result") != "OK":
        raise HTTPException(401, "Authentication failed")

    pol = post("PCF_URL", "/npcf/policy", {"supi": req.supi, "snssai": req.snssai, "dnn": req.dnn}, headers=h)

    smf = post("SMF_URL", "/nsmf/pdu-sessions",
               {"supi": req.supi, "dnn": req.dnn, "snssai": req.snssai, "policy_id": pol.get("policy_id")},
               headers=h)

    reg_id = str(uuid.uuid4())
    ctx = {"trace_id": trace_id, "reg_id": reg_id, "supi": req.supi, "snssai": req.snssai, "dnn": req.dnn, "policy": pol, "pdu": smf}
    UE_CTX[req.supi] = ctx
    REG_CTX[reg_id] = ctx

    return {"trace_id": trace_id, "result": "REGISTRATION_OK", "reg_id": reg_id, "pdu_session_id": smf.get("pdu_session_id"), "assigned_ip": smf.get("ue_ip"), "policy_id": pol.get("policy_id")}

@app.post("/n1/service-request")
def n1_service_request(req: ServiceReq):
    ctx = REG_CTX.get(req.reg_id)
    if not ctx:
        raise HTTPException(404, "Unknown reg_id")
    return {"trace_id": ctx.get("trace_id"), "result": "SERVICE_REQUEST_OK", "reg_id": req.reg_id, "supi": ctx["supi"], "note": "Simulated placeholder: in real 5G, Service Request resumes connectivity/user-plane."}

@app.post("/n1/pdu-close")
def n1_pdu_close(req: PduCloseReq, request: Request):
    ctx = REG_CTX.get(req.reg_id)
    if not ctx:
        raise HTTPException(404, "Unknown reg_id")

    trace_id = ctx.get("trace_id") or get_trace_id(request)
    h = mk_headers(trace_id)

    pdu_id = ctx["pdu"]["pdu_session_id"]
    smf_rel = delete("SMF_URL", f"/nsmf/pdu-sessions/{pdu_id}", headers=h)

    return {"trace_id": trace_id, "result": "PDU_RELEASED", "reg_id": req.reg_id, "pdu_session_id": pdu_id, "smf_release": smf_rel}

@app.post("/n1/pdu-modify")
def n1_pdu_modify(req: PduModifyReq, request: Request):
    ctx = REG_CTX.get(req.reg_id)
    if not ctx:
        raise HTTPException(404, "Unknown reg_id")

    trace_id = ctx.get("trace_id") or get_trace_id(request)
    h = mk_headers(trace_id)

    pdu_id = ctx["pdu"]["pdu_session_id"]
    policy_id = ctx["policy"]["policy_id"]

    pcf_update = patch("PCF_URL", f"/npcf/policy/{policy_id}", {"five_qi": req.five_qi, "max_ul_mbps": req.max_ul_mbps, "max_dl_mbps": req.max_dl_mbps}, headers=h)
    new_policy = pcf_update["policy"]
    new_qos = new_policy["qos"]

    smf_mod = patch("SMF_URL", f"/nsmf/pdu-sessions/{pdu_id}/modify", {"qos": new_qos}, headers=h)

    ctx["policy"] = new_policy
    ctx["qos"] = new_qos
    ctx["pdu_mod"] = smf_mod
    ctx["trace_id"] = trace_id
    REG_CTX[req.reg_id] = ctx

    return {"trace_id": trace_id, "result": "PDU_MODIFY_OK", "reg_id": req.reg_id, "pdu_session_id": pdu_id, "policy_id": policy_id, "new_qos": new_qos, "smf": smf_mod}
