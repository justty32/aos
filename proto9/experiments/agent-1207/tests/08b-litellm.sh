# tests/08b-litellm.sh: run.sh section 8b (llm/litellm (the real one's adapter, against a fake OpenAI server on 127.0.0.1: no network)); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 8b. llm/litellm (the real one's adapter, against a fake OpenAI server on 127.0.0.1: no network)"
LL=$ME/llm/litellm
IN='{}' xt "8.4 only the allowed prefixes (default chatgpt-, gpt-, deepseek-): ollama-* -> 2" 2 '^litellm: model "ollama-qwen" is not allowed here: only names starting with chatgpt-, gpt-, deepseek- \(the default; AOS_LITELLM_ALLOW=' "$LL" --model ollama-qwen
IN='{}' xt "8.4 ... lm-* -> 2" 2 'not allowed' "$LL" --model lm-studio-x
IN='{}' xt "8.4 ... claude-* -> 2" 2 'not allowed' "$LL" --model claude-opus
FREE=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')     # a port nobody listens on
NOBODY="http://127.0.0.1:$FREE/v1/chat/completions"
IN='{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' xt "8.4 nobody listening -> 1, the reason on stdout" 1 "^litellm: cannot reach http://127\\.0\\.0\\.1:$FREE/" "$LL" --timeout 5 --url "$NOBODY" --model gpt-x
# 12-13 (line main-fsm-1213): no default model (the old one, sol, was gone); the allowed prefixes can be set
IN='{}' xt "8.4a no --model -> 2: says to put --model M in the llm line and how to see the proxy's models" 2 '^litellm: no model given: put --model M in the llm line .*litellm --models \(or curl -s http://localhost:4000/v1/models\)' "$LL"
IN='{}' xt "8.4a ... the same with only --url: the models address follows it" 2 "curl -s http://127\\.0\\.0\\.1:$FREE/v1/models\\)" "$LL" --url "$NOBODY"
IN='{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' xt "8.4a deepseek-* is allowed by default (goes out: nobody listening -> 1)" 1 '^litellm: cannot reach ' "$LL" --timeout 5 --url "$NOBODY" --model deepseek-chat
IN='{"system": "", "history": [{"role": "user", "text": "hi"}], "tools": []}' xt "8.4a AOS_LITELLM_ALLOW=ollama-, lm-: ollama-* goes out (-> 1, nobody listening)" 1 '^litellm: cannot reach ' env AOS_LITELLM_ALLOW='ollama-, lm-' "$LL" --timeout 5 --url "$NOBODY" --model ollama-qwen
IN='{}' xt "8.4a ... and then gpt-* is not allowed (-> 2; the message names the env)" 2 'only names starting with ollama-, lm- \(AOS_LITELLM_ALLOW;' env AOS_LITELLM_ALLOW='ollama-, lm-' "$LL" --model gpt-x
IN='{}' xt "8.4a AOS_LITELLM_ALLOW blank or only commas: the default" 2 'only names starting with chatgpt-, gpt-, deepseek- \(the default' env AOS_LITELLM_ALLOW=' , ,' "$LL" --model ollama-qwen
xt "8.4a --models with nobody listening -> 1" 1 "^litellm: cannot reach http://127\\.0\\.0\\.1:$FREE/v1/models" "$LL" --models --timeout 5 --url "$NOBODY"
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
# 12-13 (line main-fsm-1213): --models; --fresh (only this round goes to the model, like eca-llm --fresh)
xt "8.6 --models: the proxy's models sorted, each allowed or not allowed, then one line saying where and which prefixes" 0 '' "$LL" --models --url "$URL"
c "8.6 ... the lines" [ "$OUT" = "chatgpt-gpt-luna${TAB}allowed
deepseek-chat${TAB}allowed
gpt-x${TAB}allowed
lm-studio-x${TAB}not allowed
ollama-qwen${TAB}not allowed
(5 models at ${URL%/chat/completions}/models; allowed here: names starting with chatgpt-, gpt-, deepseek- (the default))" ]
H3='[{"role": "user", "text": "a"}, {"role": "assistant", "text": "b", "ids": ["m1"]}, {"role": "user", "text": "c"}, {"role": "assistant", "text": "", "calls": [{"id": "k1", "name": "add", "args": {"a": 1, "b": 1}}]}, {"role": "tool", "id": "k1", "name": "add", "text": "2"}]'
IN="{\"system\": \"s\", \"history\": $H3, \"tools\": [], \"round\": [{\"id\": \"m2\", \"text\": \"c\"}]}" xt "8.6 --fresh with a round: answered" 0 '' "$LL" --fresh --url "$URL" --model chatgpt-test
c "8.6 ... only what came after the last answered round (the assistant entry with ids) went out: c, its call and its result" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [x["role"] for x in m]==["system","user","assistant","tool"] and m[1]["content"]=="c", m' "$W/oai.req"
IN="{\"system\": \"s\", \"history\": $H3, \"tools\": []}" xt "8.6 --fresh with no round (a summary's call): answered" 0 '' "$LL" --fresh --url "$URL" --model chatgpt-test
c "8.6 ... the whole history went out" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [x["role"] for x in m]==["system","user","assistant","user","assistant","tool"], m' "$W/oai.req"
newagent; P8F=$P
xt "8.7 an agent on litellm --fresh" 0 '' "$C" "$P8F" agent llm set "$LL" --url "$URL" --model chatgpt-test --fresh
xt "8.7 ... round 1: the tool call goes out and comes back" 0 '^final: 5$' "$C" "$P8F" agent ask -t 15 add two and three please
xt "8.7 ... round 2 answered" 0 '^final: 5$' "$C" "$P8F" agent ask -t 15 the second letter
c "8.7 ... round 2 went out alone: system, its sentence, its call, its result (nothing of round 1)" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [x["role"] for x in m]==["system","user","assistant","tool"] and m[1]["content"]=="the second letter" and "add two" not in json.dumps(m), m' "$W/oai.req"
x "$C" "$P8F" agent history ls -j -a
c "8.7 ... the agent's own history keeps both rounds (8 entries)" [ "$(printf '%s\n' "$OUT" | grep -c .)" = 8 ]
xt "8.7 agent compact on litellm --fresh -> 0: nothing to compact, the history kept" 0 '^nothing to compact: its llm is litellm --fresh' "$C" "$P8F" agent compact
x "$C" "$P8F" agent history ls -j -a
c "8.7 ... still 8 entries" [ "$(printf '%s\n' "$OUT" | grep -c .)" = 8 ]
kill "$FO" 2>/dev/null; wait "$FO" 2>/dev/null
