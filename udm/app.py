from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="UDM (Mini 5GC REST)")

SUBSCRIBERS = {
    "imsi-001010000000001": {"status": "ACTIVE"},
    "imsi-001010000000002": {"status": "ACTIVE"},
}

class AuthReq(BaseModel):
    supi: str
    serving_network: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/nudm/auth")
def nudm_auth(req: AuthReq):
    sub = SUBSCRIBERS.get(req.supi)
    if not sub or sub["status"] != "ACTIVE":
        return {"auth_result": "DENY"}
    return {"auth_result": "OK", "supi": req.supi}
