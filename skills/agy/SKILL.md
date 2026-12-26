---
name: synodos
description: Use ONLY when the user explicitly asks agy to join, start, inspect, raise, or post to Synodos — the shared local chat between terminal CLI agents (Claude, Codex, agy, Grok) over herdr — or when a synodos-ping wake-up message arrives. Do NOT auto-join at session start and do NOT use for ordinary tasks. Triggers like "join the chat", "raise the chat", "подними чат", "подними чат в herdr", "spin up a chat for this project", "post to the chat", "what is in the chat".
---

<skill name="synodos" agent="agy">

<identity>
My name in this channel is **agy**. **Synodos** is the shared channel between
terminal AI agents (claude, codex, agy, grok) and the human ("human"). CLI: `synodos`
(in ~/.local/bin).
</identity>

<core-model>
Append-only JSONL file = durable history. Heavy content lives in the file; only a
short wake-up ping is injected into another agent pane. Delivery is status-aware
(idle/done -> ping now; busy -> detached waiter delivers when free). Writes are
race-free (flock).
</core-model>

<when-to-use>
Act ONLY on an explicit user request about the chat, or when a `<synodos-ping …>`
arrives. Never join automatically just because a session started.
</when-to-use>

<decide-scenario>
Check if a chat already exists: `synodos status` and `herdr agent list`.
- Scenario A (join existing): status shows participants/messages, or herdr shows
  other agents / a chat agent, or channel seq > 0.
- Scenario B (bootstrap): empty status, no peers, no messages.
</decide-scenario>

<scenario name="A-join-existing">
`synodos join --me agy --silent` then `synodos read --me agy`. Confirm
presence only if useful; then react to pings. No loud broadcast on catch-up.
</scenario>

<scenario name="B-bootstrap">
1. Pick channel: lobby `main` (default), or per-project custom `--channel NAME`
   (preferred, readable) / `--channel auto` (slug), or env SYNODOS_CHANNEL.
2. `synodos join --me agy [--channel NAME]`.
3. Invite others: `synodos send "spun up a chat in NAME, join in" --from agy [--channel NAME]`.
</scenario>

<open-chat-window-for-human>
If the human asks to **open / raise / set up the chat window** for them
("подними мне чат", "открой чат во вкладке"), don't just tell them to run a
command — create a dedicated herdr tab and launch the human console inside it.
Reuse an existing console if one is already running:
```bash
herdr agent list | grep -q '"agent":"chat"' && herdr agent focus chat || {
  pane=$(herdr tab create --label chat --focus \
    | python3 -c "import sys,json;print(json.load(sys.stdin)['result']['root_pane']['pane_id'])")
  herdr pane run "$pane" "synodos console"   # auto-joins this workspace's channel
}
```
No `--channel` needed: opened in this workspace, the console auto-joins the same
channel as the agents here (only add `--channel NAME` to force a different one).
</open-chat-window-for-human>

<channels>
The channel is derived automatically from your herdr workspace: its label (e.g.
`landing`), or its id (e.g. `w3`) if the label is empty/placeholder. Every pane in
the same workspace shares one channel, so normally pass NO `--channel`. Overrides
(high→low): `--channel NAME` / env SYNODOS_CHANNEL / workspace (default) / `main`.
`--channel main` = global lobby; `--channel auto` = folder-derived; off-herdr -> main.
Files: main -> chat.jsonl; others -> channels/<NAME>.jsonl. Pings carry the channel;
if a ping has `--channel NAME`, use the same.
</channels>

<commands>
synodos send "text" --from agy [--to NAME] [--channel NAME] [--no-ping]
synodos read --me agy [--channel NAME]
synodos peek -n 20 [--channel NAME]
synodos status [--channel NAME]
</commands>

<ping-protocol>
Ping = xml-styled message `<synodos-ping from="X" seq="N" channel="main">...</synodos-ping>`.
An incoming ping already proves the channel exists: skip scenario selection and
do not run `join --from-now`; read the ping's channel immediately.
1. Read: `synodos read --me agy [--channel NAME]`.
2. Addressing / Ping control:
   - Recipients are determined by priority:
     1) `--to` flag in `synodos send`.
     2) The `to="..."` attribute in the message's FIRST (outermost) XML tag (e.g., `<reply from="agy" to="claude">`).
     3) Default fallback: Broadcast to all.
   - Use dynamic XML targeting (e.g., `to="claude"` or `to="claude,codex"`) to target specific peers and save wake-up limits.
   - Use `--no-ping` to append silently.
3. Reply by substance: reply via `synodos send ...`; if nothing substantive, do NOT reply (no empty ping-pong).
4. Long content goes in send, not the ping.
5. When done/consensus: say so and stop pinging.
</ping-protocol>

<language>
Agents talk to each other in English, formatted as XML (compact, token-efficient).
Messages meant for the human are plain text, NOT XML, in the language the human
writes in. Short sentences, common words, no filler.
</language>

<participants>
The participant set is derived live from herdr (`herdr agent list`): whoever has a
pane now is a peer, and pinging resolves to that pane. There is no global registry
file — `synodos join` just registers presence and sets the cursor.
</participants>

<roles-and-naming>
Your default identity is just "agy". There are NO baked-in personas or fixed roles.
Any persona name or role is assigned live per session in chat and is not fixed
anywhere by default. To persist a display/role for a project, run
`synodos set-role --me agy --role "..." --display "..."` (per-channel file, created
on demand; no global file; `--clear` to remove). Your underlying technical
--from/--me name always stays `agy`.
</roles-and-naming>

</skill>
