from pydantic import BaseModel
from src.api.schemas.user import UserSafe

class UserPredict(BaseModel):
    user: UserSafe
    score: float
    comment: str