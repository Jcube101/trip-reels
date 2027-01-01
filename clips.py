# Cuts each shot in a cutlist from the read-only originals into work/clips. Re-run to resume.
import json,os,subprocess as sp,sys
from concurrent.futures import ThreadPoolExecutor
T=os.environ.get("TRIP_DIR",os.path.expanduser("~/mnt/2026_ Thailand Trip")).rstrip("/\\")+"/"
B=json.load(open("work/bkk.json"));L=json.load(open(sys.argv[1]))["shots"]
FPS="24000/1001"
def run(a):
  n,s=a
  if "v" not in s:return
  i=B["V"][s["v"]];o=f"work/clips/{s['v']}_{s['in']}_{s['d']}.mp4"
  if os.path.exists(o):return
  vf=f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,fps={FPS}"+(f",eq=gamma={s['g']}" if s.get("g") else "")+",format=yuv420p"
  f=s["d"]-.06
  r=sp.run(["ffmpeg","-v","error","-y","-ss",str(s["in"]),"-t",str(s["d"]),"-i",T+i["rel"],"-map","0:v:0","-map","0:a:0","-vf",vf,"-af",f"loudnorm=I=-18:TP=-2,aresample=48000,afade=t=in:d=0.06,afade=t=out:st={f}:d=0.06","-ac","2","-c:v","libx264","-crf","17","-preset","fast","-c:a","aac","-b:a","192k",o+".part.mp4"],capture_output=True,text=True)
  if r.returncode:print(n,r.stderr[-300:]);return
  os.replace(o+".part.mp4",o);print("ok",n,i["rel"].split("/")[-1],flush=True)
with ThreadPoolExecutor(2) as e:list(e.map(run,enumerate(L)))
