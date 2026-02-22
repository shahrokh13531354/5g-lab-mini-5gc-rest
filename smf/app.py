from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Dict, Any
import uuid

from common import post, delete, patch, mk_headers, new_trace_id

app = FastAPI(title="SMF (Mini 5GC REST)")

PDU: Dict[str, Dict[str, Any]] = {}
IP_POOL = [f"10.10.0.{i}" for i in range(2, 250)]
IP_USED = set()

def get_trace_id(request: Request) -> str:
    return request.headers.get("x-trace-id") or new_trace_id()

class PduReq(BaseModel):
    supi: str
    dnn: str
    snssai: str
    policy_id: str | None = None

class PduModifyReq(BaseModel):
    qos: dict

@app.get("/health")
def health():
    return {"status": "ok"}

def alloc_ip() -> str:
    for ip in IP_POOL:
        if ip not in IP_USED:
            IP_USED.add(ip)
            return ip
    raise RuntimeError("IP pool exhausted")

def free_ip(ip: str):
    IP_USED.discard(ip)

@app.post("/nsmf/pdu-sessions")
def nsmf_create(req: PduReq, request: Request):
    trace_id = get_trace_id(request)
    h = mk_headers(trace_id)

    pdu_session_id = str(uuid.uuid4())
    ue_ip = alloc_ip()

    upf = post(
        "UPF_URL",
        "/nupf/sessions",
        {
            "supi": req.supi,
            "pdu_session_id": pdu_session_id,
            "ue_ip": ue_ip,
            "dnn": req.dnn,
            "qos": {"5qi": 9, "max_ul_mbps": 50, "max_dl_mbps": 100},
        },
        headers=h,
    )

    ctx = {
        "trace_id": trace_id,
        "pdu_session_id": pdu_session_id,
        "supi": req.supi,
        "dnn": req.dnn,
        "snssai": req.snssai,
        "ue_ip": ue_ip,
        "policy_id": req.policy_id,
        "upf_session_id": upf.get("upf_session_id"),
        "state": "ACTIVE",
        "qos": {"5qi": 9, "max_ul_mbps": 50, "max_dl_mbps": 100},
    }
    PDU[pdu_session_id] = ctx

    return {
        "trace_id": trace_id,
        "result": "PDU_SESSION_ESTABLISHED",
        "pdu_session_id": pdu_session_id,
        "ue_ip": ue_ip,
        "upf_session_id": ctx["upf_session_id"],
        "state": ctx["state"],
        "qos": ctx["qos"],
    }

@app.get("/nsmf/pdu-sessions/{pdu_session_id}")
def nsmf_get(pdu_session_id: str):
    ctx = PDU.get(pdu_session_id)
    if not ctx:
        raise HTTPException(404, "Unknown PDU session")
    return {
        "trace_id": ctx.get("trace_id"),
        "pdu_session_id": ctx["pdu_session_id"],
        "supi": ctx["supi"],
        "dnn": ctx["dnn"],
        "snssai": ctx["snssai"],
        "ue_ip": ctx["ue_ip"],
        "policy_id": ctx["policy_id"],
        "upf_session_id": ctx["upf_session_id"],
        "state": ctx["state"],
        "qos": ctx.get("qos"),
    }

@app.patch("/nsmf/pdu-sessions/{pdu_session_id}/modify")
def nsmf_modify(pdu_session_id: str, req: PduModifyReq, request: Request):
    trace_id = get_trace_id(request)
    h = mk_headers(trace_id)

    ctx = PDU.get(pdu_session_id)
    if not ctx:
        raise HTTPException(404, "Unknown PDU session")
    if ctx.get("state") != "ACTIVE":
        raise HTTPException(409, f"PDU not ACTIVE (state={ctx.get('state')})")

    ctx["qos"] = req.qos
    ctx["trace_id"] = trace_id
    PDU[pdu_session_id] = ctx

    upf_id = ctx["upf_session_id"]
    upf_resp = patch("UPF_URL", f"/nupf/sessions/{upf_id}", {"qos": req.qos}, headers=h)

    return {
        "trace_id": trace_id,
        "result": "PDU_SESSION_MODIFIED",
        "pdu_session_id": pdu_session_id,
        "qos": req.qos,
        "upf": upf_resp,
    }

@app.delete("/nsmf/pdu-sessions/{pdu_session_id}")
def nsmf_delete(pdu_session_id: str, request: Request):
    trace_id = get_trace_id(request)
    h = mk_headers(trace_id)

    ctx = PDU.get(pdu_session_id)
    if not ctx:
        raise HTTPException(404, "Unknown PDU session")

    upf_id = ctx["upf_session_id"]
    delete("UPF_URL", f"/nupf/sessions/{upf_id}", headers=h)

    free_ip(ctx["ue_ip"])
    del PDU[pdu_session_id]

    return {"trace_id": trace_id, "result": "PDU_SESSION_RELEASED", "pdu_session_id": pdu_session_id}
