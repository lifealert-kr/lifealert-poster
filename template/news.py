import asyncio, json, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__)); SPEC=sys.argv[1]; O=sys.argv[2]
W,H=1080,1920; Y=(255,204,0)
f=lambda n,s:ImageFont.truetype(f'{D}/Pretendard-{n}.otf',s)
S=json.load(open(SPEC))
# 1) TTS per segment
def tts(i,text):
    out=f'{O}/a{i}.mp3'
    try:
        import edge_tts
        asyncio.run(edge_tts.Communicate(text,S['voice'],rate=S.get('rate','+8%'),pitch=S.get('pitch','+0Hz')).save(out))
        engine='edge'
    except Exception as e:
        print('edge fail',e); from gtts import gTTS; gTTS(text,lang='ko').save(out); engine='gtts'
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]))
    return out,d,engine
segs=[tts(i,s['say']) for i,s in enumerate(S['segs'])]
import requests
K=os.environ.get('PIXABAY_KEY','')
def media(i,qs):
    for q in qs:
        try:
            r=requests.get('https://pixabay.com/api/videos/',params={'key':K,'q':q,'safesearch':'true','video_type':'film','per_page':5},timeout=20).json()
            for h in r.get('hits',[]):
                if not any(w in h.get('tags','').lower() for w in q.lower().split()): continue
                v=h['videos'].get('medium') or h['videos'].get('small')
                if v and v.get('url'):
                    fn=f'{O}/m{i}.mp4'; open(fn,'wb').write(requests.get(v['url'],timeout=60).content); return fn,'video',q
        except Exception as e: print('vid err',q,e)
    for q in qs:
        try:
            r=requests.get('https://pixabay.com/api/',params={'key':K,'q':q,'image_type':'photo','safesearch':'true','per_page':5},timeout=20).json()
            for h in r.get('hits',[]):
                if not any(w in h.get('tags','').lower() for w in q.lower().split()): continue
                fn=f'{O}/m{i}.jpg'; open(fn,'wb').write(requests.get(h['largeImageURL'],timeout=60).content); return fn,'photo',q
        except Exception as e: print('img err',q,e)
    return f'{D}/anchor.png','photo','anchor'
GK=os.environ.get('GEMINI_KEY','')
errs=[]
def gem(i,prompt):
    import base64
    if not GK or not prompt: errs.append('no key' if not GK else 'no prompt'); return None
    for model in ['gemini-3.1-flash-image-preview','gemini-2.5-flash-image']:
        try:
            r=requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',headers={'x-goog-api-key':GK,'Content-Type':'application/json'},
              json={'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseModalities':['IMAGE'],'imageConfig':{'aspectRatio':'1:1'}}},timeout=120)
            j=r.json()
            for part in j.get('candidates',[{}])[0].get('content',{}).get('parts',[]):
                d=part.get('inlineData') or part.get('inline_data')
                if d: fn=f'{O}/g{i}.png'; open(fn,'wb').write(base64.b64decode(d['data'])); return fn,'ai',model
            errs.append(f"{model}: {r.status_code} {str(j.get('error',{}).get('message',''))[:150]}")
        except Exception as e: errs.append(f'{model}: {e}'[:150])
    return None
def own(s):
    p=s.get('photo')
    if p and os.path.exists(os.path.join(os.path.dirname(D),p)): return os.path.join(os.path.dirname(D),p),('ownv' if p.endswith('.mp4') else 'own'),s.get('credit','자료 사진')
    return None
meds=[]
for i,s in enumerate(S['segs']):
    # share_img: 2장면당 그림 1장(홀수 장면은 앞 장면 그림 재사용) — 그림 비용 절반
    if S.get('share_img') and i%2==1 and not s.get('photo'): meds.append(meds[i-1]); continue
    meds.append(own(s) or gem(i,s.get('img')) or media(i,s.get('q',[])))
AI=any(k=='ai' for _,k,_ in meds)
open(f'{O}/log.txt','w').write(json.dumps({'tts':[e for _,_,e in segs],'media':[(k,q) for _,k,q in meds],'errs':errs},ensure_ascii=False))
print(open(f'{O}/log.txt').read())
print('engines',[e for _,_,e in segs],'durs',[round(d,2) for _,d,_ in segs])
# 2) layers
bg=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(bg)
d.ellipse([60,70,110,120],fill=(120,96,0)); d.text((126,74),'오늘의 생활경보',font=f('ExtraBold',36),fill=(140,140,140))
d.text((W-60,78),S['date'],font=f('ExtraBold',32),fill=(140,140,140),anchor='ra'); bg.save(f'{O}/bg.png')
src=Image.open(f'{D}/anchor.png').convert('RGB')
crop=src.crop((0,380,756,1106)).resize((1000,960),Image.LANCZOS)
m=Image.new('L',(1000,960),0); ImageDraw.Draw(m).rounded_rectangle([0,0,999,959],28,fill=255); crop.putalpha(m); crop.save(f'{O}/img.png')
for i,s in enumerate(S['segs']):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); ft=f('Black',84)
    for k,ln in enumerate(s['lines']):
        parts=[(p[1:],1) if p.startswith('*') else (p,0) for p in ln]
        tw=sum(d.textlength(t,font=ft) for t,_ in parts); x=(W-tw)/2; y=340+k*118
        for t,c in parts: d.text((x,y),t,font=ft,fill=Y if c else 'white'); x+=d.textlength(t,font=ft)
    d.text((60,1622),('출처 '+s['src']+' · ' if s.get('src') else '')+({'ai':'AI 생성 이미지','own':meds[i][2],'ownv':meds[i][2]}.get(meds[i][1],'자료 영상 Pixabay')+' · AI 낭독'),font=f('Medium',28),fill=(165,165,165))
    im.save(f'{O}/t{i}.png')
# 3) compose
pad=0.35; starts=[]; t=0
for _,dd,_ in segs: starts.append(t); t+=dd+pad
T=t+0.4
with open(f'{O}/al.txt','w') as fl:
    for (a,dd,_) in segs: fl.write(f"file '{a}'\n")
subprocess.run(['ffmpeg','-y','-loglevel','error']+sum([['-i',a] for a,_,_ in segs],[])+['-filter_complex',''.join(f'[{i}]apad=pad_dur={pad}[p{i}];' for i in range(len(segs)))+''.join(f'[p{i}]' for i in range(len(segs)))+f'concat=n={len(segs)}:v=0:a=1[a]','-map','[a]',f'{O}/voice.m4a'],check=True)
m=Image.new('L',(1000,960),0); ImageDraw.Draw(m).rounded_rectangle([0,0,999,959],28,fill=255); m.save(f'{O}/mask.png')
ins=['-loop','1','-i',f'{O}/bg.png']
for fn,k,_ in meds: ins+=(['-stream_loop','-1','-i',fn] if k in ('video','ownv') else ['-loop','1','-i',fn])
ins+=sum([['-i',f'{O}/t{i}.png'] for i in range(len(segs))],[])+['-loop','1','-i',f'{O}/mask.png','-i',f'{O}/voice.m4a']
n=len(segs); fc=''
for i in range(n):
    a0=starts[i]; dur=(starts[i+1] if i+1<n else T)-a0
    up=4400 if meds[i][1] not in ('video','ownv') else 1100; uh=int(up*0.96)
    fc+=f"[{i+1}]scale=w='if(gt(a,1000/960),-2,{up})':h='if(gt(a,1000/960),{uh},-2)',crop={up}:{uh},zoompan=z='1+0.0008*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1000x960:fps=30,trim=duration={dur:.2f},setpts=PTS-STARTPTS,setsar=1[c{i}];"
fc+=''.join(f'[c{i}]' for i in range(n))+f"concat=n={n}:v=1:a=0,format=rgba[cl];[{2*n+1}]format=gray,trim=duration={T:.2f}[mk];[cl][mk]alphamerge[cm];[0][cm]overlay=40:640,trim=duration={T:.2f}[v0];"
for i in range(n):
    a0=starts[i]; b0=starts[i+1] if i+1<n else 999
    fc+=f"[v{i}][{n+1+i}]overlay=enable='between(t,{a0:.2f},{b0:.2f})'[v{i+1}];"
fc+=f"[v{n}]format=yuv420p[vo]"
subprocess.run(['ffmpeg','-y','-loglevel','error']+ins+['-filter_complex',fc,'-map','[vo]','-map',f'{2*n+2}:a','-t',f'{T:.2f}','-r','30','-c:v','libx264','-preset','veryfast','-crf','20','-c:a','aac','-b:a','128k',f'{O}/out.mp4'],check=True)
print('done',T)
