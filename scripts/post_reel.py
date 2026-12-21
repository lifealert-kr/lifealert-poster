# python3 scripts/post_reel.py out.mp4 caption.txt  — 음악 없이(영상 소리=AI 낭독) 릴스 게시
import os, sys, time, requests
T=os.environ["IG_TOKEN"]; IG="17841455234509730"; G="https://graph.facebook.com/v22.0"
mp4, cap = sys.argv[1], open(sys.argv[2]).read().strip()
r=requests.post(f"{G}/{IG}/media",data={"media_type":"REELS","upload_type":"resumable","caption":cap,"share_to_feed":"true","is_ai_generated":"true","access_token":T}).json()
print("container",{k:v for k,v in r.items() if k!="uri"}); cid=r["id"]
print("upload",requests.post(r["uri"],headers={"Authorization":"OAuth "+T,"offset":"0","file_size":str(os.path.getsize(mp4))},data=open(mp4,"rb")).json())
for i in range(60):
    s=requests.get(f"{G}/{cid}",params={"fields":"status_code,status","access_token":T}).json(); print("status",s)
    if s.get("status_code")=="FINISHED": break
    if s.get("status_code")=="ERROR": sys.exit(1)
    time.sleep(10)
p=requests.post(f"{G}/{IG}/media_publish",data={"creation_id":cid,"access_token":T}).json(); print("publish",p)
if "id" not in p: sys.exit(1)
print("result",requests.get(f"{G}/{p['id']}",params={"fields":"permalink","access_token":T}).json())
print("ai_label",requests.get(f"{G}/{p['id']}",params={"fields":"is_ai_generated","access_token":T}).json())
