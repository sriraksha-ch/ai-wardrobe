from .auth import UserRegister, UserLogin, TokenResponse, UserPreferencesSchema, UserProfile
from .wardrobe import WardrobeItemCreate, WardrobeItemUpdate, WardrobeItemResponse
from .outfit import OutfitGenerateRequest, OutfitResponse, CompatibilityEvaluateRequest
from .intelligence import GapAnalysisResponse, DuplicatesResponse, WardrobeStatsResponse
from .shopping import ShouldIBuyRequest, ShouldIBuyResponse, CostPerWearRequest, CostPerWearResponse

__all__ = [
    'UserRegister', 'UserLogin', 'TokenResponse', 'UserPreferencesSchema', 'UserProfile',
    'WardrobeItemCreate', 'WardrobeItemUpdate', 'WardrobeItemResponse',
    'OutfitGenerateRequest', 'OutfitResponse', 'CompatibilityEvaluateRequest',
    'GapAnalysisResponse', 'DuplicatesResponse', 'WardrobeStatsResponse',
    'ShouldIBuyRequest', 'ShouldIBuyResponse', 'CostPerWearRequest', 'CostPerWearResponse'
]
