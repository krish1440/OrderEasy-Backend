import asyncio
import os
import httpx
from app.core.logger import get_logger

logger = get_logger(__name__)

DEFAULT_TARGET_URL = "https://ordereasy-backend-fwl1.onrender.com/"
DEFAULT_INTERVAL_SECONDS = 14 * 60  # 14 minutes (840 seconds)


async def self_ping_task(target_url: str = None, interval_seconds: int = None):
    """
    Background worker loop that periodically sends a GET ping to the target URL
    to keep the Render web service active and prevent cold starts.
    """
    if not target_url:
        target_url = os.getenv("BACKEND_URL", DEFAULT_TARGET_URL)

    if not target_url.endswith("/"):
        target_url += "/"

    if interval_seconds is None:
        try:
            interval_seconds = int(os.getenv("PING_INTERVAL_SECONDS", str(DEFAULT_INTERVAL_SECONDS)))
        except ValueError:
            interval_seconds = DEFAULT_INTERVAL_SECONDS

    logger.info(f"Self-ping scheduler initialized. Target: {target_url} (Interval: {interval_seconds}s)")

    # Async HTTP client with standard timeout
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        while True:
            try:
                await asyncio.sleep(interval_seconds)
                logger.info(f"[Scheduler] Sending keep-alive self-ping to {target_url}...")
                response = await client.get(target_url)
                if response.status_code == 200:
                    logger.info(f"[Scheduler] Keep-alive ping successful (Status: {response.status_code})")
                else:
                    logger.warning(f"[Scheduler] Keep-alive ping returned status {response.status_code}")
            except asyncio.CancelledError:
                logger.info("[Scheduler] Self-ping task stopped.")
                break
            except Exception as e:
                logger.warning(f"[Scheduler] Self-ping failed due to error: {e}")
