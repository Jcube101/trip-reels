import json,os,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
T=os.environ.get("TRIP_DIR",os.path.expanduser("~/mnt/2026_ Thailand Trip"));O="work/"
s=open(T+"/_tripmap/trip.js",encoding="utf8").read()
d=json.JSONDecoder().raw_decode(s[s.index("{"):])[0]
ov=json.load(open(T+"/overrides.json",encoding="utf8"))["overrides"]
arch={k.replace("\\","/") for k,v in ov.items() if v and v.get("archived")}
it=sorted([i for i in d["items"] if i["day"]>="2026-10-08" and i["rel"] not in arch],key=lambda x:x["t"])
V=[i for i in it if i["type"]=="video"];P=[i for i in it if i["type"]=="photo"]
json.dump({"V":V,"P":P},open(O+"bkk.json","w"))
W,H=112,198
def fit(f):
  h,w=f.shape[:2];r=max(W/w,H/h);f=cv2.resize(f,(max(W,round(w*r)),max(H,round(h*r))),interpolation=cv2.INTER_AREA);h,w=f.shape[:2]
  return f[(h-H)//2:(h-H)//2+H,(w-W)//2:(w-W)//2+W].copy()
def lab(f,t):
  cv2.rectangle(f,(0,0),(W,15),(0,0,0),-1);cv2.putText(f,t,(2,12),0,.4,(0,255,255),1,cv2.LINE_AA);return f
def vid(a):
  n,i=a;c=cv2.VideoCapture(T+"/_tripmap/"+i["media"]);o=[];k=min(14,max(2,int(i["dur"]/5)))
  for j in range(k):
    t=i["dur"]*(j+.5)/k;c.set(0,t*1000);ok,f=c.read()
    if ok:o.append(lab(fit(f),f"V{n} {t:.0f}s"+("H" if i["ar"]>1 else "")))
  return o
with ThreadPoolExecutor(4) as e:
  fr=[x for l in e.map(vid,enumerate(V)) for x in l]
ph=[lab(fit(cv2.imread(T+"/_tripmap/"+p["card"])),f"P{n}") for n,p in enumerate(P)]
def sheet(L,name):
  C,R=14,7
  for s in range(0,len(L),C*R):
    g=np.zeros((R*H,C*W,3),np.uint8)
    for j,f in enumerate(L[s:s+C*R]):y,x=divmod(j,C);g[y*H:y*H+H,x*W:x*W+W]=f
    cv2.imwrite(O+f"sheets/{name}{s//(C*R)}.jpg",g,[1,82])
sheet(fr,"v");sheet(ph,"p");print(len(V),len(P),len(fr),len(ph))
for n,i in enumerate(V):print(n,i["day"][8:],i["dur"],i["rel"].split("/")[-1],end=" | ")
