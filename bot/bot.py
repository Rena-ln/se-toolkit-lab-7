#!/usr/bin/env python3
"""SE Toolkit Telegram Bot - Entry point with --test mode."""

import sys
import os
import asyncio
import json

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
from services.lms_api import LMSAPIClient
from services.llm_client import LLMClient
from handlers.intent_router import IntentRouter


# Handler registry - maps command names to handler functions
HANDLERS = {
    "/start": handle_start,
    "/help": handle_help,
    "/health": handle_health,
    "/labs": handle_labs,
    "/scores": handle_scores,
}


def run_test_mode(command: str, config: dict) -> None:
    """Run a command in test mode - print response to stdout."""
    # Check if this is a natural language query (not a slash command)
    if not command.strip().startswith("/"):
        # Use intent router for natural language queries
        async def run_intent():
            lms_client = LMSAPIClient(config["LMS_API_URL"], config["LMS_API_KEY"])
            llm_client = LLMClient(
                config["LLM_API_KEY"],
                config["LLM_API_BASE_URL"],
                config["LLM_API_MODEL"],
            )
            router = IntentRouter(lms_client, llm_client)
            try:
                result = await router.route(command)
                print(result)
            finally:
                await lms_client.close()
                await llm_client.close()

        asyncio.run(run_intent())
        sys.exit(0)

    # Parse command and arguments for slash commands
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
    from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import (
        Application,
        CommandHandler,
        MessageHandler,
        CallbackQueryHandler,
        ContextTypes,
        filters,
    )

    # Initialize LLM clients for intent routing
    lms_client = LMSAPIClient(config["LMS_API_URL"], config["LMS_API_KEY"])
    llm_client = LLMClient(
        config["LLM_API_KEY"],
        config["LLM_API_BASE_URL"],
        config["LLM_API_MODEL"],
    )
    intent_router = IntentRouter(lms_client, llm_client)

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

    async def handle_text_message(
        update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle natural language messages using LLM intent routing."""
        user_message = update.message.text

        # Show typing indicator
        await update.message.chat.send_action(action="typing")

        try:
            result = await intent_router.route(user_message)
            await update.message.reply_text(result)
        except Exception as e:
            await update.message.reply_text(f"Error processing your request: {str(e)}")

    # Inline keyboard buttons for common actions
    def get_main_keyboard() -> InlineKeyboardMarkup:
        """Get main inline keyboard with common actions."""
        keyboard = [
            [
                InlineKeyboardButton("📚 Available Labs", callback_data="labs"),
                InlineKeyboardButton("💚 Health Check", callback_data="health"),
            ],
            [
                InlineKeyboardButton("📊 Scores Lab 04", callback_data="scores_lab-04"),
                InlineKeyboardButton("🏆 Top Learners", callback_data="top_learners"),
            ],
            [
                InlineKeyboardButton("❓ Help", callback_data="help"),
            ],
        ]
        return InlineKeyboardMarkup(keyboard)

    async def handle_callback(
        update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle inline keyboard button callbacks."""
        query = update.callback_query
        await query.answer()

        data = query.data

        if data == "labs":
            result = handle_labs("")
        elif data == "health":
            result = handle_health("")
        elif data == "help":
            result = handle_help("")
        elif data == "scores_lab-04":
            result = handle_scores("lab-04")
        elif data == "top_learners":
            # Use intent router for this query
            result = await intent_router.route("who are the top 5 students in lab 04?")
        else:
            result = "Unknown action."

        await query.edit_message_text(result)

    async def handle_start_with_keyboard(
        update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Handle /start command with inline keyboard."""
        result = handle_start("")
        await update.message.reply_text(result, reply_markup=get_main_keyboard())

    # Create application
    application = Application.builder().token(config["BOT_TOKEN"]).build()

    # Register command handlers
    application.add_handler(CommandHandler("start", handle_start_with_keyboard))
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

    # Register text message handler for natural language queries
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message)
    )

    # Register callback handler for inline keyboard
    application.add_handler(CallbackQueryHandler(handle_callback))

    # Run bot
    print("Bot is starting...")
    await application.run_polling(allowed_updates=Update.ALL_TYPES)


def main() -> None:
    """Main entry point."""
    # Check for --test mode
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":
        command = " ".join(sys.argv[2:])
        config = load_config()
        run_test_mode(command, config)
        return

    # Telegram mode
    config = load_config()

    if not config["BOT_TOKEN"]:
        print("Error: BOT_TOKEN not set in .env.bot.secret")
        sys.exit(1)

    asyncio.run(run_telegram_mode(config))


if __name__ == "__main__":
    main()
