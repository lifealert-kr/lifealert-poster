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
def create(aid):
    d={"media_type":"REELS","upload_type":"resumable","caption":cap,"share_to_feed":"true","access_token":T}
    if aid: d["audio_configuration"]=json.dumps({"audio_id":aid,"audio_volume":60,"video_volume":0})
    return requests.post(f"{G}/{IG}/media",data=d).json()
aid=audio()
if os.environ.get("DRY"): print("DRY: 게시 안 함, 음악", aid); sys.exit(0)
r=create(aid)
if "id" not in r and aid:
    print("with audio failed",r); r=create(None)
print("container",{k:v for k,v in r.items() if k!="uri"})
cid=r["id"]; sz=os.path.getsize(mp4)
print("upload",requests.post(r["uri"],headers={"Authorization":"OAuth "+T,"offset":"0","file_size":str(sz)},data=open(mp4,"rb")).json())
for i in range(40):
    s=requests.get(f"{G}/{cid}",params={"fields":"status_code,status","access_token":T}).json(); print("status",s)
    if s.get("status_code")=="FINISHED": break
    if s.get("status_code")=="ERROR": sys.exit(1)
    time.sleep(10)
p=requests.post(f"{G}/{IG}/media_publish",data={"creation_id":cid,"access_token":T}).json(); print("publish",p)
if "id" not in p: sys.exit(1)
m=requests.get(f"{G}/{p['id']}",params={"fields":"permalink,media_audio_type","access_token":T}).json(); print("result",m)
