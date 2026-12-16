from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LogSearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service: str | None = None
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] | None = None
    request_id: str | None = None
    error_code: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    keyword: str | None = Field(default=None, min_length=1, max_length=200)
    limit: int = Field(default=20, ge=1, le=50)

    @field_validator("service")
    @classmethod
    def normalize_service_name(cls, value):
        if value is None:
            return None
        return "-".join(value.strip().lower().replace("_", "-").split())

    @model_validator(mode="after")
    def validate_time_range(self):
        for timestamp in [self.start_time, self.end_time]:
            if timestamp is not None:
                if timestamp.utcoffset() is None:
                    raise ValueError("Timestamps must include a timezone")
        if self.start_time and self.end_time:
            if self.start_time > self.end_time:
                raise ValueError("start_time cannot be after end_time")
        return self
