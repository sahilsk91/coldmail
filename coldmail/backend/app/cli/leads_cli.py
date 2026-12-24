"""
🔥 GREY HAT LEAD HUNTER CLI
"""
import asyncio
import csv
from datetime import datetime
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(help="Grey Hat Lead Scraper")
console = Console()


@app.command()
def hunt(
    keyword: str = typer.Argument(..., help="Target keyword to hunt for"),
    max_results: int = typer.Option(20, "--max", "-m", help="Maximum leads to find"),
    max_dorks: int = typer.Option(10, "--dorks", "-d", help="Number of dorks to run"),
    output: str = typer.Option(None, "--output", "-o", help="Output CSV filename"),
    proxy: str = typer.Option(None, "--proxy", "-p", help="Proxy URL (socks5://...)"),
    use_tor: bool = typer.Option(False, "--tor", "-t", help="Use Tor network (must be running)")
):
    """
    Hunt for leads using grey hat dorking techniques.
    
    Examples:
        python leads_cli.py hunt "SaaS Founders NYC" --max 50
        python leads_cli.py hunt "Crypto Investors" --dorks 20 -o leads.csv
        python leads_cli.py hunt "Plumbers Miami" --proxy socks5://127.0.0.1:9050
    """
    from app.services.lead_scraper import GreyHatScraper
    
    console.print(f"\n[bold red]🎯 GREY HAT LEAD HUNTER[/bold red]")
    console.print(f"[dim]Target: {keyword}[/dim]\n")
    
    async def run():
        scraper = GreyHatScraper(proxy=proxy, use_tor=use_tor)
        try:
            results = await scraper.hunt(keyword, max_results, max_dorks)
            return results
        finally:
            await scraper.close()
    
    try:
        results = asyncio.run(run())
        
        if not results:
            console.print("\n[yellow]⚠️  No leads found. Try different keywords or more dorks.[/yellow]")
            return
        
        # Display results table
        table = Table(title=f"🏆 Leads Found: {len(results)}")
        table.add_column("#", style="dim", width=4)
        table.add_column("Source", style="cyan", max_width=30)
        table.add_column("Emails", style="green", max_width=40)
        table.add_column("Phones", style="yellow", max_width=20)
        table.add_column("Social", style="magenta", max_width=20)
        
        for i, lead in enumerate(results, 1):
            emails = "\n".join(lead.emails[:3]) if lead.emails else "-"
            phones = "\n".join(lead.phones[:2]) if lead.phones else "-"
            social = ", ".join(lead.social_links.keys()) if lead.social_links else "-"
            source = lead.source_url[:30] + "..." if len(lead.source_url) > 30 else lead.source_url
            
            table.add_row(str(i), source, emails, phones, social)
        
        console.print(table)
        
        # Save to CSV
        filename = output or f"leads_{keyword.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Source URL", "Title", "Emails", "Phones", "LinkedIn", "Twitter", "Names", "Context"])
            for lead in results:
                writer.writerow([
                    lead.source_url,
                    lead.title,
                    "; ".join(lead.emails),
                    "; ".join(lead.phones),
                    lead.social_links.get('linkedin', ''),
                    lead.social_links.get('twitter', ''),
                    "; ".join(lead.names),
                    lead.context[:200]
                ])
        
        console.print(f"\n[bold green]💾 Saved {len(results)} leads to: {filename}[/bold green]")
        
        # Stats
        total_emails = sum(len(l.emails) for l in results)
        total_phones = sum(len(l.phones) for l in results)
        console.print(f"[dim]📧 Total Emails: {total_emails} | 📞 Total Phones: {total_phones}[/dim]\n")
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(code=1)


@app.command()
def test():
    """Quick test to verify the scraper is working."""
    from app.services.lead_scraper import GreyHatScraper
    
    console.print("[bold]Testing scraper engines...[/bold]\n")
    
    async def run():
        scraper = GreyHatScraper()
        try:
            # Test each engine
            console.print("Testing Bing...")
            bing = await scraper.search_bing("test", 5)
            console.print(f"  Bing: {len(bing)} results")
            
            console.print("Testing Brave...")
            brave = await scraper.search_brave("test", 5)
            console.print(f"  Brave: {len(brave)} results")
            
            console.print("Testing DDG...")
            ddg = await scraper.search_ddg("test", 5)
            console.print(f"  DDG: {len(ddg)} results")
            
            console.print("Testing Startpage...")
            sp = await scraper.search_startpage("test", 5)
            console.print(f"  Startpage: {len(sp)} results")
            
            return bing or brave or ddg or sp
        finally:
            await scraper.close()
    
    results = asyncio.run(run())
    
    if results:
        console.print("\n[green]✅ At least one engine is working![/green]")
    else:
        console.print("\n[red]❌ All engines blocked. Consider using a proxy.[/red]")


@app.command("scrape-url")
def scrape_url(
    url: str = typer.Argument(..., help="URL to scrape for leads"),
):
    """
    Directly scrape a single URL for emails, phones, and social links.
    
    Example:
        python leads_cli.py scrape-url "https://yelp.com/biz/plumbers-miami"
    """
    from app.services.lead_scraper import GreyHatScraper
    
    console.print(f"\n[bold cyan]⛏️  Scraping: {url}[/bold cyan]\n")
    
    async def run():
        scraper = GreyHatScraper()
        try:
            lead = await scraper.scrape_page(url)
            return lead
        finally:
            await scraper.close()
    
    try:
        lead = asyncio.run(run())
        
        console.print(f"[bold]Title:[/bold] {lead.title}")
        console.print(f"[bold green]Emails:[/bold green] {', '.join(lead.emails) if lead.emails else 'None'}")
        console.print(f"[bold yellow]Phones:[/bold yellow] {', '.join(lead.phones) if lead.phones else 'None'}")
        console.print(f"[bold magenta]Social:[/bold magenta] {lead.social_links if lead.social_links else 'None'}")
        console.print(f"[bold blue]Names:[/bold blue] {', '.join(lead.names[:5]) if lead.names else 'None'}")
        console.print(f"\n[dim]Context: {lead.context[:200]}...[/dim]")
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


if __name__ == "__main__":
    app()
