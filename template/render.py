# 생활경보 고정 틀 — 사용: python3 render.py spec.json out.mp4  (같은 폴더에 Pretendard-*.otf, 사진 파일 필요)
import cv2, numpy as np, json, os, sys, shutil, subprocess
from PIL import Image, ImageDraw, ImageFont
D=os.path.dirname(os.path.abspath(__file__))+"/"
def F(w,s): return ImageFont.truetype(D+f"Pretendard-{w}.otf",s)
W,H,FPS=1080,1920,30
BK=(17,17,17); WH=(255,255,255); YEL=(255,214,0); RED=(225,29,42); GR=(120,120,120); BG=(250,248,240); SLOT=(238,236,228)
SX,SY,SW,SH=60,660,960,700          # 그림 칸 (고정)
TY=330                               # 후킹 글자 칸 시작 (고정)
DUR=[3.0,2.6,2.6,3.0]
def logo(d,x,y,s=1.0):
    r=int(34*s); cx,cy=x+r,y+r
    d.ellipse([x,y,x+2*r,y+2*r],fill=BK)
    d.pieslice([cx-int(17*s),cy-int(18*s),cx+int(17*s),cy+int(16*s)],180,360,fill=YEL)
    d.rectangle([cx-int(17*s),cy-int(1*s),cx+int(17*s),cy+int(8*s)],fill=YEL)
    d.rectangle([cx-int(21*s),cy+int(10*s),cx+int(21*s),cy+int(16*s)],fill=WH)
    for a in (-60,-90,-120):
        t=np.radians(a); d.line([(cx+np.cos(t)*24*s,cy-4*s+np.sin(t)*24*s),(cx+np.cos(t)*30*s,cy-4*s+np.sin(t)*30*s)],fill=YEL,width=max(2,int(4*s)))
    d.text((x+2*r+16,cy),"오늘의 생활경보",font=F("ExtraBold",int(36*s)),fill=BK,anchor="lm")
def frame(n,src):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    logo(d,60,200)
    for i in range(4):
        d.rounded_rectangle([892+i*32,226,892+i*32+(40 if i==n-1 else 18),244],9,fill=BK if i==n-1 else (200,200,200))
    d.rounded_rectangle([SX,SY,SX+SW,SY+SH],40,fill=SLOT)
    d.text((SX,SY+SH+52),"출처: "+src,font=F("Medium",30),fill=GR,anchor="ls")
    return im
def sticker(d,x,y,text,size,bg,fg,pad=(24,12)):
    f=F("ExtraBold",size); tw=d.textlength(text,font=f)
    d.rectangle([x,y,x+tw+pad[0]*2,y+size+pad[1]*2],fill=bg)
    d.text((x+pad[0],y+pad[1]+size*0.52),text,font=f,fill=fg,anchor="lm")
    return y+size+pad[1]*2
def hook(d,lines,mark,y0,maxw=W-120,big=130):
    # 유마드 규칙: 최대 2줄, 굵게 한 색(검정), 강조는 노랑 1곳만, 기호 없음, 로고 왼쪽 끝선(60) 안쪽에서 끝남
    size=big
    while size>60 and max(d.textlength(l,font=F("ExtraBold",size)) for l in lines)>maxw: size-=2
    f=F("ExtraBold",size); y=y0
    for l in lines[:2]:
        x=60
        if mark and mark in l:
            a,b=l.split(mark,1); wa=d.textlength(a,font=f); wm=d.textlength(mark,font=f)
            d.rectangle([x+wa-6,y+size*0.18,x+wa+wm+6,y+size*1.08],fill=YEL)
        d.text((x,y),l,font=f,fill=BK,anchor="lt"); y+=int(size*1.18)
    return y
def step(d,n,q):
    d.text((60,TY+20),f"STEP {n}",font=F("ExtraBold",40),fill=RED,anchor="ls")
    hook(d,[q],"",TY+50,big=84)
def slot_canvas(): return Image.new("RGB",(SW,SH),SLOT)
def photo_slot(S):
    src=cv2.imread(os.path.join(D,S["photo"])); k=src.shape[1]/1568
    for x0,y0,x1,y1 in S.get("blur",[]):
        a=[int(v*k) for v in (x0,y0,x1,y1)]; src[a[1]:a[3],a[0]:a[2]]=cv2.GaussianBlur(src[a[1]:a[3],a[0]:a[2]],(0,0),18)
    h,w=src.shape[:2]; t=SW/SH
    if w/h>t: cw=int(h*t); src=src[:,(w-cw)//2:(w-cw)//2+cw]
    else: ch=int(w/t); src=src[(h-ch)//3:(h-ch)//3+ch]
    return Image.fromarray(cv2.cvtColor(cv2.resize(src,(SW,SH),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB))
def scenes(S):
    out=[]
    def t1(d,blink): hook(d,S["hook"],S.get("mark",""),TY+10)
    out.append((t1,photo_slot(S)))
    f=S["fact"]; c=slot_canvas(); d=ImageDraw.Draw(c)
    d.text((60,330),f["num"],font=F("ExtraBold",300),fill=RED,anchor="ls")
    d.text((60+d.textlength(f["num"],font=F("ExtraBold",300))+16,330),f["unit"],font=F("ExtraBold",120),fill=BK,anchor="ls")
    d.text((60,440),f["l1"],font=F("Bold",56),fill=BK,anchor="ls"); d.text((60,520),f["l2"],font=F("Medium",46),fill=GR,anchor="ls")
    sticker(d,60,580,f["mark"],54,YEL,BK)
    out.append((lambda d,b,f=f:step(d,1,f["title"]),c))
    f=S["compare"]; c=slot_canvas(); d=ImageDraw.Draw(c); mx=max(v for _,v in f["items"]); y=70
    for i,(nm,v) in enumerate(f["items"]):
        col=RED if i==0 else (60,60,60)
        d.text((60,y+50),nm,font=F("Bold",52),fill=BK,anchor="ls"); d.text((SW-60,y+50),f"{v}{f['unit']}",font=F("ExtraBold",58),fill=RED if i==0 else BK,anchor="rs")
        d.rounded_rectangle([60,y+78,SW-60,y+116],19,fill=WH); d.rounded_rectangle([60,y+78,60+int((SW-120)*v/mx),y+116],19,fill=col); y+=175
    sticker(d,60,y+10,f["mark"],52,YEL,BK)
    out.append((lambda d,b,f=f:step(d,2,f["title"]),c))
    f=S["todo"]; c=slot_canvas(); d=ImageDraw.Draw(c); y=50
    for a,b in f["items"]:
        d.rounded_rectangle([40,y,SW-40,y+150],28,fill=WH)
        d.rounded_rectangle([70,y+45,130,y+105],10,outline=BK,width=6); d.line([(82,y+74),(98,y+92),(122,y+58)],fill=RED,width=9)
        d.text((160,y+52),a,font=F("Bold",44),fill=GR,anchor="lm"); d.text((160,y+108),b,font=F("ExtraBold",54),fill=BK,anchor="lm"); y+=170
    d.rounded_rectangle([40,y+10,SW-40,y+120],60,fill=RED); d.text((SW//2,y+65),"부모님께 보내드리세요",font=F("ExtraBold",56),fill=WH,anchor="mm")
    def t4(d,b,f=f):
        d.text((60,TY+20),"저장 필수",font=F("ExtraBold",40),fill=RED,anchor="ls"); hook(d,[f["title"]],"",TY+50,big=84)
    out.append((t4,c))
    return out
def ease(p): return 1-(1-min(max(p,0),1))**3
def render(S,outp):
    tmp=D+"_frames"; shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp)
    sc=scenes(S); k=0
    for n,((txt,slot),dur) in enumerate(zip(sc,DUR),1):
        base=frame(n,S["source"]); sl=np.array(slot)
        for i in range(int(dur*FPS)):
            t=i/FPS; im=base.copy()
            z=1.0+0.05*(t/dur)
            m=cv2.resize(sl,None,fx=z,fy=z); oy=(m.shape[0]-SH)//2; ox=(m.shape[1]-SW)//2
            sp=ease(t/0.35); off=0 if n==1 else int((1-sp)*80)
            crop=Image.fromarray(m[oy:oy+SH,ox:ox+SW]); mask=Image.new("L",(SW,SH),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,SW,SH],40,fill=255)
            im.paste(crop,(SX,SY+off),mask)
            lay=Image.new("RGBA",(W,H),(0,0,0,0)); txt(ImageDraw.Draw(lay),int(t*4)%2==0)
            p=ease(t/0.25); s=0.92+0.08*p
            lay=lay.resize((int(W*s),int(H*s))); cx=int(60*(1-s)); cy=int(TY*(1-s))
            im.paste(lay,(cx,cy),lay)
            d=ImageDraw.Draw(im); g=(sum(DUR[:n-1])+t)/sum(DUR)
            d.rectangle([0,160,int(W*g),168],fill=YEL)
            im.save(f"{tmp}/{k:04d}.png",compress_level=1); k+=1
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",f"{tmp}/%04d.png","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",outp],check=True)
    shutil.rmtree(tmp)
if __name__=="__main__":
    S=json.load(open(sys.argv[1])); render(S,sys.argv[2])
