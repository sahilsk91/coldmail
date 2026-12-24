from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey, 
    JSON, Enum as SQLEnum, Float, Index
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from enum import Enum
from ..core.database import Base


class AccountStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    WARMING = "warming"
    ERROR = "error"


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class EnrollmentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REPLIED = "replied"
    BOUNCED = "bounced"
    UNSUBSCRIBED = "unsubscribed"


class EventType(str, Enum):
    SENT = "sent"
    OPENED = "opened"
    CLICKED = "clicked"
    REPLIED = "replied"
    BOUNCED = "bounced"
    UNSUBSCRIBED = "unsubscribed"


def utcnow():
    return datetime.now(timezone.utc)


class Account(Base):
    """Email account for sending."""
    __tablename__ = "accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=True)
    
    # SMTP settings
    smtp_host = Column(String(255), nullable=False)
    smtp_port = Column(Integer, default=587)
    smtp_user = Column(String(255), nullable=False)
    smtp_password_encrypted = Column(Text, nullable=False)  # Fernet encrypted
    smtp_use_tls = Column(Boolean, default=True)
    
    # IMAP settings (for reply detection)
    imap_host = Column(String(255), nullable=True)
    imap_port = Column(Integer, default=993)
    imap_user = Column(String(255), nullable=True)
    imap_password_encrypted = Column(Text, nullable=True)
    
    # Limits & warmup
    daily_limit = Column(Integer, default=40)
    sent_today = Column(Integer, default=0)
    last_sent_date = Column(DateTime, nullable=True)
    
    # Warmup tracking
    warmup_enabled = Column(Boolean, default=False)
    warmup_started_at = Column(DateTime, nullable=True)
    warmup_day = Column(Integer, default=0)
    warmup_pool_enabled = Column(Boolean, default=False)  # Part of warmup network
    warmup_reputation_score = Column(Float, default=50.0)  # 0-100 score
    
    # Status
    status = Column(SQLEnum(AccountStatus), default=AccountStatus.ACTIVE)
    last_error = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    
    # Relationships
    sent_emails = relationship("SentEmail", back_populates="account")
    
    @property
    def effective_daily_limit(self) -> int:
        """Get daily limit based on warmup status."""
        if not self.warmup_enabled:
            return self.daily_limit
        # During warmup: start at 5, increase by 5 every 2 days
        from ..core.config import settings
        warmup_limit = settings.warmup_start_limit + (
            (self.warmup_day // settings.warmup_increment_days) * settings.warmup_increment
        )
        return min(warmup_limit, self.daily_limit)
    
    @property
    def can_send(self) -> bool:
        """Check if account can send more emails today."""
        return self.status == AccountStatus.ACTIVE and self.sent_today < self.effective_daily_limit


class Campaign(Base):
    """Email campaign with sequences."""
    __tablename__ = "campaigns"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Status
    status = Column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT)
    
    # Send window (business hours)
    timezone = Column(String(50), default="UTC")
    send_window_start = Column(Integer, default=9)  # Hour (0-23)
    send_window_end = Column(Integer, default=17)   # Hour (0-23)
    weekdays_only = Column(Boolean, default=True)
    
    # Settings
    track_opens = Column(Boolean, default=True)
    track_clicks = Column(Boolean, default=True)
    
    # Stats cache (updated periodically)
    total_contacts = Column(Integer, default=0)
    total_sent = Column(Integer, default=0)
    total_opened = Column(Integer, default=0)
    total_clicked = Column(Integer, default=0)
    total_replied = Column(Integer, default=0)
    total_bounced = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    steps = relationship("SequenceStep", back_populates="campaign", order_by="SequenceStep.step_order")
    enrollments = relationship("Enrollment", back_populates="campaign")


class SequenceStep(Base):
    """Single step in an email sequence."""
    __tablename__ = "sequence_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    
    step_order = Column(Integer, nullable=False)  # 1, 2, 3...
    delay_days = Column(Integer, default=0)       # Days to wait after previous step
    
    # Email content (default variant or single variant)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)  # Plain text with {{variables}}
    
    # A/B Testing
    ab_enabled = Column(Boolean, default=False)  # Enable A/B testing for this step
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="steps")
    variants = relationship("ABVariant", back_populates="step", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("ix_sequence_steps_campaign_order", "campaign_id", "step_order"),
    )


class ABVariant(Base):
    """A/B testing variant for a sequence step."""
    __tablename__ = "ab_variants"
    
    id = Column(Integer, primary_key=True, index=True)
    step_id = Column(Integer, ForeignKey("sequence_steps.id", ondelete="CASCADE"), nullable=False)
    
    # Variant identifier (A, B, C, etc.)
    variant_name = Column(String(10), nullable=False, default="A")
    
    # Variant content
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    
    # Traffic split (percentage 0-100)
    weight = Column(Integer, default=50)  # 50% split by default
    
    # Stats (updated after sends)
    send_count = Column(Integer, default=0)
    open_count = Column(Integer, default=0)
    click_count = Column(Integer, default=0)
    reply_count = Column(Integer, default=0)
    
    # Winning variant flag
    is_winner = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    
    # Relationships
    step = relationship("SequenceStep", back_populates="variants")
    
    @property
    def open_rate(self) -> float:
        """Calculate open rate percentage."""
        return round((self.open_count / self.send_count * 100), 2) if self.send_count > 0 else 0
    
    @property
    def reply_rate(self) -> float:
        """Calculate reply rate percentage."""
        return round((self.reply_count / self.send_count * 100), 2) if self.send_count > 0 else 0
    
    __table_args__ = (
        Index("ix_ab_variants_step", "step_id"),
    )


class Contact(Base):
    """Contact/lead to email."""
    __tablename__ = "contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, index=True)
    
    # Basic info
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    company_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    
    # Custom fields (JSON)
    custom_fields = Column(JSON, default=dict)
    
    # Status
    is_unsubscribed = Column(Boolean, default=False)
    unsubscribed_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    
    # Relationships
    enrollments = relationship("Enrollment", back_populates="contact")
    
    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.last_name]
        return " ".join(p for p in parts if p) or ""


class Enrollment(Base):
    """Contact enrolled in a campaign."""
    __tablename__ = "enrollments"
    
    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    contact_id = Column(Integer, ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False)
    
    # Progress
    current_step = Column(Integer, default=1)
    status = Column(SQLEnum(EnrollmentStatus), default=EnrollmentStatus.PENDING)
    
    # Scheduling
    next_send_at = Column(DateTime, nullable=True, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="enrollments")
    contact = relationship("Contact", back_populates="enrollments")
    sent_emails = relationship("SentEmail", back_populates="enrollment")
    received_emails = relationship("ReceivedEmail", back_populates="enrollment")
    
    __table_args__ = (
        Index("ix_enrollments_campaign_status", "campaign_id", "status"),
        Index("ix_enrollments_next_send", "next_send_at", "status"),
    )


class SentEmail(Base):
    """Record of a sent email."""
    __tablename__ = "sent_emails"
    
    id = Column(Integer, primary_key=True, index=True)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id", ondelete="CASCADE"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True)
    variant_id = Column(Integer, ForeignKey("ab_variants.id", ondelete="SET NULL"), nullable=True)  # A/B variant used
    
    step = Column(Integer, nullable=False)
    
    # Email details
    message_id = Column(String(255), unique=True, nullable=False, index=True)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    
    # Tracking
    tracking_id = Column(String(64), unique=True, nullable=False, index=True)  # For open/click tracking
    
    # Status
    opened = Column(Boolean, default=False)
    opened_at = Column(DateTime, nullable=True)
    clicked = Column(Boolean, default=False)
    clicked_at = Column(DateTime, nullable=True)
    replied = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)
    bounced = Column(Boolean, default=False)
    bounced_at = Column(DateTime, nullable=True)
    
    # Timestamps
    sent_at = Column(DateTime, default=utcnow)
    
    # Relationships
    enrollment = relationship("Enrollment", back_populates="sent_emails")
    account = relationship("Account", back_populates="sent_emails")
    events = relationship("TrackingEvent", back_populates="sent_email")


class ReceivedEmail(Base):
    """Record of a received reply."""
    __tablename__ = "received_emails"
    
    id = Column(Integer, primary_key=True, index=True)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id", ondelete="CASCADE"), nullable=False)
    
    # Email details
    message_id = Column(String(255), unique=True, nullable=False, index=True)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    from_email = Column(String(255), nullable=False)
    
    # Timestamp
    received_at = Column(DateTime, default=utcnow)
    
    # Relationships
    enrollment = relationship("Enrollment", back_populates="received_emails")



class TrackingEvent(Base):
    """Individual tracking event."""
    __tablename__ = "tracking_events"
    
    id = Column(Integer, primary_key=True, index=True)
    sent_email_id = Column(Integer, ForeignKey("sent_emails.id", ondelete="CASCADE"), nullable=False)
    
    event_type = Column(SQLEnum(EventType), nullable=False)
    
    # Metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    link_url = Column(Text, nullable=True)  # For click events
    
    # Timestamp
    created_at = Column(DateTime, default=utcnow, index=True)
    
    # Relationships
    sent_email = relationship("SentEmail", back_populates="events")
    
    __table_args__ = (
        Index("ix_tracking_events_email_type", "sent_email_id", "event_type"),
    )


class WarmupEmail(Base):
    """Track warmup emails sent between accounts in the warmup pool."""
    __tablename__ = "warmup_emails"
    
    id = Column(Integer, primary_key=True, index=True)
    from_account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    to_account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    
    message_id = Column(String(255), unique=True, nullable=False, index=True)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    
    # Delivery status
    delivered = Column(Boolean, default=False)
    delivered_at = Column(DateTime, nullable=True)
    inbox_placement = Column(Boolean, nullable=True)  # True=inbox, False=spam, None=unknown
    
    # Engagement (performed by receiving account)
    opened = Column(Boolean, default=False)
    opened_at = Column(DateTime, nullable=True)
    replied = Column(Boolean, default=False)
    replied_at = Column(DateTime, nullable=True)
    marked_important = Column(Boolean, default=False)
    starred = Column(Boolean, default=False)
    moved_from_spam = Column(Boolean, default=False)
    
    # Timestamps
    sent_at = Column(DateTime, default=utcnow)
    
    # Relationships
    from_account = relationship("Account", foreign_keys=[from_account_id], backref="warmup_sent")
    to_account = relationship("Account", foreign_keys=[to_account_id], backref="warmup_received")
    
    __table_args__ = (
        Index("ix_warmup_emails_from_to", "from_account_id", "to_account_id"),
        Index("ix_warmup_emails_sent_at", "sent_at"),
    )


class WarmupStats(Base):
    """Daily warmup statistics per account."""
    __tablename__ = "warmup_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    date = Column(DateTime, nullable=False)  # Date only (time set to midnight)
    
    # Counts
    sent_count = Column(Integer, default=0)
    received_count = Column(Integer, default=0)
    opened_count = Column(Integer, default=0)
    replied_count = Column(Integer, default=0)
    
    # Placement tracking
    inbox_count = Column(Integer, default=0)
    spam_count = Column(Integer, default=0)
    
    # Health metrics
    reputation_score = Column(Float, default=50.0)  # 0-100 scale
    deliverability_rate = Column(Float, default=0.0)  # Inbox / (Inbox + Spam)
    
    # Relationships
    account = relationship("Account", backref="warmup_stats")
    
    __table_args__ = (
        Index("ix_warmup_stats_account_date", "account_id", "date", unique=True),
    )

