import asyncio
from services.lms_api import LMSAPIClient
from config import load_config


async def handle_labs_async(args: str = "") -> str:
    """Handle /labs command - lists available labs."""
    config = load_config()
    client = LMSAPIClient(
        base_url=config["LMS_API_URL"],
        api_key=config["LMS_API_KEY"]
    )
    
    try:
        success, result = await client.get_labs()
        if success:
            labs = result
            if not labs:
                return "No labs available."
            
            lines = ["Available labs:"]
            for lab in labs:
                title = lab.get("title", "Unknown")
                lines.append(f"- {title}")
            return "\n".join(lines)
        else:
            return f"Error fetching labs: {result}"
    finally:
        await client.close()


def handle_labs(args: str = "") -> str:
    """Handle /labs command - synchronous wrapper."""
    return asyncio.run(handle_labs_async(args))
