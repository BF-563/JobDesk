"""Staging only. Never use an externally supplied origin or production state."""
import hashlib,json,os,sys,subprocess,threading,http.client,re
from pathlib import Path
base=Path(__file__).resolve().parent
os.chdir(base)
sys.path.insert(0,str(base/"JobDesk-cloud"))
os.environ["STATE_DIRECTORY"]=str(base/"state"/"cloud")
os.environ.pop("JOBDESK_ENABLE_DRAFT",None)
import accounts,server,resume_match

def catalog(folder):
    if not folder:return {}
    groups={}
    for p in Path(folder).iterdir():
        if not p.is_file() or p.is_symlink() or p.suffix.lower() not in (".pdf",".docx",".png",".jpg",".jpeg"):continue
        for k,label in resume_match.LABELS.items():
            if p.stem.endswith(label+"简历"):
                groups.setdefault(k,[]).append(p)
    out={}
    for k,paths in groups.items():
        pref=sorted(paths,key=lambda x:(x.suffix.lower()!=".pdf",x.name))
        copies=[f for f in pref if f.suffix.lower()==pref[0].suffix.lower()]
        if len(copies)==1 or len({hashlib.sha256(f.read_bytes()).digest() for f in copies})==1:
            out[k]=pref[0].name
    return out

def match(data,opts):
    versions=catalog(opts.get("folder"))
    jobs=[];seen=set()
    for j in data:
        if not j['title'] or not j['company'] or j['city'].split('·')[0]!=opts['city']:continue
        if opts.get('online') and not j.get("online"):continue
        if any(x.strip().lower() in (j['title']+j['company']).lower() for x in re.split('[,，、]',opts.get('exclude','')) if x.strip()):continue
        if opts.get('pay'):
            m=re.match(r'(\d+)(?:-(\d+))?[kK]',j['salary'])
            if not m or int(m[2] or m[1])<opts['pay']:continue
        if opts.get('size'):
            m=re.match(r'(\d+)',j['scale'])
            if not m or int(m[1])<opts['size']:continue
        key=(j['title'],j['company'],j['city'],j['salary'])
        if key in seen:continue
        seen.add(key)
        result=resume_match.choose(j,versions)
        jobs.append(dict(title=j['title'],company=j['company'],city=j['city'],salary=j['salary'],
                         resume=versions.get(result['key'],'待人工选择'),reason=result['reason'],role=result['key']))
    return dict(status='ready',total=len(data),jobs=jobs,versions=len(versions))

class Bridge:
    def __init__(self):
        self.child=None
        self.name=None
        self.service=None
    def close_browser(self):
        if self.child:
            self.child.stdin.close()
            try:self.child.wait(timeout=10)
            except subprocess.TimeoutExpired:self.child.terminate()
            self.child=None
    def close(self):
        self.close_browser()
        if self.service:
            self.service.shutdown()
            self.service.server_close()
    def call(self,d):
        name=d['name']
        assert name in ('alpha','bravo')
        if d['cmd']=='cloud':
            if not self.service:
                if not Path(os.environ['STATE_DIRECTORY']).exists():accounts.init()
                self.service=server.http.server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
                threading.Thread(target=self.service.serve_forever,daemon=True).start()
            meta=accounts.account_file(name)
            if not meta.exists():user=accounts.provision(name)
            else:
                user=accounts.provision(name,'rotate-sync')
                user.update(accounts.provision(name,'rotate-login'))
            return dict(user,port=self.service.server_port,status='ready')
        if d['cmd']=='close':
            self.close_browser()
            return dict(status='closed')
        if d['cmd'] not in ('login','status','search'):raise ValueError()
        if self.name!=name:self.close_browser()
        if not self.child or self.child.poll()!=None:
            self.name=name
            self.child=subprocess.Popen(['node','get_jobs/read.mjs',name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,encoding='utf8')
        # Deliberately never pass resumes, filters, state paths or credentials to the search process.
        request={k:d[k] for k in ('cmd','keyword','city') if k in d}
        self.child.stdin.write(json.dumps(request)+'\n')
        self.child.stdin.flush()
        result=json.loads(self.child.stdout.readline())
        if "jobs" in result:return match(result["jobs"],d)
        return dict(status=result["status"],reason=result.get("reason",""))
if __name__=="__main__":
    bridge=Bridge()
    try:
        for line in sys.stdin:
            try:r=bridge.call(json.loads(line.lstrip('\ufeff')))
            except Exception as exc:r=dict(status="error",reason=type(exc).__name__)
            print(json.dumps(r),flush=True)
    finally:bridge.close()
