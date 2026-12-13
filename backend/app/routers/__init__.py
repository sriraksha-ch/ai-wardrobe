from .auth import router as auth_router
from .wardrobe import router as wardrobe_router
from .recommendations import router as recommendations_router
from .intelligence import router as intelligence_router
from .shopping import router as shopping_router
from .favorites import router as favorites_router
from .evaluation import router as evaluation_router

__all__ = [
    'auth_router',
    'wardrobe_router',
    'recommendations_router',
    'intelligence_router',
    'shopping_router',
    'favorites_router',
    'evaluation_router'
]
