import asyncio, json, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__)); O=sys.argv[1]
W,H=1080,1920; Y=(255,204,0)
f=lambda n,s:ImageFont.truetype(f'{D}/Pretendard-{n}.otf',s)
S=json.load(open(f'{D}/script.json'))
# 1) TTS per segment
def tts(i,text):
    out=f'{O}/a{i}.mp3'
    try:
        import edge_tts
        asyncio.run(edge_tts.Communicate(text,S['voice'],rate=S.get('rate','+8%')).save(out))
        engine='edge'
    except Exception as e:
        print('edge fail',e); from gtts import gTTS; gTTS(text,lang='ko').save(out); engine='gtts'
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]))
    return out,d,engine
segs=[tts(i,s['say']) for i,s in enumerate(S['segs'])]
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
    if s.get('src'): d.text((W/2,595),'출처 '+s['src'],font=f('Medium',30),fill=(150,150,150),anchor='mm')
    d.text((60,1625),'앵커 이미지는 AI 생성 · 음성은 AI 낭독',font=f('Medium',26),fill=(110,110,110))
    im.save(f'{O}/t{i}.png')
# 3) compose
pad=0.35; starts=[]; t=0
for _,dd,_ in segs: starts.append(t); t+=dd+pad
T=t+0.4
with open(f'{O}/al.txt','w') as fl:
    for (a,dd,_) in segs: fl.write(f"file '{a}'\n")
subprocess.run(['ffmpeg','-y','-loglevel','error']+sum([['-i',a] for a,_,_ in segs],[])+['-filter_complex',''.join(f'[{i}]apad=pad_dur={pad}[p{i}];' for i in range(len(segs)))+''.join(f'[p{i}]' for i in range(len(segs)))+f'concat=n={len(segs)}:v=0:a=1[a]','-map','[a]',f'{O}/voice.m4a'],check=True)
ins=['-loop','1','-i',f'{O}/bg.png','-loop','1','-i',f'{O}/img.png']+sum([['-i',f'{O}/t{i}.png'] for i in range(len(segs))],[])+['-i',f'{O}/voice.m4a']
fc=f"[1]scale=1100:1056,zoompan=z='1+0.0006*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1000x960:fps=30,format=rgba[z];[1]alphaextract,scale=1000:960[am];[z][am]alphamerge[zz];[0][zz]overlay=40:640,trim=duration={T:.2f}[v0];"
for i in range(len(segs)):
    a=starts[i]; b=starts[i+1] if i+1<len(segs) else 999
    fc+=f"[v{i}][{i+2}]overlay=enable='between(t,{a:.2f},{b:.2f})'[v{i+1}];"
fc+=f"[v{len(segs)}]format=yuv420p[vo]"
subprocess.run(['ffmpeg','-y','-loglevel','error']+ins+['-filter_complex',fc,'-map','[vo]','-map',f'{len(segs)+2}:a','-t',f'{T:.2f}','-r','30','-c:v','libx264','-preset','veryfast','-crf','20','-c:a','aac','-b:a','128k',f'{O}/tts_sample.mp4'],check=True)
print('done',T)
