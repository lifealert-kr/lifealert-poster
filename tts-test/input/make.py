import asyncio, sys, edge_tts
O=sys.argv[1]
T="이천이십칠 년 내 운세, 봐주는 무당이 사람이 아닙니다. 안경 쓴 로봇이 카메라로 얼굴을 보고, 로봇 팔로 그림까지 그리며 관상을 풀어줍니다."
V=[("1","ko-KR-SunHiNeural","+18%"),("2","ko-KR-SunHiNeural","+6%"),("3","ko-KR-HyunsuMultilingualNeural","+12%"),("4","ko-KR-InJoonNeural","+10%")]
log=[]
for n,v,r in V:
    try: asyncio.run(edge_tts.Communicate(T,v,rate=r).save(f'tts-test/out/voice{n}.mp3')); log.append(f'{n} {v} {r} ok')
    except Exception as e: log.append(f'{n} {v} {e}')
open(f'{O}/log.txt','w').write('\n'.join(log)); open(f'{O}/tts_sample.mp4','wb').write(b'')
