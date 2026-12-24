"""Account management service - CRUD and testing."""
from datetime import datetime, timezone
from typing import Optional, List
import asyncio

import aiosmtplib
from sqlalchemy import select, update, delete, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Account, AccountStatus
from ..core.security import encrypt_value, decrypt_value


class AccountService:
    """Manage email accounts."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(
        self,
        email: str,
        smtp_host: str,
        smtp_password: str,
        smtp_port: int = 587,
        smtp_user: Optional[str] = None,
        smtp_use_tls: bool = True,
        imap_host: Optional[str] = None,
        imap_port: int = 993,
        imap_password: Optional[str] = None,
        name: Optional[str] = None,
        daily_limit: int = 40,
        enable_warmup: bool = False
    ) -> Account:
        """Create a new email account."""
        # Encrypt passwords
        smtp_encrypted = encrypt_value(smtp_password)
        imap_encrypted = encrypt_value(imap_password) if imap_password else None
        
        account = Account(
            email=email,
            name=name,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_user=smtp_user or email,
            smtp_password_encrypted=smtp_encrypted,
            smtp_use_tls=smtp_use_tls,
            imap_host=imap_host,
            imap_port=imap_port,
            imap_user=email,
            imap_password_encrypted=imap_encrypted,
            daily_limit=daily_limit,
            warmup_enabled=enable_warmup,
            warmup_started_at=datetime.now(timezone.utc) if enable_warmup else None,
            status=AccountStatus.WARMING if enable_warmup else AccountStatus.ACTIVE
        )
        
        self.db.add(account)
        await self.db.commit()
        await self.db.refresh(account)
        return account
    
    async def get(self, account_id: int) -> Optional[Account]:
        """Get account by ID."""
        result = await self.db.execute(
            select(Account).where(Account.id == account_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[Account]:
        """Get account by email."""
        result = await self.db.execute(
            select(Account).where(Account.email == email)
        )
        return result.scalar_one_or_none()
    
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Account]:
        """List all accounts."""
        result = await self.db.execute(
            select(Account)
            .order_by(Account.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def update(
        self, 
        account_id: int, 
        **kwargs
    ) -> Optional[Account]:
        """Update account fields."""
        account = await self.get(account_id)
        if not account:
            return None
        
        # Handle password encryption
        if 'smtp_password' in kwargs:
            kwargs['smtp_password_encrypted'] = encrypt_value(kwargs.pop('smtp_password'))
        if 'imap_password' in kwargs:
            kwargs['imap_password_encrypted'] = encrypt_value(kwargs.pop('imap_password'))
        
        for key, value in kwargs.items():
            if hasattr(account, key):
                setattr(account, key, value)
        
        await self.db.commit()
        await self.db.refresh(account)
        return account
    
    async def delete(self, account_id: int) -> bool:
        """Delete an account."""
        result = await self.db.execute(
            delete(Account).where(Account.id == account_id)
        )
        await self.db.commit()
        return result.rowcount > 0
    
    async def test_smtp(self, account_id: int) -> dict:
        """Test SMTP connection for an account."""
        account = await self.get(account_id)
        if not account:
            return {'success': False, 'error': 'Account not found'}
        
        try:
            smtp_password = decrypt_value(account.smtp_password_encrypted)
            
            smtp = aiosmtplib.SMTP(
                hostname=account.smtp_host,
                port=account.smtp_port,
                use_tls=account.smtp_use_tls,
                start_tls=not account.smtp_use_tls
            )
            
            await smtp.connect()
            await smtp.login(account.smtp_user, smtp_password)
            await smtp.quit()
            
            # Clear any previous error
            if account.last_error:
                account.last_error = None
                await self.db.commit()
            
            return {'success': True, 'message': 'SMTP connection successful'}
            
        except Exception as e:
            error_msg = str(e)
            account.last_error = error_msg
            await self.db.commit()
            return {'success': False, 'error': error_msg}
    
    async def test_imap(self, account_id: int) -> dict:
        """Test IMAP connection for an account."""
        account = await self.get(account_id)
        if not account:
            return {'success': False, 'error': 'Account not found'}
        
        if not account.imap_host or not account.imap_password_encrypted:
            return {'success': False, 'error': 'IMAP not configured'}
        
        try:
            import imaplib
            
            imap_password = decrypt_value(account.imap_password_encrypted)
            
            if account.imap_port == 993:
                mail = imaplib.IMAP4_SSL(account.imap_host, account.imap_port)
            else:
                mail = imaplib.IMAP4(account.imap_host, account.imap_port)
            
            mail.login(account.imap_user or account.email, imap_password)
            mail.logout()
            
            return {'success': True, 'message': 'IMAP connection successful'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def pause(self, account_id: int) -> Optional[Account]:
        """Pause an account."""
        return await self.update(account_id, status=AccountStatus.PAUSED)
    
    async def resume(self, account_id: int) -> Optional[Account]:
        """Resume a paused account."""
        account = await self.get(account_id)
        if not account:
            return None
        
        new_status = AccountStatus.WARMING if account.warmup_enabled else AccountStatus.ACTIVE
        return await self.update(account_id, status=new_status)
    
    async def get_stats(self) -> dict:
        """Get overall account statistics."""
        result = await self.db.execute(
            select(
                func.count(Account.id).label('total'),
                func.sum(case((Account.status == AccountStatus.ACTIVE, 1), else_=0)).label('active'),
                func.sum(case((Account.status == AccountStatus.WARMING, 1), else_=0)).label('warming'),
                func.sum(case((Account.status == AccountStatus.PAUSED, 1), else_=0)).label('paused'),
                func.sum(case((Account.status == AccountStatus.ERROR, 1), else_=0)).label('error'),
                func.sum(Account.sent_today).label('sent_today')
            )
        )
        row = result.one()
        
        return {
            'total': row.total or 0,
            'active': row.active or 0,
            'warming': row.warming or 0,
            'paused': row.paused or 0,
            'error': row.error or 0,
            'sent_today': row.sent_today or 0
        }
