"""Email verification service using MX lookup and SMTP check.

Provides multi-level email verification:
1. Syntax validation
2. MX record lookup (domain has mail server)
3. SMTP verification (catch-all detection, mailbox exists)

No external API required - uses DNS and SMTP directly.
"""
import re
import dns.resolver
import asyncio
import aiosmtplib
from typing import Optional, Tuple
from enum import Enum
from dataclasses import dataclass
from datetime import datetime


class EmailStatus(str, Enum):
    VALID = "valid"           # Email exists and can receive mail
    INVALID = "invalid"       # Email definitely doesn't exist
    RISKY = "risky"           # Catch-all domain, can't confirm
    UNKNOWN = "unknown"       # Couldn't verify (timeout, etc)
    DISPOSABLE = "disposable" # Disposable email domain


@dataclass
class VerificationResult:
    email: str
    status: EmailStatus
    reason: str
    mx_records: list = None
    is_catch_all: bool = False
    verified_at: datetime = None
    
    def __post_init__(self):
        self.verified_at = self.verified_at or datetime.utcnow()


# Common disposable email domains
DISPOSABLE_DOMAINS = {
    'tempmail.com', 'throwaway.email', 'guerrillamail.com', 'mailinator.com',
    'temp-mail.org', '10minutemail.com', 'fakeinbox.com', 'sharklasers.com',
    'grr.la', 'yopmail.com', 'maildrop.cc', 'discard.email', 'getnada.com',
    'tempail.com', 'mohmal.com', 'mailnesia.com', 'mintemail.com',
    'tempinbox.com', 'trashmail.com', 'mailcatch.com', 'emailondeck.com'
}


class EmailVerifier:
    """Verify email addresses without external API."""
    
    def __init__(self, timeout: float = 10.0, verify_smtp: bool = True):
        """
        Args:
            timeout: DNS/SMTP timeout in seconds
            verify_smtp: Whether to do SMTP verification (slower but more accurate)
        """
        self.timeout = timeout
        self.verify_smtp = verify_smtp
    
    def _validate_syntax(self, email: str) -> Tuple[bool, str]:
        """Validate email syntax."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "Invalid email syntax"
        return True, "Valid syntax"
    
    def _get_domain(self, email: str) -> str:
        """Extract domain from email."""
        return email.split('@')[1].lower()
    
    def _is_disposable(self, domain: str) -> bool:
        """Check if domain is a known disposable email provider."""
        return domain in DISPOSABLE_DOMAINS
    
    async def _get_mx_records(self, domain: str) -> list:
        """Get MX records for domain."""
        try:
            loop = asyncio.get_event_loop()
            # Run DNS query in thread pool
            answers = await asyncio.wait_for(
                loop.run_in_executor(None, lambda: dns.resolver.resolve(domain, 'MX')),
                timeout=self.timeout
            )
            # Sort by priority (lower is better)
            mx_records = sorted(
                [(r.preference, str(r.exchange).rstrip('.')) for r in answers],
                key=lambda x: x[0]
            )
            return [mx[1] for mx in mx_records]
        except dns.resolver.NXDOMAIN:
            return []
        except dns.resolver.NoAnswer:
            return []
        except dns.resolver.Timeout:
            return []
        except Exception:
            return []
    
    async def _verify_smtp(self, email: str, mx_host: str) -> Tuple[bool, str, bool]:
        """
        Verify email via SMTP.
        
        Returns:
            (is_valid, reason, is_catch_all)
        """
        try:
            # Connect to MX server
            smtp = aiosmtplib.SMTP(hostname=mx_host, port=25, timeout=self.timeout)
            await smtp.connect()
            
            # Say hello
            await smtp.ehlo()
            
            # Set sender (use a fake but valid-looking address)
            code, _ = await smtp.execute_command(b"MAIL FROM:<verify@coldmail.io>")
            if code >= 500:
                await smtp.quit()
                return False, "Server rejected sender", False
            
            # Check recipient (the actual verification)
            code, message = await smtp.execute_command(f"RCPT TO:<{email}>")
            
            # Also check catch-all by testing a random address
            random_email = f"verify-{datetime.utcnow().timestamp()}@{self._get_domain(email)}"
            catch_code, _ = await smtp.execute_command(f"RCPT TO:<{random_email}>")
            is_catch_all = catch_code < 500
            
            await smtp.quit()
            
            if code == 250:
                if is_catch_all:
                    return True, "Accepted (catch-all domain)", True
                return True, "Mailbox exists", False
            elif code == 550:
                return False, "Mailbox does not exist", False
            elif code == 552:
                return False, "Mailbox full", False
            else:
                return False, f"Server response: {code}", False
                
        except aiosmtplib.SMTPConnectError:
            return False, "Could not connect to mail server", False
        except asyncio.TimeoutError:
            return False, "SMTP timeout", False
        except Exception as e:
            return False, f"SMTP error: {str(e)}", False
    
    async def verify(self, email: str) -> VerificationResult:
        """
        Verify an email address.
        
        Returns:
            VerificationResult with status and details
        """
        email = email.strip().lower()
        
        # Step 1: Syntax check
        valid, reason = self._validate_syntax(email)
        if not valid:
            return VerificationResult(
                email=email,
                status=EmailStatus.INVALID,
                reason=reason
            )
        
        domain = self._get_domain(email)
        
        # Step 2: Disposable check
        if self._is_disposable(domain):
            return VerificationResult(
                email=email,
                status=EmailStatus.DISPOSABLE,
                reason="Disposable email domain"
            )
        
        # Step 3: MX lookup
        mx_records = await self._get_mx_records(domain)
        if not mx_records:
            return VerificationResult(
                email=email,
                status=EmailStatus.INVALID,
                reason="Domain has no MX records",
                mx_records=[]
            )
        
        # Step 4: SMTP verification (optional)
        if self.verify_smtp:
            # Try first 2 MX servers
            for mx_host in mx_records[:2]:
                is_valid, reason, is_catch_all = await self._verify_smtp(email, mx_host)
                
                if is_valid:
                    status = EmailStatus.RISKY if is_catch_all else EmailStatus.VALID
                    return VerificationResult(
                        email=email,
                        status=status,
                        reason=reason,
                        mx_records=mx_records,
                        is_catch_all=is_catch_all
                    )
                elif "does not exist" in reason:
                    return VerificationResult(
                        email=email,
                        status=EmailStatus.INVALID,
                        reason=reason,
                        mx_records=mx_records
                    )
            
            # All MX servers failed or inconclusive
            return VerificationResult(
                email=email,
                status=EmailStatus.UNKNOWN,
                reason="Could not verify mailbox",
                mx_records=mx_records
            )
        
        # Without SMTP verification, assume valid if MX exists
        return VerificationResult(
            email=email,
            status=EmailStatus.VALID,
            reason="Domain has valid MX records",
            mx_records=mx_records
        )
    
    async def verify_batch(self, emails: list, concurrency: int = 10) -> list:
        """
        Verify multiple emails concurrently.
        
        Args:
            emails: List of email addresses
            concurrency: Max concurrent verifications
        
        Returns:
            List of VerificationResult
        """
        semaphore = asyncio.Semaphore(concurrency)
        
        async def limited_verify(email):
            async with semaphore:
                return await self.verify(email)
        
        tasks = [limited_verify(email) for email in emails]
        return await asyncio.gather(*tasks)


# Convenience function for quick verification
async def verify_email(email: str, smtp_check: bool = False) -> VerificationResult:
    """
    Quick email verification.
    
    Args:
        email: Email address to verify
        smtp_check: Whether to do SMTP verification (slower)
    
    Returns:
        VerificationResult
    """
    verifier = EmailVerifier(verify_smtp=smtp_check)
    return await verifier.verify(email)
