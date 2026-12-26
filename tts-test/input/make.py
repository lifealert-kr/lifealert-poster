import asyncio, sys, edge_tts
O=sys.argv[1]
B="이천이십칠 년 내 운세, 봐주는 무당이... 사람이 아니에요. 서울 한복판에 있는 점집인데요. 안경 쓴 로봇이 얼굴을 가만히 보고, 그림까지 그려가면서 관상을 풀어줍니다. 프랑스 통신사도 찾아와서 취재했다고 해요. 운세는 재미로만 보시고, 결정은 내가 하는 걸로요."
G="안녕하세요, 오늘의 생활경보입니다. "
V=[("5","ko-KR-SunHiNeural","-4%","-4Hz",B),("6","ko-KR-HyunsuMultilingualNeural","-4%","-2Hz",B),("7","ko-KR-SunHiNeural","-4%","-4Hz",G+B)]
log=[]
for n,v,r,p,t in V:
    try: asyncio.run(edge_tts.Communicate(t,v,rate=r,pitch=p).save(f'tts-test/out/voice{n}.mp3')); log.append(f'{n} {v} {r} ok')
    except Exception as e: log.append(f'{n} {v} {e}')
open(f'{O}/log.txt','w').write('\n'.join(log)); open(f'{O}/tts_sample.mp4','wb').write(b'')
