import discord

from discord import app_commands, ui
from discord.ext import commands

from shared.utils.permissions import permission_check, Level, has_permission
from shared.transpeak_bot import TranspeakBot
from shared.utils.misc import require_server

options: list[discord.SelectOption] = []

class Optin(commands.Cog):
    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    def get_roles_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#roles"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ValueError(f"Could not find the text channel for #roles")

        return channel

    async def post_optin_embed(self, channel: discord.TextChannel, server: discord.Guild) -> None:
        embed_title = "Opt into channels"
        embed_colour = discord.Colour.green()

        optin_embed = discord.Embed(
            title = embed_title,
            colour = embed_colour,
            description = "Opt into channels by picking them from the list below!"
        )

        await channel.send(embed = optin_embed, view = UserOptin(self.bot, server))
        return

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def post_optin_info(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        server = await require_server(interaction)
        roles_channel = self.get_roles_channel()

        await self.post_optin_embed(roles_channel, server)
        await interaction.response.send_message("Optin embed posted", ephemeral=True)

class UserOptin(ui.View):
    def __init__(self, bot: TranspeakBot, server: discord.Guild):
        super().__init__()
        self.bot = bot
        self.server = server

        self.set_options()

        self.optin.options = options
        self.optin.max_values = len(options)

    def set_options(self) -> None:
        opt_channels = self.bot.config["opt_channels"]

        for channel in opt_channels:
            option = discord.SelectOption(label=channel)
            options.append(option)

    def get_role(self, role_name: str) -> discord.Role:
        role_ids = self.bot.config["rl_id"]
        id = role_ids[f"#{role_name}"]
        role = self.server.get_role(id)

        return role

    @discord.ui.select(cls=ui.Select, placeholder="Pick an option", min_values=1, custom_id="optin")
    async def optin(self, interaction: discord.Interaction[commands.Bot], select: ui.Select) -> None:
        member = interaction.user

        if not isinstance(member, discord.Member):
            await interaction.response.send_message("Something went wrong. Please try again or contact a member of staff.", ephemeral=True)
            return

        selected = ", ".join(x for x in select.values)
        roles_to_add = []

        for role in select.values:
            roles_to_add.append(self.get_role(role))

        regular_only = ["passing-advice", "fashion", "cosmetics"]

        if any(regular_only) in roles_to_add and not has_permission(member, Level.REGULAR):
            await interaction.followup.send("You need to be a regular to opt into this") # Add more info later pls

        await member.add_roles(*roles_to_add, reason = f"{member} opted into {selected}")

        await interaction.response.send_message(f"You opted into {selected}", ephemeral=True)
        return

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Optin(bot))