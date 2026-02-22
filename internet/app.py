from fastapi import FastAPI
from datetime import datetime

app = FastAPI(title="INTERNET (Fake Website)")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/page")
def page():
    return {
        "title": "Welcome to Mini Internet",
        "time": datetime.utcnow().isoformat() + "Z",
        "content": "This is a simulated webpage response (JSON)."
    }
