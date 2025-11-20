import discord
from discord.ext import commands
import config
import os

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} bejelentkezve!')
    
    # Load cogs
    for filename in os.listdir('./cogs'):
        if filename.endswith('.py'):
            try:
                await bot.load_extension(f'cogs.{filename[:-3]}')
                print(f'✅ Betöltve: {filename}')
            except Exception as e:
                print(f'❌ Hiba a {filename} betöltésekor: {e}')

    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f'✅ {len(synced)} slash parancs szinkronizálva')
    except Exception as e:
        print(f'❌ Hiba a parancsok szinkronizálásakor: {e}')

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    print(f'Hiba: {error}')

if __name__ == '__main__':
    if not config.DISCORD_BOT_TOKEN:
        print('❌ DISCORD_BOT_TOKEN nincs beállítva!')
        exit(1)
    
    bot.run(config.DISCORD_BOT_TOKEN)

