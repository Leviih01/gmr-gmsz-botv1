import os
from dotenv import load_dotenv

load_dotenv()

# Discord
DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
DISCORD_GUILD_ID = int(os.getenv('DISCORD_GUILD_ID', 0))
DISCORD_MENTOS_ROLE_ID = int(os.getenv('DISCORD_MENTOS_ROLE_ID', 0))
DISCORD_SZOLGALATBAN_ROLE_ID = int(os.getenv('DISCORD_SZOLGALATBAN_ROLE_ID', 0))

# Database
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'gmsz_db')
}

