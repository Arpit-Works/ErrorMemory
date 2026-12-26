"""Read raw UTF-8 bodies without multipart spooling or request body caching."""

import re

from fastapi import HTTPException, Request

LIMITS = {"traceback": 100 * 1024, "incident": 2 * 1024 * 1024}
MAX_LINES = 20_000
MAX_LINE_BYTES = 16 * 1024
_BINARY = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


async def read_input(request: Request, mode: str) -> str:
    if mode not in LIMITS:
        raise HTTPException(404, "Unknown input mode.")
    media = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media == "application/octet-stream":
        if mode != "incident" or request.headers.get("x-file-extension", "").lower() != ".log":
            raise HTTPException(415, "Choose a .log file in incident mode.")
    elif media != "text/plain":
        raise HTTPException(415, "Send plain text or a .log file.")

    limit = LIMITS[mode]
    length = request.headers.get("content-length")
    if length is not None:
        if not re.fullmatch(r"[0-9]{1,16}", length):
            raise HTTPException(400, "Invalid input length.")
        if int(length) > limit:
            raise HTTPException(413, "Input exceeds the size limit.")

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            raise HTTPException(413, "Input exceeds the size limit.")
        body.extend(chunk)

    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(400, "Expected UTF-8 text.") from None
    if _BINARY.search(text) or "\u2028" in text or "\u2029" in text:
        raise HTTPException(400, "Unsupported control characters or binary input.")
    if not text.strip():
        raise HTTPException(400, "Enter some text first.")

    # Iterate over delimiters to avoid allocating a list for newline floods.
    start = 0
    count = 0
    for separator in re.finditer(rb"\r\n?|\n|$", body):
        if start == len(body):
            break
        count += 1
        if mode == "incident" and count > MAX_LINES:
            raise HTTPException(413, "Incident exceeds 20,000 lines.")
        if separator.start() - start > MAX_LINE_BYTES:
            raise HTTPException(413, "A line exceeds 16 KB.")
        start = separator.end()
    return text
