"""The model's reply message -> the fixed shape the agent keeps."""
import json

from core.errors import BrainError


def normalize_reply(reply, tid, rnd):
    """The model's message -> (assistant message to keep, its tool calls). Raises BrainError on shapes we cannot use."""
    if not isinstance(reply, dict):
        raise BrainError("the model's message is not a JSON object")
    content = reply.get("content")
    if isinstance(content, list):                         # content parts: keep the text ones
        content = "".join(p["text"] for p in content if isinstance(p, dict) and isinstance(p.get("text"), str))
    elif content is not None and not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    if not content and isinstance(reply.get("refusal"), str):
        content = reply["refusal"]
    raw_calls = reply.get("tool_calls")
    calls = []
    if raw_calls not in (None, []):
        if not isinstance(raw_calls, list):
            raise BrainError("the model's tool_calls is not a list")
        for i, c in enumerate(raw_calls):
            fn = c.get("function") if isinstance(c, dict) else None
            if not isinstance(fn, dict) or not isinstance(fn.get("name"), str) or not fn["name"]:
                raise BrainError("the model's tool_calls[%d] has no function name" % i)
            args = fn.get("arguments")
            if args is None:
                args = "{}"
            elif not isinstance(args, str):                # some endpoints send an object, not a JSON string
                args = json.dumps(args, ensure_ascii=False)
            cid = c.get("id") if isinstance(c.get("id"), str) and c.get("id") else "call_%d_%d_%d" % (tid, rnd, i)
            calls.append({"id": cid, "type": "function", "function": {"name": fn["name"], "arguments": args}})
    if not calls and not (content and content.strip()):
        raise BrainError("the model answered with neither text nor tool calls")
    msg = {"role": "assistant", "content": content if content else None}
    if calls:
        msg["tool_calls"] = calls
    return msg, calls
