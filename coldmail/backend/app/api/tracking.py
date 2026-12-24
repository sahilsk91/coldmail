"""Tracking endpoints for opens, clicks, and unsubscribes."""
from fastapi import APIRouter, Depends, Request, Response, Query
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..services import TrackingService, TRACKING_PIXEL

router = APIRouter(prefix="/track", tags=["tracking"])


@router.get("/open/{tracking_id}")
async def track_open(
    tracking_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Track email open via pixel."""
    service = TrackingService(db)
    
    await service.record_open(
        tracking_id=tracking_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    
    # Return 1x1 transparent GIF
    return Response(
        content=TRACKING_PIXEL,
        media_type="image/gif",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


@router.get("/click/{tracking_id}")
async def track_click(
    tracking_id: str,
    url: str = Query(...),
    request: Request = None,
    db: AsyncSession = Depends(get_db)
):
    """Track link click and redirect."""
    service = TrackingService(db)
    
    original_url = await service.record_click(
        tracking_id=tracking_id,
        url=url,
        ip_address=request.client.host if request and request.client else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    
    if original_url:
        return RedirectResponse(url=original_url, status_code=302)
    else:
        # Invalid tracking ID - just redirect anyway
        return RedirectResponse(url=url, status_code=302)


@router.get("/unsubscribe/{tracking_id}")
async def show_unsubscribe_page(
    tracking_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Show unsubscribe confirmation page."""
    return HTMLResponse(content=f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Unsubscribe</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
        }}
        .container {{
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            border-radius: 24px;
            padding: 48px;
            text-align: center;
            max-width: 480px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }}
        h1 {{ font-size: 28px; margin-bottom: 16px; }}
        p {{ color: rgba(255, 255, 255, 0.7); margin-bottom: 32px; line-height: 1.6; }}
        .btn {{
            display: inline-block;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 16px 32px;
            border-radius: 12px;
            text-decoration: none;
            font-weight: 600;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 40px rgba(102, 126, 234, 0.4);
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Unsubscribe</h1>
        <p>Are you sure you want to unsubscribe? You will no longer receive emails from this sender.</p>
        <a href="/unsubscribe/{tracking_id}/confirm" class="btn">Confirm Unsubscribe</a>
    </div>
</body>
</html>
""")


@router.get("/unsubscribe/{tracking_id}/confirm")
async def confirm_unsubscribe(
    tracking_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Process unsubscribe confirmation."""
    service = TrackingService(db)
    
    success = await service.process_unsubscribe(
        tracking_id=tracking_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    
    if success:
        return HTMLResponse(content="""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Unsubscribed</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
        }
        .container {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(20px);
            border-radius: 24px;
            padding: 48px;
            text-align: center;
            max-width: 480px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .check {
            width: 80px;
            height: 80px;
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 24px;
            font-size: 40px;
        }
        h1 { font-size: 28px; margin-bottom: 16px; }
        p { color: rgba(255, 255, 255, 0.7); line-height: 1.6; }
    </style>
</head>
<body>
    <div class="container">
        <div class="check">✓</div>
        <h1>Unsubscribed</h1>
        <p>You have been successfully unsubscribed. You will no longer receive emails from this sender.</p>
    </div>
</body>
</html>
""")
    else:
        return HTMLResponse(content="""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Error</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, sans-serif;
            background: #1a1a2e;
            color: #fff;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
        }
        .container { text-align: center; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Error</h1>
        <p>Could not process unsubscribe request. The link may be invalid or expired.</p>
    </div>
</body>
</html>
""", status_code=400)
