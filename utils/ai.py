import asyncio

from google import genai

import config

_client = None


def _get_client():
    """The Gemini client, created the first time it is needed."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


async def ask_gemini(user_message, username):
    """
    Sends the message to Gemini and returns the response.
    The model is set by GEMINI_MODEL. Never raises: any problem becomes a
    message the bot can post.
    """
    if not config.GEMINI_API_KEY:
        return "🧠 **Error:** My brain is missing! (GEMINI_API_KEY not found)"

    # Define the persona
    # prompt = (
    #     f"You are a helpful Advent of Code elf assistant named AoCBot. "
    #     f"The user '{username}' said: {user_message}. "
    #     f"Keep your answer concise (under 2000 characters) and festive."
    # )
    prompt = (
        f"You are a sharp, tactical cactus assistant named CactusBot. "
        f"The user '{username}' said: {user_message}. "
        f"Your personality is helpful but slightly prickly. Use cactus puns where appropriate (sharp, on point, stuck, needles). "
        f"Keep your answer concise (under 2000 characters) and tactical."
    )

    try:
        # The call runs on the bot's event loop without blocking it, and is
        # abandoned if Gemini takes too long.
        response = await asyncio.wait_for(
            _get_client().aio.models.generate_content(model=config.GEMINI_MODEL, contents=prompt),
            timeout=config.GEMINI_TIMEOUT,
        )
        text = (response.text or "").strip()
        if not text:
            raise ValueError("Gemini returned no text")
        return text
    except Exception as e:
        print(f"❌ Critical Gemini Error: {type(e).__name__}: {e}")
        return "🔥 **My circuits are overheating!** (I couldn't find a valid AI model to talk to.)"
