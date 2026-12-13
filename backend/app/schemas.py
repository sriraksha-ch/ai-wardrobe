from pydantic import BaseModel, ConfigDict
from typing import Optional
class RegisterIn(BaseModel): email: str; password: str; name: str=''
class LoginIn(BaseModel): email: str; password: str
class UserOut(BaseModel): model_config=ConfigDict(from_attributes=True); id:int; email:str; name:str
class Token(BaseModel): access_token:str; token_type:str='bearer'; user:UserOut
class ItemIn(BaseModel):
    category:str='tops'; subcategory:str=''; dominant_color:str='unknown'; secondary_colors:str=''; pattern:str='solid'; material:str='unknown'; style:str='casual'; occasion:str='casual'; season:str='all'; brand:str=''; purchase_price:float=0; purchase_date:str=''; wear_count:int=0; favorite:bool=False
class ItemOut(ItemIn): model_config=ConfigDict(from_attributes=True); id:int; image_path:Optional[str]=None
class PreferenceIn(BaseModel): preferred_colors:str=''; style:str='casual'; default_occasion:str='college'
class OutfitRequest(BaseModel): occasion:str='casual'; season:str='all'; style:str='casual'; optional_item_id:Optional[int]=None
class BuyRequest(BaseModel): category:str='tops'; dominant_color:str='unknown'; price:float=0; expected_wears:int=10
