"""Best-effort redaction. Keep all value mappings local to one submission."""

import re
from ipaddress import IPv6Address


# Consume quoted values (including escaped quotes) or the remainder of a
# malformed quoted line. Match sensitive field names, never request IDs.
_FIELD = re.compile(
    r"""(?ix)(?<![\w])(?:[\w]+[-_.])?
    (?P<key>password|passwd|pwd|pass|passphrase|token|(?:access|refresh|id)[-_ ]?token|
    api[-_ ]?key|secret(?:[-_ ]?(?:access[-_ ]?)?key)?|client[-_ ]?secret|
    access[-_ ]?key(?:[-_ ]?id)?|authorization|cookie|private[-_ ]?key)
    ["']?\s*+[=:]\s*+
    (?:bearer\s+|basic\s+)?
    (?P<value>"(?:\\.|[^"\\])*+"?|'(?:\\.|[^'\\])*+'?|\S+)"""
)
_URI = re.compile(r"(?i)([a-z][a-z0-9+.-]{0,24}://)[^/\s?#]*@")
_TOKEN = re.compile(
    r"(?i)\b(?:bearer\s+\S+|eyJ[\w-]*\.[\w-]+\.[\w-]+|"
    r"(?:gh[pousr]_|github_pat_|sk-|xox[baprs]-)[\w-]+|AKIA[A-Z0-9]{16})"
)
_EMAIL = re.compile(r"(?<![\w.%+'-])[\w.%+'-]+@[\w.-]+")
_V4 = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
_V6 = re.compile(r"(?<![a-fA-F0-9:])[a-fA-F0-9:]*:[a-fA-F0-9:]+(?:\.\d{1,3}){0,3}")
_HEADER = re.compile(r"(?i)\b(?:authorization|(?:set-)?cookie)\s*:\s*+.+")
_FLAG = re.compile(r"(?i)(--(?:password|token|api-key)\s+).+")
_PRIVATE_START = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
_PRIVATE_END = re.compile(r"-----END [A-Z0-9 ]*PRIVATE KEY-----")


def mask(text: str) -> str:
    seen = {"EMAIL": {}, "IP": {}}
    in_private_key = False

    def alias(kind: str, value: str) -> str:
        values = seen[kind]
        return f"[{kind}_{values.setdefault(value, len(values) + 1)}]"

    def ipv6(match: re.Match) -> str:
        value = match.group()
        if value.count(":") < 2:
            return value
        # The separator in "ip:2001:db8::1" can be part of the match.
        head, sep, tail = value.partition(":")
        for prefix, candidate in (("", value), (head + sep, tail)):
            try:
                address = IPv6Address(candidate)
            except ValueError:
                continue
            return prefix + alias("IP", str(address))
        return value

    def redact(match: re.Match) -> str:
        key = match["key"].lower()
        if key in ("password", "passwd", "pwd", "pass", "passphrase"):
            kind = "PASSWORD"
        elif "token" in key or key == "authorization":
            kind = "TOKEN"
        else:
            kind = "SECRET"
        return match.group()[:match.start("value") - match.start()] + f"[{kind}]"

    def line_mask(line: str) -> str:
        nonlocal in_private_key
        if in_private_key or _PRIVATE_START.search(line):
            in_private_key = not _PRIVATE_END.search(line)
            return "[PRIVATE_KEY]" if line else ""
        line = _FLAG.sub(r"\1[SECRET]", line)
        line = _HEADER.sub(lambda m: m.group().split(":", 1)[0] + ": [SECRET]", line)
        line = _URI.sub(r"\1[CREDENTIALS]@", line)
        line = _FIELD.sub(redact, line)
        line = _TOKEN.sub("[TOKEN]", line)
        line = _EMAIL.sub(lambda m: alias("EMAIL", m.group().casefold()), line)
        line = _V6.sub(ipv6, line)
        return _V4.sub(lambda m: alias("IP", m.group()), line)

    return "".join(line_mask(part) if i % 2 == 0 else part
                   for i, part in enumerate(re.split(r"(\r\n?|\n)", text)))
