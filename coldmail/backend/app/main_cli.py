"""CLI interface for ColdMail."""
import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

# Initialize
app = typer.Typer(
    name="coldmail",
    help="🚀 ColdMail - Cold email outreach system",
    add_completion=False
)
console = Console()

# Sub-apps
account_app = typer.Typer(help="Manage email accounts")
campaign_app = typer.Typer(help="Manage campaigns")
sequence_app = typer.Typer(help="Manage email sequences")
contact_app = typer.Typer(help="Manage contacts")

app.add_typer(account_app, name="account")
app.add_typer(campaign_app, name="campaign")
app.add_typer(sequence_app, name="sequence")
app.add_typer(contact_app, name="contact")

# Lead scraping subcommand
try:
    from .cli.leads_cli import app as leads_app
    app.add_typer(leads_app, name="leads", help="Grey hat lead scraping")
except ImportError:
    pass  # leads_cli not available


def get_async_session():
    """Get async database session."""
    from app.core.database import async_session
    return async_session()


def run_async(coro):
    """Run async coroutine."""
    return asyncio.run(coro)


# === ACCOUNT COMMANDS ===

@account_app.command("add")
def account_add(
    email: str = typer.Option(..., "--email", "-e", help="Email address"),
    smtp_host: str = typer.Option(..., "--smtp", help="SMTP host"),
    password: str = typer.Option(..., "--password", "-p", help="SMTP password", hide_input=True),
    smtp_port: int = typer.Option(587, "--port", help="SMTP port"),
    imap_host: str = typer.Option(None, "--imap", help="IMAP host for reply detection"),
    daily_limit: int = typer.Option(40, "--limit", help="Daily send limit"),
    warmup: bool = typer.Option(False, "--warmup", help="Enable warmup mode")
):
    """Add a new email account."""
    async def _add():
        async with get_async_session() as db:
            from app.services import AccountService
            service = AccountService(db)
            
            # Check if exists
            existing = await service.get_by_email(email)
            if existing:
                console.print(f"[red]✗ Account {email} already exists[/red]")
                raise typer.Exit(1)
            
            account = await service.create(
                email=email,
                smtp_host=smtp_host,
                smtp_password=password,
                smtp_port=smtp_port,
                imap_host=imap_host,
                imap_password=password if imap_host else None,
                daily_limit=daily_limit,
                enable_warmup=warmup
            )
            
            console.print(f"[green]✓ Added account {email} (ID: {account.id})[/green]")
            if warmup:
                console.print(f"[yellow]  ⚡ Warmup enabled - starting at 5 emails/day[/yellow]")
    
    run_async(_add())


@account_app.command("list")
def account_list():
    """List all email accounts."""
    async def _list():
        async with get_async_session() as db:
            from app.services import AccountService
            service = AccountService(db)
            accounts = await service.list_all()
            
            if not accounts:
                console.print("[yellow]No accounts found[/yellow]")
                return
            
            table = Table(title="📧 Email Accounts")
            table.add_column("ID", style="cyan")
            table.add_column("Email")
            table.add_column("Status")
            table.add_column("Sent Today")
            table.add_column("Limit")
            table.add_column("Warmup Day")
            
            for acc in accounts:
                status_color = {
                    "active": "green",
                    "warming": "yellow",
                    "paused": "dim",
                    "error": "red"
                }.get(acc.status.value, "white")
                
                table.add_row(
                    str(acc.id),
                    acc.email,
                    f"[{status_color}]{acc.status.value}[/{status_color}]",
                    str(acc.sent_today),
                    str(acc.daily_limit if not acc.warmup_enabled else acc.effective_daily_limit),
                    str(acc.warmup_day) if acc.warmup_enabled else "-"
                )
            
            console.print(table)
    
    run_async(_list())


@account_app.command("test")
def account_test(
    account_id: int = typer.Argument(..., help="Account ID to test")
):
    """Test SMTP connection for an account."""
    async def _test():
        async with get_async_session() as db:
            from app.services import AccountService
            service = AccountService(db)
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                progress.add_task(description="Testing SMTP connection...", total=None)
                result = await service.test_smtp(account_id)
            
            if result['success']:
                console.print(f"[green]✓ SMTP connection successful[/green]")
            else:
                console.print(f"[red]✗ SMTP failed: {result['error']}[/red]")
    
    run_async(_test())


# === CAMPAIGN COMMANDS ===

@campaign_app.command("create")
def campaign_create(
    name: str = typer.Option(..., "--name", "-n", help="Campaign name")
):
    """Create a new campaign."""
    async def _create():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            campaign = await service.create(name=name)
            console.print(f"[green]✓ Created campaign '{name}' (ID: {campaign.id})[/green]")
    
    run_async(_create())


@campaign_app.command("list")
def campaign_list():
    """List all campaigns."""
    async def _list():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            campaigns = await service.list_all()
            
            if not campaigns:
                console.print("[yellow]No campaigns found[/yellow]")
                return
            
            table = Table(title="📬 Campaigns")
            table.add_column("ID", style="cyan")
            table.add_column("Name")
            table.add_column("Status")
            table.add_column("Steps")
            table.add_column("Sent")
            table.add_column("Opened")
            table.add_column("Replied")
            
            for c in campaigns:
                status_color = {
                    "draft": "dim",
                    "active": "green",
                    "paused": "yellow",
                    "completed": "blue"
                }.get(c.status.value, "white")
                
                table.add_row(
                    str(c.id),
                    c.name,
                    f"[{status_color}]{c.status.value}[/{status_color}]",
                    str(len(c.steps)),
                    str(c.total_sent),
                    str(c.total_opened),
                    str(c.total_replied)
                )
            
            console.print(table)
    
    run_async(_list())


@campaign_app.command("start")
def campaign_start(
    campaign_id: int = typer.Argument(..., help="Campaign ID")
):
    """Start a campaign."""
    async def _start():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            try:
                campaign = await service.start(campaign_id)
                if campaign:
                    console.print(f"[green]✓ Started campaign '{campaign.name}'[/green]")
                else:
                    console.print("[red]✗ Campaign not found[/red]")
            except ValueError as e:
                console.print(f"[red]✗ {str(e)}[/red]")
    
    run_async(_start())


@campaign_app.command("pause")
def campaign_pause(
    campaign_id: int = typer.Argument(..., help="Campaign ID")
):
    """Pause a campaign."""
    async def _pause():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            campaign = await service.pause(campaign_id)
            if campaign:
                console.print(f"[yellow]⏸ Paused campaign '{campaign.name}'[/yellow]")
            else:
                console.print("[red]✗ Campaign not found[/red]")
    
    run_async(_pause())


@campaign_app.command("stats")
def campaign_stats(
    campaign_id: int = typer.Argument(..., help="Campaign ID")
):
    """Show campaign statistics."""
    async def _stats():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            stats = await service.get_stats(campaign_id)
            
            if not stats:
                console.print("[red]✗ Campaign not found[/red]")
                return
            
            panel = Panel(
                f"""[bold]{stats['name']}[/bold] ({stats['status']})

📊 Enrollments:
  • Total: {stats['enrollments']['total']}
  • Pending: {stats['enrollments']['pending']}
  • In Progress: {stats['enrollments']['in_progress']}
  • Completed: {stats['enrollments']['completed']}
  • Replied: {stats['enrollments']['replied']}
  • Bounced: {stats['enrollments']['bounced']}

📧 Emails:
  • Sent: {stats['emails']['sent']}
  • Opened: {stats['emails']['opened']} ({stats['rates']['open_rate']}%)
  • Clicked: {stats['emails']['clicked']} ({stats['rates']['click_rate']}%)
  • Replied: {stats['emails']['replied']} ({stats['rates']['reply_rate']}%)
  • Bounced: {stats['emails']['bounced']} ({stats['rates']['bounce_rate']}%)""",
                title="📬 Campaign Stats",
                border_style="blue"
            )
            console.print(panel)
    
    run_async(_stats())


# === SEQUENCE COMMANDS ===

@sequence_app.command("add")
def sequence_add(
    campaign_id: int = typer.Argument(..., help="Campaign ID"),
    step: int = typer.Option(..., "--step", help="Step number (1, 2, 3...)"),
    delay: int = typer.Option(0, "--delay", help="Days to wait after previous step"),
    subject: str = typer.Option(..., "--subject", "-s", help="Email subject"),
    body_file: Path = typer.Option(..., "--body-file", "-f", help="Path to email body file")
):
    """Add a step to campaign sequence."""
    if not body_file.exists():
        console.print(f"[red]✗ File not found: {body_file}[/red]")
        raise typer.Exit(1)
    
    body = body_file.read_text()
    
    async def _add():
        async with get_async_session() as db:
            from app.services import CampaignService
            service = CampaignService(db)
            
            seq_step = await service.add_step(
                campaign_id=campaign_id,
                step_order=step,
                delay_days=delay,
                subject=subject,
                body=body
            )
            
            console.print(f"[green]✓ Added step {step} to campaign {campaign_id}[/green]")
            console.print(f"  Subject: {subject}")
            console.print(f"  Delay: {delay} days")
    
    run_async(_add())


# === CONTACT COMMANDS ===

@contact_app.command("import")
def contact_import(
    campaign_id: int = typer.Argument(..., help="Campaign ID to enroll contacts in"),
    csv_file: Path = typer.Argument(..., help="Path to CSV file"),
    email_col: str = typer.Option("email", "--email-col", help="Email column name"),
    name_col: str = typer.Option("first_name", "--name-col", help="Name column name")
):
    """Import contacts from CSV and enroll in campaign."""
    if not csv_file.exists():
        console.print(f"[red]✗ File not found: {csv_file}[/red]")
        raise typer.Exit(1)
    
    csv_content = csv_file.read_text()
    
    async def _import():
        async with get_async_session() as db:
            from app.services import ContactService
            service = ContactService(db)
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                progress.add_task(description="Importing contacts...", total=None)
                
                result = await service.import_csv(
                    campaign_id=campaign_id,
                    csv_content=csv_content,
                    column_mapping={
                        'email': email_col,
                        'first_name': name_col
                    }
                )
            
            console.print(f"[green]✓ Import complete[/green]")
            console.print(f"  • Total rows: {result['total_rows']}")
            console.print(f"  • Created: {result['created']}")
            console.print(f"  • Existing: {result['existing']}")
            console.print(f"  • Enrolled: {result['enrolled']}")
            console.print(f"  • Skipped: {result['skipped']}")
            
            if result['errors']:
                console.print(f"[yellow]  ⚠ Errors:[/yellow]")
                for err in result['errors'][:5]:
                    console.print(f"    - {err}")
    
    run_async(_import())


# === DAEMON COMMAND ===

@app.command("run")
def run_daemon():
    """Run the email sending daemon."""
    console.print(Panel(
        "[bold blue]🚀 ColdMail Daemon[/bold blue]\n\n"
        "Processing email queue and checking replies...\n"
        "Press Ctrl+C to stop.",
        border_style="blue"
    ))
    
    async def _run():
        from app.core.database import init_db, async_session
        from app.services import SendScheduler, ReplyDetector
        
        await init_db()
        
        while True:
            try:
                async with async_session() as db:
                    # Process email queue
                    scheduler = SendScheduler(db)
                    send_stats = await scheduler.process_queue()
                    
                    if send_stats['sent'] > 0:
                        console.print(f"[green]📧 Sent {send_stats['sent']} emails[/green]")
                    if send_stats['errors'] > 0:
                        console.print(f"[red]❌ {send_stats['errors']} errors[/red]")
                
                async with async_session() as db:
                    # Check replies
                    detector = ReplyDetector(db)
                    reply_stats = await detector.check_all_accounts()
                    
                    if reply_stats['replies_found'] > 0:
                        console.print(f"[cyan]💬 Found {reply_stats['replies_found']} replies[/cyan]")
                
                await asyncio.sleep(60)  # Check every minute
                
            except KeyboardInterrupt:
                console.print("\n[yellow]👋 Shutting down...[/yellow]")
                break
            except Exception as e:
                error_count = getattr(run, 'error_count', 0) + 1
                run.error_count = error_count
                console.print(f"[red]Error ({error_count}/10): {str(e)}[/red]")
                if error_count >= 10:
                    console.print("[red]❌ Too many errors, shutting down.[/red]")
                    break
                # Exponential backoff: 60s, 120s, 240s... max 30min
                wait_time = min(60 * (2 ** (error_count - 1)), 1800)
                console.print(f"[dim]Retrying in {wait_time}s...[/dim]")
                await asyncio.sleep(wait_time)
    
    run_async(_run())


@app.command("init")
def init_db_cmd():
    """Initialize the database."""
    async def _init():
        from app.core.database import init_db
        from app.core.security import generate_encryption_key
        
        await init_db()
        console.print("[green]✓ Database initialized[/green]")
        
        # Generate encryption key if needed
        key = generate_encryption_key()
        console.print(f"\n[yellow]⚠ Add this to your .env file:[/yellow]")
        console.print(f"ENCRYPTION_KEY={key}")
    
    run_async(_init())


@app.callback()
def main():
    """
    🚀 ColdMail - Cold email outreach system
    
    Self-hosted Instantly.ai clone for sending cold emails at scale.
    """
    pass


if __name__ == "__main__":
    app()
