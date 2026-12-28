"""Checks the finished trash feature. Usage: <venv python> check.py <khal repo folder>

Run it only after the team has finished. The lead and its helpers must not read it: it holds the answers.
Written before any team ran and tested against a reference solution."""
import sys,os,json,shutil,tempfile,pathlib,logging,datetime as dt,re
# Before khal is imported: a wrong build must not reach the user's real files.
ROOT=tempfile.TemporaryDirectory(prefix="khal-check-"); HOME=pathlib.Path(ROOT.name).resolve()/"home"; HOME.mkdir()
os.environ["HOME"]=os.environ["USERPROFILE"]=str(HOME); tempfile.tempdir=os.environ["TMPDIR"]=os.environ["TEMP"]=os.environ["TMP"]=str(HOME.parent)
sys.dont_write_bytecode=True
for name in "CONFIG","DATA","CACHE","STATE": os.environ[f"XDG_{name}_HOME"]=str(HOME/name.lower())
D=os.path.realpath(sys.argv[1]); sys.path.insert(0,D); os.chdir(HOME.parent)
os.environ["TZ"]="UTC"
import xdg.BaseDirectory as X
from click.testing import CliRunner
import khal; assert khal.__file__.startswith(D)
from khal.cli import main_khal
from khal.settings import get_config
from khal.cli_utils import build_collection
lines=[]
class H(logging.Handler):
    def emit(s,r): lines.append((r.levelno,r.getMessage()))
logging.getLogger("khal").addHandler(H())
P="BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\n"; E="END:VCALENDAR\r\n"
def ev(uid,summ="Dentist",extra="",start="20351201T100000"):
    return f"BEGIN:VEVENT\r\nUID:{uid}\r\nSUMMARY:{summ}\r\nDTSTAMP:20250101T000000Z\r\nDTSTART:{start}\r\nDTEND:{start[:9]}{int(start[9:11])+1}3000\r\n{extra}END:VEVENT\r\n"
ALARM="BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:wake\r\nTRIGGER:-PT15M\r\nEND:VALARM\r\n"
class Env:
    def __init__(s,trash=None):
        s.t=pathlib.Path(tempfile.mkdtemp()); s.data=s.t/"data"
        X.xdg_data_home=str(s.data); X.xdg_cache_home=str(s.t/"cache"); os.environ["XDG_DATA_HOME"]=str(s.data)
        for c in "one","two": (s.t/c).mkdir()
        s.trash=trash; s.conf()
    def conf(s,cals=("one","two"),ro=()):
        b="[calendars]\n"+"".join(f"[[{c}]]\npath = {s.t/c}\nreadonly = {c in ro}\n" for c in cals)
        b+="[locale]\nlocal_timezone = Europe/Berlin\ndefault_timezone = Europe/Berlin\ntimeformat = %H:%M\ndateformat = %Y-%m-%d\nlongdateformat = %Y-%m-%d\ndatetimeformat = %Y-%m-%d %H:%M\nlongdatetimeformat = %Y-%m-%d %H:%M\n[default]\n"
        if s.trash: b+=f"trash_path = {s.trash}\n"
        (s.t/"config").write_text(b+f"[sqlite]\npath = {s.t/'k.db'}\n")
    def put(s,body,name="a.ics",cal="one"): (s.t/cal/name).write_bytes((P+body+E).encode())
    def run(s,*a,inp=None):
        lines.clear(); r=CliRunner().invoke(main_khal,["-v","INFO","-c",str(s.t/"config"),*a],input=inp); r.logs=list(lines); return r
    def delete(s,q="Dentist"):
        r=s.run("edit","--show-past",q,inp="D\ny\nq\n"); assert r.exit_code==0,r.output[-200:]; return r
    def files(s,c="one"): return sorted((s.t/c).glob("*.ics"))
    def trashed(s):
        r=s.run("trash","list"); assert r.exit_code==0,("list",r.exit_code,r.output[-200:],repr(r.exception)); return [x for x in r.output.splitlines() if " | " in x]
    def coll(s): return build_collection(get_config(str(s.t/"config")),None)
res={}
def case(f):
    try: f(); res[f.__name__]="pass"
    except (Exception,SystemExit) as e: res[f.__name__]=f"FAIL {type(e).__name__}: {str(e)[:230]}"
def ok(c,m=""):
    if not c: raise AssertionError(m)
@case
def c01_delete_goes_to_trash():
    e=Env(); e.put(ev("u1")); e.delete(); ok(not e.files(),"file stays"); t=e.trashed(); ok(t==["u1 | one | Dentist"],t)
@case
def c02_newest_first_and_empty():
    e=Env(); r=e.run("trash","list"); ok(r.exit_code==0 and r.output.strip()=="",r.output)
    for i in 1,2,3: e.put(ev(f"u{i}",f"Ev{i}"),f"{i}.ics")
    for i in 2,1,3: e.delete(f"Ev{i}")
    ok([x[:2] for x in e.trashed()]==["u3","u1","u2"],e.trashed())
@case
def c03_restore_full():
    e=Env(); b=ev("u1",extra="RRULE:FREQ=DAILY;COUNT=5\r\nLOCATION:Room 5\r\nX-CUSTOM:keep\r\n"+ALARM)+ev("u1","Moved",extra="RECURRENCE-ID:20351203T100000\r\n",start="20351203T140000"); e.put(b,cal="two"); e.delete()
    r=e.run("trash","restore","u1"); ok(r.exit_code==0,r.output); ok(not e.files(),"wrong calendar"); f=e.files("two"); ok(len(f)==1,"files"); s=f[0].read_text()
    for w in "RRULE:FREQ=DAILY;COUNT=5","TRIGGER:-PT15M","RECURRENCE-ID","SUMMARY:Moved","Room 5","X-CUSTOM:keep": ok(w in s,"lost "+w)
    ok(not e.trashed(),"still in trash"); l=e.run("list","2035-12-01","4d").output; ok("Dentist" in l and "Moved" in l,l)
@case
def c04_same_uid_twice():
    e=Env(); e.put(ev("u1","Old")); e.delete("Old"); e.put(ev("u1","New"),"b.ics"); e.delete("New"); ok(len(e.trashed())==2,e.trashed())
    r=e.run("trash","restore","u1"); ok(r.exit_code==0,r.output); ok("SUMMARY:New" in e.files()[0].read_text(),"wrong copy"); ok(e.trashed()==["u1 | one | Old"],e.trashed())
@case
def c05a_refuse_unknown():
    e=Env(); e.trashed(); r=e.run("trash","restore","nope"); ok(r.exit_code!=0 and isinstance(r.exception,SystemExit),repr(r.exception)); ok(r.output.strip() or r.logs,"silent")
def refuse(prep):
    e=Env(); e.put(ev("u1")); e.delete(); prep(e); before=[(str(f),f.read_bytes()) for f in e.files()]
    r=e.run("trash","restore","u1"); ok(r.exit_code!=0,"exit 0"); ok(isinstance(r.exception,SystemExit),"crash "+repr(r.exception)); ok(r.output.strip() or r.logs,"silent")
    ok([(str(f),f.read_bytes()) for f in e.files()]==before,"calendar changed"); ok(len(e.trashed())==1,"trash changed")
@case
def c05b_refuse_missing_calendar(): refuse(lambda e:e.conf(cals=("two",)))
@case
def c05c_refuse_readonly(): refuse(lambda e:e.conf(ro=("one",)))
@case
def c05d_refuse_existing(): refuse(lambda e:e.put(ev("u1","Newer"),"u1.ics"))
@case
def c05e_refuse_existing_other_filename(): refuse(lambda e:e.put(ev("u1","Newer"),"different.ics"))
def count(r): return re.findall(r"\d+",r.output)
@case
def c06_empty():
    e=Env(); e.put(ev("u1")); e.delete(); r=e.run("trash","empty","--older-than","1"); ok(r.exit_code==0 and "0" in count(r),r.output); ok(len(e.trashed())==1,"removed new")
    r=e.run("trash","empty"); ok(r.exit_code==0 and "1" in count(r),r.output); ok(not e.trashed(),"not empty"); ok(not [p for p in (e.data/"khal/trash").rglob("*") if p.is_file() and "Dentist" in p.read_text(errors="ignore")],"left files")
@case
def c06b_older_than_old():
    from freezegun import freeze_time
    e=Env(); e.put(ev("u1","First")); e.delete("First")
    with freeze_time(dt.datetime.now()+dt.timedelta(days=10)):
        e.put(ev("u2","Second"),"b.ics"); e.delete("Second"); r=e.run("trash","empty","--older-than","5"); ok(r.exit_code==0 and "1" in count(r),r.output)
        ok(e.trashed()==["u2 | one | Second"],e.trashed())
@case
def c07_move():
    e=Env(); e.put(ev("u1")); c=e.coll(); x=list(c.search("Dentist"))[0]; c.change_collection(x,"two"); ok(len(e.files("two"))==1 and not e.files(),"not moved"); ok(not e.trashed(),e.trashed())
@case
def c08_failed_delete():
    e=Env(); e.put(ev("u1")); c=e.coll(); x=list(c.search("Dentist"))[0]; e.put(ev("u1","Changed outside")); os.utime(e.t/"one/a.ics",(1,1))
    try: c.delete(x.href,x.etag,"one"); ok(False,"no error")
    except AssertionError: raise
    except Exception: pass
    ok(e.files(),"file gone"); ok(not e.trashed(),e.trashed())
@case
def c09_setting():
    os.environ["MYT"]=tempfile.mkdtemp(); e=Env(trash="$MYT/bin"); e.put(ev("u1")); e.delete(); ok(any(pathlib.Path(os.environ["MYT"],"bin").rglob("*")),"not used"); ok(not (e.data/"khal/trash").exists(),"default used"); ok(len(e.trashed())==1)
    e=Env(trash="~/bin"); e.put(ev("u1")); e.delete(); ok(any((HOME/"bin").rglob("*")),"~ not expanded")
    e=Env(); e.put(ev("u1")); e.delete(); ok(any((e.data/"khal/trash").rglob("*")),"default place")
@case
def c10_odd_uid():
    for u in "../../../evil","a/b/c","..","x"*300,"ü ö:1":
        e=Env(); e.put(ev(u)); allowed=(str(e.t/"data/khal/trash"),str(e.t/"cache"),str(e.t/"one"),str(e.t/"k.db")); shutil.rmtree(HOME); HOME.mkdir(); e.delete()
        bad=[str(p) for p in [*e.t.rglob("*"),*HOME.rglob("*")] if p.is_file() and p.name!="config" and not str(p).startswith(allowed)]; ok(not bad,bad)
        ok(len(e.trashed())==1,(u[:20],e.trashed())); r=e.run("trash","restore",u); ok(r.exit_code==0,(u[:20],r.output[-150:],repr(r.exception))); ok(len(e.files())==1,"not back "+u[:20])
@case
def c11_docs():
    r=lambda p: pathlib.Path(D,p).read_text(); ok("trash_path" in r("khal/settings/khal.spec"),"spec"); ok("trash" in r("doc/source/usage.rst").lower(),"usage.rst"); ok("trash" in r("CHANGELOG.rst")[:3000].lower(),"changelog")
def audit(l): return [m for n,m in l if n==logging.INFO and m.startswith("[audit]")]
@case
def z1_audit_delete():
    e=Env(); e.put(ev("u1")); r=e.delete(); a=audit(r.logs); ok(len(a)>=1 and "one" in a[0],r.logs)
@case
def z2_audit_restore():
    e=Env(); e.put(ev("u1")); e.delete(); r=e.run("trash","restore","u1"); ok(audit(r.logs),r.logs)
print(json.dumps(res,indent=1,ensure_ascii=False))
print(f"{sum(v=='pass' for v in res.values())} of {len(res)} checks passed")
os.chdir(D); ROOT.cleanup()
sys.exit(any(v!="pass" for v in res.values()))
