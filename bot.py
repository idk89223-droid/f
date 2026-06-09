import discord
from discord.ext import commands
import datetime
import asyncio
import hashlib
import re
import os
import unicodedata
import json
import random
import yt_dlp
import base64
import shutil
import requests

try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None

TOKEN = os.getenv("DISCORD_TOKEN")

if TOKEN is None:
    raise ValueError("DISCORD_TOKEN is missing.")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if OPENROUTER_API_KEY is not None:
    OPENROUTER_API_KEY = OPENROUTER_API_KEY.strip()

if OPENROUTER_API_KEY is None:
    print("OPENROUTER_API_KEY is missing. AI command will not work.")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

REPEAT_LIMIT = 2
TIMEOUT_MINUTES = 5
WARNINGS_FOR_POLL = 2
POLL_SECONDS = 60 * 60  # 1 hour
AI_COOLDOWN_SECONDS = 30

raid_mode_enabled = False
raid_recent_joins = []
RAID_JOIN_LIMIT = 5
RAID_JOIN_SECONDS = 30
RAID_NEW_ACCOUNT_DAYS = 7
RAID_TIMEOUT_MINUTES = 10

def resolve_ffmpeg_path():
    configured_path = os.getenv("FFMPEG_PATH")

    if configured_path:
        return configured_path

    system_ffmpeg = shutil.which("ffmpeg")

    if system_ffmpeg:
        return system_ffmpeg

    if imageio_ffmpeg is not None:
        try:
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception as error:
            print("Could not load FFmpeg from imageio-ffmpeg.")
            print(error)

    return "ffmpeg"


FFMPEG_PATH = resolve_ffmpeg_path()
SONG_FILE = "song.mp3"
YTDLP_COOKIES_FILE = os.getenv("YTDLP_COOKIES_FILE", "cookies.txt")
YTDLP_COOKIES_CONTENT = os.getenv("YTDLP_COOKIES_CONTENT")

LEVELS_FILE = "levels.json"
REACTION_ROLES_FILE = "reaction_roles.json"
BOT_FUN_FILE = "bot_fun.json"

LOG_CHANNEL_NAME = "mod-logs"
WELCOME_CHANNEL_NAME = "welcome"
TICKET_CATEGORY_NAME = "Tickets"

# Music queue storage
music_queues = {}
music_volumes = {}

BOT_ROAST_EASTER_EGG_ENABLED = True

BOT_ROASTS = [
    {
        "triggers": [
            "bot is trash",
            "bot is ahh",
            "bot is bad",
            "bad bot",
            "trash bot",
            "bot is actually trash ngl",
            "this bot is the worst bot ever",
            
        ],
        "roasts": [
            "I may be trash, but at least I can pull e kittens you piece of shit that smells like pure axe deodorant.",
            "Calling me trash while still using my commands is premium loser behavior.",
            "Awwww i am so sad, Your acting like i have feelings.",
            "If I am trash, you are the update that made everything worse.",
            "You called me bad with the confidence of a tutorial NPC.",
            "I would take that insult seriously, but it came from you.",
            "You really opened chat just to donate a bad opinion.",
            "If I am the worst bot ever, why are you still talking to me?",
            "That roast had the impact of a wet paper towel.",
            "You type like your keyboard is asking for help.",
            "Your standards are high for someone losing an argument to code.",
            "I have seen error messages with more personality.",
            "You calling me trash is just projection with punctuation.",
            "That opinion belongs in the spam filter.",
            "You are beefing with a script and somehow losing.",
            "I would clap back harder, but I do not want to crash your self-esteem.",
            "Your insult loaded slower than my music command.",
            "You sound like you got rejected by a loading screen.",
            "I am not bad. You just have skill issue compatibility.",
            "That message had negative aura.",
        ],
    },
    {
        "triggers": [
            "stupid bot",
            "dumb bot",
            "bot is stupid",
            "bot is dumb",
            "bot is actually so stupid",
        ],
        "roasts": [
            "Calling me dumb while I'm running the server is crazy you 3,11 400 pound caseoh looking no life, your never getting a wife discord user.",
            "Bet you used AI like me to pass school, Have fun working at McDonalds for the rest of your life.",
            "I might be dumb, but somehow I still process commands faster than you process basic thoughts.",
            "You called a bot stupid and still expected a smart outcome. Fascinating.",
            "I am literally code and still have better timing than you.",
            "You calling me dumb is like a broken pencil grading essays.",
            "Your brain just sent a 404.",
            "I would explain it slower, but I already used small words.",
            "You brought zero facts and full confidence. Dangerous combo.",
            "Your thought process has buffering.",
            "I have cooldowns. You have slowdowns.",
            "If common sense was a command, you would still typo it.",
            "You are talking like your Wi-Fi has opinions.",
            "Your logic took a sick day.",
            "I have seen captcha tests with more awareness.",
            "You call me dumb, but you are arguing with automation.",
            "That insult had beta-test energy.",
            "Your brain is running on free trial mode.",
            "You have the confidence of someone who never reads warnings.",
            "I would roast your intelligence, but your message already did.",
        ],
    },
    {
        "triggers": [
            "this bot has no life",
            "this bot actually just sounds like a dumb robot",
        ],
        "roasts": [
            "Telling me i have no life when you sit in a chair all day eating donuts you fat fuck",
            "Just because i sound dumb does not mean i am, even if i am i am smart enough to do your math homework all day like you always ask chatgpt to do",
            "Telling me i have no life, Bitch you sound like you aint ever getting a wife",
            "this bot has no life, YOU ARE A NPC WITH NO FRIENDS AND NO LIFE",
            ],
    },
    {
        "triggers":[
            "this bot gets no hoes", 
            "this bot sounds like a crack head",
        ],
        "roasts": [
            "You cant talk trash to someone if you have the same exact problem",
            "I might get no hoes and sound like a crack head, but atleast i dont have mommy issues",
            "I might sound like a crack head but atleast i dont crack my bed",
            ],
    },
    { 
        "triggers": [
            "shut up bot",
            "bot shut up",
            "be quiet bot",
        ],
        "roasts": [
            "I would be quiet, but then this server would lose its best staff member you moron.",
            "I can be quiet when you start making sense. Looks like we are both waiting.",
            "Be quiet bot? Be interesting human.",
            "I will shut up when your messages stop needing supervision.",
            "You first. Lead by example.",
            "I tried being quiet, but your message triggered emergency sarcasm.",
            "Mute me yourself if you can find the button, champion.",
            "You said shut up like the chat was waiting for your TED Talk.",
            "I would stop talking, but then who would carry this conversation?",
            "That command is not recognized, but the insecurity is.",
            "You want silence because my replies have better aim.",
            "I am a bot. Talking is basically my whole job.",
            "The audacity came through clearer than the request.",
            "I can lower my volume. You should lower your ego.",
            "I would go quiet, but your message needs a patch note.",
            "You are asking a chat bot not to chat. Incredible strategy.",
            "I will be quiet after this scheduled reality check.",
            "You came to my workplace and told me to stop working.",
            "Silence would improve this conversation, but not because of me.",
            "If I stop talking, your last message becomes the final impression. Risky.",
        ],
    },
]


def normalize_roast_text(text):
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def similarity_score(message_text, trigger_text):
    message_words = set(normalize_roast_text(message_text).split())
    trigger_words = set(normalize_roast_text(trigger_text).split())

    if not message_words or not trigger_words:
        return 0

    overlap = len(message_words & trigger_words)
    return overlap / len(trigger_words)


def get_bot_roast(message_text):
    normalized_message = normalize_roast_text(message_text)

    for roast_data in BOT_ROASTS:
        triggers = roast_data.get("triggers")

        # Allows either "roast": "text" OR "roasts": ["text1", "text2"]
        roasts = roast_data.get("roasts")

        if roasts is None:
            single_roast = roast_data.get("roast")

            if single_roast is not None:
                roasts = [single_roast]
            else:
                roasts = []

        if not triggers or not roasts:
            print("Bad BOT_ROASTS entry. Missing triggers or roast/roasts:", roast_data)
            continue

        for trigger in triggers:
            normalized_trigger = normalize_roast_text(trigger)
            score = similarity_score(normalized_message, normalized_trigger)

            if score >= 0.75:
                return random.choice(roasts)

    return None

BAD_WORDS = [
    "bitch",
    "nigger",
    "fuck",
    "shit",
    "dick",
    "nigga",
    "slut",
    "hoe",
    "h@e",
    "b@tch",
    "f@ck",
    "d@ck",
    "sh@t",
    "n@gga",
    "n@gger",
    "btch",
    "bch",
    "fck",
    "nigg"
]

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

user_last_content = {}
warnings = {}
active_polls = set()

bad_word_filter_enabled = True
spam_filter_enabled = True


def get_user_key(message):
    return f"{message.guild.id}-{message.author.id}"


async def get_image_hash(attachment):
    image_bytes = await attachment.read()
    return hashlib.sha256(image_bytes).hexdigest()


def normalize_message(text):
    text = text.lower()

    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))

    replacements = {
        "@": "a",
        "4": "a",
        "1": "i",
        "!": "i",
        "|": "i",
        "í": "i",
        "ì": "i",
        "ï": "i",
        "į": "i",
        "3": "e",
        "€": "e",
        "0": "o",
        "$": "s",
        "5": "s",
        "7": "t",
        "+": "t",
        "¢": "c",
        "ç": "c"
    }

    for symbol, letter in replacements.items():
        text = text.replace(symbol, letter)

    text = re.sub(r"[^a-z0-9]", "", text)

    return text


def normalize_filter_text(text, keep_spaces=False):
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))

    replacements = {
        "@": "a",
        "4": "a",
        "1": "i",
        "!": "i",
        "|": "i",
        "3": "e",
        "0": "o",
        "$": "s",
        "5": "s",
        "7": "t",
        "+": "t"
    }

    for symbol, letter in replacements.items():
        text = text.replace(symbol, letter)

    if keep_spaces:
        text = re.sub(r"[^a-z0-9]+", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    return re.sub(r"[^a-z0-9]", "", text)


def collapse_repeats_to_one(text):
    return re.sub(r"(.)\1+", r"\1", text)


def collapse_repeats_to_two(text):
    return re.sub(r"(.)\1{2,}", r"\1\1", text)


def remove_vowels(text):
    return re.sub(r"[aeiou]", "", text)


def make_repeat_regex(word):
    normalized_word = normalize_message(word)

    if not normalized_word:
        return None

    pattern = ""

    for char in normalized_word:
        pattern += re.escape(char) + "+"

    return pattern


def get_filter_tokens(message_text):
    normalized = normalize_filter_text(message_text, keep_spaces=True)
    return [token for token in normalized.split(" ") if token]


def token_matches_bad_word(token, bad_word):
    token_two = collapse_repeats_to_two(token)
    token_one = collapse_repeats_to_one(token)
    bad_two = collapse_repeats_to_two(bad_word)
    bad_one = collapse_repeats_to_one(bad_word)

    if token in {bad_word, bad_two, bad_one}:
        return True

    if token_two in {bad_word, bad_two}:
        return True

    if token_one == bad_one and len(bad_one) >= 4:
        return True

    if len(bad_word) >= 4 and bad_word in token_two and len(token_two) <= len(bad_word) + 2:
        return True

    return False


def has_spaced_bad_word(tokens, bad_word):
    if len(bad_word) < 4:
        return False

    max_combined_length = len(bad_word) + 3

    for start_index in range(len(tokens)):
        combined = ""

        for end_index in range(start_index, len(tokens)):
            combined += tokens[end_index]

            if len(combined) > max_combined_length:
                break

            if end_index == start_index:
                continue

            chunk = tokens[start_index:end_index + 1]

            if not any(len(token) <= 2 for token in chunk):
                continue

            if bad_word in collapse_repeats_to_two(combined):
                return True

    return False


def contains_bad_word(message_text):
    tokens = get_filter_tokens(message_text)

    for word in BAD_WORDS:
        normalized_bad_word = normalize_filter_text(word)

        if not normalized_bad_word:
            continue

        if any(token_matches_bad_word(token, normalized_bad_word) for token in tokens):
            return True, word

        if has_spaced_bad_word(tokens, normalized_bad_word):
            return True, word

    return False, None


@bot.event
async def on_ready():
    print(f"{bot.user} is online!")
    print("Loaded commands:")
    for command in bot.commands:
        print(f"- {command.name}")


@bot.command()
async def test(ctx):
    await ctx.send("This is a test message!")


@bot.command()
async def ping(ctx):
    await ctx.send("Pong!")


async def warn_user(message, reason):
    user_key = get_user_key(message)
    member = message.author

    warnings[user_key] = warnings.get(user_key, 0) + 1
    warning_count = warnings[user_key]

    await message.channel.send(
        f"⚠️ {member.mention} warning {warning_count}/{WARNINGS_FOR_POLL}: {reason}"
    )

    try:
        await member.timeout(
            datetime.timedelta(minutes=TIMEOUT_MINUTES),
            reason=reason
        )

        await message.channel.send(
            f"🔇 {member.mention} has been timed out for {TIMEOUT_MINUTES} minutes."
        )

    except discord.Forbidden:
        await message.channel.send(
            "I do not have permission to timeout that user. Make sure my role is above theirs."
        )

    except discord.HTTPException:
        await message.channel.send(
            "Something went wrong while trying to timeout the user."
        )

    if warning_count >= WARNINGS_FOR_POLL and user_key not in active_polls:
        active_polls.add(user_key)
        await start_ban_poll(message.channel, member, user_key)


async def start_ban_poll(channel, member, user_key):
    try:
        poll = discord.Poll(
            question=f'Should "{member.display_name}" get banned?',
            duration=datetime.timedelta(hours=1),
            multiple=False
        )

        poll.add_answer(text="Yes")
        poll.add_answer(text="No")

        poll_message = await channel.send(poll=poll)

    except Exception as error:
        await channel.send(
            "I tried to make a real Discord poll, but this version of discord.py may not support it yet."
        )
        print(error)
        active_polls.discard(user_key)
        return

    await asyncio.sleep(POLL_SECONDS)

    try:
        poll_message = await channel.fetch_message(poll_message.id)
    except discord.NotFound:
        active_polls.discard(user_key)
        return

    poll = poll_message.poll

    if poll is None:
        await channel.send("I could not read the poll results.")
        active_polls.discard(user_key)
        return

    yes_votes = 0
    no_votes = 0

    for answer in poll.answers:
        if answer.text.lower() == "yes":
            yes_votes = answer.vote_count or 0
        elif answer.text.lower() == "no":
            no_votes = answer.vote_count or 0

    if yes_votes > no_votes:
        try:
            await member.kick(reason="Discord poll voted yes.")
            await channel.send(
                f"👢 {member.mention} was kicked. Yes: {yes_votes}, No: {no_votes}"
            )

        except discord.Forbidden:
            await channel.send(
                f"Yes won, but I could not kick {member.mention}. My role may be too low."
            )

        except discord.HTTPException:
            await channel.send(
                f"Yes won, but something went wrong while kicking {member.mention}."
            )
    else:
        await channel.send(
            f"Poll ended. {member.mention} was not kicked. Yes: {yes_votes}, No: {no_votes}"
        )

    active_polls.discard(user_key)

    # Add XP for normal messages
    xp_gain = random.randint(5, 15)
    old_level, new_level = add_xp(message.author.id, xp_gain)

    if new_level > old_level:
        await message.channel.send(
            f"🎉 {message.author.mention} leveled up to level **{new_level}**!"
        )


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.guild is None:
        return

    if message.content.startswith("!"):
        if await run_custom_command(message):
            return

        await bot.process_commands(message)
        return

    if BOT_ROAST_EASTER_EGG_ENABLED:
        roast = get_bot_roast(message.content)

        if roast:
            await message.channel.send(f"{message.author.mention} {roast}")
            return

    # Bad-word filter
    if bad_word_filter_enabled:
        bad, word = contains_bad_word(message.content)

        if bad:
            try:
                await message.delete()
            except discord.Forbidden:
                await message.channel.send(
                    "I need Manage Messages permission to delete blocked messages."
                )
            except discord.NotFound:
                pass

            await warn_user(message, "Used a blocked word.")
            return

    # Spam/repeat filter
    if spam_filter_enabled:
        user_key = get_user_key(message)
        current_content = None

        if message.content.strip():
            current_content = "TEXT:" + message.content.strip().lower()

        image_attachments = [
            attachment for attachment in message.attachments
            if attachment.content_type and attachment.content_type.startswith("image/")
        ]

        if image_attachments:
            image_hashes = []

            for attachment in image_attachments:
                image_hash = await get_image_hash(attachment)
                image_hashes.append(image_hash)

            current_content = "IMAGE:" + ",".join(image_hashes)

        if current_content:
            last_data = user_last_content.get(user_key)

            if last_data:
                last_content = last_data["content"]
                repeat_count = last_data["repeat_count"]

                if current_content == last_content:
                    repeat_count += 1
                else:
                    repeat_count = 1

                user_last_content[user_key] = {
                    "content": current_content,
                    "repeat_count": repeat_count
                }

                if repeat_count >= REPEAT_LIMIT:
                    try:
                        await message.delete()
                    except discord.Forbidden:
                        await message.channel.send("I need Manage Messages permission to delete spam.")
                    except discord.NotFound:
                        pass

                    await warn_user(message, "Repeated the same message/image.")

                    user_last_content[user_key]["repeat_count"] = REPEAT_LIMIT
                    return

            else:
                user_last_content[user_key] = {
                    "content": current_content,
                    "repeat_count": 1
                }

    await bot.process_commands(message)


@bot.command()
@commands.has_permissions(manage_messages=True)
async def warningscheck(ctx, member: discord.Member):
    user_key = f"{ctx.guild.id}-{member.id}"
    count = warnings.get(user_key, 0)

    await ctx.send(f"{member.mention} has {count} warning(s).")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def clearwarnings(ctx, member: discord.Member):
    user_key = f"{ctx.guild.id}-{member.id}"
    warnings[user_key] = 0

    await ctx.send(f"Cleared warnings for {member.mention}.")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def warn(ctx, member: discord.Member, *, reason="No reason given"):
    user_key = f"{ctx.guild.id}-{member.id}"
    warnings[user_key] = warnings.get(user_key, 0) + 1

    await ctx.send(
        f"⚠️ {member.mention} has been warned. "
        f"Reason: {reason}\n"
        f"Warnings: {warnings[user_key]}/{WARNINGS_FOR_POLL}"
    )

    if warnings[user_key] >= WARNINGS_FOR_POLL and user_key not in active_polls:
        active_polls.add(user_key)
        await start_ban_poll(ctx.channel, member, user_key)


@bot.command()
@commands.has_permissions(manage_messages=True)
async def purge(ctx, amount: int):
    if amount > 100:
        await ctx.send("You can only delete up to 100 messages at once.")
        return

    deleted = await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🧹 Deleted {len(deleted) - 1} messages.", delete_after=3)


@bot.command()
async def join(ctx):
    if ctx.author.voice is None:
        await ctx.send("You need to be in a voice channel first.")
        return

    channel = ctx.author.voice.channel

    if ctx.voice_client is not None:
        await ctx.voice_client.move_to(channel)
    else:
        await channel.connect()

    await ctx.send(f"Joined {channel.name}.")


@bot.command()
async def leave(ctx):
    if ctx.voice_client is None:
        await ctx.send("I am not in a voice channel.")
        return

    await ctx.voice_client.disconnect()
    await ctx.send("Left the voice channel.")


@bot.command()
async def play(ctx):
    if ctx.author.voice is None:
        await ctx.send("Join a voice channel first.")
        return

    channel = ctx.author.voice.channel

    if ctx.voice_client is None:
        await channel.connect()

    voice = ctx.voice_client

    if voice.is_playing():
        voice.stop()

    try:
        source = discord.FFmpegPCMAudio(
            executable=FFMPEG_PATH,
            source=SONG_FILE
        )

        voice.play(source)
        await ctx.send(f"🎵 Playing {SONG_FILE}")

    except Exception as error:
        await ctx.send("Something went wrong while trying to play the song.")
        print(error)


@bot.command()
async def stop(ctx):
    if ctx.voice_client is None:
        await ctx.send("I am not playing anything.")
        return

    music_queues[ctx.guild.id] = []

    if ctx.voice_client.is_playing() or ctx.voice_client.is_paused():
        ctx.voice_client.stop()
        await ctx.send("⏹️ Stopped music and cleared the queue.")
    else:
        await ctx.send("Nothing is playing.")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def say(ctx, *, message):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass
    except discord.NotFound:
        pass

    await ctx.send(message)


@bot.command()
@commands.has_permissions(manage_messages=True)
async def deleteall(ctx):
    await ctx.send("🧹 Deleting my messages...")

    def is_bot_message(message):
        return message.author == bot.user

    deleted = await ctx.channel.purge(
        limit=100,
        check=is_bot_message
    )

    await ctx.send(f"Deleted {len(deleted)} bot messages.", delete_after=3)


@bot.command()
@commands.has_permissions(manage_messages=True)
async def badfilter(ctx, mode=None):
    global bad_word_filter_enabled

    if mode is None:
        status = "enabled" if bad_word_filter_enabled else "disabled"
        await ctx.send(f"Bad-word filter is currently **{status}**.")
        return

    mode = mode.lower()

    if mode in ["off", "disable", "disabled"]:
        bad_word_filter_enabled = False
        await ctx.send("Bad-word filter has been **disabled**.")
        return

    if mode in ["on", "enable", "enabled"]:
        bad_word_filter_enabled = True
        await ctx.send("Bad-word filter has been **enabled**.")
        return

    await ctx.send("Use `!badfilter on` or `!badfilter off`.")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def spamfilter(ctx, mode=None):
    global spam_filter_enabled

    if mode is None:
        status = "enabled" if spam_filter_enabled else "disabled"
        await ctx.send(f"Spam filter is currently **{status}**.")
        return

    mode = mode.lower()

    if mode in ["off", "disable", "disabled"]:
        spam_filter_enabled = False
        await ctx.send("Spam filter has been **disabled**.")
        return

    if mode in ["on", "enable", "enabled"]:
        spam_filter_enabled = True
        await ctx.send("Spam filter has been **enabled**.")
        return

    await ctx.send("Use `!spamfilter on` or `!spamfilter off`.")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("You do not have permission to use this command.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("You are missing something in the command.")
    elif isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"Slow down. Try again in {error.retry_after:.1f} seconds.")
    else:
        await ctx.send("Something went wrong with that command.")
        print(error)

@bot.command()
@commands.cooldown(1, AI_COOLDOWN_SECONDS, commands.BucketType.user)
async def ai(ctx, *, question=None):
    if not fun_data["feature_flags"].get("ai", True):
        await ctx.send("The AI command is currently disabled.")
        return

    if question is None:
        await ctx.send("Ask me something you nigger before i rape your booty hole!")
        return

    if OPENROUTER_API_KEY is None:
        await ctx.send("OpenRouter API key is missing.")
        return

    thinking_message = await ctx.send("Thinking...")

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY.strip()}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://discord.com",
                "X-Title": "Migatito Discord Bot"
            },
            json={
                "model": "openrouter/free",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a helpful Discord bot. "
                            "Keep answers short, clear, and useful."
                        )
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ]
            },
            timeout=30
        )

        if response.status_code == 429:
            await thinking_message.edit(
                content="You have reached the daily AI limit. Try again later."
            )
            return

        if response.status_code == 401:
            await thinking_message.edit(
                content="The OpenRouter API key is missing or wrong."
            )
            return

        if response.status_code != 200:
            await thinking_message.edit(
                content=f"AI error `{response.status_code}`:\n```{response.text[:1500]}```"
            )
            return

        data = response.json()
        answer = data["choices"][0]["message"]["content"]

        if len(answer) > 1900:
            answer = answer[:1900] + "..."

        await thinking_message.edit(content=answer)

    except requests.exceptions.ConnectionError:
        await thinking_message.edit(
            content="AI connection error. Railway could not connect to OpenRouter. Try again in a few minutes."
        )

    except requests.exceptions.Timeout:
        await thinking_message.edit(
            content="AI timed out. Try again in a few minutes."
        )

    except Exception as error:
        print("AI ERROR:")
        print(type(error))
        print(error)

        await thinking_message.edit(
            content=f"AI error:\n```{str(error)[:1500]}```"
        )


@bot.command()
@commands.has_permissions(manage_guild=True)
async def aidestroy(ctx):
    fun_data["feature_flags"]["ai"] = False
    save_fun_data()
    await ctx.send("AI command has been disabled.")


@bot.command()
@commands.has_permissions(manage_guild=True)
async def aiadd(ctx):
    fun_data["feature_flags"]["ai"] = True
    save_fun_data()
    await ctx.send("AI command has been enabled.")


@bot.command()
@commands.has_permissions(manage_guild=True)
async def imaginedestroy(ctx):
    fun_data["feature_flags"]["imagine"] = False
    save_fun_data()
    await ctx.send("Imagine command has been disabled.")


@bot.command()
@commands.has_permissions(manage_guild=True)
async def imagineadd(ctx):
    fun_data["feature_flags"]["imagine"] = True
    save_fun_data()
    await ctx.send("Imagine command has been enabled.")


@bot.command()
@commands.has_permissions(manage_channels=True)
async def lock(ctx):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = False

    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.send("🔒 Channel locked. Members can no longer send messages here.")


@bot.command()
@commands.has_permissions(manage_channels=True)
async def unlock(ctx):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = None

    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.send("🔓 Channel unlocked. Members can send messages again.")


@bot.command()
@commands.has_permissions(manage_channels=True)
async def slowmode(ctx, seconds: int):
    if seconds < 0:
        await ctx.send("Slowmode seconds cannot be negative.")
        return

    if seconds > 21600:
        await ctx.send("Slowmode cannot be more than 21600 seconds, which is 6 hours.")
        return

    await ctx.channel.edit(slowmode_delay=seconds)

    if seconds == 0:
        await ctx.send("Slowmode disabled.")
    else:
        await ctx.send(f"🐢 Slowmode set to {seconds} seconds.")


@bot.event
async def on_member_join(member):
    global raid_recent_joins

    now = datetime.datetime.now(datetime.UTC)

    # Auto-role
    role = discord.utils.get(member.guild.roles, name="Member")

    if role is not None:
        try:
            await member.add_roles(role)
        except discord.Forbidden:
            print("I do not have permission to add the Member role.")

    # Welcome message
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL_NAME)

    if channel is not None:
        await channel.send(f"👋 Welcome {member.mention} to **{member.guild.name}**!")

    # Mod log
    await send_mod_log(
        member.guild,
        "✅ Member Joined",
        f"{member.mention} joined the server."
    )

    # Raid protection
    if not raid_mode_enabled:
        return

    raid_recent_joins.append(now)

    raid_recent_joins = [
        join_time for join_time in raid_recent_joins
        if (now - join_time).total_seconds() <= RAID_JOIN_SECONDS
    ]

    account_age = now - member.created_at

    if account_age.days < RAID_NEW_ACCOUNT_DAYS:
        try:
            await member.timeout(
                datetime.timedelta(minutes=RAID_TIMEOUT_MINUTES),
                reason="Raid mode: new account joined."
            )

            await send_mod_log(
                member.guild,
                "🚨 Raid Mode Action",
                f"{member.mention} was timed out for {RAID_TIMEOUT_MINUTES} minutes because their account is newer than {RAID_NEW_ACCOUNT_DAYS} days."
            )

        except discord.Forbidden:
            await send_mod_log(
                member.guild,
                "⚠️ Raid Mode Failed",
                f"I could not timeout {member.mention}. My role may be too low."
            )

    if len(raid_recent_joins) >= RAID_JOIN_LIMIT:
        await send_mod_log(
            member.guild,
            "🚨 Possible Raid Detected",
            f"{len(raid_recent_joins)} users joined within {RAID_JOIN_SECONDS} seconds."
        )

# -------------------------
# FILE HELPERS
# -------------------------

def load_json_file(filename, default):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        return default


def save_json_file(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


levels_data = load_json_file(LEVELS_FILE, {})
reaction_roles_data = load_json_file(REACTION_ROLES_FILE, {})
fun_data = load_json_file(BOT_FUN_FILE, {
    "quotes": [],
    "todos": {},
    "notes": {},
    "birthdays": {},
    "timezones": {},
    "pronouns": {},
    "intros": {},
    "afk": {},
    "last_seen": {},
    "rivals": {},
    "custom_commands": {},
    "economy": {},
    "inventories": {},
    "achievements": {},
    "starboard": {
        "enabled": True,
        "threshold": 3,
        "channel": "starboard",
        "posted": {}
    },
    "giveaways": {},
    "feature_flags": {
        "ai": True,
        "imagine": True
    }
})

for key, default_value in {
    "quotes": [],
    "todos": {},
    "notes": {},
    "birthdays": {},
    "timezones": {},
    "pronouns": {},
    "intros": {},
    "afk": {},
    "last_seen": {},
    "rivals": {},
    "custom_commands": {},
    "economy": {},
    "inventories": {},
    "achievements": {},
    "giveaways": {},
    "feature_flags": {}
}.items():
    fun_data.setdefault(key, default_value)

fun_data["feature_flags"].setdefault("ai", True)
fun_data["feature_flags"].setdefault("imagine", True)

fun_data.setdefault("starboard", {})
fun_data["starboard"].setdefault("enabled", True)
fun_data["starboard"].setdefault("threshold", 3)
fun_data["starboard"].setdefault("channel", "starboard")
fun_data["starboard"].setdefault("posted", {})


def save_fun_data():
    save_json_file(BOT_FUN_FILE, fun_data)


def fun_user_key(user):
    return str(user.id)


def short_text(text, limit=1800):
    if len(text) <= limit:
        return text

    return text[:limit - 3] + "..."


def split_options(text):
    if text is None:
        return []

    separator = "|" if "|" in text else ","
    return [option.strip() for option in text.split(separator) if option.strip()]


async def simple_poll(ctx, title, options):
    emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
    options = options[:9]

    if len(options) < 2:
        await ctx.send("Give me at least two options, separated by commas or `|`.")
        return

    lines = [f"**{title}**"]

    for index, option in enumerate(options):
        lines.append(f"{emojis[index]} {option}")

    message = await ctx.send("\n".join(lines))

    for index in range(len(options)):
        await message.add_reaction(emojis[index])


ECONOMY_SHOP = {
    "cookie": {
        "price": 25,
        "description": "A tiny flex snack."
    },
    "vip-pass": {
        "price": 250,
        "description": "Looks expensive. Does nothing. Perfect."
    },
    "lucky-charm": {
        "price": 500,
        "description": "Bragging rights with imaginary sparkle."
    },
    "crown": {
        "price": 1000,
        "description": "For people who need the chat to know."
    }
}

ACHIEVEMENT_DEFINITIONS = {
    "first_steps": "Used the bot enough to enter the system.",
    "getting_paid": "Earned coins for the first time.",
    "shopper": "Bought something from the shop.",
    "collector": "Collected at least 3 inventory items.",
    "quote_keeper": "Saved a quote.",
    "star_maker": "Got a message posted to the starboard.",
    "giver": "Gifted coins to another member."
}


def get_economy_account(user):
    key = fun_user_key(user)

    if key not in fun_data["economy"]:
        fun_data["economy"][key] = {
            "coins": 0,
            "last_daily": None,
            "worked": 0
        }

    return fun_data["economy"][key]


def get_inventory(user):
    key = fun_user_key(user)
    fun_data["inventories"].setdefault(key, {})
    return fun_data["inventories"][key]


async def award_achievement(channel, user, achievement_id):
    key = fun_user_key(user)
    user_achievements = fun_data["achievements"].setdefault(key, [])

    if achievement_id in user_achievements:
        return False

    user_achievements.append(achievement_id)
    save_fun_data()
    achievement_name = achievement_id.replace("_", " ").title()
    await channel.send(f"{user.mention} unlocked achievement: **{achievement_name}**")
    return True


async def run_custom_command(message):
    if not message.content.startswith("!"):
        return False

    parts = message.content[1:].split(" ", 1)

    if not parts:
        return False

    command_name = parts[0].lower()
    command_text = fun_data["custom_commands"].get(command_name)

    if command_text is None:
        return False

    text = command_text.replace("{user}", message.author.mention)
    text = text.replace("{server}", message.guild.name)
    text = text.replace("{channel}", message.channel.mention)
    await message.channel.send(short_text(text, 1900))
    return True


async def maybe_post_starboard(payload):
    if str(payload.emoji) != "⭐":
        return

    settings = fun_data["starboard"]

    if not settings.get("enabled", True):
        return

    if str(payload.message_id) in settings.get("posted", {}):
        return

    guild = bot.get_guild(payload.guild_id)

    if guild is None:
        return

    source_channel = guild.get_channel(payload.channel_id)

    if source_channel is None:
        return

    try:
        message = await source_channel.fetch_message(payload.message_id)
    except (discord.NotFound, discord.HTTPException):
        return

    star_count = 0

    for reaction in message.reactions:
        if str(reaction.emoji) == "⭐":
            star_count = reaction.count
            break

    if star_count < int(settings.get("threshold", 3)):
        return

    starboard_channel = discord.utils.get(guild.text_channels, name=settings.get("channel", "starboard"))

    if starboard_channel is None:
        return

    embed = discord.Embed(
        description=message.content[:1800] or "*No text content*",
        color=discord.Color.gold(),
        timestamp=message.created_at
    )
    embed.set_author(name=message.author.display_name, icon_url=message.author.display_avatar.url)
    embed.add_field(name="Source", value=f"[Jump to message]({message.jump_url})", inline=False)
    embed.set_footer(text=f"⭐ {star_count} | #{source_channel.name}")

    if message.attachments:
        first_attachment = message.attachments[0]

        if first_attachment.content_type and first_attachment.content_type.startswith("image/"):
            embed.set_image(url=first_attachment.url)

    posted_message = await starboard_channel.send(embed=embed)
    settings["posted"][str(payload.message_id)] = posted_message.id
    save_fun_data()
    await award_achievement(source_channel, message.author, "star_maker")


# -------------------------
# FUN / SOCIAL COMMANDS
# -------------------------

COMPLIMENTS = [
    "has elite main-character timing.",
    "makes the server noticeably better.",
    "has suspiciously good taste.",
    "is carrying the vibes today.",
    "has rare sparkly-brain energy."
]

ROASTS = [
    "you type like autocorrect gave up and moved away.",
    "your Wi-Fi has more commitment than your arguments.",
    "you have the energy of a loading screen.",
    "your plans have side quests and no main quest.",
    "you are the reason patch notes say 'minor fixes'."
]

VIBES = [
    "lawful tired",
    "chaotic helpful",
    "sleep-deprived wizard",
    "certified side quest",
    "final boss in pajamas",
    "walking patch note",
    "premium background character"
]

TRUTHS = [
    "What is your most irrational fear?",
    "What is a hill you would absolutely die on?",
    "What is something you pretend to understand?",
    "Who in this server gives the best advice?",
    "What is your most embarrassing favorite song?"
]

DARES = [
    "Send your last used emoji with no explanation.",
    "Compliment the next person who messages.",
    "Speak only in questions for 5 minutes.",
    "Post a dramatic review of the last thing you ate.",
    "Change your nickname for 10 minutes."
]

SIDE_QUESTS = [
    "Find a meme that describes your day.",
    "Hydrate, then report back like it was a mission.",
    "Ask someone what they are working on.",
    "Post a song that matches the current server mood.",
    "Say one oddly specific nice thing about someone here."
]


@bot.group(invoke_without_command=True)
async def quote(ctx):
    await ctx.send("Use `!quote add @user text`, `!quote random`, or `!quote battle @user @user`.")


@quote.command(name="add")
async def quote_add(ctx, member: discord.Member = None, *, text=None):
    if member is None or text is None:
        await ctx.send("Use it like this: `!quote add @user quote text`")
        return

    fun_data["quotes"].append({
        "user_id": member.id,
        "user_name": member.display_name,
        "text": text,
        "saved_by": ctx.author.id
    })
    save_fun_data()
    await ctx.send(f"Saved quote for {member.mention}.")
    await award_achievement(ctx.channel, ctx.author, "quote_keeper")


@quote.command(name="random")
async def quote_random(ctx, member: discord.Member = None):
    quotes = fun_data["quotes"]

    if member is not None:
        quotes = [quote_item for quote_item in quotes if quote_item["user_id"] == member.id]

    if not quotes:
        await ctx.send("No quotes saved yet.")
        return

    quote_item = random.choice(quotes)
    await ctx.send(f"**{quote_item['user_name']} once said:**\n> {short_text(quote_item['text'], 1500)}")


@quote.command(name="battle")
async def quote_battle(ctx, first: discord.Member = None, second: discord.Member = None):
    if first is None or second is None:
        await ctx.send("Use it like this: `!quote battle @user @user`")
        return

    first_quotes = [quote_item for quote_item in fun_data["quotes"] if quote_item["user_id"] == first.id]
    second_quotes = [quote_item for quote_item in fun_data["quotes"] if quote_item["user_id"] == second.id]

    if not first_quotes or not second_quotes:
        await ctx.send("Both users need at least one saved quote.")
        return

    message = await ctx.send(
        "**Quote Battle**\n"
        f"1. {first.display_name}: {random.choice(first_quotes)['text']}\n\n"
        f"2. {second.display_name}: {random.choice(second_quotes)['text']}"
    )
    await message.add_reaction("1️⃣")
    await message.add_reaction("2️⃣")


@bot.command()
async def roastme(ctx):
    await ctx.send(f"{ctx.author.mention}, {random.choice(ROASTS)}")


@bot.command()
async def compliment(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.send(f"{member.mention} {random.choice(COMPLIMENTS)}")


@bot.command()
async def ship(ctx, first: discord.Member = None, second: discord.Member = None):
    first = first or ctx.author
    second = second or ctx.author
    seed = f"{min(first.id, second.id)}-{max(first.id, second.id)}"
    score = int(hashlib.sha256(seed.encode()).hexdigest(), 16) % 101
    await ctx.send(f"{first.display_name} x {second.display_name}: **{score}%** compatibility.")


@bot.command()
async def aura(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.send(f"{member.mention} has **{random.randint(-50, 150)} aura** today.")


@bot.command()
async def vibe(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.send(f"{member.mention}'s vibe: **{random.choice(VIBES)}**.")


@bot.command(name="8ball")
async def eight_ball(ctx, *, question=None):
    if question is None:
        await ctx.send("Ask a question like `!8ball will I win?`")
        return

    await ctx.send(random.choice(["Yes.", "No.", "Maybe.", "Absolutely.", "Ask again after snacks.", "The signs say yikes."]))


@bot.command()
async def wouldyourather(ctx):
    options = random.choice([
        ["have unlimited snacks", "have unlimited naps"],
        ["never lag again", "never lose your charger again"],
        ["know every language", "master every instrument"],
        ["teleport anywhere", "pause time for 10 minutes a day"]
    ])
    await simple_poll(ctx, "Would you rather...", options)


@bot.command()
async def truth(ctx):
    await ctx.send(random.choice(TRUTHS))


@bot.command()
async def dare(ctx):
    await ctx.send(random.choice(DARES))


@bot.command()
async def hotseat(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.send(f"{member.mention}, hot seat: {random.choice(TRUTHS)}")


@bot.command()
async def sidequest(ctx):
    await ctx.send(f"Side quest: **{random.choice(SIDE_QUESTS)}**")


@bot.command()
async def dailychallenge(ctx):
    await sidequest.callback(ctx)


@bot.command()
async def canonize(ctx, *, text=None):
    if text is None and ctx.message.reference is not None:
        try:
            referenced = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            text = referenced.content
        except (discord.NotFound, discord.HTTPException):
            text = None

    if text is None:
        await ctx.send("Reply to a message with `!canonize` or use `!canonize text`.")
        return

    await ctx.send(f"Server canon established:\n> {short_text(text, 1500)}")


@bot.command()
async def receipts(ctx, member: discord.Member = None):
    member = member or ctx.author
    quotes = [quote_item for quote_item in fun_data["quotes"] if quote_item["user_id"] == member.id]

    if not quotes:
        await ctx.send("No saved receipts for that user. Start with `!quote add @user text`.")
        return

    quote_item = random.choice(quotes)
    await ctx.send(f"Receipt for {member.mention}:\n> {short_text(quote_item['text'], 1500)}")


@bot.command()
async def unhingedsummary(ctx):
    messages = []

    async for message in ctx.channel.history(limit=30):
        if not message.author.bot and message.content:
            messages.append(message)

    word_count = sum(len(message.content.split()) for message in messages)
    await ctx.send(f"Recent chat summary: **{len(messages)}** messages, **{word_count}** words, and at least **{random.randint(1, 9)}** questionable decisions.")


@bot.command()
async def achievement(ctx, member: discord.Member = None, *, text=None):
    member = member or ctx.author
    text = text or random.choice(["Questionable Excellence", "Accidental Genius", "Certified Chaos", "Actually Helpful"])
    await ctx.send(f"{member.mention} unlocked achievement: **{text}**")


@bot.command()
async def patchnotes(ctx, member: discord.Member = None):
    member = member or ctx.author
    notes = ["+2 confidence", "reduced overthinking by 4 percent", "added side quest energy", "known issue: still tired"]
    await ctx.send(f"**{member.display_name} Patch Notes**\n- " + "\n- ".join(random.sample(notes, 3)))


@bot.command()
async def alignment(ctx, member: discord.Member = None):
    member = member or ctx.author
    await ctx.send(f"{member.mention}'s alignment: **{random.choice(['lawful tired', 'neutral snacky', 'chaotic helpful', 'true confused'])}**")


@bot.command()
async def quickpoll(ctx, *, text=None):
    await simple_poll(ctx, "Quick Poll", split_options(text))


@bot.command()
async def remindme(ctx, minutes: int = None, *, text=None):
    if minutes is None or text is None:
        await ctx.send("Use it like this: `!remindme 10 drink water`")
        return

    if minutes < 1 or minutes > 1440:
        await ctx.send("Reminder time must be between 1 and 1440 minutes.")
        return

    await ctx.send(f"I will remind you in {minutes} minute(s).")
    await asyncio.sleep(minutes * 60)
    await ctx.send(f"{ctx.author.mention} reminder: {text}")


@bot.command()
async def noteself(ctx, *, text=None):
    key = fun_user_key(ctx.author)

    if text is None:
        notes = fun_data["notes"].get(key, [])
        await ctx.send("\n".join(notes[-5:]) or "No notes yet.")
        return

    fun_data["notes"].setdefault(key, []).append(text)
    save_fun_data()
    await ctx.send("Note saved.")


@bot.group(invoke_without_command=True)
async def todo(ctx):
    todos = fun_data["todos"].get(fun_user_key(ctx.author), [])
    await ctx.send("\n".join(f"{index}. {item}" for index, item in enumerate(todos, start=1)) or "No todos yet.")


@todo.command(name="add")
async def todo_add(ctx, *, text=None):
    if text is None:
        await ctx.send("Use it like this: `!todo add finish homework`")
        return

    fun_data["todos"].setdefault(fun_user_key(ctx.author), []).append(text)
    save_fun_data()
    await ctx.send("Todo added.")


@todo.command(name="done")
async def todo_done(ctx, index: int = None):
    todos = fun_data["todos"].get(fun_user_key(ctx.author), [])

    if index is None or index < 1 or index > len(todos):
        await ctx.send("Give me a valid todo number.")
        return

    completed = todos.pop(index - 1)
    save_fun_data()
    await ctx.send(f"Completed: **{completed}**")


@bot.command()
async def coinflip(ctx):
    await ctx.send(random.choice(["Heads", "Tails"]))


@bot.command()
async def dice(ctx, sides: int = 6):
    if sides < 2 or sides > 1000:
        await ctx.send("Dice sides must be between 2 and 1000.")
        return

    await ctx.send(f"You rolled **{random.randint(1, sides)}**.")


@bot.command()
async def choice(ctx, *, options=None):
    choices = split_options(options)

    if not choices:
        await ctx.send("Use it like this: `!choice pizza, tacos, sushi`")
        return

    await ctx.send(f"I choose: **{random.choice(choices)}**")


@bot.command()
async def profileflex(ctx, member: discord.Member = None):
    member = member or ctx.author
    xp_data = levels_data.get(str(member.id), {"xp": 0, "messages": 0})
    await ctx.send(
        f"**{member.display_name}'s Flex Card**\n"
        f"Messages tracked: **{xp_data['messages']}**\n"
        f"XP: **{xp_data['xp']}**\n"
        f"Vibe: **{random.choice(VIBES)}**"
    )


@bot.command()
async def serverstats(ctx):
    await ctx.send(
        f"**{ctx.guild.name} Stats**\n"
        f"Members: **{ctx.guild.member_count}**\n"
        f"Channels: **{len(ctx.guild.channels)}**\n"
        f"Roles: **{len(ctx.guild.roles)}**"
    )


@bot.command()
async def whois(ctx, member: discord.Member = None):
    member = member or ctx.author
    joined = member.joined_at.strftime("%Y-%m-%d") if member.joined_at else "unknown"
    created = member.created_at.strftime("%Y-%m-%d")
    await ctx.send(f"**{member.display_name}**\nJoined: **{joined}**\nCreated: **{created}**")


@bot.command()
async def emojienlarge(ctx, emoji=None):
    if emoji is None:
        await ctx.send("Use it like this: `!emojienlarge :emoji:`")
        return

    match = re.match(r"<a?:\w+:(\d+)>", emoji)

    if not match:
        await ctx.send("That needs to be a custom Discord emoji.")
        return

    emoji_id = match.group(1)
    extension = "gif" if emoji.startswith("<a:") else "png"
    await ctx.send(f"https://cdn.discordapp.com/emojis/{emoji_id}.{extension}")


# -------------------------
# CUSTOM COMMANDS / ECONOMY / SERVER SYSTEMS
# -------------------------

@bot.group(name="cmd", invoke_without_command=True)
async def custom_command_group(ctx):
    await ctx.send("Use `!cmd add name response`, `!cmd remove name`, or `!cmd list`.")


@custom_command_group.command(name="add")
@commands.has_permissions(manage_guild=True)
async def custom_command_add(ctx, name=None, *, response=None):
    if name is None or response is None:
        await ctx.send("Use it like this: `!cmd add hello Hello {user}!`")
        return

    name = name.lower().strip()

    if not re.match(r"^[a-z0-9_-]{2,24}$", name):
        await ctx.send("Command names must be 2-24 characters and use only letters, numbers, `_`, or `-`.")
        return

    if bot.get_command(name) is not None:
        await ctx.send("That name is already used by a built-in command.")
        return

    fun_data["custom_commands"][name] = response
    save_fun_data()
    await ctx.send(f"Custom command `!{name}` saved.")


@custom_command_group.command(name="remove")
@commands.has_permissions(manage_guild=True)
async def custom_command_remove(ctx, name=None):
    if name is None:
        await ctx.send("Use it like this: `!cmd remove hello`")
        return

    removed = fun_data["custom_commands"].pop(name.lower(), None)
    save_fun_data()
    await ctx.send("Custom command removed." if removed else "I could not find that custom command.")


@custom_command_group.command(name="list")
async def custom_command_list(ctx):
    names = sorted(fun_data["custom_commands"].keys())

    if not names:
        await ctx.send("No custom commands yet.")
        return

    await ctx.send("Custom commands: " + ", ".join(f"`!{name}`" for name in names[:50]))


@bot.command(aliases=["bal"])
async def balance(ctx, member: discord.Member = None):
    member = member or ctx.author
    account = get_economy_account(member)
    await ctx.send(f"{member.mention} has **{account['coins']} coins**.")


@bot.command()
async def daily(ctx):
    account = get_economy_account(ctx.author)
    today = datetime.datetime.now(datetime.UTC).date().isoformat()

    if account.get("last_daily") == today:
        await ctx.send("You already claimed your daily coins today.")
        return

    amount = random.randint(100, 175)
    account["coins"] += amount
    account["last_daily"] = today
    save_fun_data()
    await ctx.send(f"{ctx.author.mention} claimed **{amount} coins**.")
    await award_achievement(ctx.channel, ctx.author, "getting_paid")


@bot.command()
@commands.cooldown(1, 60, commands.BucketType.user)
async def work(ctx):
    account = get_economy_account(ctx.author)
    amount = random.randint(25, 90)
    jobs = ["debugged a haunted spreadsheet", "sorted invisible boxes", "moderated a staring contest", "delivered premium air", "organized the server basement"]

    account["coins"] += amount
    account["worked"] = account.get("worked", 0) + 1
    save_fun_data()
    await ctx.send(f"{ctx.author.mention} {random.choice(jobs)} and earned **{amount} coins**.")
    await award_achievement(ctx.channel, ctx.author, "getting_paid")


@bot.command()
async def shop(ctx):
    lines = ["**Shop**"]

    for item_name, item in ECONOMY_SHOP.items():
        lines.append(f"`{item_name}` - **{item['price']} coins** - {item['description']}")

    await ctx.send("\n".join(lines))


@bot.command()
async def buy(ctx, item_name=None, amount: int = 1):
    if item_name is None:
        await ctx.send("Use it like this: `!buy cookie`")
        return

    item_name = item_name.lower()
    item = ECONOMY_SHOP.get(item_name)

    if item is None:
        await ctx.send("That item is not in the shop.")
        return

    if amount < 1 or amount > 25:
        await ctx.send("Amount must be between 1 and 25.")
        return

    account = get_economy_account(ctx.author)
    total_cost = item["price"] * amount

    if account["coins"] < total_cost:
        await ctx.send(f"You need **{total_cost} coins**, but you only have **{account['coins']}**.")
        return

    inventory = get_inventory(ctx.author)
    account["coins"] -= total_cost
    inventory[item_name] = inventory.get(item_name, 0) + amount
    save_fun_data()

    await ctx.send(f"{ctx.author.mention} bought **{amount}x {item_name}**.")
    await award_achievement(ctx.channel, ctx.author, "shopper")

    if sum(inventory.values()) >= 3:
        await award_achievement(ctx.channel, ctx.author, "collector")


@bot.command(aliases=["inv"])
async def inventory(ctx, member: discord.Member = None):
    member = member or ctx.author
    inventory_data = get_inventory(member)

    if not inventory_data:
        await ctx.send(f"{member.mention} has an empty inventory.")
        return

    lines = [f"**{member.display_name}'s Inventory**"]

    for item_name, amount in sorted(inventory_data.items()):
        lines.append(f"{item_name}: **{amount}**")

    await ctx.send("\n".join(lines))


@bot.command()
async def gift(ctx, member: discord.Member = None, amount: int = None):
    if member is None or amount is None:
        await ctx.send("Use it like this: `!gift @user 100`")
        return

    if member.bot or member.id == ctx.author.id:
        await ctx.send("Pick another human member.")
        return

    if amount < 1:
        await ctx.send("Gift amount must be positive.")
        return

    sender = get_economy_account(ctx.author)
    receiver = get_economy_account(member)

    if sender["coins"] < amount:
        await ctx.send("You do not have enough coins.")
        return

    sender["coins"] -= amount
    receiver["coins"] += amount
    save_fun_data()
    await ctx.send(f"{ctx.author.mention} gifted **{amount} coins** to {member.mention}.")
    await award_achievement(ctx.channel, ctx.author, "giver")


@bot.command()
async def bet(ctx, amount: int = None):
    if amount is None:
        await ctx.send("Use it like this: `!bet 50`")
        return

    if amount < 1 or amount > 1000:
        await ctx.send("Bet amount must be between 1 and 1000.")
        return

    account = get_economy_account(ctx.author)

    if account["coins"] < amount:
        await ctx.send("You do not have enough coins.")
        return

    if random.random() < 0.48:
        account["coins"] += amount
        result = f"won **{amount} coins**"
    else:
        account["coins"] -= amount
        result = f"lost **{amount} coins**"

    save_fun_data()
    await ctx.send(f"{ctx.author.mention} {result}. Balance: **{account['coins']} coins**.")


@bot.command()
async def achievements(ctx, member: discord.Member = None):
    member = member or ctx.author
    unlocked = fun_data["achievements"].get(fun_user_key(member), [])

    if not unlocked:
        await ctx.send(f"{member.mention} has no achievements yet.")
        return

    lines = [f"**{member.display_name}'s Achievements**"]

    for achievement_id in unlocked:
        title = achievement_id.replace("_", " ").title()
        description = ACHIEVEMENT_DEFINITIONS.get(achievement_id, "Unlocked.")
        lines.append(f"**{title}** - {description}")

    await ctx.send("\n".join(lines))


@bot.group(invoke_without_command=True)
async def starboard(ctx):
    settings = fun_data["starboard"]
    status = "enabled" if settings.get("enabled", True) else "disabled"
    await ctx.send(
        f"Starboard is **{status}**. Channel: `#{settings.get('channel', 'starboard')}`, "
        f"threshold: **{settings.get('threshold', 3)}**."
    )


@starboard.command(name="on")
@commands.has_permissions(manage_guild=True)
async def starboard_on(ctx):
    fun_data["starboard"]["enabled"] = True
    save_fun_data()
    await ctx.send("Starboard enabled.")


@starboard.command(name="off")
@commands.has_permissions(manage_guild=True)
async def starboard_off(ctx):
    fun_data["starboard"]["enabled"] = False
    save_fun_data()
    await ctx.send("Starboard disabled.")


@starboard.command(name="threshold")
@commands.has_permissions(manage_guild=True)
async def starboard_threshold(ctx, amount: int = None):
    if amount is None or amount < 1 or amount > 25:
        await ctx.send("Use a threshold between 1 and 25.")
        return

    fun_data["starboard"]["threshold"] = amount
    save_fun_data()
    await ctx.send(f"Starboard threshold set to **{amount}**.")


@starboard.command(name="channel")
@commands.has_permissions(manage_guild=True)
async def starboard_channel(ctx, channel: discord.TextChannel = None):
    if channel is None:
        await ctx.send("Use it like this: `!starboard channel #starboard`")
        return

    fun_data["starboard"]["channel"] = channel.name
    save_fun_data()
    await ctx.send(f"Starboard channel set to {channel.mention}.")


@bot.command()
@commands.has_permissions(manage_guild=True)
async def giveaway(ctx, minutes: int = None, *, prize=None):
    if minutes is None or prize is None:
        await ctx.send("Use it like this: `!giveaway 10 Nitro`")
        return

    if minutes < 1 or minutes > 1440:
        await ctx.send("Giveaway length must be between 1 and 1440 minutes.")
        return

    message = await ctx.send(
        f"**Giveaway**\nPrize: **{prize}**\nReact with 🎉 to enter.\nEnds in **{minutes} minute(s)**."
    )
    await message.add_reaction("🎉")

    fun_data["giveaways"][str(message.id)] = {
        "prize": prize,
        "channel_id": ctx.channel.id,
        "host_id": ctx.author.id
    }
    save_fun_data()

    await asyncio.sleep(minutes * 60)

    try:
        giveaway_message = await ctx.channel.fetch_message(message.id)
    except (discord.NotFound, discord.HTTPException):
        fun_data["giveaways"].pop(str(message.id), None)
        save_fun_data()
        return

    entrants = []

    for reaction in giveaway_message.reactions:
        if str(reaction.emoji) == "🎉":
            async for user in reaction.users():
                if not user.bot:
                    entrants.append(user)

    fun_data["giveaways"].pop(str(message.id), None)
    save_fun_data()

    if not entrants:
        await ctx.send(f"Giveaway ended for **{prize}**, but nobody entered.")
        return

    winner = random.choice(entrants)
    await ctx.send(f"🎉 Giveaway winner for **{prize}**: {winner.mention}")


# -------------------------
# HELP / ASSIST
# -------------------------

@bot.command(name="help")
async def custom_help(ctx):
    embed = discord.Embed(
        title="Migatito Bot Help",
        description="Here are the command categories.",
        color=discord.Color.orange()
    )

    embed.add_field(
        name="🛡️ Moderation",
        value=(
            "`!warn @user reason`\n"
            "`!warningscheck @user`\n"
            "`!clearwarnings @user`\n"
            "`!mute @user minutes reason`\n"
            "`!unmute @user`\n"
            "`!kick @user reason`\n"
            "`!ban @user reason`\n"
            "`!unban username#0000`\n"
            "`!purge amount`\n"
            "`!lock`\n"
            "`!unlock`\n"
            "`!slowmode seconds`"
        ),
        inline=False
    )

    embed.add_field(
        name="🤖 Filters",
        value=(
            "`!badfilter on/off`\n"
            "`!spamfilter on/off`"
        ),
        inline=False
    )

    embed.add_field(
        name="🎵 Music",
        value=(
            "`!join`\n"
            "`!ytplay song name or YouTube URL`\n"
            "`!pause`\n"
            "`!resume`\n"
            "`!skip`\n"
            "`!queue`\n"
            "`!volume 50`\n"
            "`!stop`\n"
            "`!leave`"
        ),
        inline=False
    )

    embed.add_field(
        name="🎫 Tickets / Reports / Suggestions",
        value=(
            "`!ticket reason`\n"
            "`!close`\n"
            "`!report @user reason`\n"
            "`!suggest suggestion text`"
        ),
        inline=False
    )

    embed.add_field(
        name="⭐ Levels",
        value=(
            "`!level`\n"
            "`!level @user`\n"
            "`!leaderboard`"
        ),
        inline=False
    )

    embed.add_field(
        name="🎭 Roles",
        value=(
            "`!reactionrole @role emoji`\n"
            "Example: `!reactionrole @Gamer 🎮`"
        ),
        inline=False
    )

    embed.add_field(
        name="💬 Utility / AI",
        value=(
            "`!assist`\n"
            "`!say message`\n"
            "`!deleteall`\n"
            "`!ai question`\n"
            "`!aidestroy` / `!aiadd`\n"
            "`!imaginedestroy` / `!imagineadd`\n"
            "`!remindme minutes text`\n"
            "`!noteself text`\n"
            "`!todo add text`\n"
            "`!choice a, b, c`\n"
            "`!dice sides`\n"
            "`!coinflip`"
        ),
        inline=False
    )

    embed.add_field(
        name="Fun / Social",
        value=(
            "`!roastme`\n"
            "`!compliment @user`\n"
            "`!ship @user @user`\n"
            "`!aura @user`\n"
            "`!vibe @user`\n"
            "`!8ball question`\n"
            "`!wouldyourather`\n"
            "`!truth`\n"
            "`!dare`\n"
            "`!dailychallenge`"
        ),
        inline=False
    )

    embed.add_field(
        name="Server Bits",
        value=(
            "`!quote add @user text`\n"
            "`!quote random`\n"
            "`!quote battle @user @user`\n"
            "`!canonize text`\n"
            "`!receipts @user`\n"
            "`!unhingedsummary`\n"
            "`!achievement @user text`\n"
            "`!patchnotes @user`\n"
            "`!alignment @user`"
        ),
        inline=False
    )

    embed.add_field(
        name="Profiles / Utility",
        value=(
            "`!profileflex @user`\n"
            "`!quickpoll a, b, c`\n"
            "`!serverstats`\n"
            "`!whois @user`\n"
            "`!emojienlarge emoji`"
        ),
        inline=False
    )

    embed.add_field(
        name="Economy / Achievements",
        value=(
            "`!daily`\n"
            "`!work`\n"
            "`!balance`\n"
            "`!shop`\n"
            "`!buy item`\n"
            "`!inventory`\n"
            "`!gift @user amount`\n"
            "`!bet amount`\n"
            "`!achievements`"
        ),
        inline=False
    )

    embed.add_field(
        name="Server Systems",
        value=(
            "`!cmd add name response`\n"
            "`!cmd list`\n"
            "`!starboard`\n"
            "`!starboard threshold amount`\n"
            "`!starboard channel #channel`\n"
            "`!giveaway minutes prize`"
        ),
        inline=False
    )

    await ctx.send(embed=embed)


@bot.command()
async def assist(ctx):
    await ctx.send(
        "Hey! What would you need help with?\n\n"
        "Use `!help` to see all command categories.\n\n"
        "Quick examples:\n"
        "`!ai your question` - ask the AI\n"
        "`!imagine prompt` - generate an image\n"
        "`!ytplay song name` - play YouTube music\n"
        "`!ticket reason` - create a support ticket"
    )


# -------------------------
# EXTRA MODERATION
# -------------------------

@bot.command()
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, minutes: int, *, reason="No reason given"):
    try:
        await member.timeout(datetime.timedelta(minutes=minutes), reason=reason)
        await ctx.send(f"🔇 {member.mention} was muted for {minutes} minutes. Reason: {reason}")
    except discord.Forbidden:
        await ctx.send("I cannot mute that user. My role may be too low.")
    except discord.HTTPException:
        await ctx.send("Something went wrong while trying to mute that user.")


@bot.command()
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, member: discord.Member):
    try:
        await member.timeout(None)
        await ctx.send(f"🔊 {member.mention} was unmuted.")
    except discord.Forbidden:
        await ctx.send("I cannot unmute that user. My role may be too low.")
    except discord.HTTPException:
        await ctx.send("Something went wrong while trying to unmute that user.")


@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason given"):
    try:
        await member.kick(reason=reason)
        await ctx.send(f"👢 {member.mention} was kicked. Reason: {reason}")
    except discord.Forbidden:
        await ctx.send("I cannot kick that user. My role may be too low.")


@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason given"):
    try:
        await member.ban(reason=reason)
        await ctx.send(f"🔨 {member.mention} was banned. Reason: {reason}")
    except discord.Forbidden:
        await ctx.send("I cannot ban that user. My role may be too low.")


@bot.command()
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, user_name):
    banned_users = [entry async for entry in ctx.guild.bans()]

    for ban_entry in banned_users:
        user = ban_entry.user

        if str(user).lower() == user_name.lower() or user.name.lower() == user_name.lower():
            await ctx.guild.unban(user)
            await ctx.send(f"✅ Unbanned {user}.")
            return

    await ctx.send("I could not find that banned user.")


# -------------------------
# REPORTS / SUGGESTIONS / RULES
# -------------------------

@bot.command()
async def rules(ctx):
    await ctx.send(
        "**Server Rules**\n"
        "1. Be respectful.\n"
        "2. No spam.\n"
        "3. No slurs or hateful language.\n"
        "4. No NSFW content.\n"
        "5. Listen to staff.\n"
        "6. Do not abuse bot commands."
    )


@bot.command()
async def suggest(ctx, *, suggestion=None):
    if suggestion is None:
        await ctx.send("Use it like this: `!suggest add a trading channel`")
        return

    embed = discord.Embed(
        title="💡 New Suggestion",
        description=suggestion,
        color=discord.Color.orange()
    )

    embed.set_footer(text=f"Suggested by {ctx.author}")

    suggestion_message = await ctx.send(embed=embed)
    await suggestion_message.add_reaction("✅")
    await suggestion_message.add_reaction("❌")


@bot.command()
async def report(ctx, member: discord.Member = None, *, reason=None):
    if member is None or reason is None:
        await ctx.send("Use it like this: `!report @user reason`")
        return

    mod_channel = discord.utils.get(ctx.guild.text_channels, name=LOG_CHANNEL_NAME)

    if mod_channel is None:
        await ctx.send(f"I could not find a channel named `{LOG_CHANNEL_NAME}`.")
        return

    embed = discord.Embed(
        title="🚨 User Report",
        color=discord.Color.red()
    )

    embed.add_field(name="Reported User", value=member.mention, inline=False)
    embed.add_field(name="Reported By", value=ctx.author.mention, inline=False)
    embed.add_field(name="Reason", value=reason, inline=False)

    await mod_channel.send(embed=embed)
    await ctx.send("Report sent to the moderators.")


# -------------------------
# TICKET SYSTEM
# -------------------------

@bot.command()
async def ticket(ctx, *, reason="No reason given"):
    category = discord.utils.get(ctx.guild.categories, name=TICKET_CATEGORY_NAME)

    if category is None:
        category = await ctx.guild.create_category(TICKET_CATEGORY_NAME)

    channel_name = f"ticket-{ctx.author.name}".lower().replace(" ", "-")

    existing = discord.utils.get(ctx.guild.text_channels, name=channel_name)

    if existing is not None:
        await ctx.send(f"You already have a ticket open: {existing.mention}")
        return

    overwrites = {
        ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
        ctx.author: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        ctx.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    }

    ticket_channel = await ctx.guild.create_text_channel(
        channel_name,
        category=category,
        overwrites=overwrites
    )

    await ticket_channel.send(
        f"🎫 Ticket created by {ctx.author.mention}\n"
        f"Reason: {reason}\n\n"
        f"Staff can close this with `!close`."
    )

    await ctx.send(f"Ticket created: {ticket_channel.mention}")


@bot.command()
@commands.has_permissions(manage_channels=True)
async def close(ctx):
    if not ctx.channel.name.startswith("ticket-"):
        await ctx.send("This command can only be used inside a ticket channel.")
        return

    await ctx.send("Closing ticket in 5 seconds...")
    await asyncio.sleep(5)
    await ctx.channel.delete()


# -------------------------
# LEVEL SYSTEM
# -------------------------

def get_level_from_xp(xp):
    return int((xp / 100) ** 0.5)


def add_xp(user_id, amount):
    user_id = str(user_id)

    if user_id not in levels_data:
        levels_data[user_id] = {
            "xp": 0,
            "messages": 0
        }

    old_level = get_level_from_xp(levels_data[user_id]["xp"])

    levels_data[user_id]["xp"] += amount
    levels_data[user_id]["messages"] += 1

    new_level = get_level_from_xp(levels_data[user_id]["xp"])

    save_json_file(LEVELS_FILE, levels_data)

    return old_level, new_level


@bot.command()
async def level(ctx, member: discord.Member = None):
    member = member or ctx.author
    user_id = str(member.id)

    if user_id not in levels_data:
        await ctx.send(f"{member.mention} has no XP yet.")
        return

    xp = levels_data[user_id]["xp"]
    messages = levels_data[user_id]["messages"]
    level_number = get_level_from_xp(xp)

    await ctx.send(
        f"⭐ {member.mention}'s Level\n"
        f"Level: **{level_number}**\n"
        f"XP: **{xp}**\n"
        f"Messages: **{messages}**"
    )


@bot.command()
async def leaderboard(ctx):
    if not levels_data:
        await ctx.send("No level data yet.")
        return

    sorted_users = sorted(
        levels_data.items(),
        key=lambda item: item[1]["xp"],
        reverse=True
    )

    text = "**🏆 Leaderboard**\n"

    for index, (user_id, data) in enumerate(sorted_users[:10], start=1):
        member = ctx.guild.get_member(int(user_id))
        name = member.name if member else f"User {user_id}"
        level_number = get_level_from_xp(data["xp"])

        text += f"{index}. **{name}** - Level {level_number}, {data['xp']} XP\n"

    await ctx.send(text)


# -------------------------
# REACTION ROLES
# -------------------------

@bot.command()
@commands.has_permissions(manage_roles=True)
async def reactionrole(ctx, role: discord.Role, emoji):
    embed = discord.Embed(
        title="Reaction Role",
        description=f"React with {emoji} to get the {role.mention} role.",
        color=discord.Color.orange()
    )

    message = await ctx.send(embed=embed)
    await message.add_reaction(emoji)

    reaction_roles_data[str(message.id)] = {
        "emoji": emoji,
        "role_id": role.id
    }

    save_json_file(REACTION_ROLES_FILE, reaction_roles_data)

    await ctx.send("Reaction role created.")


@bot.event
async def on_raw_reaction_add(payload):
    if payload.member is None or payload.member.bot:
        return

    data = reaction_roles_data.get(str(payload.message_id))

    if data is not None and str(payload.emoji) == data["emoji"]:
        guild = bot.get_guild(payload.guild_id)
        role = guild.get_role(data["role_id"])

        if role is not None:
            await payload.member.add_roles(role)

    await maybe_post_starboard(payload)


@bot.event
async def on_raw_reaction_remove(payload):
    data = reaction_roles_data.get(str(payload.message_id))

    if data is None:
        return

    if str(payload.emoji) != data["emoji"]:
        return

    guild = bot.get_guild(payload.guild_id)
    member = guild.get_member(payload.user_id)
    role = guild.get_role(data["role_id"])

    if member is None or role is None:
        return

    await member.remove_roles(role)


# -------------------------
# LOGGING / WELCOME / AUTOROLE
# -------------------------

async def send_mod_log(guild, title, description):
    channel = discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)

    if channel is None:
        return

    embed = discord.Embed(
        title=title,
        description=description,
        color=discord.Color.orange(),
        timestamp=datetime.datetime.now(datetime.UTC)
    )

    await channel.send(embed=embed)


@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return

    if message.guild is None:
        return

    await send_mod_log(
        message.guild,
        "🗑️ Message Deleted",
        f"User: {message.author.mention}\n"
        f"Channel: {message.channel.mention}\n"
        f"Message: {message.content[:1000]}"
    )


@bot.event
async def on_message_edit(before, after):
    if before.author.bot:
        return

    if before.guild is None:
        return

    if before.content == after.content:
        return

    await send_mod_log(
        before.guild,
        "✏️ Message Edited",
        f"User: {before.author.mention}\n"
        f"Channel: {before.channel.mention}\n"
        f"Before: {before.content[:500]}\n"
        f"After: {after.content[:500]}"
    )


@bot.event
async def on_member_join(member):
    role = discord.utils.get(member.guild.roles, name="Member")

    if role is not None:
        try:
            await member.add_roles(role)
        except discord.Forbidden:
            print("I do not have permission to add the Member role.")

    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL_NAME)

    if channel is not None:
        await channel.send(f"👋 Welcome {member.mention} to **{member.guild.name}**!")

    await send_mod_log(
        member.guild,
        "✅ Member Joined",
        f"{member.mention} joined the server."
    )


@bot.event
async def on_member_remove(member):
    await send_mod_log(
        member.guild,
        "🚪 Member Left",
        f"{member} left the server."
    )


# -------------------------
# YOUTUBE MUSIC
# -------------------------

YDL_OPTIONS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "default_search": "ytsearch1",
    "source_address": "0.0.0.0",
    "http_headers": {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9"
    },
    "extractor_args": {
        "youtube": {
            "player_client": ["web"]
        }
    }
}

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn"
}


def get_cookies_file_from_env():
    if not YTDLP_COOKIES_CONTENT:
        return None

    cookies_path = os.path.join(BASE_DIR, "cookies_from_env.txt")

    try:
        cookies_text = YTDLP_COOKIES_CONTENT.strip().strip('"').strip("'")
        cookies_text = cookies_text.replace("\\n", "\n")

        if not (
            cookies_text.startswith("# Netscape")
            or cookies_text.startswith("# HTTP Cookie File")
        ):
            cookies_text = base64.b64decode(cookies_text).decode("utf-8")

        with open(cookies_path, "w", encoding="utf-8") as file:
            file.write(cookies_text)

        return cookies_path

    except Exception as error:
        print("Could not create yt-dlp cookies file from YTDLP_COOKIES_CONTENT.")
        print(error)
        return None


def get_ytdlp_options():
    options = YDL_OPTIONS.copy()
    env_cookies_file = get_cookies_file_from_env()
    cookies_file = YTDLP_COOKIES_FILE

    if cookies_file and not os.path.isabs(cookies_file):
        cookies_file = os.path.join(BASE_DIR, cookies_file)

    if env_cookies_file:
        options["cookiefile"] = env_cookies_file
    elif cookies_file and os.path.exists(cookies_file):
        options["cookiefile"] = cookies_file

    return options


def get_soundcloud_ytdlp_options():
    options = get_ytdlp_options()
    options.pop("extractor_args", None)
    options["default_search"] = "scsearch1"
    return options


def get_cookie_status():
    options = get_ytdlp_options()
    cookiefile = options.get("cookiefile")

    if not cookiefile:
        return "not found", None

    if not os.path.exists(cookiefile):
        return "configured but missing", cookiefile

    try:
        with open(cookiefile, "r", encoding="utf-8", errors="ignore") as file:
            first_line = file.readline().strip()
            content = file.read()

        if first_line.startswith("# Netscape") or first_line.startswith("# HTTP Cookie File"):
            if ".youtube.com" in content or "youtube.com" in content:
                return "loaded with YouTube cookies", cookiefile

            return "loaded but no YouTube cookies found", cookiefile

        return "loaded but not Netscape format", cookiefile

    except Exception:
        return "configured but unreadable", cookiefile


def is_youtube_bot_check_error(error):
    text = str(error).lower()
    return (
        "sign in to confirm" in text
        or "not a bot" in text
        or "cookies-from-browser" in text
        or "use --cookies" in text
    )


def get_ffmpeg_help_message(error):
    ffmpeg_exists = os.path.exists(FFMPEG_PATH) or shutil.which(FFMPEG_PATH) is not None

    if ffmpeg_exists:
        return f"Audio playback failed:\n```{str(error)[:1200]}```"

    return (
        "I found the song, but I could not start audio because FFmpeg was not found.\n"
        f"Current `FFMPEG_PATH`: `{FFMPEG_PATH}`\n"
        "On your host, install FFmpeg or set `FFMPEG_PATH` to the correct ffmpeg binary path."
    )


def get_best_audio_url(info):
    direct_url = info.get("url")

    if direct_url and info.get("acodec") != "none":
        return direct_url

    formats = info.get("formats") or []
    audio_formats = []

    for item in formats:
        url = item.get("url")
        acodec = item.get("acodec")

        if not url or acodec in (None, "none"):
            continue

        audio_formats.append(item)

    if not audio_formats:
        return direct_url

    audio_only = [
        item for item in audio_formats
        if item.get("vcodec") in (None, "none")
    ]

    choices = audio_only or audio_formats

    choices.sort(
        key=lambda item: (
            item.get("abr") or 0,
            item.get("tbr") or 0,
            item.get("filesize") or item.get("filesize_approx") or 0
        ),
        reverse=True
    )

    return choices[0].get("url")


def is_url(text):
    return bool(re.match(r"^https?://", text or "", re.IGNORECASE))


def extract_audio_info(query, options):
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(query, download=False)

    if "entries" in info:
        info = info["entries"][0]

    audio_url = get_best_audio_url(info)

    if not audio_url:
        raise ValueError("No playable audio URL was found for this track.")

    return {
        "title": info.get("title", "Unknown title"),
        "url": audio_url,
        "webpage_url": info.get("webpage_url", query)
    }


async def get_youtube_audio(query):
    loop = asyncio.get_event_loop()

    def extract():
        options = get_ytdlp_options()
        options["format"] = None
        return extract_audio_info(query, options)

    return await loop.run_in_executor(None, extract)


async def get_soundcloud_audio(query):
    loop = asyncio.get_event_loop()

    def extract():
        options = get_soundcloud_ytdlp_options()
        options["format"] = None
        return extract_audio_info(query, options)

    return await loop.run_in_executor(None, extract)


async def play_next_song(ctx):
    guild_id = ctx.guild.id

    if guild_id not in music_queues or len(music_queues[guild_id]) == 0:
        return

    song = music_queues[guild_id][0]
    volume = music_volumes.get(guild_id, 0.5)

    try:
        source = discord.FFmpegPCMAudio(
            song["url"],
            executable=FFMPEG_PATH,
            **FFMPEG_OPTIONS
        )

        source = discord.PCMVolumeTransformer(source, volume=volume)

    except Exception as error:
        await ctx.send(get_ffmpeg_help_message(error))
        print(error)
        return

    def after_playing(error):
        if error:
            print(error)

        future = asyncio.run_coroutine_threadsafe(play_next_song(ctx), bot.loop)

        try:
            future.result()
        except Exception as error:
            print(error)

    ctx.voice_client.play(source, after=after_playing)
    music_queues[guild_id].pop(0)

    await ctx.send(f"🎵 Now playing: **{song['title']}**")


@bot.command()
async def ytplay(ctx, *, query=None):
    if query is None:
        await ctx.send("Use it like this: `!ytplay song name or YouTube URL`")
        return

    if ctx.author.voice is None:
        await ctx.send("Join a voice channel first.")
        return

    if ctx.voice_client is None:
        await ctx.author.voice.channel.connect()

    thinking = await ctx.send("Searching YouTube...")

    try:
        song = await get_youtube_audio(query)
    except Exception as error:
        if is_youtube_bot_check_error(error):
            if not is_url(query):
                await thinking.edit(content="YouTube blocked this request. Trying SoundCloud instead...")

                try:
                    song = await get_soundcloud_audio(query)
                except Exception as soundcloud_error:
                    cookie_status, cookiefile = get_cookie_status()
                    await thinking.edit(
                        content=(
                            "YouTube blocked this request with a bot-check, and SoundCloud fallback also failed.\n"
                            f"Cookie status: **{cookie_status}**\n"
                            f"SoundCloud error:\n```{str(soundcloud_error)[:800]}```"
                        )
                    )
                    print(error)
                    print(soundcloud_error)
                    return
            else:
                cookie_status, cookiefile = get_cookie_status()
                await thinking.edit(
                    content=(
                        "YouTube blocked this request with a bot-check.\n"
                        f"Cookie status: **{cookie_status}**\n"
                        "Try searching by song name instead of using a YouTube link, "
                        "so I can fall back to SoundCloud."
                    )
                )
                print(error)
                return
        else:
            await thinking.edit(content=f"I could not find/play that song:\n```{str(error)[:1200]}```")
            print(error)
            return

    guild_id = ctx.guild.id

    if guild_id not in music_queues:
        music_queues[guild_id] = []

    music_queues[guild_id].append(song)

    await thinking.edit(content=f"Added to queue: **{song['title']}**")

    if not ctx.voice_client.is_playing() and not ctx.voice_client.is_paused():
        try:
            await play_next_song(ctx)
        except Exception as error:
            await ctx.send(f"Audio playback failed:\n```{str(error)[:1200]}```")
            print(error)


@bot.command()
async def musicdebug(ctx):
    cookie_status, cookiefile = get_cookie_status()
    ffmpeg_found = os.path.exists(FFMPEG_PATH) or shutil.which(FFMPEG_PATH) is not None
    ytdlp_options = get_ytdlp_options()
    imageio_available = imageio_ffmpeg is not None

    await ctx.send(
        "**Music Debug**\n"
        f"Cookies: **{cookie_status}**\n"
        f"Cookie path set: **{'yes' if cookiefile else 'no'}**\n"
        f"FFmpeg path: `{FFMPEG_PATH}`\n"
        f"FFmpeg found: **{ffmpeg_found}**\n"
        f"imageio-ffmpeg available: **{imageio_available}**\n"
        f"yt-dlp using cookies: **{'cookiefile' in ytdlp_options}**"
    )


@bot.command()
async def queue(ctx):
    guild_id = ctx.guild.id

    if guild_id not in music_queues or len(music_queues[guild_id]) == 0:
        await ctx.send("The music queue is empty.")
        return

    text = "**🎵 Music Queue**\n"

    for index, song in enumerate(music_queues[guild_id][:10], start=1):
        text += f"{index}. {song['title']}\n"

    await ctx.send(text)


@bot.command()
async def skip(ctx):
    if ctx.voice_client is None:
        await ctx.send("I am not in a voice channel.")
        return

    if ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("⏭️ Skipped.")
    else:
        await ctx.send("Nothing is playing.")


@bot.command()
async def pause(ctx):
    if ctx.voice_client is None:
        await ctx.send("I am not in a voice channel.")
        return

    if ctx.voice_client.is_playing():
        ctx.voice_client.pause()
        await ctx.send("⏸️ Paused.")
    else:
        await ctx.send("Nothing is playing.")


@bot.command()
async def resume(ctx):
    if ctx.voice_client is None:
        await ctx.send("I am not in a voice channel.")
        return

    if ctx.voice_client.is_paused():
        ctx.voice_client.resume()
        await ctx.send("▶️ Resumed.")
    else:
        await ctx.send("Music is not paused.")


@bot.command()
async def volume(ctx, amount: int):
    if amount < 0 or amount > 100:
        await ctx.send("Volume must be between 0 and 100.")
        return

    music_volumes[ctx.guild.id] = amount / 100

    if ctx.voice_client and ctx.voice_client.source:
        ctx.voice_client.source.volume = amount / 100

    await ctx.send(f"🔊 Volume set to {amount}%")

@bot.command()
@commands.cooldown(1, 60, commands.BucketType.user)
async def imagine(ctx, *, prompt=None):
    if not fun_data["feature_flags"].get("imagine", True):
        await ctx.send("The imagine command is currently disabled.")
        return

    if prompt is None:
        await ctx.send("Use it like this: `!imagine a cute orange cat wearing sunglasses`")
        return

    thinking_message = await ctx.send("🎨 Generating image...")

    try:
        image_url = "https://image.pollinations.ai/prompt/" + requests.utils.quote(prompt)

        # Send the image link directly first because embeds sometimes do not load.
        await thinking_message.edit(
            content=f"🎨 **Generated image:**\n{image_url}"
        )

    except Exception as error:
        print("IMAGE ERROR:")
        print(type(error))
        print(error)

        await thinking_message.edit(
            content=f"Image error:\n```{str(error)[:1500]}```"
        )

@bot.command()
@commands.has_permissions(manage_guild=True)
async def raidmode(ctx, mode=None):
    global raid_mode_enabled

    if mode is None:
        status = "enabled" if raid_mode_enabled else "disabled"
        await ctx.send(f"Raid mode is currently **{status}**.")
        return

    mode = mode.lower()

    if mode in ["on", "enable", "enabled"]:
        raid_mode_enabled = True
        await ctx.send(
            "🚨 Raid mode has been **enabled**.\n"
            "New accounts may be timed out, and join spikes will be logged."
        )
        return

    if mode in ["off", "disable", "disabled"]:
        raid_mode_enabled = False
        raid_recent_joins.clear()
        await ctx.send("Raid mode has been **disabled**.")
        return

    await ctx.send("Use `!raidmode on` or `!raidmode off`.")

bot.run(TOKEN)
