"""Run with Python 3.12+ and Node 24. Uses only disposable state and loopback."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import ssl
import hashlib
from base64 import b64encode
from tempfile import TemporaryDirectory
from threading import Thread

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"JobDesk-cloud"))
import accounts
import server
import snapshot

def tls_fixture(base, httpd):
    cert, key = base/"cert.pem", base/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
        "-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1",
        "-keyout",str(key),"-out",str(cert)],check=True,stderr=subprocess.PIPE)
    pub=subprocess.check_output(["openssl","x509","-in",str(cert),"-noout","-pubkey"])
    spki=subprocess.check_output(["openssl","pkey","-pubin","-outform","DER"],input=pub)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert,key)
    httpd.socket=ctx.wrap_socket(httpd.socket,server_side=True)
    os.environ["NODE_EXTRA_CA_CERTS"]=str(cert)
    return ssl.create_default_context(cafile=str(cert)), b64encode(hashlib.sha256(spki).digest()).decode()

def post(path, body=None, session="", code=200, **headers):
    connection = (http.client.HTTPSConnection("127.0.0.1",port,timeout=8,context=tls) if tls
                  else http.client.HTTPConnection("127.0.0.1",port,timeout=8))
    with closing(connection) as client:
        client.request("POST","/"+path,json.dumps(body or {}),{
            "Content-Type":"application/json","X-Session":session,**headers})
        r = client.getresponse()
        result = json.loads(r.read())
        assert r.status==code, (path, r.status, code, list(result))
        return result

def push(user, events, code=200, token=None):
    return post("delivery-sync", {"events":events}, code=code, **{
        "X-JobDesk-Sync":token or user["token"], "X-Account":user["name"]})

def login(user):
    return post("login",dict(name=user["name"],access=user["access"]))["session"]

def db_rows(user):
    home = accounts.home(user)
    with closing(sqlite3.connect(home/"desk.db")) as db:
        return db.execute("SELECT payload FROM delivery_sync ORDER BY rowid").fetchall()

def check(users, base):
    a,b = users
    for u in users:
        folder=accounts.home(u)/"resumes"
        (folder/"同名测试工程师简历.pdf").write_bytes(u["name"].encode())
        (folder/(u["name"]+".docx")).write_bytes(b"fake")
    sa,sb=map(login,users)
    post("login",dict(name=a["name"],access=b["access"]),code=403)
    post("login",dict(name=a["name"],access=a["token"]),code=403)
    post("state",code=403)
    post("state",session=a["token"],code=403)
    post("state",session=sa,body={"owner":b["id"]},code=400)
    post("state",code=403,**{"X-Access":a["access"]})
    for u,s in zip(users,[sa,sb]):
        post("profile",{"facts":u["name"],"skills":"Python"},s)
        job={"company":u["name"],"title":"测试工程师","link":"https://www.zhipin.com/job_detail/mock01.html"}
        assert post("boss-preview",job,s)["choice"]["key"]=="qa"
        assert not post("state",session=s)["jobs"]
        assert post("boss-save",job,s)["id"]==1
        assert b64decode(post("resume",{"name":"同名测试工程师简历.pdf"},s)["content"]).decode()==u["name"]
    post("update",{"id":1,"status":"HR回复"},sa)
    assert post("state",session=sb)["jobs"][0]["status"]=="待审核"
    post("resume",{"name":"bravo.docx"},sa,400)
    post("resume",{"name":"../bravo.docx"},sa,400)
    assert accounts.home(a)!=accounts.home(b)
    print("PASS 01  独立登录、同编号岗位、同名简历、资料、越权与路径检查",flush=True)
    now=dt.datetime.now(dt.UTC)
    event=dict(at=(now-dt.timedelta(minutes=2)).isoformat(),job_ref="a02",event_id="a"*32,
               status="已投递",title="模拟测试工程师",company="甲方示例公司",city="深圳",salary="12-16K")
    reply=dict(job_ref="a02",event_id="b"*32,status="replied",at=now.isoformat())
    batch=[event,reply]
    for token in [a["access"],sa,b["token"]]:
        push(a,batch,403,token)
    push(a,[dict(event,account=b["id"])],400)
    push(a,[dict(event,chat="forbidden")],400)
    push(b,[reply],400)
    with ThreadPoolExecutor(4) as pool:
        for ack in pool.map(lambda _:push(a,batch),range(8)):
            assert ack=={"accepted":["a"*32,"b"*32],"owner":a["id"]}
    assert len(db_rows(a))==2 and not db_rows(b)
    push(a,[dict(event,event_id="c"*32),dict(event,title="conflict")],400)
    assert len(db_rows(a))==2
    push(b,[dict(event,company="乙方示例公司"),dict(reply,status="waiting")])
    push(a,[dict(reply,status="waiting",event_id="c"*32,at=(now-dt.timedelta(seconds=1)).isoformat())])
    for s,u,expected,other in [(sa,a,"已回复","bravo"),(sb,b,"等待回复","alpha")]:
        data=post("state",session=s)
        delivery=data["delivery"]
        assert data["p"]["facts"]==u["name"] and data["jobs"][0]["company"]==u["name"]
        assert other not in json.dumps(data)
        assert delivery["counts"]["已投递"]==1 and sum(d["count"] for d in delivery["days"])==1
        assert delivery["recent"][0]["reply"]==expected
    print("PASS 02  8 次并发重放仅 2 行、跨账号同事件编号、冲突整批回滚、乱序回复",flush=True)
    post("logout",session=sb)
    post("state",session=sb,code=403)
    for u,company,reply_code in [(a,"青山模拟公司","replied"),(b,"蓝海模拟公司","waiting")]:
        push(u,[dict(event,job_ref="a01",event_id="d"*32,company=company,at=now.isoformat()),
                dict(reply,job_ref="a01",event_id="e"*32,status=reply_code)])
    node=HERE/"browser.mjs"
    args=dict(users=users,base=str(base),pin=pin,url=("https" if tls else "http")+"://127.0.0.1:"+str(port),
              evidence=os.environ.get("EVIDENCE",""))
    subprocess.run(["node",str(node)],input=json.dumps(args).encode(),check=True,timeout=100)
    for u,expect in zip(users,["已回复","等待回复"]):
        data=post("state",session=login(u))["delivery"]
        assert data["counts"]["已投递"]==2 and len(data["recent"])==2
        assert data["recent"][0]["reply"]==expect
        raw=str(db_rows(u))
        assert all(key not in raw for key in ["greeting","recruiterName","resume","token","private","data:image"])
    print("PASS 06  状态最小字段、无简历或对话内容",flush=True)
    rotated=accounts.provision("alpha","rotate-sync")
    push(a,batch,403)
    push(rotated,batch)
    accounts.provision("alpha","rotate-login")
    post("state",session=sa,code=403)
    accounts.provision("bravo","disable")
    post("login",dict(name="bravo",access=b["access"]),code=403)
    push(b,batch,403)
    print("PASS 07  退出、轮换登录码和同步凭据、停用账号",flush=True)

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("不得以 -O 运行")
    with TemporaryDirectory(prefix="jobdesk-") as temp:
        base=Path(temp).resolve()
        os.environ["STATE_DIRECTORY"]=str(base/"state")
        os.environ.pop("JOBDESK_ENABLE_DRAFT",None)
        accounts.init()
        users=[accounts.provision(name) for name in ("alpha","bravo")]
        with server.http.server.ThreadingHTTPServer(("127.0.0.1",0), server.Handler) as httpd:
            tls,pin=tls_fixture(base,httpd) if "--tls" in sys.argv else (None,None)
            print("本机回环 · "+("临时 HTTPS" if tls else "HTTP"),flush=True)
            port=httpd.server_port
            thread=Thread(target=httpd.serve_forever,daemon=True)
            thread.start()
            try:
                check(users,base)
            finally:
                httpd.shutdown()
                thread.join()
        before=list(map(db_rows,users))
        backup=base/"backup"
        snapshot.backup(backup)
        snapshot.restore(backup, base/"restored")
        os.environ["STATE_DIRECTORY"]=str(base/"restored")
        assert list(map(db_rows,users))==before
        assert all((accounts.home(u)/"resumes"/"同名测试工程师简历.pdf").read_bytes()==u["name"].encode() for u in users)
        assert all(accounts.load(u["name"])["id"]==u["id"] for u in users)
        (backup/".jobdesk-team-v1").write_text("bad",encoding="utf8")
        try:
            snapshot.restore(backup,base/"invalid")
            raise AssertionError("损坏的备份未被拒绝")
        except ValueError:
            pass
        print("PASS 08  双库一致性备份、新目录恢复、账号与简历比对、拒绝损坏的备份")
