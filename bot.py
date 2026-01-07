import discord
from discord.ext import commands
import json
import os
from dotenv import load_dotenv

load_dotenv()

# ======================
# Config laden
# ======================
with open("config.json", "r") as f:
    config = json.load(f)

TOKEN = os.getenv("DISCORD_TOKEN")

GUILD_ID = config["guild_id"]
AUTO_ROLE_ID = config["auto_role_id"]
APPROVED_ROLE_ID = config["approved_role_id"]
REQUEST_CHANNEL_ID = config["request_channel_id"]
LOG_CHANNEL_ID = config["log_channel_id"]
STAFF_ROLE_ID = config["staff_role_id"]

# ======================
# Bot setup
# ======================
intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ======================
# Automatische rol bij join
# ======================
@bot.event
async def on_member_join(member):
    rol = member.guild.get_role(AUTO_ROLE_ID)
    if rol:
        await member.add_roles(rol)

# ======================
# Verificatie aanvraag knop
# ======================
class RequestView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verificatie aanvragen",
        style=discord.ButtonStyle.primary,
        custom_id="verificatie_aanvragen"
    )
    async def request(self, interaction: discord.Interaction, button: discord.ui.Button):
        log_channel = bot.get_channel(LOG_CHANNEL_ID)

        embed = discord.Embed(
            title="Nieuwe verificatie-aanvraag",
            description=(
                f"Gebruiker: {interaction.user.mention}\n"
                f"Gebruiker-ID: `{interaction.user.id}`"
            ),
            color=discord.Color.orange()
        )

        await log_channel.send(
            embed=embed,
            view=ApprovalView(interaction.user.id)
        )

        await interaction.response.send_message(
            "✅ Je verificatie-aanvraag is verstuurd en wordt beoordeeld door staff.",
            ephemeral=True
        )

# ======================
# Goedkeuren / Afwijzen
# ======================
class ApprovalView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=None)
        self.user_id = user_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        staff_role = interaction.guild.get_role(STAFF_ROLE_ID)
        if staff_role not in interaction.user.roles:
            await interaction.response.send_message(
                "❌ Je hebt geen toestemming om dit te doen.",
                ephemeral=True
            )
            return False
        return True

    @discord.ui.button(
        label="Goedkeuren",
        style=discord.ButtonStyle.success,
        custom_id="verificatie_goedgekeuren"
    )
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        member = interaction.guild.get_member(self.user_id)

        auto_rol = interaction.guild.get_role(AUTO_ROLE_ID)
        geverifieerd_rol = interaction.guild.get_role(APPROVED_ROLE_ID)

        if member:
            if auto_rol and auto_rol in member.roles:
                await member.remove_roles(auto_rol)
            if geverifieerd_rol:
                await member.add_roles(geverifieerd_rol)

        await interaction.message.edit(
            content="✅ Verificatie goedgekeurd",
            embed=None,
            view=None
        )

        await interaction.response.send_message(
            "De gebruiker is succesvol geverifieerd.",
            ephemeral=True
        )

    @discord.ui.button(
        label="Afwijzen",
        style=discord.ButtonStyle.danger,
        custom_id="verificatie_afwijzen"
    )
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.message.edit(
            content="❌ Verificatie afgewezen",
            embed=None,
            view=None
        )

        await interaction.response.send_message(
            "De verificatie-aanvraag is afgewezen.",
            ephemeral=True
        )

# ======================
# Bot klaar
# ======================
@bot.event
async def on_ready():
    print(f"Ingelogd als {bot.user}")

    # Persistent views registreren
    bot.add_view(RequestView())
    bot.add_view(ApprovalView(0))

    kanaal = bot.get_channel(REQUEST_CHANNEL_ID)

    embed = discord.Embed(
        title="Server verificatie",
        description=(
            "Welkom!\n\n"
            "Klik op de knop hieronder om verificatie aan te vragen."
        ),
        color=discord.Color.blue()
    )

    await kanaal.send(embed=embed, view=RequestView())

# ======================
bot.run(TOKEN)
