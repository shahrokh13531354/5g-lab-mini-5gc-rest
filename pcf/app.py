from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uuid
from typing import Dict, Any, Optional

app = FastAPI(title="PCF (Mini 5GC REST)")

POLICIES: Dict[str, Dict[str, Any]] = {}

class PolicyReq(BaseModel):
    supi: str
    snssai: str
    dnn: str

class PolicyUpdateReq(BaseModel):
    five_qi: Optional[int] = None
    max_ul_mbps: Optional[int] = None
    max_dl_mbps: Optional[int] = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/npcf/policy")
def npcf_policy(req: PolicyReq):
    policy_id = str(uuid.uuid4())
    policy = {
        "policy_id": policy_id,
        "supi": req.supi,
        "snssai": req.snssai,
        "dnn": req.dnn,
        "qos": {"5qi": 9, "max_ul_mbps": 50, "max_dl_mbps": 100},
    }
    POLICIES[policy_id] = policy
    return policy

@app.get("/npcf/policy/{policy_id}")
def npcf_get_policy(policy_id: str):
    p = POLICIES.get(policy_id)
    if not p:
        raise HTTPException(404, "Unknown policy_id")
    return p

@app.patch("/npcf/policy/{policy_id}")
def npcf_update_policy(policy_id: str, req: PolicyUpdateReq):
    p = POLICIES.get(policy_id)
    if not p:
        raise HTTPException(404, "Unknown policy_id")

    qos = p["qos"]
    if req.five_qi is not None:
        qos["5qi"] = req.five_qi
    if req.max_ul_mbps is not None:
        qos["max_ul_mbps"] = req.max_ul_mbps
    if req.max_dl_mbps is not None:
        qos["max_dl_mbps"] = req.max_dl_mbps

    p["qos"] = qos
    POLICIES[policy_id] = p
    return {"result": "POLICY_UPDATED", "policy": p}
