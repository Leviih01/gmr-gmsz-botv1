import discord
from discord.ext import commands
from discord import app_commands
import mysql.connector
from datetime import datetime
import config

class SalesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_db_connection(self):
        return mysql.connector.connect(**config.DB_CONFIG)

    @app_commands.command(name="kotszer", description="Kötszer eladás rögzítése")
    @app_commands.describe(
        nev="A beteg neve",
        mennyiseg="Az eladott mennyiség",
        osszeg="Az eladás összege (Ft)"
    )
    async def kotszer(
        self,
        interaction: discord.Interaction,
        nev: str,
        mennyiseg: int,
        osszeg: float
    ):
        """Record a medical supply sale"""
        try:
            # Check if user has Mentős role
            guild = interaction.guild
            member = interaction.user
            mentos_role = guild.get_role(config.DISCORD_MENTOS_ROLE_ID)

            if not mentos_role or mentos_role not in member.roles:
                await interaction.response.send_message(
                    "❌ Nincs jogosultságod ehhez a parancshoz. A **Mentős** rang szükséges.",
                    ephemeral=True
                )
                return

            db = mysql.connector.connect(**config.DB_CONFIG)
            cursor = db.cursor()

            # Get user from database
            cursor.execute(
                "SELECT id FROM users WHERE discord_id = %s",
                (str(member.id),)
            )
            user_result = cursor.fetchone()

            if not user_result:
                await interaction.response.send_message(
                    "❌ Nem található fiók a rendszerben. Kérlek regisztrálj a weboldalon!",
                    ephemeral=True
                )
                cursor.close()
                db.close()
                return

            user_id = user_result[0]

            # Validate inputs
            if mennyiseg <= 0:
                await interaction.response.send_message(
                    "❌ A mennyiségnek pozitív számnak kell lennie!",
                    ephemeral=True
                )
                cursor.close()
                db.close()
                return

            if osszeg <= 0:
                await interaction.response.send_message(
                    "❌ Az összegnek pozitív számnak kell lennie!",
                    ephemeral=True
                )
                cursor.close()
                db.close()
                return

            # Insert sales log
            cursor.execute(
                "INSERT INTO sales_logs (user_id, patient_name, amount, total_price) VALUES (%s, %s, %s, %s)",
                (user_id, nev, mennyiseg, osszeg)
            )

            # Update user total_sales
            cursor.execute(
                "UPDATE users SET total_sales = total_sales + %s WHERE id = %s",
                (osszeg, user_id)
            )

            db.commit()

            # Optional: Log notification if LOG_CHANNEL_ID is configured
            if hasattr(config, 'DISCORD_LOG_CHANNEL_ID') and config.DISCORD_LOG_CHANNEL_ID:
                log_channel = guild.get_channel(config.DISCORD_LOG_CHANNEL_ID)
                if log_channel:
                    log_embed = discord.Embed(
                        title="Kötszer eladás",
                        description=f"{member.mention} kötszert adott el",
                        color=0x00ff00,
                        timestamp=datetime.now()
                    )
                    log_embed.add_field(name="Beteg neve", value=nev, inline=True)
                    log_embed.add_field(name="Mennyiség", value=str(mennyiseg), inline=True)
                    log_embed.add_field(name="Összeg", value=f"{osszeg:,.0f} Ft", inline=True)
                    await log_channel.send(embed=log_embed)

            await interaction.response.send_message(
                f"✅ Kötszer eladás sikeresen rögzítve!\n"
                f"📋 Beteg: {nev}\n"
                f"📦 Mennyiség: {mennyiseg}\n"
                f"💰 Összeg: {osszeg:,.0f} EUR",
                ephemeral=True
            )

            cursor.close()
            db.close()

        except Exception as e:
            print(f"Error recording sale: {e}")
            await interaction.response.send_message(
                "❌ Hiba történt a kötszer eladás rögzítése során. Kérlek próbáld újra később.",
                ephemeral=True
            )

async def setup(bot):
    await bot.add_cog(SalesCog(bot))

