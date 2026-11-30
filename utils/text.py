"""Fitting text into Discord's message size limit."""


def split_message(text, limit=2000):
    """Split `text` into chunks of at most `limit` characters.

    Chunks break between lines where possible. A single line longer than the
    limit is cut hard. Empty text gives no chunks.
    """
    chunks = []
    current = None                      # None means "nothing collected yet"
    for line in text.split("\n"):
        candidate = line if current is None else current + "\n" + line
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            chunks.append(current)
        while len(line) > limit:
            chunks.append(line[:limit])
            line = line[limit:]
        current = line
    if current:
        chunks.append(current)
    return chunks
