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

    # Get the #roles channel
    def get_roles_channel(self) -> discord.TextChannel:
        channel_id = self.bot.config["ch_id"]["#roles"]
        channel = self.bot.get_channel(channel_id)

        if not isinstance(channel, discord.TextChannel):
            raise ValueError(f"Could not find the text channel for #roles")

        return channel

    # Construct and post the optin embed
    async def post_optin_embed(self, channel: discord.TextChannel) -> None:
        embed_title = "Opt in to channels"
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
        roles_channel = self.get_roles_channel()

        await self.post_optin_embed(roles_channel)
        await interaction.response.send_message("Optin embed posted", ephemeral=True)

# A discord.ui.View. This one is a select menu
class UserOptin(ui.View):
    def __init__(self, bot: TranspeakBot):
        super().__init__(timeout=None) # timeout=None makes it continue to listen even after the default duration of 3 minutes
        self.bot = bot
        self.roles_to_add: list[discord.Role] = []

        self.set_options()

        self.optin.options = options # Set the options in the select menu attached to the optin embed
        self.optin.max_values = len(options) # Make it possible to select several optin roles at once

    # Get the optin channels and add them to the options list
    def set_options(self) -> None:
        opt_channels = self.bot.config["opt_channels"]

        opt_channels.sort()

        if len(options) >= len(opt_channels): return

        for channel in opt_channels:
            option = discord.SelectOption(label=channel)
            options.append(option)

    # Get a role from the rl_id list in bot config based on a specified role_name
    def get_role(self, role_name: str, server: discord.Guild) -> discord.Role:
        role_ids = self.bot.config["rl_id"]
        id = role_ids[f"#{role_name}"]
        role = server.get_role(id)

        if role == None:
            raise ValueError(f"Could not find #{role_name} in bot config")

        return role

    # Get the channels which you need to be a regular to opt in to
    def get_regular_roles(self, server: discord.Guild) -> list[discord.Role]:
        regular_only: list[str] = ["passing-advice", "fashion", "cosmetics", "politics"]
        regular_only_roles: list[discord.Role] = []

        for role_name in regular_only:
            role = self.get_role(role_name, server)

            regular_only_roles.append(role)

        return regular_only_roles

    # Check whether the user is a regular or not and edit the response depending on this
    def check_permissions(self, member: discord.Member | discord.User, server: discord.Guild) -> str:
        response: str = ""
        regular_only: list[discord.Role] = self.get_regular_roles(server)

        # Optin roles that are regular only in roles_to_add. Only used if the user isn't a regular
        attempted_optins: list[discord.Role] = [x for x in self.roles_to_add if x in regular_only]
        
        if len(attempted_optins) > 0 and not has_permission(member, Level.REGULAR):
            response += f"\nYou need to be a regular to opt into: {", ".join(x.name for x in attempted_optins)}"
            self.roles_to_add = list(set(self.roles_to_add) - set(attempted_optins))

        return response

    # Check whether the user is already opted in to the selected channels and edit the response depending on this
    def check_already_present_optins(self, interaction: discord.Interaction) -> str:
        response: str = ""
        user_roles: list[discord.Role] = interaction.user.roles
        already_opted: list[discord.Role] = [x for x in self.roles_to_add if x in user_roles]
        self.roles_to_add = list(set(self.roles_to_add) - set(already_opted))

        if len(already_opted) > 0:
            response += f"\nYou are already opted into {", ".join(x.name for x in already_opted)}"

        return response

    async def add_optin_roles(self, interaction: discord.Interaction, selected_roles: list[discord.Role]) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        member: discord.User | discord.Member = interaction.user
        server: discord.Guild = await require_server(interaction)

        if not isinstance(member, discord.Member):
            await interaction.followup.send("Something went wrong. Please try again or contact a member of staff.", ephemeral=True)
            return

        for role in selected_roles:
            self.roles_to_add.append(self.get_role(role, server))

        response = self.check_permissions(member, server)
        response += self.check_already_present_optins(interaction)

        if len(self.roles_to_add) > 0:
            response += f"\n\nYou opted in to: {", ".join(x.name for x in self.roles_to_add)}"

        selected: str = ", ".join(f"#{x}" for x in self.roles_to_add)
        
        await member.add_roles(*self.roles_to_add, reason = f"{member} opted in to {selected}")
        await interaction.followup.send(response, ephemeral=True)
        return

    # Logic for what happens when a user pick options from the select menu
    @discord.ui.select(cls=ui.Select, placeholder="Pick an option", min_values=1, custom_id="optin")
    async def optin(self, interaction: discord.Interaction[commands.Bot], select: ui.Select) -> None:
        await self.add_optin_roles(interaction, select.values)

    @discord.ui.button(label="Opt in to all channels", custom_id="optin_all")
    async def optin_all(self, interaction: discord.Interaction[commands.Bot], button: ui.Button):
        optin_roles: list[str] = self.bot.config["opt_channels"]

        # Copying old optin logic. Opting into these roles must be a concious choice
        for role in optin_roles:
            if role in ["plurality", "neurodivergent", "physical-disabilities", "alterhuman", "politics"]:
                optin_roles.remove(role)

        await self.add_optin_roles(interaction, optin_roles)

# Makes the views persistent, i.e you can interact with the optin select menu even after the bot has restarted
def setup_persistent_views(bot: TranspeakBot) -> None:
    bot.add_view(UserOptin(bot))
    print(f"Persistent views: {len(bot.persistent_views)}")

async def setup(bot: TranspeakBot) -> None:
    setup_persistent_views(bot)
    await bot.add_cog(Optin(bot))