from pydantic import BaseModel


class DatasetSummary(BaseModel):
    name: str
    label: str
    count: int


class HealthResponse(BaseModel):
    status: str
    service: str

