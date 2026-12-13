from io import BytesIO
from typing import Any
import numpy as np
from PIL import Image
from fastapi import FastAPI,UploadFile,File
import torch
import torch.nn as nn

app=FastAPI(title='AI Wardrobe ML Service',version='1.0.0')
_model=None; _weights=False

def image_features(data:bytes):
    img=Image.open(BytesIO(data)).convert('RGB').resize((224,224)); a=np.asarray(img).astype(np.float32)/255
    # Transparent visual embedding fallback: color histogram + spatial RGB + edge/texture summaries.
    hist=[]
    for c in range(3): hist.extend(np.histogram(a[:,:,c],bins=16,range=(0,1),density=True)[0].tolist())
    small=np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((16,16))).reshape(-1)/255
    gray=a.mean(2); gx=np.abs(np.diff(gray,axis=1)).mean(); gy=np.abs(np.diff(gray,axis=0)).mean()
    v=np.concatenate([hist,small,[gx,gy]]).astype(np.float32); v/=max(np.linalg.norm(v),1e-8); return v

def dominant_color(data):
    a=np.asarray(Image.open(BytesIO(data)).convert('RGB').resize((64,64))).reshape(-1,3).mean(0)
    r,g,b=a
    if max(a)-min(a)<18:
        if r<55:return 'black'
        if r>215:return 'white'
        return 'gray'
    if r>g*1.25 and r>b*1.2:return 'red'
    if g>r*1.15 and g>b*1.1:return 'green'
    if b>r*1.15 and b>g*1.05:return 'blue'
    if r>160 and g>120 and b<120:return 'yellow'
    if r>120 and g<100 and b<100:return 'brown'
    if b>r*1.05 and r>100:return 'purple'
    return 'beige'

def category_guess(data):
    # Prototype heuristic; production can replace this with a fine-tuned fashion classifier.
    img=Image.open(BytesIO(data)).convert('RGB'); w,h=img.size
    ratio=h/max(w,1)
    if ratio>1.45:return 'dresses'
    if ratio<0.85:return 'bags'
    return 'tops'

class OutfitAttention(nn.Module):
    def __init__(self,d=32):
        super().__init__(); self.attn=nn.MultiheadAttention(d,4,batch_first=True); self.norm=nn.LayerNorm(d); self.head=nn.Sequential(nn.Linear(d,32),nn.ReLU(),nn.Linear(32,1),nn.Sigmoid())
    def forward(self,x):
        y,_=self.attn(x,x,x); z=self.norm(x+y).mean(1); return self.head(z).squeeze(-1)
_attention=OutfitAttention(); _attention.eval()

def item_vec(item):
    cats={'tops':1,'shirts':2,'t-shirts':3,'blouses':4,'bottoms':5,'jeans':6,'trousers':7,'skirts':8,'dresses':9,'shoes':10,'bags':11,'accessories':12}
    colors={'black':1,'white':2,'beige':3,'gray':4,'brown':5,'blue':6,'green':7,'red':8,'yellow':9,'purple':10}
    x=np.zeros(32,np.float32); x[0]=cats.get(item.get('category','tops'),0)/12; x[1]=colors.get(item.get('color','unknown'),0)/10; x[2]=hash(item.get('style','casual'))%100/100; x[3]=hash(item.get('occasion','casual'))%100/100; return torch.tensor(x)

@app.get('/health')
def health(): return {'status':'ok','service':'ml','embedding_mode':'visual_histogram_fallback','attention':'PyTorch MultiheadAttention'}
@app.post('/analyze')
async def analyze(file:UploadFile=File(...)):
    data=await file.read(); c=dominant_color(data); return {'category':category_guess(data),'subcategory':'auto-detected prototype','dominant_color':c,'secondary_colors':[],'pattern':'solid','material':'unknown','embedding_model':'visual-feature-fallback'}
@app.post('/embed')
async def embed(file:UploadFile=File(...)):
    data=await file.read(); v=image_features(data); return {'embedding':v.tolist(),'dimension':len(v),'model':'visual-feature-fallback'}
@app.post('/compatibility')
async def compatibility(payload:dict[str,Any]):
    items=payload.get('items',[])
    if not items:return {'attention_score':50.0,'explanation':'No items supplied.'}
    x=torch.stack([item_vec(i) for i in items]).unsqueeze(0)
    with torch.no_grad(): raw=float(_attention(x).item())
    colors=[i.get('color') for i in items]; cat=[i.get('category') for i in items]
    diversity=len(set(colors))/max(1,len(colors)); structure=1 if ('tops' in cat or 'shirts' in cat) and any(c in cat for c in ['bottoms','jeans','trousers','skirts','dresses']) else .7
    score=round((raw*.35+diversity*.35+structure*.30)*100,1)
    return {'attention_score':score,'raw_attention':raw,'explanation':'Self-attention models relationships among the supplied item representations; transparent diversity and outfit-structure signals are combined with it.'}
