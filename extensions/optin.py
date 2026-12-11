import discord

from discord import app_commands, ui
from discord.ext import commands

from shared.utils.permissions import permission_check, Level, has_permission
from shared.transpeak_bot import TranspeakBot
from shared.utils.misc import require_server

class Optin(commands.Cog):
    def __init__(self, bot: TranspeakBot):
        self.bot = bot

    def get_optin_channel(self, channel_name: str) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"][channel_name]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ValueError(f"Could not find #{channel_name} from config ID")

        return channel

    async def post_optin_embed(self, channel: discord.TextChannel) -> None:
        embed_title = "Opt into channels"
        embed_colour = discord.Colour.green()

        optin_embed = discord.Embed(
            title = embed_title,
            colour = embed_colour,
            description = "Opt into channels by picking them from the list below!"
        )

        await channel.send(embed = optin_embed, view = UserOptin(self.bot))
        return

    @app_commands.command()
    @permission_check(Level.LEAD)
    async def post_optin_info(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        await self.post_optin_embed(interaction.channel)
        await interaction.response.send_message("Optin embed posted", ephemeral=True)

class UserOptin(discord.ui.View):
    options: list[discord.SelectOption] = []

    def __init__(self, bot: TranspeakBot):
        super().__init__()
        self.bot = bot
        options = self.get_options()

    def get_options(self) -> list[discord.SelectOption]:
        opts: list[discord.SelectOption] = []
        channels = self.bot.config["opt_channels"]
        
        for chan in channels:
            option = discord.SelectOption(label = "#" + chan)
            opts.append(option)

        return opts

    async def get_roles(self, interaction: discord.Interaction[TranspeakBot]) -> list[discord.Role]:
        opt_channels = self.bot.config["opt_channels"]
        role_ids = self.bot.config["rl_id"]
        roles: list[discord.Role] = []
        server = await require_server(interaction)

        for channel in opt_channels:
            try:
                role_id = role_ids[f"#{channel}"]
                role = server.get_role(role_id)

                roles.append(role)

            except Exception as e:
                print(e)

        return roles

    @discord.ui.select(cls=discord.ui.RoleSelect, placeholder="Pick an option", default_values = options, max_values=25, custom_id="optin_select")
    async def optin(self, interaction: discord.Interaction[commands.Bot], select: discord.ui.Select) -> None:
        member = interaction.user

        if not isinstance(member, discord.Member):
            await interaction.response.send_message("Something went wrong. Please try again or contact a member of staff.", ephemeral=True)
            return

        selected = ", ".join(x.name for x in select.values)

        await interaction.response.send_message(f"You opted into {selected}", ephemeral=True)
        return

async def setup(bot: TranspeakBot) -> None:
    await bot.add_cog(Optin(bot))