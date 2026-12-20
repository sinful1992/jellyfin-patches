# Runtime test of the Dolby Vision label (p6): rt.py <image> <port> <clip.mkv>. Own container, own config.
# The clip is a stream copy of a DV profile 8.1 film (video + TrueHD), so the server must convert the sound and copy the video.
import json,os,shutil,subprocess as sp,sys,tempfile,time,urllib.request,urllib.parse
img,port,clip=sys.argv[1],sys.argv[2],sys.argv[3]; name=f"jf-t272-{port}"; B=f"http://127.0.0.1:{port}"
root=tempfile.mkdtemp(prefix=f"rt{port}-",dir=os.environ.get("TMPDIR","/tmp"))
cfg,med=root+"/config",root+"/media"; os.makedirs(cfg); os.makedirs(med+"/Film (2011)")
shutil.copy(clip,med+"/Film (2011)/Film (2011).mkv")
tok=None
def req(m,p,d=None,raw=False):
    h={"Content-Type":"application/json","Authorization":'MediaBrowser Client="t272", Device="t", DeviceId="t272", Version="1"'+(f', Token="{tok}"' if tok else "")}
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
LISTS={"DV TV":"SDR|HDR10|HDR10Plus|HLG|DOVI|DOVIWithHDR10|DOVIWithHLG|DOVIWithSDR|DOVIWithEL|DOVIWithHDR10Plus|DOVIWithELHDR10Plus",
       "HDR10-only TV":"SDR|HDR10|HDR10Plus|HLG|DOVIWithHDR10|DOVIWithHLG|DOVIWithSDR",
       "no range types (hero.91)":None}
try:
    sp.run(["docker","run","-d","--name",name,"-p",f"127.0.0.1:{port}:8096","-e","PUID=1000","-e","PGID=1000","-v",cfg+":/config","-v",med+":/data/movies:ro",img],check=True,stdout=sp.DEVNULL)
    wait(lambda:req("GET","/Startup/Configuration"),120,"wizard")
    req("POST","/Startup/Configuration",{"UICulture":"en-US","MetadataCountryCode":"GB","PreferredMetadataLanguage":"en"})
    req("GET","/Startup/User"); req("POST","/Startup/User",{"Name":"t","Password":"throwaway"}); req("POST","/Startup/Complete")
    tok=req("POST","/Users/AuthenticateByName",{"Username":"t","Pw":"throwaway"})["AccessToken"]
    req("POST","/Library/VirtualFolders?name=Films&collectionType=movies&refreshLibrary=true",{"LibraryOptions":{"PathInfos":[{"Path":"/data/movies"}]}})
    def film():
        items=req("GET","/Items?recursive=true&includeItemTypes=Movie")["Items"]
        if not items: req("POST","/Library/Refresh"); time.sleep(5)  # the first scan can run before the folder is seen
        return items
    it=wait(film,180,"film")[0]["Id"]
    v=wait(lambda:[s for s in req("GET",f"/Items/{it}")["MediaStreams"] if s["Type"]=="Video"],60,"streams")[0]
    print(img,"video:",v["Codec"],v.get("VideoRangeType"),v.get("DvProfile"),v.get("DvLevel"))
    q=dict(MediaSourceId=it,VideoCodec="hevc,h264",AudioCodec="aac,ac3,eac3,mp3",AudioStreamIndex=1,VideoBitrate=97161507,AudioBitrate=2838493,
           MaxWidth=4096,MaxHeight=4096,SegmentContainer="mp4",PlaySessionId="t272",RequireAvc="false",
           **{"hevc-level":153,"hevc-videobitdepth":10,"hevc-profile":"main10","aac-audiochannels":8},TranscodeReasons="AudioCodecNotSupported")
    for k,l in LISTS.items():
        qq=dict(q); 
        if l: qq["hevc-rangetype"]=l
        m=req("GET",f"/Videos/{it}/master.m3u8?"+urllib.parse.urlencode(qq),raw=True).decode()
        print(f"--- {k}"); [print(x) for x in m.splitlines() if x.startswith("#EXT-X-STREAM-INF")]
except SystemExit as e:
    d=cfg+"/log"; print(e, "".join(open(f"{d}/{f}",errors="replace").read() for f in sorted(os.listdir(d)) if f.startswith("log_"))[-2500:]); raise
finally:
    sp.run(["docker","rm","-f",name],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    sp.run(["docker","run","--rm","-v",root+":/r","--entrypoint","rm",img,"-rf","/r/config","/r/media"],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    shutil.rmtree(root,ignore_errors=True)
