from pydantic import BaseModel, Field, UUID4
from datetime import datetime
import uuid

class SyncEvent(BaseModel):
    event_id: UUID4 = Field(default_factory=uuid.uuid4)
    payload: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True