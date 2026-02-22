# 5g-lab-mini-5gc-rest

A **Wireshark-friendly (HTTP/1.1, no TLS)** learning lab that simulates 5G SBA-style NFs using small REST microservices.
This is **NOT** a real 3GPP core (no NAS/NGAP/GTP-U). It’s designed to help you practice:
- REST call patterns between NFs (UE ⇄ AMF ⇄ SMF ⇄ UPF, plus UDM/PCF)
- PDU Session lifecycle: **Create → Modify QoS → Release**
- Correlation tracing with **X-Trace-Id** (easy Wireshark filters)
- A simple **UE GUI** to trigger flows

## Architecture (logical)
```
UE GUI (5001)  --->  AMF (5002)  --->  UDM (5005)   [auth]
                  |              --->  PCF (5006)   [policy/QoS]
                  --->  SMF (5003)  --->  UPF (5004) [session/QoS]
UE GUI also calls:
  - SMF for PDU status checks (ACTIVE gating)
  - INTERNET (5010) to simulate browsing payloads
```

## Services / Ports
- UE GUI: http://localhost:5001 (login: `/ui/login`)
- AMF: http://localhost:5002
- SMF: http://localhost:5003
- UPF: http://localhost:5004
- UDM: http://localhost:5005
- PCF: http://localhost:5006
- INTERNET (fake webpage): http://localhost:5010

## Run
```powershell
docker compose up --build
```

## UE GUI
Open:
- http://localhost:5001/ui/login

Default creds (change in docker-compose env):
- user: shah
- pass: 1234

## What to click (recommended learning sequence)
1) **Register** (UE → AMF → UDM/PCF → SMF → UPF)
2) **Browse** (UE checks SMF state; must be **ACTIVE**)
3) **Apply QoS** (AMF → PCF PATCH → SMF PATCH → UPF PATCH)
4) **PDU Close** (AMF → SMF DELETE → UPF DELETE)

## Wireshark (filters)
All traffic is **plain HTTP**.

### Capture tip (Windows)
- Use **Npcap Loopback Adapter** (Npcap install option: “Support loopback traffic”)
- Or capture on `vEthernet (WSL)` if Docker Desktop uses WSL2

### Display filters
Show only lab ports:
```
tcp.port==5001 || tcp.port==5002 || tcp.port==5003 || tcp.port==5004 || tcp.port==5005 || tcp.port==5006 || tcp.port==5010
```

Show only HTTP:
```
http
```

Follow one full chain using trace header:
```
http && http.header contains "X-Trace-Id"
```
Tip: Copy `trace_id` from AMF response and filter:
```
http && http.header contains "X-Trace-Id: <trace_id>"
```

Common endpoint filters:
- Registration: `http.request.uri contains "/n1/registrations"`
- UDM auth: `http.request.uri contains "/nudm/auth"`
- PCF policy: `http.request.uri contains "/npcf/policy"`
- SMF create: `http.request.uri contains "/nsmf/pdu-sessions" && http.request.method=="POST"`
- UPF create: `http.request.uri contains "/nupf/sessions" && http.request.method=="POST"`
- PDU modify: `http.request.uri contains "/modify"`
- PDU close: `http.request.method=="DELETE"`

## Push to GitHub
From the repo folder:
```powershell
git init
git add .
git commit -m "5g-lab-mini-5gc-rest: initial commit"
git branch -M main
git remote add origin https://github.com/<you>/5g-lab-mini-5gc-rest.git
git push -u origin main
```

---
Made for learning REST + Wireshark filters in a 5G-flavored lab.
