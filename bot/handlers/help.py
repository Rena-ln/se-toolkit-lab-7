def handle_help(args: str = "") -> str:
    """Handle /help command."""
    return """Available commands:
/start - Welcome message
/help - Show this help
/health - Check backend status
/labs - List available labs
/scores <lab_id> - Get pass rates for a lab (e.g., /scores lab-04)"""
