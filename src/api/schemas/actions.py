from pydantic import BaseModel
from enum import Enum


class Action(str, Enum):
    LIKE = 'LIKE'
    SEEN = 'SEEN'
    BLOCK = 'BLOCK'


class ReportReason(str, Enum):
    SPAM = "SPAM"
    FAKE_PROFILE = "FAKE_PROFILE"
    HARASSMENT = "HARASSMENT"
    INAPPROPRIATE_CONTENT = "INAPPROPRIATE_CONTENT"
    HATE_SPEECH = "HATE_SPEECH"
    SCAM = "SCAM"
    UNDERAGE = "UNDERAGE"
    OTHER = "OTHER"


class ReportStatus(str, Enum):
    REVIEW = "REVIEW"
    REJECTED = "REJECTED"
    ACCEPTED = "ACCEPTED"


class UpdateStatus(str, Enum):
    REJECTED = "REJECTED"
    ACCEPTED = "ACCEPTED"


class SourceType(str, Enum):
    MESSAGE = "MESSAGE"
    PHOTO = "PHOTO"


class ActionCreate(BaseModel):
    target_id: str
    type: Action

class ActionReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }

    id: int
    actor_id: str
    target_id: str
    type: str


class ReportCreate(BaseModel):
    target_id: str
    reason: ReportReason
    source_type: SourceType
    source_id: int


class ReportReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }

    id: int
    actor_id: str
    target_id: str
    reason: ReportReason
    source_type: SourceType
    source_id: int
    status: ReportStatus


class ReportStatusUpdate(BaseModel):
    status: UpdateStatus

