import discord
from discord.ext import commands

from shared.transpeak_bot import TranspeakBot


class Starboard(commands.GroupCog):

    def __init__(self, bot: TranspeakBot):
        self.bot = bot

        self.starboard_channel_id = self.bot.config['ch_id']['#fezboard']
        self.staff_starboard_channel_id = self.bot.config['ch_id']['#staff-starboard']

        self.fezboard_emoji_id = self.bot.config['emoji_id']['fezboard']
        self.staff_star_emoji = ''

    def make_fezboard_embed(self, reaction: discord.Reaction):

    async def handle_fezboard_react(self, reaction: discord.Reaction, user: discord.User | discord.Member) -> None:
        if not reaction.count >= 7: return

        other_reactions = reaction.message.reactions
        for other_reaction in other_reactions:
            if other_reaction.emoji == ':no_entry_sign:' or other_reaction.emoji == ":prohibited:":
                if user in [x async for x in other_reaction.users()]: return



    @commands.Cog.listener()
    async def on_reaction_add(self, reaction: discord.Reaction, user: discord.User | discord.Member) -> None:
        if reaction.me: return

        emoji = reaction.emoji
        if isinstance(emoji, discord.Emoji | discord.PartialEmoji):
            if not emoji.id == self.fezboard_emoji_id: return


