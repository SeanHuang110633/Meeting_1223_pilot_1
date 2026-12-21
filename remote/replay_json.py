"""Transport wrapper only. Preserve the existing stage validators."""
import json
import re

FENCE = re.compile(r'```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```', re.I | re.S)


def payload(text):
    text = text.strip().removeprefix('\ufeff').strip()
    match = FENCE.fullmatch(text)
    return match[1] if match else text


def parse(text):
    return json.loads(payload(text))
