# 사용: python3 scripts/post.py out.mp4 caption.txt [music검색어]
import os, sys, json, time, requests
T=os.environ["IG_TOKEN"]; IG="17841455234509730"; G="https://graph.facebook.com/v22.0"
mp4, capf = sys.argv[1], sys.argv[2]; q = sys.argv[3] if len(sys.argv)>3 else ""
cap=open(capf).read().strip()
def audio():
    if not q: return None
    for kw in [q, "calm", ""]:
        p={"audio_type":"music","user_id":IG,"access_token":T}
        if kw: p["search_query"]=kw
        r=requests.get(f"{G}/ig_audio",params=p).json()
        items=r.get("audio") or r.get("data") or []
        print("audio search",kw,"->",len(items), "" if items else r)
        for a in items:
            if a.get("duration_in_ms",0)>=12000:
                print("audio pick",a.get("audio_id"),a.get("title"),a.get("display_artist")); return a["audio_id"]
    return None
VURL=os.environ.get("VIDEO_URL","")
def create(aid, resumable=False):
    d={"media_type":"REELS","caption":cap,"share_to_feed":"true","is_ai_generated":"true","access_token":T}
    if resumable: d["upload_type"]="resumable"
    else: d["video_url"]=VURL
    if aid: d["audio_configuration"]=json.dumps({"audio_id":aid,"audio_volume":60,"video_volume":0})
    return requests.post(f"{G}/{IG}/media",data=d).json()
aid=audio()
if os.environ.get("DRY"): print("DRY: 게시 안 함, 음악", aid); sys.exit(0)
def wait(cid):
    for i in range(40):
        s=requests.get(f"{G}/{cid}",params={"fields":"status_code,status","access_token":T}).json(); print("status",s)
        if s.get("status_code")=="FINISHED": return True
        if s.get("status_code")=="ERROR": return False
        time.sleep(10)
    return False
def plan_b():
    # 인스타 음악이 안 되면: 저작권 없는 잔잔한 배경음을 영상에 직접 넣고 파일로 올림
    print("PLAN B: 배경음 직접 넣기")
    import subprocess
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",mp4,"-f","lavfi","-i",
      "aevalsrc='0.10*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.25*t))+0.08*sin(2*PI*277.18*t)+0.07*sin(2*PI*329.63*t)+0.04*sin(2*PI*440*t)':s=44100",
      "-filter_complex","[1:a]afade=t=in:d=0.8,lowpass=f=1800,volume=0.9[a]","-map","0:v","-map","[a]","-shortest","-c:v","copy","-c:a","aac","-b:a","128k","b.mp4"],check=True)
    r=create(None,resumable=True); print("container B",{k:v for k,v in r.items() if k!="uri"})
    sz=os.path.getsize("b.mp4")
    print("upload",requests.post(r["uri"],headers={"Authorization":"OAuth "+T,"offset":"0","file_size":str(sz)},data=open("b.mp4","rb")).json())
    return r["id"] if wait(r["id"]) else None
cid=None
if VURL and aid:
    r=create(aid); print("container A",r)
    if "id" in r and wait(r["id"]): cid=r["id"]
    else: print("PLAN A failed")
if not cid: cid=plan_b()
if not cid: sys.exit(1)
p=requests.post(f"{G}/{IG}/media_publish",data={"creation_id":cid,"access_token":T}).json(); print("publish",p)
if "id" not in p: sys.exit(1)
m=requests.get(f"{G}/{p['id']}",params={"fields":"permalink,media_audio_type","access_token":T}).json(); print("result",m)
