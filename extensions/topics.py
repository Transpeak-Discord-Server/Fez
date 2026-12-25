#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import discord
from discord import app_commands
from shared.transpeak_bot import TranspeakBot
from shared.utils.permissions import permission_check, Level


async def set_topic(channel: discord.TextChannel, topic: str) -> None:
    _ = await channel.edit(topic="Topic: " + topic)
    _ = await channel.send(f'**Channel Topic Updated!**\nNew topic: "{topic}"')


class RequestView(discord.ui.View):

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Apply Topic", style=discord.ButtonStyle.success, custom_id="topics:apply")
    async def apply_topic(
        self, interaction: discord.Interaction, _button: discord.ui.Button[RequestView]
    ) -> None:

        await interaction.response.defer()

        if not interaction.message: return
        fields = {
            field.name: field.value
            for field in interaction.message.embeds[0].fields
            if field.name and field.value
        }

        topic = fields.get("Topic")
        channel_str = fields.get("Channel")

        if not topic or not channel_str: return

        channel_id = int(channel_str.strip("<#>"))
        channel = interaction.client.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel): return

        await set_topic(channel, topic)
        await interaction.message.edit(view=None, content=f"*Topic approved by: {interaction.user.display_name}*")


    @discord.ui.button(label="Dismiss Topic", style=discord.ButtonStyle.red, custom_id="topics:dismiss")
    async def dismiss_topic(
        self, interaction: discord.Interaction, _button: discord.ui.Button[RequestView]
    ) -> None:
        if interaction.message:
            await interaction.message.edit(view=None, content=f"*Topic denied by: {interaction.user.display_name}*")


class Topics(app_commands.Group):
    topic_channel_ids: list[int]
    topic_channels_: list[discord.TextChannel] | None = None
    request_channel_id: int
    request_channel_: discord.TextChannel | None = None
    bot: TranspeakBot

    def __init__(self, bot: TranspeakBot):
        super().__init__()
        self.bot = bot

        self.topic_channel_ids = [
            self.bot.config["ch_id"][c] for c in self.bot.config["topic_channels"]
        ]
        self.request_channel_id = self.bot.config["ch_id"][
            self.bot.config["topic_requests_channel"]
        ]

    @property
    def topic_channels(self) -> list[discord.TextChannel]:
        if self.topic_channels_ is None:
            self.topic_channels_ = []
            for id in self.topic_channel_ids:
                channel = self.bot.get_channel(id)
                if isinstance(channel, discord.TextChannel):
                    self.topic_channels_.append(channel)

        return self.topic_channels_

    @property
    def request_channel(self) -> discord.TextChannel:
        if self.request_channel_ is None:
            channel = self.bot.get_channel(self.request_channel_id)
            assert isinstance(channel, discord.TextChannel)
            self.request_channel_ = channel

        return self.request_channel_

    def create_request_embed(
        self,
        author: discord.User | discord.Member,
        channel: discord.TextChannel,
        topic: str,
    ) -> discord.Embed:
        return (
            discord.Embed(title="New Topic Requested")
            .add_field(name="Topic", value=topic)
            .add_field(name="Channel", value=channel.mention)
            .set_author(name=author.display_name, icon_url=author.display_avatar)
        )

    @app_commands.command()
    @permission_check(Level.STAFF)
    async def set(
        self,
        interaction: discord.Interaction[TranspeakBot],
        topic: str,
        channel: discord.TextChannel | None,
    ) -> None:
        _ = await interaction.response.defer(thinking=True, ephemeral=True)

        if channel is None and isinstance(interaction.channel, discord.TextChannel):
            channel = interaction.channel

        if channel and channel in self.topic_channels:
            await set_topic(channel, topic)
            await interaction.followup.send("Channel topic set!", ephemeral=True)
        else:
            await interaction.followup.send(
                "Not a channel that can have it's topic set!", ephemeral=True
            )

    @app_commands.command()
    @permission_check(Level.REGISTERED)
    async def request(
        self,
        interaction: discord.Interaction[TranspeakBot],
        topic: str,
        channel: discord.TextChannel | None,
    ) -> None:
        _ = await interaction.response.defer(thinking=True, ephemeral=True)

        if channel is None and isinstance(interaction.channel, discord.TextChannel):
            channel = interaction.channel

        if channel and channel in self.topic_channels:
            _ = await self.request_channel.send(
                embed=self.create_request_embed(interaction.user, channel, topic),
                view=RequestView(),
            )
            await interaction.followup.send(
                "Your request has been sent to staff", ephemeral=True
            )
        else:
            await interaction.followup.send(
                "Not a channel that can have it's topic set!", ephemeral=True
            )


async def setup(bot: TranspeakBot) -> None:
    bot.add_view(RequestView())
    bot.tree.add_command(Topics(bot))
