# Connecting Atlas (Atlantis) to Taxora

`taxora/mcp_server/` is a local MCP server for an AI accountant. The assistant reads returns and writes
**drafts**. A person approves them in Taxora. No tool approves, finalizes, applies, deletes or exports.

**Untested against Atlas's own MCP client.** The public Atlas checkout that was read (coolchan03/atlas) has the
tool policy and extension interface but not the MCP client itself. The server has been tested only with Taxora's
own tests (synthetic data). Expect to adjust origins or protocol details on first contact.

**Privacy: a cloud model in Atlas sends client data off this computer.** Whatever the tools return (client names,
amounts, diagnostics, draft notes) goes into the model's prompt. Use a local model in Atlas for real client data,
unless you have the right (consent and the disclosure rules that apply to tax return information) to send it out.
The server cannot tell which model Atlas uses.

## Start the server (same Windows PC as Atlas desktop)

```
python -m taxora.mcp_server --workspace "C:\path\to\clients" --token-file "C:\Users\you\taxora-mcp-token.txt"
```

- Listens on `http://127.0.0.1:8765/mcp` only. `--port` changes the port.
- The token file is created on first start; keep it private (on Windows it gets the folder's normal permissions,
  so put it in your own user folder). Without `--token-file` a new token is printed at each start. Delete the file
  to change the token.
- `--unlock` asks, at this terminal, for the password of each encrypted client file (Enter skips). Unlocked
  clients stay readable until the server stops. Locked clients are only counted, not named.
- This needs a Python installation with Taxora's source. The packaged Windows exe has no launcher for it yet.

## Set up in Atlas

Add an MCP server with transport **Streamable HTTP**, URL `http://127.0.0.1:8765/mcp`, and the header
`Authorization: Bearer <the token>`.

- If Atlas calls it from its window (origin `app://atlas`), also start the server with
  `--allow-origin app://atlas`. A `403 origin not allowed` error is the sign that this is needed. Origins are
  refused by default.
- A client that can only start a program uses stdio: command `python`, arguments
  `-m taxora.mcp_server --workspace <folder> --stdio` (run from the Taxora source folder). No token is used and
  `--unlock` is not available.
- Atlas on a phone cannot reach this server: it listens on this computer only. Do not forward or proxy the port.
- Atlas classes tools it does not know as `write` (`src/services/tools/toolPolicy.ts`), so it should ask before
  every Taxora call, reads included. Keep that on. The two propose tools are also marked `readOnlyHint: false`.

## Tools

| Tool | Does |
|---|---|
| `list_clients` | Number, name, entity, years; count of locked files |
| `get_return` | Saved 2025 amounts and check boxes, entry diagnostics. Text boxes (names, addresses, SSNs, bank numbers) are withheld |
| `list_drafts` | Draft, approved and rejected entries |
| `propose_line_values` | Draft a value or correction: line, full amount, reason |
| `propose_categorizations` | Draft Schedule C line totals from named items |
| `search_official_sources` | Cited passages from the pinned official sources (needs `references/`; without it, no hits) |

Proposals work only for a 2025 Form 1040, 1065, 1120 or 1120-S client and the entry lines Taxora's approval
path accepts (`taxora/approved_inputs.py`, `LINES_BY_ENTITY`; totals, computed lines and Schedule C line 24b are
left out). Other forms and entities can be read but not written to. Everything proposed stays a draft until a named
person approves it.

## Approving

Open the client, then Approvals (Ctrl+8). Assistant rows show source `AI assistant`, warning `from_assistant`, and
the reason in the text column; approving them asks for confirmation and repeats each reason. From a terminal:

```
python -m taxora approvals --client 1001 list
python -m taxora approvals --client 1001 approve ID --reviewer "Your Name" --accept-flags
python -m taxora approvals --client 1001 reject ID --reviewer "Your Name"
```

An assistant value is the **whole amount** for its line. It is never added to another approved value: withdraw the
other approval first. Replacing a different amount already on the return asks first (`--overwrite` in a terminal).

The approval gate protects against the assistant only through this server. If Atlas is also given tools that run
commands or edit files on this computer, it could bypass Taxora altogether; do not give it those for this folder.
