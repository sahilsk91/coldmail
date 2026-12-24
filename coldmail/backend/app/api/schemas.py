"""Pydantic schemas for API request/response models."""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# === Account Schemas ===

class AccountStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    WARMING = "warming"
    ERROR = "error"


class AccountCreate(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    smtp_host: str
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: str
    smtp_use_tls: bool = True
    imap_host: Optional[str] = None
    imap_port: int = 993
    imap_password: Optional[str] = None
    daily_limit: int = 40
    enable_warmup: bool = False


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_password: Optional[str] = None
    smtp_use_tls: Optional[bool] = None
    imap_host: Optional[str] = None
    imap_port: Optional[int] = None
    imap_password: Optional[str] = None
    daily_limit: Optional[int] = None


class AccountResponse(BaseModel):
    id: int
    email: str
    name: Optional[str]
    smtp_host: str
    smtp_port: int
    smtp_use_tls: bool
    imap_host: Optional[str]
    imap_port: int
    daily_limit: int
    sent_today: int
    warmup_enabled: bool
    warmup_day: int
    status: AccountStatus
    last_error: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class AccountStats(BaseModel):
    total: int
    active: int
    warming: int
    paused: int
    error: int
    sent_today: int


class AccountTestResult(BaseModel):
    success: bool
    message: Optional[str] = None
    error: Optional[str] = None


# === Campaign Schemas ===

class CampaignStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class SequenceStepCreate(BaseModel):
    step_order: int
    delay_days: int = 0
    subject: str
    body: str
    ab_enabled: bool = False


class SequenceStepUpdate(BaseModel):
    step_order: Optional[int] = None
    delay_days: Optional[int] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    ab_enabled: Optional[bool] = None


# === A/B Testing Schemas ===

class ABVariantCreate(BaseModel):
    variant_name: str = "A"
    subject: str
    body: str
    weight: int = 50  # 0-100 percentage


class ABVariantUpdate(BaseModel):
    variant_name: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    weight: Optional[int] = None


class ABVariantResponse(BaseModel):
    id: int
    step_id: int
    variant_name: str
    subject: str
    body: str
    weight: int
    send_count: int
    open_count: int
    click_count: int
    reply_count: int
    is_winner: bool
    open_rate: float
    reply_rate: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class ABStatsResponse(BaseModel):
    step_id: int
    total_sent: int
    variants: List[ABVariantResponse]
    winner: Optional[str] = None  # variant_name of winner


class SequenceStepResponse(BaseModel):
    id: int
    campaign_id: int
    step_order: int
    delay_days: int
    subject: str
    body: str
    ab_enabled: bool = False
    variants: List[ABVariantResponse] = []
    created_at: datetime
    
    class Config:
        from_attributes = True


class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    timezone: str = "UTC"
    send_window_start: int = Field(default=9, ge=0, le=23)
    send_window_end: int = Field(default=17, ge=0, le=23)
    weekdays_only: bool = True
    track_opens: bool = True
    track_clicks: bool = True


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    timezone: Optional[str] = None
    send_window_start: Optional[int] = None
    send_window_end: Optional[int] = None
    weekdays_only: Optional[bool] = None
    track_opens: Optional[bool] = None
    track_clicks: Optional[bool] = None


class CampaignResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    status: CampaignStatus
    timezone: str
    send_window_start: int
    send_window_end: int
    weekdays_only: bool
    track_opens: bool
    track_clicks: bool
    total_contacts: int
    total_sent: int
    total_opened: int
    total_clicked: int
    total_replied: int
    total_bounced: int
    created_at: datetime
    started_at: Optional[datetime]
    steps: List[SequenceStepResponse] = []
    
    class Config:
        from_attributes = True


class CampaignStats(BaseModel):
    campaign_id: int
    name: str
    status: str
    enrollments: Dict[str, int]
    emails: Dict[str, int]
    rates: Dict[str, float]


# === Contact Schemas ===

class ContactCreate(BaseModel):
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company_name: Optional[str] = None
    phone: Optional[str] = None
    custom_fields: Optional[Dict[str, Any]] = None


class ContactUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company_name: Optional[str] = None
    phone: Optional[str] = None
    custom_fields: Optional[Dict[str, Any]] = None


class ContactResponse(BaseModel):
    id: int
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    company_name: Optional[str]
    phone: Optional[str]
    custom_fields: Optional[Dict[str, Any]]
    is_unsubscribed: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class CSVImportRequest(BaseModel):
    campaign_id: int
    column_mapping: Dict[str, str] = Field(
        default={
            'email': 'email',
            'first_name': 'first_name',
            'company_name': 'company_name'
        }
    )


class CSVImportResponse(BaseModel):
    total_rows: int
    created: int
    existing: int
    enrolled: int
    skipped: int
    errors: List[str]


# === Tracking Schemas ===

class TrackingEventResponse(BaseModel):
    id: int
    sent_email_id: int
    event_type: str
    ip_address: Optional[str]
    user_agent: Optional[str]
    link_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# === Dashboard Stats ===

class DashboardStats(BaseModel):
    accounts: AccountStats
    campaigns: Dict[str, int]
    contacts_total: int
    emails_sent_today: int
    emails_sent_total: int
    open_rate: float
    reply_rate: float
