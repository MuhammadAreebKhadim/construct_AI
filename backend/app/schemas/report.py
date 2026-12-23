from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from app.models.report import ReportType


class ReportResponse(BaseModel):
    id: int
    inspection_id: Optional[int] = None
    site_id: Optional[int] = None
    generated_by: int
    report_type: ReportType
    report_data: Dict[str, Any]
    file_path: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ReportListResponse(BaseModel):
    reports: list[ReportResponse]
    total: int
