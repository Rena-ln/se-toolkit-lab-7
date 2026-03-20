import asyncio
from services.lms_api import LMSAPIClient
from config import load_config


async def handle_scores_async(args: str = "") -> str:
    """Handle /scores command - shows per-task pass rates for a lab."""
    if not args:
        return "Usage: /scores <lab_id> (e.g., /scores lab-04). Use /labs to see available labs."
    
    config = load_config()
    client = LMSAPIClient(
        base_url=config["LMS_API_URL"],
        api_key=config["LMS_API_KEY"]
    )
    
    try:
        success, result = await client.get_pass_rates(args)
        if success:
            rates = result
            # Extract lab number from lab_id for display
            lab_display = args.replace("-", " ").title()
            lines = [f"Pass rates for {lab_display}:"]
            for rate in rates:
                task = rate.get("task", "Unknown task")
                avg_score = rate.get("avg_score", 0)
                attempts = rate.get("attempts", 0)
                lines.append(f"- {task}: {avg_score}% ({attempts} attempts)")
            return "\n".join(lines)
        else:
            return f"Error: {result}"
    finally:
        await client.close()


def handle_scores(args: str = "") -> str:
    """Handle /scores command - synchronous wrapper."""
    return asyncio.run(handle_scores_async(args))
