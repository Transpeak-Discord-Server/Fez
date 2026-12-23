# Fez/TransBot - A Discord.py bot for Transpeak
# Copyright (C) 2026 Fez project contributors
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import discord

from discord import app_commands, ui
from discord.ext import commands

from shared.utils.permissions import permission_check, Level, has_permission
from shared.transpeak_bot import TranspeakBot
from shared.utils.misc import require_server
from shared.database.OptinDAO import OptinDAO
from shared.database import data
from shared.config import Config

optin_options: list[discord.SelectOption] = []
optout_options: list[discord.SelectOption] = []
optinban_options: list[app_commands.Choice] = []

class OptinGroup(app_commands.Group):
    def __init__(self, bot: TranspeakBot):
        super().__init__()

        self.bot = bot
        self.name = "optin"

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
            description = "Opt in to channels by picking them from the list below. To opt out, click the opt out button below and follow the instructions."
        )

        await channel.send(embed = optin_embed, view = UserOptin(self.bot))
        return

    # Command to post the optin embed
    @app_commands.command()
    @permission_check(Level.LEAD)
    async def post_optin_info(self, interaction: discord.Interaction[TranspeakBot]) -> None:
        roles_channel = self.get_roles_channel()

        await self.post_optin_embed(roles_channel)
        await interaction.response.send_message("Optin embed posted", ephemeral=True)

    # Ban a member from an optin channel
    @app_commands.choices(channel = optinban_options)
    @app_commands.command()
    @permission_check(Level.STAFF)
    async def ban(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, channel: app_commands.Choice[str]) -> None:
        try:
            await interaction.response.defer(thinking=True)

            if channel.value not in self.bot.config["opt_channels"]:
                await interaction.followup.send(f"{channel.name} is not a valid optin channel", ephemeral=True)
                return

            async with self.bot.database.get_session() as session:
                optin_dao: OptinDAO = OptinDAO(session)
                optin_ban: data.Optinban = await optin_dao.add_optin_ban(user.id, channel.value)

            role_id: int = self.bot.config["rl_id"][channel.name]
            banned_role: discord.Role = interaction.guild.get_role(role_id)
            response: str = f"Added optin ban for {user.display_name} in #{optin_ban.channel_name}. "

            if banned_role in user.roles:
                await user.remove_roles(banned_role)

                response += "The role has also been removed from the user's roles."

            await interaction.followup.send(response)

        except Exception as e:
            print(e)
            await interaction.followup.send(f"Something went wrong. It may be that the user is already banned from opting in to #{channel.value}", ephemeral=True)

    # Unban a user from an optin channel
    @app_commands.choices(channel = optinban_options)
    @app_commands.command()
    @permission_check(Level.STAFF)
    async def unban(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member, channel: app_commands.Choice[str]) -> None:
        try:
            await interaction.response.defer(thinking=True)

            if channel.value not in self.bot.config["opt_channels"]:
                await interaction.followup.send(f"**{channel.name}** is not a valid optin channel", ephemeral=True)
                return

            async with self.bot.database.get_session() as session:
               optin_dao: OptinDAO = OptinDAO(session)

               await optin_dao.remove_optin_ban(user.id, channel.value)

            await interaction.followup.send(f"Removed optin ban for {user.display_name} in {channel.name}")

        except Exception as e:
            print(e)
            await interaction.followup.send(f"Something went wrong. It may be that the user is not banned from opting in to {channel.name}", ephemeral=True)

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def get_bans(self, interaction: discord.Interaction[TranspeakBot], user: discord.User | discord.Member) -> None:
        try:
            await interaction.response.defer(thinking=True)

            async with self.bot.database.get_session() as session:
                optin_dao: OptinDAO = OptinDAO(session)
                optin_bans: list[data.Optinban] = await optin_dao.get_optin_bans(user.id)

            if len(optin_bans) == 0:
                await interaction.followup.send(f"{user.display_name} does not have any optin bans.")
                return

            banned_channels: list[str] = [f"#{x.channel_name}" for x in optin_bans]

            await interaction.followup.send(f"{user.display_name} is optin banned from the following channels: {", ".join(x for x in banned_channels)}")

        except Exception as e:
            print(e)
            await interaction.followup.send("Something went wrong. Contact a bot admin for more information.")

# A discord.ui.View. This one contains a select menu and two buttons for opting in to channels
class UserOptin(ui.View):
    def __init__(self, bot: TranspeakBot):
        super().__init__(timeout=None) # timeout=None makes it continue to listen even after the default duration of 3 minutes
        self.bot = bot
        self.roles_to_add: list[discord.Role] = []

        self.set_options()

        self.optin.options = optin_options # Set the options in the select menu attached to the optin embed
        self.optin.max_values = len(optin_options) # Make it possible to select several optin roles at once

    # Get the optin channels and add them to the options list
    def set_options(self) -> None:
        opt_channels = self.bot.config["opt_channels"]

        opt_channels.sort()

        if len(optin_options) >= len(opt_channels): return

        for channel in opt_channels:
            option = discord.SelectOption(label=channel)
            optin_options.append(option)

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

    # Check if the user is optin banned from any channels and adjust the response
    async def check_optin_ban(self, user_id: int, server: discord.Guild) -> str:
        async with self.bot.database.get_session() as session:
            optin_dao: OptinDAO = OptinDAO(session)
            result: list[data.Optinban] = await optin_dao.get_optin_bans(user_id)

        response: str = ""
        optin_bans: list[discord.Role] = [self.get_role(x.channel_name, server) for x in result]
        attempted_optins: list[discord.Role] = [x for x in self.roles_to_add if x in optin_bans]
        self.roles_to_add = list(set(self.roles_to_add) - set(attempted_optins))

        if len(result) > 0:
            response += f"\nCould not opt in to channels you are banned from: {", ".join(f"#{x.channel_name}" for x in result)}"

        return response

    # Construct and post the optout embed
    async def post_optout_embed(self, interaction: discord.Interaction) -> None:
        embed_title = "Opt out from channels"
        embed_colour = discord.Colour.red()

        optin_embed = discord.Embed(
            title = embed_title,
            colour = embed_colour,
            description = "Opt out from channels by picking them from the list below."
        )

        await interaction.followup.send(embed = optin_embed, view = UserOptout(self.bot, interaction.user.roles), ephemeral=True)
        return

    # Add the selected optin roles to the user
    async def add_optin_roles(self, interaction: discord.Interaction, selected_roles: list[str]) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)
        
        member: discord.User | discord.Member = interaction.user
        server: discord.Guild = await require_server(interaction)

        if not isinstance(member, discord.Member):
            await interaction.followup.send("Something went wrong. Please try again or contact a member of staff.", ephemeral=True)
            return

        for role in selected_roles:
            self.roles_to_add.append(self.get_role(role, server))

        response = self.check_permissions(member, server)
        response += await self.check_optin_ban(interaction.user.id, server)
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

    # Opt in to (almost) all channels
    @discord.ui.button(label="Opt in to all channels", custom_id="optin_all", style=discord.ButtonStyle.blurple)
    async def optin_all(self, interaction: discord.Interaction[commands.Bot], button: ui.Button) -> None:
        optin_roles: list[str] = self.bot.config["opt_channels"]

        # Copying old optin logic. Opting into these roles must be a concious choice
        for role in optin_roles:
            if role in ["plurality", "neurodivergent", "physical-disabilities", "alterhuman", "politics"]:
                optin_roles.remove(role)

        await self.add_optin_roles(interaction, optin_roles)
        return

    # Post opt out embed to let users opt out from channels
    @discord.ui.button(label="Opt out", custom_id="optout")
    async def optout(self, interaction: discord.Interaction[commands.Bot], button: ui.Button):
        await interaction.response.defer(thinking=True, ephemeral=True)

        optin_names: list[str] = self.bot.config["opt_channels"]
        optins_in_user_roles: list[discord.Role] = get_optins_in_user(optin_names, interaction.user.roles)

        if len(optins_in_user_roles) == 0:
            await interaction.followup.send("You are not opted in to any channels")

        else:
            await self.post_optout_embed(interaction)

        return

# A discord.ui.View. This one contains a select menu and one button for opting out from channels
class UserOptout(ui.View):
    def __init__(self, bot: TranspeakBot, user_roles: list[discord.Role]):
        super().__init__()

        self.bot = bot
        self.user_roles = user_roles

        self.set_options()

        self.optout.options = optout_options # Set the options in the select menu attached to the optout embed
        self.optout.max_values = len(optout_options) # Make it possible to select several optin roles at once

    # Set the options that will be added to the select menu to whatever optin roles the user has
    def set_options(self) -> None:
        optin_names: list[str] = self.bot.config["opt_channels"]
        optins_in_user_roles: list[discord.Role] = get_optins_in_user(optin_names, self.user_roles)

        if len(optout_options) >= len(optins_in_user_roles): return

        for role in optins_in_user_roles:
            option = discord.SelectOption(label=role.name)
            optout_options.append(option)

    # A select menu. Remove the selected roles from the user
    @discord.ui.select(cls=ui.Select, placeholder="Pick an option", min_values=1)
    async def optout(self, interaction: discord.Interaction[commands.Bot], select: ui.Select) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)

        server: discord.Guild = await require_server(interaction)

        # Remove the # from the selected options. Otherwise, they'll get double # when used in the get_role function below
        sliced_selected: list[str] = [x[1:] for x in select.values]
        roles_to_remove: list[discord.Role] = [UserOptin.get_role(self, x, server) for x in sliced_selected]
        selected: str = ", ".join(select.values)

        await interaction.user.remove_roles(*roles_to_remove, reason=f"Opted {interaction.user.name} from {selected}")
        await interaction.followup.send(f"You opted out from {selected}")

    # A button. Remove all optin roles from the user
    @discord.ui.button(label="Opt out from all channels")
    async def optout_all(self, interaction: discord.Interaction[commands.Bot], button: ui.Button) -> None:
        await interaction.response.defer(thinking=True, ephemeral=True)

        optin_in_user_roles: list[discord.Role] = get_optins_in_user(self.bot.config["opt_channels"], interaction.user.roles)
        selected: str = ", ".join(x.name for x in optin_in_user_roles)

        await interaction.user.remove_roles(*optin_in_user_roles, reason=f"Opted {interaction.user.name} from {selected}")
        await interaction.followup.send(f"You opted out from {selected}")

# Get the optin roles present in a user's roles. Returns an empty list if there are none
def get_optins_in_user(optin_names: list[str], user_roles: list[discord.Role]) -> list[discord.Role]:
    optins = [f"#{x}" for x in optin_names]
    optins_in_user_roles: list[discord.Role] = []

    for role in user_roles:
        if role.name in optins:
            optins_in_user_roles.append(role)

    return optins_in_user_roles

# Set the ban/unban choices
def set_choices() -> None:
    opt_channels = Config.json_config["opt_channels"]

    opt_channels.sort()

    for channel_name in opt_channels:
        choice = app_commands.Choice(name=f"#{channel_name}", value=channel_name)
        optinban_options.append(choice)

# Makes the views persistent, i.e you can interact with the optin select menu even after the bot has restarted
def setup_persistent_views(bot: TranspeakBot) -> None:
    bot.add_view(UserOptin(bot))
    print(f"Persistent views: {len(bot.persistent_views)}")

async def setup(bot: TranspeakBot) -> None:
    set_choices()
    setup_persistent_views(bot)
    bot.tree.add_command(OptinGroup(bot))