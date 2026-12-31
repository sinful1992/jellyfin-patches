# Runtime test of p7: rt.py <image> <port> <failedstart|idle>. Own container, own config, generated media.
# failedstart (about 2 min): a conversion that cannot start must not make later requests of the same play session wait.
# idle (about 11 min, the server's own idle time): an idle stop must not write an old position over newer user data.
import json,os,shutil,subprocess as sp,sys,tempfile,time,urllib.request,urllib.error,urllib.parse,threading
img,port,mode=sys.argv[1],sys.argv[2],sys.argv[3]; NAMES=("One",) if mode=="failedstart" else ("One","Two","Three","Four","Five","Six"); name=f"jf-t293-{port}"; B=f"http://127.0.0.1:{port}"
root=tempfile.mkdtemp(prefix=f"rt{port}-",dir=os.environ.get("TMPDIR","/tmp"))
cfg,med=root+"/config",root+"/media"; os.makedirs(cfg)
for n in NAMES: os.makedirs(f"{med}/{n} (2020)")
tok=None
def req(m,p,d=None,raw=False,dev="A",to=40):
    h={"Content-Type":"application/json","Authorization":f'MediaBrowser Client="t293", Device="{dev}", DeviceId="t293{dev}", Version="1"'+(f', Token="{tok}"' if tok else "")}
    r=urllib.request.Request(B+p,method=m,headers=h,data=None if d is None else json.dumps(d).encode())
    b=urllib.request.urlopen(r,timeout=to).read()
    return b if raw else (json.loads(b) if b else None)
def wait(f,t,what):
    e=time.time()+t
    while time.time()<e:
        try:
            v=f()
            if v: return v
        except Exception: pass
        time.sleep(.5)
    print("last items",json.dumps(req("GET","/Items?recursive=true&fields=Path"))[:600]); print(sp.run(["docker","logs",name],capture_output=True,text=True).stdout[-1500:]); raise SystemExit("timeout: "+what)
def seg(u,to):
    t=time.time()
    try: r=urllib.request.urlopen(B+u,timeout=to); return f"200 {len(r.read())}B {time.time()-t:.1f}s"
    except urllib.error.HTTPError as e: return f"HTTP {e.code} {time.time()-t:.1f}s"
    except Exception as e: return f"NO ANSWER ({type(e).__name__}) after {time.time()-t:.1f}s"
try:
    sp.run(["docker","run","-d","--name",name,"-p",f"127.0.0.1:{port}:8096","-e","PUID=1000","-e","PGID=1000","-v",cfg+":/config","-v",med+":/data/movies",img],check=True,stdout=sp.DEVNULL)
    for n in NAMES:
        sp.run(["docker","exec","-u","1000",name,"/usr/lib/jellyfin-ffmpeg/ffmpeg","-v","error","-f","lavfi","-i","testsrc=s=320x180:r=5:d=600","-f","lavfi","-i","sine=440:r=48000:d=600","-c:v","libx264","-preset","ultrafast","-g","5","-c:a","aac","-ac","2",f"/data/movies/{n} (2020)/{n} (2020).mkv"],check=True)
    wait(lambda:req("GET","/Startup/Configuration"),120,"wizard")
    req("POST","/Startup/Configuration",{"UICulture":"en-US","MetadataCountryCode":"GB","PreferredMetadataLanguage":"en"})
    req("GET","/Startup/User"); req("POST","/Startup/User",{"Name":"t","Password":"throwaway"}); req("POST","/Startup/Complete")
    a=req("POST","/Users/AuthenticateByName",{"Username":"t","Pw":"throwaway"}); tok=a["AccessToken"]; uid=a["User"]["Id"]
    req("POST","/Library/VirtualFolders?name=Films&collectionType=movies&refreshLibrary=true",{"LibraryOptions":{"EnableRealtimeMonitor":False,"PathInfos":[{"Path":"/data/movies"}]}})
    def films():
        i=req("GET","/Items?recursive=true&includeItemTypes=Movie&fields=Path")["Items"]
        if len(i)==len(NAMES) and all(x.get("RunTimeTicks") for x in i): return i
        if not i: req("POST","/Library/Refresh"); time.sleep(4)  # the first scan can run before the folder is seen
    items=wait(films,120,"films")
    print("films",[(x["Name"],x.get("Path"),x.get("RunTimeTicks")) for x in items],flush=True)
    ids={x["Path"].split("/")[3].split(" ")[0]:x["Id"] for x in items}; time.sleep(5)
    if mode=="failedstart":
        it=ids["One"]; f=f"{med}/One (2020)/One (2020).mkv"
        q=urllib.parse.urlencode(dict(mediaSourceId=it,deviceId="t293A",playSessionId="s1",videoCodec="h264",audioCodec="aac",segmentContainer="ts",segmentLength=3,minSegments=1,allowVideoStreamCopy="true",allowAudioStreamCopy="true",videoBitRate=20000000,audioBitRate=128000,ApiKey=tok))
        pl=req("GET",f"/Videos/{it}/main.m3u8?{q}",raw=True).decode().splitlines(); u=f"/Videos/{it}/"+[l for l in pl if l and l[0]!="#"][0]
        os.rename(f,f+".away")
        print(img,"1 file away:",seg(u,40),flush=True); print(img,"2 file away, retry:",seg(u,25),flush=True)
        os.rename(f+".away",f)
        print(img,"3 file back, same session:",seg(u,25),flush=True)
        print(img,"4 file back, new session:",seg(u.replace("playSessionId=s1","playSessionId=s2").replace("PlaySessionId=s1","PlaySessionId=s2"),25),flush=True)
    else:
        M=600000000
        ud=lambda i:(lambda d:(d["Played"],round(d["PlaybackPositionTicks"]/M,1)))(req("GET",f"/Items/{i}?userId={uid}")["UserData"])
        def play(i,dev,pos,start=True):
            if start: req("POST","/Sessions/Playing",{"ItemId":i,"PositionTicks":0,"PlayMethod":"DirectPlay","CanSeek":True},dev=dev)
            req("POST","/Sessions/Playing/Progress",{"ItemId":i,"PositionTicks":pos*M,"PlayMethod":"DirectPlay","CanSeek":True,"IsPaused":True},dev=dev)
        # These sessions all vanish without a stop. Then, while they hang:
        # One: marked watched. Two: played on to 7 min on another device. Three: nothing. Four: watched before, marked unwatched.
        # Five: only a start report, then played to 7 min elsewhere. Six: a normal stop at 5 min, which must still be saved.
        req("POST",f"/UserPlayedItems/{ids['Four']}?userId={uid}",dev="phone")
        for x in("One","Two","Three","Four","Six"): play(ids[x],x,3)
        req("POST","/Sessions/Playing",{"ItemId":ids["Five"],"PlayMethod":"DirectPlay","CanSeek":True},dev="Five")
        req("POST","/Sessions/Playing/Stopped",{"ItemId":ids["Six"],"PositionTicks":5*M},dev="Six")
        time.sleep(2); req("POST",f"/UserPlayedItems/{ids['One']}?userId={uid}",dev="phone")
        req("DELETE",f"/UserPlayedItems/{ids['Four']}?userId={uid}",dev="phone")
        for x in("Two","Five"):
            play(ids[x],"other",7); req("POST","/Sessions/Playing/Stopped",{"ItemId":ids[x],"PositionTicks":7*M},dev="other")
        before={x:ud(ids[x]) for x in ids}; print(img,"before idle stop",before,flush=True)
        t=time.time()
        while time.time()-t<680:
            time.sleep(20)
            if not [s for s in req("GET","/Sessions") if s.get("NowPlayingItem")]: break
        else: raise SystemExit("sessions never ended")
        after={x:ud(ids[x]) for x in ids}; print(img,f"after idle stop ({time.time()-t:.0f}s)",after,flush=True)
        n=sum("stopped playback of" in l for l in sp.run(["docker","logs",name],capture_output=True,text=True).stdout.splitlines())
        print(img,"stops logged",n,"(3 from clients, 5 idle)"); print(img,"PASS" if before==after and n==8 else "FAIL: changed "+str([x for x in before if before[x]!=after[x]]),flush=True)
finally:
    sp.run(["docker","rm","-f",name],stdout=sp.DEVNULL,stderr=sp.DEVNULL); shutil.rmtree(root,ignore_errors=True)
