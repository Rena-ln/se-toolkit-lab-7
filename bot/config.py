import os
from dotenv import load_dotenv


def load_config(env_file: str = None) -> dict:
    """Load configuration from environment file."""
    if env_file is None:
        # Try .env.bot.secret in the bot/ directory first, then parent directory
        bot_dir = os.path.dirname(__file__)
        parent_dir = os.path.dirname(bot_dir)

        # Check bot/.env.bot.secret
        local_env = os.path.join(bot_dir, ".env.bot.secret")
        if os.path.exists(local_env):
            env_file = local_env
        else:
            # Fall back to parent/.env.bot.secret
            env_file = os.path.join(parent_dir, ".env.bot.secret")

    load_dotenv(env_file)

    return {
        "BOT_TOKEN": os.getenv("BOT_TOKEN", ""),
        "LMS_API_URL": os.getenv("LMS_API_URL", "http://localhost:42002"),
        "LMS_API_KEY": os.getenv("LMS_API_KEY", ""),
        "LLM_API_KEY": os.getenv("LLM_API_KEY", ""),
        "LLM_API_BASE_URL": os.getenv("LLM_API_BASE_URL", ""),
        "LLM_API_MODEL": os.getenv("LLM_API_MODEL", "coder-model"),
    }
