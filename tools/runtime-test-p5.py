# Runtime test of one server image: rt.py <image> <port>. Own container, own config, generated media.
import json,os,struct,subprocess as sp,sys,tempfile,time,urllib.request,urllib.error,urllib.parse
img,port=sys.argv[1],sys.argv[2]; name=f"jf-t271-{port}"; B=f"http://127.0.0.1:{port}"
root=tempfile.mkdtemp(prefix=f"rt{port}-",dir=os.environ.get("TMPDIR","/tmp"))
cfg,med=root+"/config",root+"/media"; os.makedirs(cfg); os.makedirs(med+"/Film (2020)")
tok=None
def req(m,p,d=None,raw=False):
    h={"Content-Type":"application/json","Authorization":'MediaBrowser Client="t271", Device="t", DeviceId="t271", Version="1"'+(f', Token="{tok}"' if tok else "")}
    r=urllib.request.Request(p if p.startswith("http") else B+p,method=m,headers=h,data=None if d is None else json.dumps(d).encode())
    b=urllib.request.urlopen(r,timeout=40).read()
    return b if raw else (json.loads(b) if b else None)
def wait(f,t,what):
    e=time.time()+t
    while time.time()<e:
        try:
            v=f()
            if v: return v
        except Exception: pass
        time.sleep(.5)
    raise SystemExit(f"timeout: {what}")
def boxes(b,path):
    out=[];
    def walk(o,e,p):
        while o+8<=e:
            n,t=struct.unpack(">I4s",b[o:o+8]); t=t.decode("latin1")
            if n<8: break
            q=p+[t]
            if t in path: out.append((t,b[o+8:o+n],q))
            if t in("moov","trak","mdia","moof","traf"): walk(o+8,o+n,q)
            o+=n
    walk(0,len(b),[]); return out
def first_tfdt(seg):
    r={};cur=None
    for t,b,_ in boxes(seg,("tfhd","tfdt")):
        if t=="tfhd": cur=struct.unpack(">I",b[4:8])[0]
        elif cur not in r: r[cur]=struct.unpack(">q",b[4:12])[0] if b[0]==1 else struct.unpack(">i",b[4:8])[0]
    return r
def logs():
    d=cfg+"/log"; return "".join(open(f"{d}/{f}",errors="replace").read() for f in sorted(os.listdir(d)) if f.startswith("log_"))
try:
    sp.run(["docker","run","-d","--name",name,"-p",f"127.0.0.1:{port}:8096","-e","PUID=1000","-e","PGID=1000","-v",cfg+":/config","-v",med+":/data/movies",img],check=True,stdout=sp.DEVNULL)
    ff="/usr/lib/jellyfin-ffmpeg/ffmpeg"
    sp.run(["docker","exec","-u","1000",name,ff,"-v","error","-f","lavfi","-i","testsrc=s=640x360:r=24:d=30","-f","lavfi","-i","sine=440:r=48000:d=30","-c:v","libx264","-preset","ultrafast","-g","24","-c:a","eac3","-ac","2","/data/movies/Film (2020)/Film (2020).mkv"],check=True)
    wait(lambda:req("GET","/Startup/Configuration"),120,"wizard")
    req("POST","/Startup/Configuration",{"UICulture":"en-US","MetadataCountryCode":"GB","PreferredMetadataLanguage":"en"})
    req("GET","/Startup/User"); req("POST","/Startup/User",{"Name":"t","Password":"throwaway"}); req("POST","/Startup/Complete")
    tok=req("POST","/Users/AuthenticateByName",{"Username":"t","Pw":"throwaway"})["AccessToken"]
    c=req("GET","/System/Configuration"); c["LibraryMonitorDelay"]=3; req("POST","/System/Configuration",c)
    for s in (500000,3000000): print(img,"speed test",s,"->",len(req("GET",f"/Playback/BitrateTest?size={s}",raw=True)))
    req("POST","/Library/VirtualFolders?name=Films&collectionType=movies&refreshLibrary=true",{"LibraryOptions":{"EnableRealtimeMonitor":True,"PathInfos":[{"Path":"/data/movies"}]}})
    def film():
        items=req("GET","/Items?recursive=true&includeItemTypes=Movie&fields=MediaSources")["Items"]
        if not items: req("POST","/Library/Refresh"); time.sleep(5)  # the first scan can run before the folder is seen
        return items
    it=wait(film,120,"film")[0]["Id"]
    wait(lambda:req("GET",f"/Items/{it}")["MediaStreams"],30,"streams"); time.sleep(8)
    if "-v" in sys.argv: print(logs()[-1500:])
    # write-test file as Radarr makes it: create, write, delete
    def touch(f,keep=False):
        n=len(logs())
        p=f"{med}/{f}"; open(p,"w").write("test"); 
        if not keep: os.remove(p)
        time.sleep(9); new=logs()[n:]
        return [l.split("] ",2)[-1][:150] for l in new.splitlines() if "LibraryMonitor" in l or "will be refreshed" in l]
    for f in ("radarr_write_test.txt","sonarr_write_test.txt","lidarr_write_test.txt","other_test.txt"): print(img,"write",f,"->",touch(f) or "no refresh")
    q=lambda sid:urllib.parse.urlencode(dict(mediaSourceId=it,deviceId="t271",playSessionId=sid,videoCodec="h264",audioCodec="aac",segmentContainer=sid.split("_")[0],segmentLength=1,minSegments=1,allowVideoStreamCopy="true",allowAudioStreamCopy="false",videoBitRate=20000000,audioBitRate=128000,transcodingMaxAudioChannels=2,ApiKey=tok))
    for cont in("mp4","ts"):
        for first in (0,1,10):
            sid=f"{cont}_{first}"
            pl=req("GET",f"/Videos/{it}/main.m3u8?{q(sid)}",raw=True).decode().splitlines()
            seg=[l for l in pl if l and l[0]!="#"]; u=f"{B}/Videos/{it}/{seg[first]}"
            b=req("GET",u,raw=True)
            if cont=="mp4": print(img,"fMP4 from segment",first,"first tfdt per track",first_tfdt(b))
            else: print(img,"TS from segment",first,"bytes",len(b),"sync",b[0]==0x47)
            req("DELETE",f"/Videos/ActiveEncodings?deviceId=t271&playSessionId={sid}")
    for f in sorted(os.listdir(cfg+"/log")):
        if f.startswith("FFmpeg"):
            l=[x for x in open(f"{cfg}/log/{f}",errors="replace") if "-avoid_negative_ts" in x]
            for x in l: print(img,f.split("_")[0],"| ss:",x.split("-i ")[0].split("-ss ")[-1][:40] if "-ss" in x else "none","|",x.split("-avoid_negative_ts ")[1].split()[0],"|",x.split("-hls_segment_type ")[1].split()[0],"|","copy" if "-codec:v:0 copy" in x else "encode")
    print(img,"[ERR] lines:",sum("[ERR]" in l for l in logs().splitlines()))
finally:
    sp.run(["docker","rm","-f",name],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
