from itertools import product
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import WardrobeItem,Outfit,OutfitItem
from ..schemas import OutfitRequest
from ..auth import current_user
from ..services.ml_client import score_outfit
router=APIRouter(prefix='/api/recommendations',tags=['Recommendations'])
def colors_ok(a,b): return a==b or a in {'black','white','beige','gray','grey','brown','navy'} or b in {'black','white','beige','gray','grey','brown','navy'}
@router.post('/outfit')
async def outfit(req:OutfitRequest,u=Depends(current_user),db:Session=Depends(get_db)):
    items=db.query(WardrobeItem).filter_by(user_id=u.id).all(); tops=[i for i in items if i.category in ('tops','shirts','t-shirts','blouses','sweaters')]; bottoms=[i for i in items if i.category in ('bottoms','jeans','trousers','skirts')]; shoes=[i for i in items if i.category=='shoes']; bags=[i for i in items if i.category in ('bags','accessories')]
    candidates=[]
    for t,b in product(tops,bottoms):
        if req.optional_item_id and req.optional_item_id not in (t.id,b.id): continue
        base=[t,b]+(([shoes[0]]) if shoes else [])+(([bags[0]]) if bags else [])
        score=100-(15 if not colors_ok(t.dominant_color,b.dominant_color) else 0)-(5 if req.style and any(x.style not in (req.style,'casual') for x in base) else 0)
        candidates.append((score,base))
    if not candidates: raise HTTPException(422,'Not enough compatible wardrobe items. Add at least a top and bottom.')
    candidates.sort(key=lambda x:x[0],reverse=True); chosen=candidates[0][1]; ml=await score_outfit([{'id':i.id,'category':i.category,'color':i.dominant_color,'style':i.style,'occasion':i.occasion} for i in chosen]); final=round((candidates[0][0]+ml['attention_score'])/2,1)
    explanation=['The colors complement each other.' if colors_ok(chosen[0].dominant_color,chosen[1].dominant_color) else 'The colors add contrast.']; explanation += [f'Targeted for {req.occasion}.','All recommended pieces are already in your wardrobe.']
    o=Outfit(user_id=u.id,occasion=req.occasion,season=req.season,style=req.style,score=final,explanation=' '.join(explanation)); db.add(o); db.flush(); [db.add(OutfitItem(outfit_id=o.id,wardrobe_item_id=i.id)) for i in chosen]; db.commit()
    return {'score':final,'items':[{'id':i.id,'category':i.category,'color':i.dominant_color,'image_path':i.image_path} for i in chosen],'explanation':explanation,'attention_score':ml['attention_score']}
@router.get('/similar/{item_id}')
def similar(item_id:int,u=Depends(current_user),db:Session=Depends(get_db)):
    target=db.query(WardrobeItem).filter_by(id=item_id,user_id=u.id).first(); items=db.query(WardrobeItem).filter_by(user_id=u.id).all()
    if not target: raise HTTPException(404,'Item not found')
    out=[]
    for i in items:
        if i.id==target.id: continue
        score=(50 if i.category==target.category else 0)+(30 if i.dominant_color==target.dominant_color else 0)+(20 if i.style==target.style else 0)
        try:
            a=list(map(float,target.embedding.split(','))); b=list(map(float,i.embedding.split(','))); dot=sum(x*y for x,y in zip(a,b)); na=sum(x*x for x in a)**0.5; nb=sum(x*x for x in b)**0.5; score=round(max(0,dot/(na*nb))*100,2) if na and nb else score
        except Exception: pass
        out.append((score,i))
    out.sort(key=lambda x:x[0],reverse=True); return [{'id':i.id,'score':s,'category':i.category,'color':i.dominant_color} for s,i in out[:10]]

@router.get('/complementary/{item_id}')
def complementary(item_id:int,u=Depends(current_user),db:Session=Depends(get_db)):
    target=db.query(WardrobeItem).filter_by(id=item_id,user_id=u.id).first(); items=db.query(WardrobeItem).filter_by(user_id=u.id).all()
    if not target: raise HTTPException(404,'Item not found')
    wanted={'tops':'bottoms','shirts':'bottoms','t-shirts':'bottoms','blouses':'bottoms','sweaters':'bottoms','bottoms':'tops','jeans':'tops','trousers':'tops','skirts':'tops','dresses':'shoes','shoes':'tops','bags':'tops','accessories':'tops'}.get(target.category)
    ranked=[]
    for i in items:
        if i.id==target.id: continue
        score=(45 if i.category==wanted else 0)+(25 if colors_ok(i.dominant_color,target.dominant_color) else 0)+(20 if i.style==target.style else 0)+(10 if i.occasion==target.occasion else 0)
        ranked.append((score,i))
    ranked.sort(key=lambda x:x[0],reverse=True)
    return [{'id':i.id,'score':s,'category':i.category,'color':i.dominant_color,'style':i.style} for s,i in ranked[:10]]
