import os, json, sqlite3, uuid, html, subprocess, threading
from urllib.parse import urlencode, quote
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
from starlette.middleware.sessions import SessionMiddleware

DB=os.getenv("DB_PATH","/data/panel.db")
XRAY_CONFIG=os.getenv("XRAY_CONFIG","/data/xray.json")
XRAY_BIN=os.getenv("XRAY_BIN","/usr/local/bin/xray")
XRAY_PORT=int(os.getenv("XRAY_LISTEN_PORT","10000"))
xray_process=None
xray_lock=threading.Lock()
PASSWORD=os.getenv("PANEL_PASSWORD")
SESSION_SECRET=os.getenv("SESSION_SECRET")
if not PASSWORD or not SESSION_SECRET:
    raise RuntimeError("Set PANEL_PASSWORD and SESSION_SECRET in Railway Variables before deploying.")
app=FastAPI(title="VLESS Manager")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, same_site="lax", https_only=os.getenv("COOKIE_SECURE","true").lower()=="true")

def db():
    os.makedirs(os.path.dirname(DB) or ".",exist_ok=True)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS inbounds(id INTEGER PRIMARY KEY,name TEXT,port INTEGER,network TEXT,security TEXT,server TEXT,path TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY,inbound_id INTEGER,name TEXT,client_uuid TEXT UNIQUE)")

def ok(r): return bool(r.session.get("ok"))


def build_xray_config():
    with db() as c:
        inbound=c.execute("SELECT * FROM inbounds ORDER BY id LIMIT 1").fetchone()
        clients=c.execute("SELECT name,client_uuid FROM clients WHERE inbound_id=?",(inbound["id"],)).fetchall() if inbound else []
    if not inbound: return None
    return {"log":{"loglevel":"warning"},"inbounds":[{"tag":"vless-in","listen":"0.0.0.0","port":XRAY_PORT,"protocol":"vless","settings":{"clients":[{"id":x["client_uuid"],"email":x["name"]} for x in clients],"decryption":"none"},"streamSettings":{"network":"tcp","security":"none"}}],"outbounds":[{"protocol":"freedom","tag":"direct"}]}

def apply_xray_config():
    global xray_process
    with xray_lock:
        cfg=build_xray_config()
        if cfg is None:
            if xray_process and xray_process.poll() is None:
                xray_process.terminate()
                try: xray_process.wait(timeout=5)
                except subprocess.TimeoutExpired: xray_process.kill()
            xray_process=None
            return
        os.makedirs(os.path.dirname(XRAY_CONFIG) or ".",exist_ok=True)
        tmp=XRAY_CONFIG+".tmp"
        with open(tmp,"w",encoding="utf-8") as f: json.dump(cfg,f)
        check=subprocess.run([XRAY_BIN,"run","-test","-c",tmp],capture_output=True,text=True)
        if check.returncode:
            os.remove(tmp)
            raise RuntimeError("Xray config invalid: "+(check.stderr or check.stdout))
        os.replace(tmp,XRAY_CONFIG)
        if xray_process and xray_process.poll() is None:
            xray_process.terminate()
            try: xray_process.wait(timeout=5)
            except subprocess.TimeoutExpired: xray_process.kill()
        xray_process=subprocess.Popen([XRAY_BIN,"run","-c",XRAY_CONFIG])

@app.on_event("startup")
def start_xray():
    apply_xray_config()

@app.on_event("shutdown")
def stop_xray():
    global xray_process
    if xray_process and xray_process.poll() is None:
        xray_process.terminate()
        try: xray_process.wait(timeout=5)
        except subprocess.TimeoutExpired: xray_process.kill()


def page(s):
    return HTMLResponse(f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VLESS Manager</title>
<style>body{{font:15px Tahoma;max-width:950px;margin:30px auto;padding:0 15px;color:#222}}h2{{border-bottom:1px solid #ddd;padding-bottom:8px}}form{{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0}}input,select,button{{padding:9px;border:1px solid #aaa;border-radius:4px;font:inherit}}button{{cursor:pointer}}table{{width:100%;border-collapse:collapse;margin:12px 0}}td,th{{border-bottom:1px solid #ddd;padding:9px;text-align:right;vertical-align:top}}.link{{word-break:break-all}}.note{{padding:10px;background:#fff6db}}</style><body>{s}</body></html>""")

@app.get("/",response_class=HTMLResponse)
def home(r:Request):
    if not ok(r): return page('<h2>ورود</h2><form method="post" action="/login"><input type="password" name="password" placeholder="رمز پنل"><button>ورود</button></form>')
    with db() as c:
        ins=c.execute("SELECT * FROM inbounds ORDER BY id DESC").fetchall()
        cls=c.execute("SELECT clients.*,inbounds.name AS iname,inbounds.server,inbounds.port,inbounds.network,inbounds.security,inbounds.path FROM clients JOIN inbounds ON clients.inbound_id=inbounds.id ORDER BY clients.id DESC").fetchall()
    ir="".join(f"<tr><td>{i['id']}</td><td>{html.escape(str(i['name']))}</td><td>{i['port']}</td><td>{i['network']}</td><td>{i['security']}</td><td><form method='post' action='/inbounds/{i['id']}/delete'><button>حذف</button></form></td></tr>" for i in ins) or "<tr><td colspan=6>Inbound وجود ندارد.</td></tr>"
    cr=""
    for x in cls:
        p={"type":x["network"],"security":x["security"],"encryption":"none"}
        if x["path"]: p["path"]=x["path"]
        host=quote(str(x["server"]), safe=".-_[]:")
        public_host=os.getenv("RAILWAY_TCP_PROXY_DOMAIN") or os.getenv("VLESS_PUBLIC_HOST") or str(x["server"])
        public_port=os.getenv("RAILWAY_TCP_PROXY_PORT") or os.getenv("VLESS_PUBLIC_PORT") or str(x["port"])
        if public_host == "RAILWAY_TCP_PROXY_DOMAIN":
            link="TCP Proxy را در Railway فعال کن یا VLESS_PUBLIC_HOST و VLESS_PUBLIC_PORT را تنظیم کن."
        else:
            link=f"vless://{x['client_uuid']}@{public_host}:{public_port}?{urlencode(p)}#{quote(str(x['name']))}"
        cr+=f"<tr><td>{html.escape(str(x['name']))}</td><td>{html.escape(str(x['iname']))}</td><td class='link'>{html.escape(link)}</td><td><form method='post' action='/clients/{x['id']}/delete'><button>حذف</button></form></td></tr>"
    opts="".join(f"<option value='{i['id']}'>{html.escape(str(i['name']))} :{i['port']}</option>" for i in ins)
    return page(f"""<h1>VLESS Manager</h1><p><a href="/logout">خروج</a> | <a href="/xray-config">دانلود خروجی Xray</a></p>
<p class="note">Xray Core در همین سرویس اجرا می‌شود. در Railway باید TCP Proxy را روی پورت داخلی 10000 فعال کنی. این نمونه TCP بدون TLS است.</p>
<h2>۱. Inbounds</h2><form method="post" action="/inbounds"><input name="name" placeholder="نام" required><input type="hidden" name="port" value="10000"><input type="hidden" name="network" value="tcp"><input type="hidden" name="security" value="none"><input type="hidden" name="server" value="RAILWAY_TCP_PROXY_DOMAIN"><input type="hidden" name="path" value=""><button>ساخت Inbound</button></form>
<table><tr><th>ID</th><th>نام</th><th>Port</th><th>Network</th><th>Security</th><th></th></tr>{ir}</table>
<h2>۲. Clients</h2><form method="post" action="/clients"><input name="name" placeholder="نام Client" required><select name="inbound_id" required>{opts}</select><button {'disabled' if not ins else ''}>ساخت Client</button></form>
<table><tr><th>نام</th><th>Inbound</th><th>لینک VLESS</th><th></th></tr>{cr or '<tr><td colspan=4>Client وجود ندارد.</td></tr>'}</table>""")

@app.post("/login")
def login(r:Request,password:str=Form(...)):
    if password!=PASSWORD: raise HTTPException(401,"رمز اشتباه است")
    r.session["ok"]=True; return RedirectResponse("/",303)
@app.get("/logout")
def logout(r:Request):
    r.session.clear(); return RedirectResponse("/",303)
@app.post("/inbounds")
def add_in(r:Request,name:str=Form(...),port:int=Form(...),network:str=Form("tcp"),security:str=Form("none"),server:str=Form("YOUR_SERVER_HOST"),path:str=Form("")):
    if not ok(r): raise HTTPException(401)
    with db() as c:
        if c.execute("SELECT id FROM inbounds LIMIT 1").fetchone():
            raise HTTPException(400,"فقط یک Inbound در این سرویس پشتیبانی می‌شود.")
        c.execute("INSERT INTO inbounds(name,port,network,security,server,path) VALUES(?,?,?,?,?,?)",(name,XRAY_PORT,"tcp","none","RAILWAY_TCP_PROXY_DOMAIN",""))
    apply_xray_config()
    return RedirectResponse("/",303)
@app.post("/inbounds/{iid}/delete")
def del_in(r:Request,iid:int):
    if not ok(r): raise HTTPException(401)
    with db() as c:
        c.execute("DELETE FROM clients WHERE inbound_id=?",(iid,)); c.execute("DELETE FROM inbounds WHERE id=?",(iid,))
    apply_xray_config()
    return RedirectResponse("/",303)
@app.post("/clients")
def add_client(r:Request,name:str=Form(...),inbound_id:int=Form(...)):
    if not ok(r): raise HTTPException(401)
    with db() as c:
        if not c.execute("SELECT id FROM inbounds WHERE id=?",(inbound_id,)).fetchone(): raise HTTPException(400,"Inbound نامعتبر")
        c.execute("INSERT INTO clients(inbound_id,name,client_uuid) VALUES(?,?,?)",(inbound_id,name,str(uuid.uuid4())))
    apply_xray_config()
    return RedirectResponse("/",303)
@app.post("/clients/{cid}/delete")
def del_client(r:Request,cid:int):
    if not ok(r): raise HTTPException(401)
    with db() as c: c.execute("DELETE FROM clients WHERE id=?",(cid,))
    apply_xray_config()
    return RedirectResponse("/",303)
@app.get("/xray-config")
def config(r:Request):
    if not ok(r): raise HTTPException(401)
    with db() as c:
        ins=c.execute("SELECT * FROM inbounds").fetchall(); clients=c.execute("SELECT * FROM clients").fetchall()
    grouped={}
    for x in clients: grouped.setdefault(x["inbound_id"],[]).append({"id":x["client_uuid"],"email":x["name"]})
    out={"log":{"loglevel":"warning"},"inbounds":[],"outbounds":[{"protocol":"freedom","tag":"direct"}]}
    for i in ins:
        stream={"network":i["network"],"security":i["security"]}
        if i["network"]=="ws": stream["wsSettings"]={"path":i["path"] or "/"}
        out["inbounds"].append({"tag":i["name"],"listen":"0.0.0.0","port":i["port"],"protocol":"vless","settings":{"clients":grouped.get(i["id"],[]),"decryption":"none"},"streamSettings":stream})
    return PlainTextResponse(json.dumps(out,indent=2),media_type="application/json")
@app.get("/health")
def health():
    return {"status":"ok","xray":"running" if xray_process and xray_process.poll() is None else "stopped"}
