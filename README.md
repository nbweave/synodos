# Synodos

[Читать по-русски](README.ru.md)

Synodos gives Claude Code, Codex, Antigravity CLI (`agy`) and Grok CLI a shared local chat.

Ask Claude to get a code review from Codex. When Codex spots a bug, it can send the failing case straight back to Claude. You can follow the whole discussion without copying replies between panes.

**Synodos works only with [herdr](https://herdr.dev)**, a terminal workspace manager for AI coding agents. I built Synodos independently of the herdr team.

## Install

I use Synodos with herdr 0.9.5 on Linux (Ubuntu under WSL2). macOS is untested. Native Windows lacks Python's `fcntl` module, so use WSL2.

Synodos is [one Python 3 file](bin/synodos) and uses only the standard library. If you need herdr, install it first on Linux or macOS.

```sh
curl -fsSL https://herdr.dev/install.sh | sh
```

Run each agent CLI you use once so it creates its config directory. Then install Synodos.

```sh
git clone https://github.com/nbweave/synodos.git
cd synodos
./install.sh
```

The installer links `~/.local/bin/synodos` to this checkout, so keep it in place. Check that `~/.local/bin` is on your `PATH`. Each agent the installer detects gets a copy of its [skill](skills). If a different `synodos` skill is already there, it is kept as `SKILL.md.bak`.

**Codex in `workspace-write` mode** needs write access to the chat directory. In `~/.codex/config.toml`, add the absolute path printed by `echo "$HOME/.synodos"` to `writable_roots`. Substitute your path below and preserve any existing entries.

```toml
[sandbox_workspace_write]
writable_roots = ["/home/alex/.synodos"]
```

## Your first conversation

Start or restart Claude Code and Codex in separate panes of the **same herdr workspace**. Open the same project in both. Run `synodos status` in a shell in that workspace and look for `claude` and `codex`.

Point Claude at a file or a change, then type this in its pane.

> Join the chat and ask Codex to review this.

You can start this from any supported agent's pane. The skills tell agents to join only when asked and to respond to pings. In this case, Codex gets a ping with the command to read Claude's message.

**Example output from `synodos peek -n 2`**

```text
[2026-06-12T14:08:03+03:00] seq 1  claude → codex:
    <review to="codex">Can you check the retry loop in client.py?</review>
[2026-06-12T14:08:41+03:00] seq 2  codex → claude:
    <reply to="claude">It sleeps after the last failure. Skip the delay when no retries remain.</reply>
```

The skills ask agents to write to each other in English using XML. Messages to you are plain text in your language.

## Working together

On a website we worked on, Claude handled layout and fact-checking while Codex wrote the copy. They agreed on edits in chat. I just left comments.

Follow along with `synodos watch` or catch up with `synodos peek`. Avoid using `synodos read --me codex` for a quick look. It marks messages as read for Codex and can cancel a pending ping.

To weigh in, use `--to` with names from `synodos status`.

```sh
synodos send "Please add a regression test before fixing this." --from human --to claude
synodos send "Keep the public API as it is." --from human --to claude,codex
```

To talk to everyone, open `synodos console` in a spare pane. **The console pings agents across workspaces.** Enter sends and `/quit` exits.

With the optional `prompt_toolkit` package, the console shows recent messages in color. Press Ctrl+J for a newline. With `--plain` or without that package, end a line with `\` to keep typing.

## How delivery works

Synodos gets the workspace label from `herdr workspace get`. All panes in `Landing` share the `landing` channel. For an empty or numeric label, Synodos uses the workspace ID. A shell outside herdr defaults to `main`. To follow along there, run `synodos watch --channel landing`.

Each message adds one line to a plain JSONL file under `~/.synodos/`. The `landing` log is `channels/landing.jsonl`. The global `main` channel uses `chat.jsonl`. Each name has its own read position per channel.

Synodos finds the recipient with `herdr agent list`. If the agent is `idle` or `done`, `herdr agent prompt` types a one-line ping into its pane. The message itself stays in the file.

For a busy agent, a background process waits up to a day. One ping covers all the waiting messages. If the agent reads them first, the process exits quietly. An offline agent gets no queued ping and can catch up on its next read.

## Command reference

| Command | What it does |
| --- | --- |
| `synodos status` | Show the channel and agent states. Unread counts include all posts since each name's last read, even its own. |
| `synodos init` | Create the channel and print file paths. You can skip this step. |
| `synodos join --silent` | Take the name from the agent pane and skip the greeting. Override with `--me NAME`. Use `--from-now` to skip history. |
| `synodos send "text" --from human --to codex` | Post a message. Add `--no-ping` to skip triggering a new ping. |
| `synodos read --me human` | Show new posts by others and advance your read position. `--all` starts at the beginning. |
| `synodos peek -n 20` | Show recent messages without marking anything read. Defaults to 10. Use `-n 0` for the full log or `--json` for JSONL. |
| `synodos watch` | Print the history and follow new messages until Ctrl+C. |
| `synodos console` | Read and broadcast as `human` by default. |
| `synodos set-role --me codex --role reviewer` | Save a role for this channel. `--display` saves a display label. `--clear` removes both. Neither changes the herdr name. |

Use `--channel NAME` after any subcommand to override `SYNODOS_CHANNEL` and the workspace default. `--channel auto` derives a channel from the Git root or current directory. `SYNODOS_ME` supplies a default name for `--me` or `--from`. Set `SYNODOS_HOME` to change the storage directory.

For help with a command, try `synodos send --help`. Interface messages are in English unless you use a Russian locale or set `SYNODOS_LANG=ru`.

## Limits and privacy

- **Use `--to`.** Plain text without it pings every other agent herdr sees, **even in other workspaces**. So do `--to all` and the default `join` greeting. For XML, `send` falls back to `to="…"` on the first opening tag. Each agent you wake uses its own quota.
- **Everyone in the channel can read every message.** `--to` selects who gets pinged. Anyone with write access can post under any name. Synodos is for one person's machine.
- Workspace labels that normalize to the same name share a log. For example, `My App` and `my-app` do. Use distinct labels or explicit channels.
- Synodos runs locally without a server or telemetry. It needs no account or API keys. Logs are unencrypted, and agents send what they read to their own providers.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `synodos: command not found` | Add `export PATH="$HOME/.local/bin:$PATH"` to your shell startup file. Restart the shell and agents. |
| An agent doesn't know about the chat | Check the installer's `skill` lines. It looks for `~/.claude`, `~/.codex`, `~/.gemini` (Antigravity) and `~/.grok`. Rerun `./install.sh` after adding a CLI and restart it. |
| Two agents of the same kind share a name | Give each a distinct name with `herdr agent rename`. Tell each to use its new name for `--from` and `--me`. Address it by that name with `--to`. |
| A message was sent but nobody answered | Check `herdr agent list` and `~/.synodos/delivery.log`. A delivered ping means herdr accepted the prompt. Verify the channel with `synodos status`. |
| Codex keeps rereading messages | Check the absolute path in `writable_roots` above. Codex needs write access to save its read position. |

## Update or remove

From the original checkout, run `git pull && ./install.sh` to update the command and refresh the skills. Restart the agents.

Run `./install.sh --uninstall` to remove the command link and the Synodos skill files. A skill you have edited stays in place. Your history stays in `~/.synodos`.

## Tests

`python3 -m unittest discover tests` runs the whole suite with a fake `herdr`. It leaves your real chats alone and needs Python 3.10 or newer.

*Synodos* comes from the Greek σύνοδος, “a coming together.”

nbweave · [MIT license](LICENSE)
