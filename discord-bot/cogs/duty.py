import discord
from discord.ext import commands
from discord import app_commands
import mysql.connector
from datetime import datetime
import config

class DutyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_db_connection(self):
        return mysql.connector.connect(**config.DB_CONFIG)

    @app_commands.command(name="szolgalatpanel", description="Szolgálat kezelő panel megnyitása")
    async def szolgalatpanel(self, interaction: discord.Interaction):
        """Sends an embed with buttons for starting/ending duty"""
        embed = discord.Embed(
            title="Szolgálat Kezelő",
            description="Válassz egy műveletet:",
            color=0xff0000
        )
        embed.add_field(
            name="Szolgálatba állok",
            value="Kattints a gombra a szolgálat indításához",
            inline=False
        )
        embed.add_field(
            name="Szolgálatot leadok",
            value="Kattints a gombra a szolgálat befejezéséhez",
            inline=False
        )

        view = DutyView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class DutyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Szolgálatba állok", style=discord.ButtonStyle.success, emoji="✅")
    async def start_duty(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start duty"""
        try:
            db = mysql.connector.connect(**config.DB_CONFIG)
            cursor = db.cursor()

            # Get user from database
            cursor.execute(
                "SELECT id FROM users WHERE discord_id = %s",
                (str(interaction.user.id),)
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

            # Check if user already has an open duty log
            cursor.execute(
                "SELECT id FROM duty_logs WHERE user_id = %s AND end_time IS NULL",
                (user_id,)
            )
            open_duty = cursor.fetchone()

            if open_duty:
                await interaction.response.send_message(
                    "⚠️ Már van aktív szolgálatod! Először add le a jelenlegi szolgálatot.",
                    ephemeral=True
                )
                cursor.close()
                db.close()
                return

            # Insert duty log
            cursor.execute(
                "INSERT INTO duty_logs (user_id, start_time) VALUES (%s, NOW())",
                (user_id,)
            )
            db.commit()

            # Add Szolgálatban role
            guild = interaction.guild
            member = interaction.user
            role = guild.get_role(config.DISCORD_SZOLGALATBAN_ROLE_ID)
            
            if role:
                await member.add_roles(role)
                # Optional: Send log if LOG_CHANNEL_ID is configured
                if hasattr(config, 'DISCORD_LOG_CHANNEL_ID') and config.DISCORD_LOG_CHANNEL_ID:
                    log_channel = guild.get_channel(config.DISCORD_LOG_CHANNEL_ID)
                    if log_channel:
                        log_embed = discord.Embed(
                            title="Szolgálat indítva",
                            description=f"{member.mention} szolgálatba állt",
                            color=0x00ff00,
                            timestamp=datetime.now()
                        )
                        await log_channel.send(embed=log_embed)

            await interaction.response.send_message(
                "✅ Sikeresen szolgálatba álltál! A **Szolgálatban** rang hozzáadva.",
                ephemeral=True
            )

            cursor.close()
            db.close()

        except Exception as e:
            print(f"Error starting duty: {e}")
            await interaction.response.send_message(
                "❌ Hiba történt a szolgálat indítása során. Kérlek próbáld újra később.",
                ephemeral=True
            )

    @discord.ui.button(label="Szolgálatot leadok", style=discord.ButtonStyle.danger, emoji="🛑")
    async def end_duty(self, interaction: discord.Interaction, button: discord.ui.Button):
        """End duty"""
        try:
            db = mysql.connector.connect(**config.DB_CONFIG)
            cursor = db.cursor()

            # Get user from database
            cursor.execute(
                "SELECT id FROM users WHERE discord_id = %s",
                (str(interaction.user.id),)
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

            # Get open duty log
            cursor.execute(
                "SELECT id, start_time FROM duty_logs WHERE user_id = %s AND end_time IS NULL",
                (user_id,)
            )
            open_duty = cursor.fetchone()

            if not open_duty:
                await interaction.response.send_message(
                    "⚠️ Nincs aktív szolgálatod!",
                    ephemeral=True
                )
                cursor.close()
                db.close()
                return

            duty_id, start_time = open_duty

            # Calculate session minutes
            cursor.execute(
                "UPDATE duty_logs SET end_time = NOW(), session_minutes = TIMESTAMPDIFF(MINUTE, start_time, NOW()) WHERE id = %s",
                (duty_id,)
            )

            # Get session minutes
            cursor.execute(
                "SELECT session_minutes FROM duty_logs WHERE id = %s",
                (duty_id,)
            )
            session_result = cursor.fetchone()
            session_minutes = session_result[0] if session_result else 0

            # Update user total_duty_minutes
            cursor.execute(
                "UPDATE users SET total_duty_minutes = total_duty_minutes + %s WHERE id = %s",
                (session_minutes, user_id)
            )

            db.commit()

            # Remove Szolgálatban role
            guild = interaction.guild
            member = interaction.user
            role = guild.get_role(config.DISCORD_SZOLGALATBAN_ROLE_ID)
            
            if role and role in member.roles:
                await member.remove_roles(role)
                # Optional: Send log if LOG_CHANNEL_ID is configured
                if hasattr(config, 'DISCORD_LOG_CHANNEL_ID') and config.DISCORD_LOG_CHANNEL_ID:
                    log_channel = guild.get_channel(config.DISCORD_LOG_CHANNEL_ID)
                    if log_channel:
                        hours = session_minutes // 60
                        minutes = session_minutes % 60
                        log_embed = discord.Embed(
                            title="Szolgálat befejezve",
                            description=f"{member.mention} szolgálatot adott le\n⏱️ Időtartam: {hours} óra {minutes} perc",
                            color=0xff9900,
                            timestamp=datetime.now()
                        )
                        await log_channel.send(embed=log_embed)

            hours = session_minutes // 60
            minutes = session_minutes % 60
            await interaction.response.send_message(
                f"✅ Sikeresen leadtad a szolgálatot!\n⏱️ Szolgálati idő: {hours} óra {minutes} perc\nA **Szolgálatban** rang eltávolítva.",
                ephemeral=True
            )

            cursor.close()
            db.close()

        except Exception as e:
            print(f"Error ending duty: {e}")
            await interaction.response.send_message(
                "❌ Hiba történt a szolgálat leadása során. Kérlek próbáld újra később.",
                ephemeral=True
            )

async def setup(bot):
    await bot.add_cog(DutyCog(bot))

