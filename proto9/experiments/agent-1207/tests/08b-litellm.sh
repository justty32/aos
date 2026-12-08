# tests/08b-litellm.sh: run.sh section 8b (llm/litellm (the real one's adapter, against a fake OpenAI server on 127.0.0.1: no network)); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 8b. llm/litellm (the real one's adapter, against a fake OpenAI server on 127.0.0.1: no network)"
LL=$ME/llm/litellm
IN='{}' xt "8.4 only gpt / chatgpt models: ollama-* -> 2" 2 'not allowed here: only gpt / chatgpt' "$LL" --model ollama-qwen
IN='{}' xt "8.4 ... lm-* -> 2" 2 'not allowed' "$LL" --model lm-studio-x
IN='{}' xt "8.4 ... claude-* -> 2" 2 'not allowed' "$LL" --model claude-opus
FREE=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')     # a port nobody listens on
IN='{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' xt "8.4 nobody listening -> 1, the reason on stdout" 1 "^litellm: cannot reach http://127\\.0\\.0\\.1:$FREE/" "$LL" --timeout 5 --url "http://127.0.0.1:$FREE/v1/chat/completions"
python3 -I "$W/fakeoai.py" "$W" > "$W/fakeoai.log" 2>&1 & FO=$!; BG+=("$FO")
waitfor '[ -s "$W/oai.port" ]' || echo "fakeoai did not come up"
URL=http://127.0.0.1:$(cat "$W/oai.port")/v1/chat/completions
newagent; P8=$P
xt "8.5 llm set llm/litellm --url U --model M (flags kept as its own)" 0 '' "$C" "$P8" agent llm set "$LL" --url "$URL" --model chatgpt-test --effort low
xt "8.5 a tool call goes out and comes back: the agent runs add, the model answers" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 add two and three please
c "8.5 ... the last request: model, reasoning_effort, no Authorization header" python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); b=r["body"]; assert r["path"]=="/v1/chat/completions" and r["auth"] is None and b["model"]=="chatgpt-test" and b["reasoning_effort"]=="low", r' "$W/oai.req"
c "8.5 ... messages: system, user, assistant with tool_calls, tool with the same tool_call_id" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [x["role"] for x in m]==["system","user","assistant","tool"], m; assert m[0]["content"].startswith("You are alice"); tc=m[2]["tool_calls"][0]; assert tc["id"]=="call_x1" and tc["function"]["name"]=="add" and json.loads(tc["function"]["arguments"])=={"a":2,"b":3}; assert m[3]["tool_call_id"]=="call_x1" and m[3]["content"]=="5"' "$W/oai.req"
c "8.5 ... tools as OpenAI function tools (name, description, parameters = inputSchema)" python3 -c 'import json,sys; t=json.load(open(sys.argv[1]))["body"]["tools"]; f={x["function"]["name"]: x["function"] for x in t}; assert all(x["type"]=="function" for x in t) and f["add"]["description"]=="Add two numbers." and f["add"]["parameters"]["required"]==["a","b"], t' "$W/oai.req"
x "$C" "$P8" agent history ls -j -a
c "8.5 ... the history has the call and the tool entry (id call_x1, name add, 5)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L[1]["calls"][0]=={"id":"call_x1","name":"add","args":{"a":2,"b":3}}; assert L[2]["role"]=="tool" and L[2]["id"]=="call_x1" and L[2]["name"]=="add" and L[2]["text"]=="5"' "$OUT"
IN='a lone tool line' x "$C" "$P8" agent history append --role tool --id nobody
xt "8.5 a tool entry with no call before it goes as a user line (OpenAI would refuse it)" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 ok
c "8.5 ... (seen in the request)" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert any(x["role"]=="user" and x["content"]=="[tool result nobody]: a lone tool line" for x in m), m' "$W/oai.req"
xt "8.5 llm rule 6: ask --from (the request has \"round\" and the history \"from\" and \"ids\")" 0 '^final: 5$' "$C" "$P8" agent ask -t 15 --from /some/root again
c "8.5 ... litellm sends none of round, ids, from to OpenAI (they are the agent's extra keys)" python3 -c 'import json,sys; b=json.load(open(sys.argv[1]))["body"]; t=json.dumps(b); assert "round" not in b and "\"ids\"" not in t and "\"from\"" not in t and "/some/root" not in t, t' "$W/oai.req"
kill "$FO" 2>/dev/null; wait "$FO" 2>/dev/null
