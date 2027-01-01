# Joins cut clips, group photo and on-screen text into one reel. Usage: build.py <cutlist.json> <out.mp4>
import json,os,subprocess as sp,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
T=os.environ.get("TRIP_DIR",os.path.expanduser("~/mnt/2026_ Thailand Trip")).rstrip("/\\")+"/"
B=json.load(open("work/bkk.json"));C=json.load(open(sys.argv[1]));L=C["shots"]
F=os.environ.get("REEL_FONT","/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf");FPS="24000/1001"
def text(lines,o,y=430,size=92):
  im=Image.new("RGBA",(1080,1920));sh=Image.new("RGBA",(1080,1920));f=ImageFont.truetype(F,size)
  for d,c in((ImageDraw.Draw(sh),(0,0,0,230)),(ImageDraw.Draw(im),(255,255,255,255))):
    for k,l in enumerate(lines):d.text((540,y+k*int(size*1.2)),l,font=f,fill=c,anchor="mm")
  sh=sh.filter(ImageFilter.GaussianBlur(14));Image.alpha_composite(Image.alpha_composite(sh,sh),im).save(o)
files=[];t=0;marks=[]
for s in L:
  if "v" in s:o=f"work/clips/{s['v']}_{s['in']}_{s['d']}.mp4"
  else:
    o=f"work/clips/p{s['p']}.mp4";im=ImageOps.exif_transpose(Image.open(T+B["P"][s["p"]]["rel"])).convert("RGB")
    bg=ImageOps.fit(im,(1080,1920)).filter(ImageFilter.GaussianBlur(40)).point(lambda v:int(v*.55))
    fg=ImageOps.contain(im,(1080,1700));fg=im.resize((1080,round(im.height*1080/im.width)),Image.LANCZOS);bg.paste(fg,(0,(1920-fg.height)//2+60));bg.save("work/p.png")
    sp.run(["ffmpeg","-v","error","-y","-loop","1","-framerate",FPS,"-t",str(s["d"]),"-i","work/p.png","-ss",str(s["sound"]["in"]),"-t",str(s["d"]),"-i",T+B["V"][s["sound"]["v"]]["rel"],"-map","0:v:0","-map","1:a:0","-af","loudnorm=I=-18:TP=-2,aresample=48000","-ac","2","-vf",f"scale=2160:3840,zoompan=z='1+0.0006*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps={FPS},format=yuv420p","-c:v","libx264","-crf","17","-preset","fast","-c:a","aac","-b:a","192k",o],check=True)
  files.append(o);marks.append(t);t+=s["d"]
tx=C["text"];inp=[];fc="";n=len(files)
for o in files:inp+=["-i",o]
for k,x in enumerate(tx):text(x["lines"],f"work/t{k}.png",x.get("y",430),x.get("size",92));inp+=["-i",f"work/t{k}.png"]
durs=[s["d"] for s in L]
for k in range(n):fc+=f"[{k}:v]trim=duration={durs[k]},setpts=PTS-STARTPTS,setsar=1[v{k}];[{k}:a]apad,atrim=duration={durs[k]},asetpts=PTS-STARTPTS[a{k}];"
fc+="".join(f"[v{k}][a{k}]" for k in range(n))+f"concat=n={n}:v=1:a=1[c0][a];"
for k,x in enumerate(tx):
  a=marks[x["from"]]+x.get("delay",0);b=marks[x["to"]]+durs[x["to"]]
  fc+=f"[c{k}][{n+k}:v]overlay=enable='between(t,{a},{b-0.02})'[c{k+1}];"
fc+=f"[a]alimiter=limit=0.8,afade=t=out:st={t-1.5}:d=1.5[ao]"
sp.run(["ffmpeg","-v","error","-y",*inp,"-filter_complex",fc,"-map",f"[c{len(tx)}]","-map","[ao]","-r",FPS,"-c:v","libx264","-crf","19","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",sys.argv[2]],check=True)
print("length",t)
