#!/usr/bin/env python3
"""SE Toolkit Telegram Bot - Entry point with --test mode."""

import sys
import os
import asyncio

# Add bot directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import load_config
from handlers import (
    handle_start,
    handle_help,
    handle_health,
    handle_labs,
    handle_scores,
)


# Handler registry - maps command names to handler functions
HANDLERS = {
    "/start": handle_start,
    "/help": handle_help,
    "/health": handle_health,
    "/labs": handle_labs,
    "/scores": handle_scores,
}


def run_test_mode(command: str) -> None:
    """Run a command in test mode - print response to stdout."""
    # Parse command and arguments
    parts = command.strip().split(maxsplit=1)
    cmd = parts[0]
    args = parts[1] if len(parts) > 1 else ""

    # Find handler
    handler = HANDLERS.get(cmd)
    if handler is None:
        print(f"Unknown command: {cmd}")
        print(f"Available commands: {', '.join(HANDLERS.keys())}")
        print("Use /help for more information.")
        sys.exit(0)

    # Call handler and print result
    result = handler(args)
    print(result)
    sys.exit(0)


async def run_telegram_mode(config: dict) -> None:
    """Run the bot in Telegram mode."""
    from telegram import Update
    from telegram.ext import (
        Application,
        CommandHandler,
        ContextTypes,
    )

    async def handle_command(
        update: Update, context: ContextTypes.DEFAULT_TYPE, handler_func
    ) -> None:
        """Generic command handler that delegates to our handlers."""
        args = " ".join(context.args) if context.args else ""
        result = handler_func(args)
        await update.message.reply_text(result)

    async def handle_unknown_command(
        update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle unknown commands."""
        await update.message.reply_text(
            f"Unknown command. Available commands: {', '.join(HANDLERS.keys())}\nUse /help for more information."
        )

    # Create application
    application = Application.builder().token(config["BOT_TOKEN"]).build()

    # Register command handlers
    application.add_handler(
        CommandHandler("start", lambda u, c: handle_command(u, c, handle_start))
    )
    application.add_handler(
        CommandHandler("help", lambda u, c: handle_command(u, c, handle_help))
    )
    application.add_handler(
        CommandHandler("health", lambda u, c: handle_command(u, c, handle_health))
    )
    application.add_handler(
        CommandHandler("labs", lambda u, c: handle_command(u, c, handle_labs))
    )
    application.add_handler(
        CommandHandler("scores", lambda u, c: handle_command(u, c, handle_scores))
    )

    # Run bot
    print("Bot is starting...")
    await application.run_polling(allowed_updates=Update.ALL_TYPES)


def main() -> None:
    """Main entry point."""
    # Check for --test mode
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":
        command = " ".join(sys.argv[2:])
        run_test_mode(command)
        return

    # Telegram mode
    config = load_config()

    if not config["BOT_TOKEN"]:
        print("Error: BOT_TOKEN not set in .env.bot.secret")
        sys.exit(1)

    asyncio.run(run_telegram_mode(config))


if __name__ == "__main__":
    main()
