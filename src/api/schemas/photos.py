from pydantic import BaseModel


class ImageReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }
    id: int
    t_id: str
    storage_key: str
    is_primary: bool

class ImageReturnSafe(BaseModel):
    model_config = {
        "from_attributes": True
    }
    id: int
    storage_key: str
    is_primary: bool