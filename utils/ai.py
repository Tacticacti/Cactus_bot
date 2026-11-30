import asyncio

from google import genai
from google.genai import errors as genai_errors

import config

_client = None


def _get_client():
    """The Gemini client, created the first time it is needed."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def _is_busy(error):
    """True when Gemini turned the request away because of load: an overloaded
    model (a 5xx answer) or a used-up quota (429). Asking again later can work."""
    return isinstance(error, genai_errors.ServerError) or getattr(error, "code", None) == 429


async def _generate(model, prompt):
    """One request to one model. Raises when there is no usable answer."""
    # The call runs on the bot's event loop without blocking it, and is
    # abandoned if Gemini takes too long.
    response = await asyncio.wait_for(
        _get_client().aio.models.generate_content(model=model, contents=prompt),
        timeout=config.GEMINI_TIMEOUT,
    )
    text = (response.text or "").strip()
    if not text:
        raise ValueError("Gemini returned no text")
    return text


async def ask_gemini(user_message, username):
    """
    Sends the message to Gemini and returns the response.
    Asks GEMINI_MODEL first and GEMINI_FALLBACK_MODEL if that fails. Never
    raises: any problem becomes a message the bot can post.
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

    models = [config.GEMINI_MODEL]
    if config.GEMINI_FALLBACK_MODEL and config.GEMINI_FALLBACK_MODEL != config.GEMINI_MODEL:
        models.append(config.GEMINI_FALLBACK_MODEL)

    busy = False
    for attempt, model in enumerate(models):
        if attempt > 0:
            print(f"🔄 Switching to backup brain: {model}")
        try:
            return await _generate(model, prompt)
        except Exception as e:
            busy = busy or _is_busy(e)
            if attempt == 0 and len(models) > 1:
                print(f"⚠️ Primary model failed: {type(e).__name__}: {e}")
            else:
                print(f"❌ Critical Gemini Error: {type(e).__name__}: {e}")

    if busy:
        # Gemini itself is overloaded or rate limiting; nothing is wrong with the bot
        return "🔥 **My circuits are overheating!** (Gemini is swamped right now. Try again in a minute.)"
    return "🔥 **My circuits are overheating!** (I couldn't find a valid AI model to talk to.)"
