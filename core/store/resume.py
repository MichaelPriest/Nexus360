"""Pure HTTP response validation; no network or file writes."""
import re

def response_plan(status, headers, offset, total, validator=None):
    if type(offset) is not int or type(total) is not int or not 0 <= offset < total <= 2**40:
        raise ValueError("invalid bounds")
    h = {k.lower(): v for k, v in headers.items()}
    if h.get("content-encoding", "identity").lower() != "identity":
        raise ValueError("encoded response")
    if status == 200:
        if h.get("content-length") != str(total):
            raise ValueError("invalid full length")
        return "restart" if offset else "write"
    if status != 206 or not offset:
        raise ValueError("unexpected status")
    if not isinstance(validator, str) or not re.fullmatch(r'"[^"\r\n]+"', validator) or h.get("etag") != validator:
        raise ValueError("strong validator required")
    match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", h.get("content-range", ""))
    if not match or tuple(map(int, match.groups())) != (offset, total-1, total):
        raise ValueError("invalid range")
    if h.get("content-length") != str(total-offset):
        raise ValueError("invalid partial length")
    return "append"
