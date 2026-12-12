import discord

from discord import app_commands, ui
from discord.ext import commands

from shared.utils.permissions import permission_check, Level, has_permission
from shared.transpeak_bot import TranspeakBot
from shared.utils.misc import require_server

options: list[discord.SelectDefaultValue.from_role] = []

class Optin(commands.Cog):
    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    async def post_optin_embed(self, channel: discord.TextChannel, server: discord.Guild) -> None:
        embed_title = "Opt into channels"
        embed_colour = discord.Colour.green()

        optin_embed = discord.Embed(
            title = embed_title,
            colour = embed_colour,
            description = "Opt into channels by picking them from the list below!"
        )

        user_optin = UserOptin(self.bot, server)
        user_optin.get_roles()

        await channel.send(embed = optin_embed, view = user_optin)
        return

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def post_optin_info(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        server = await require_server(interaction)

        await self.post_optin_embed(interaction.channel, server)
        await interaction.response.send_message("Optin embed posted", ephemeral=True)

class UserOptin(ui.View):
    def __init__(self, bot: TranspeakBot, server: discord.Guild):
        super().__init__()
        self.bot = bot
        self.server = server

    def get_roles(self) -> None:
        opt_channels = self.bot.config["opt_channels"]
        role_ids = self.bot.config["rl_id"]

        for channel in opt_channels:
            try:
                role_id = role_ids[f"#{channel}"]
                role = self.server.get_role(role_id)

                if role != None: options.append(role)

            except Exception as e:
                print(e)

        for role in options:
            print(role)

    @discord.ui.select(cls=ui.RoleSelect, placeholder="Pick an option", default_values = options, max_values = 25)
    async def optin(self, interaction: discord.Interaction[commands.Bot], select: ui.RoleSelect) -> None:
        member = interaction.user

        if not isinstance(member, discord.Member):
            await interaction.response.send_message("Something went wrong. Please try again or contact a member of staff.", ephemeral=True)
            return

        selected = ", ".join(x.name for x in select.values)

        print(select.default_values)

        await interaction.response.send_message(f"You opted into {selected}", ephemeral=True)
        return

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Optin(bot))