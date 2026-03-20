import asyncio
from services.lms_api import LMSAPIClient
from config import load_config


async def handle_health_async(args: str = "") -> str:
    """Handle /health command - checks backend status."""
    config = load_config()
    client = LMSAPIClient(
        base_url=config["LMS_API_URL"],
        api_key=config["LMS_API_KEY"]
    )
    
    try:
        is_healthy, message = await client.health_check()
        return message
    finally:
        await client.close()


def handle_health(args: str = "") -> str:
    """Handle /health command - synchronous wrapper."""
    return asyncio.run(handle_health_async(args))
