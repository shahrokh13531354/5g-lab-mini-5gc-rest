import os
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from common import post, get, new_trace_id, mk_headers

app = FastAPI(title="UE (Mini 5GC REST + GUI)")
templates = Jinja2Templates(directory="ue/templates")

DEMO_USER = os.environ.get("UE_USER", "shah")
DEMO_PASS = os.environ.get("UE_PASS", "1234")

SESSIONS = {}

def _new_session_id() -> str:
    import uuid
    return str(uuid.uuid4())

def _get_session(request: Request):
    sid = request.cookies.get("ue_session")
    if not sid or sid not in SESSIONS:
        return None, None
    return sid, SESSIONS[sid]

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    sid, sess = _get_session(request)
    if not sess:
        return RedirectResponse("/ui/login", status_code=302)
    return RedirectResponse("/ui/dashboard", status_code=302)

@app.get("/ui/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})

@app.post("/ui/login")
def login_submit(username: str = Form(...), password: str = Form(...)):
    if username != DEMO_USER or password != DEMO_PASS:
        html = templates.get_template("login.html").render({"request": {}, "error": "Invalid credentials"})
        return HTMLResponse(html, status_code=401)

    sid = _new_session_id()
    SESSIONS[sid] = {"user": username, "reg": None, "bytes": 0}
    resp = RedirectResponse("/ui/dashboard", status_code=302)
    resp.set_cookie("ue_session", sid, httponly=True)
    return resp

@app.post("/ui/logout")
def logout(request: Request):
    sid, sess = _get_session(request)
    if sid:
        del SESSIONS[sid]
    resp = RedirectResponse("/ui/login", status_code=302)
    resp.delete_cookie("ue_session")
    return resp

@app.get("/ui/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    sid, sess = _get_session(request)
    if not sess:
        return RedirectResponse("/ui/login", status_code=302)

    msg = sess.pop("msg", None)
    reg = sess.get("reg")
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": sess["user"], "reg": reg, "bytes": sess["bytes"], "msg": msg})

@app.post("/ui/register")
def ui_register(request: Request, supi: str = Form(...), dnn: str = Form("internet"), snssai: str = Form("1-010203")):
    sid, sess = _get_session(request)
    if not sess:
        return RedirectResponse("/ui/login", status_code=302)

    trace_id = new_trace_id()
    reg = post("AMF_URL", "/n1/registrations", {"supi": supi, "dnn": dnn, "snssai": snssai}, headers=mk_headers(trace_id))
    sess["reg"] = reg
    sess["msg"] = f"Registered OK. trace_id={reg.get('trace_id')}"
    return RedirectResponse("/ui/dashboard", status_code=302)

@app.post("/ui/service-request")
def ui_service_request(request: Request):
    sid, sess = _get_session(request)
    if not sess or not sess.get("reg"):
        return RedirectResponse("/ui/dashboard", status_code=302)

    trace_id = new_trace_id()
    post("AMF_URL", "/n1/service-request", {"reg_id": sess["reg"]["reg_id"]}, headers=mk_headers(trace_id))
    sess["msg"] = "Service Request OK (placeholder)."
    return RedirectResponse("/ui/dashboard", status_code=302)

@app.post("/ui/browse")
def ui_browse(request: Request):
    sid, sess = _get_session(request)
    if not sess:
        return RedirectResponse("/ui/login", status_code=302)
    if not sess.get("reg"):
        sess["msg"] = "Please Register first (no PDU session yet)."
        return RedirectResponse("/ui/dashboard", status_code=302)

    pdu_id = sess["reg"].get("pdu_session_id")
    if not pdu_id:
        sess["msg"] = "No PDU session id found. Register again."
        return RedirectResponse("/ui/dashboard", status_code=302)

    smf_status = get("SMF_URL", f"/nsmf/pdu-sessions/{pdu_id}")
    if smf_status.get("state") != "ACTIVE":
        sess["msg"] = f"Browse blocked: PDU session is not ACTIVE (state={smf_status.get('state')})."
        return RedirectResponse("/ui/dashboard", status_code=302)

    page = get("INTERNET_URL", "/page")
    payload_bytes = len(str(page).encode("utf-8"))
    sess["bytes"] += payload_bytes
    sess["last_page"] = page
    sess["msg"] = f"Browse OK: downloaded {payload_bytes} bytes (PDU ACTIVE)."
    return RedirectResponse("/ui/page", status_code=302)

@app.get("/ui/page", response_class=HTMLResponse)
def ui_page(request: Request):
    sid, sess = _get_session(request)
    if not sess:
        return RedirectResponse("/ui/login", status_code=302)

    page = sess.get("last_page")
    return templates.TemplateResponse("page.html", {"request": request, "user": sess["user"], "page": page, "bytes": sess["bytes"]})

@app.post("/ui/pdu-close")
def ui_pdu_close(request: Request):
    sid, sess = _get_session(request)
    if not sess or not sess.get("reg"):
        return RedirectResponse("/ui/dashboard", status_code=302)

    trace_id = new_trace_id()
    post("AMF_URL", "/n1/pdu-close", {"reg_id": sess["reg"]["reg_id"]}, headers=mk_headers(trace_id))
    sess["msg"] = "PDU Closed."
    return RedirectResponse("/ui/dashboard", status_code=302)

@app.post("/ui/qos-change")
def ui_qos_change(request: Request, five_qi: int = Form(9), max_ul_mbps: int = Form(50), max_dl_mbps: int = Form(100)):
    sid, sess = _get_session(request)
    if not sess or not sess.get("reg"):
        sess["msg"] = "Please Register first."
        return RedirectResponse("/ui/dashboard", status_code=302)

    trace_id = new_trace_id()
    reg_id = sess["reg"]["reg_id"]
    resp = post("AMF_URL", "/n1/pdu-modify", {"reg_id": reg_id, "five_qi": five_qi, "max_ul_mbps": max_ul_mbps, "max_dl_mbps": max_dl_mbps}, headers=mk_headers(trace_id))
    sess["msg"] = f"QoS change applied. trace_id={resp.get('trace_id')} new_qos={resp.get('new_qos')}"
    return RedirectResponse("/ui/dashboard", status_code=302)
