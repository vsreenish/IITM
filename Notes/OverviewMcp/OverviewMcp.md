---
created: 2026-12-30
updated: 2026-12-30
---
# MCP at a glance

One line for each concept from Week 23. A linked name has a full note.

## What MCP is

| Concept | In one line | Week |
|---|---|---|
| MCP | The Model Context Protocol: a standard way to connect agents to external tools. The "USB-C for AI tools". | 23 |
| An option, not a requirement | Direct tool calling from Week 13 still works for most capstones. | 23 |
| When MCP helps | The tool is reused across agents or apps, an ecosystem connector already exists (filesystem, GitHub, Slack, a database), or one server is shared by many clients. | 23 |
| When to skip MCP | Small bespoke tools that will not be reused, a single-app tool, or latency-sensitive flows. | 23 |
| The same idea as Week 13 tools | List tools, call a tool, get a result. MCP moves the tool behind a standard protocol boundary, into a separate, reusable server. | 23 |

## Client and server

| Concept | In one line | Week |
|---|---|---|
| Client | Your agent app. It connects, lists what is available and calls tools. One host runs one client session per server. | 23 |
| Server | A lightweight program that exposes tools, resources and prompts. Tools are 90% of real usage. | 23 |
| JSON-RPC 2.0 | The simple request and response format MCP is built on. | 23 |
| The three messages | **`initialize`:** handshake and capabilities. **`tools/list`:** the server returns its tools. **`tools/call`:** the server runs the tool and returns content. | 23 |
| Stateless spec | The 2026-07-28 spec made the core stateless, retired the `initialize` handshake and added OAuth 2.1. | 23 |

## Transports

| Concept | In one line | Week |
|---|---|---|
| stdio | The server runs as a subprocess of the client and talks over stdin and stdout. Local, simple, one client per process. | 23 |
| Streamable HTTP | The server runs as a remote HTTP service for many clients. It replaced SSE, which is deprecated. | 23 |
| Which to use | stdio for local dev tools; Streamable HTTP for shared or remote services. | 23 |

## Security

| Concept | In one line | Week |
|---|---|---|
| MCP is not a security boundary | It is a protocol with process isolation. It is not a sandbox and not a permission system. | 23 |
| The agent is the attack vector | The attacker does not break into your infrastructure. They get the right words in front of your agent, through a tool's description or output. | 23 |
| Tool poisoning | Hidden instructions in a tool description, which the LLM sees and the user does not. It is indirect prompt injection from Week 18. | 23 |
| Rug pull | A server changes its tool definitions after you approved it. | 23 |
| Tool shadowing | A malicious server's description overrides a trusted tool from another server. | 23 |
| SSRF and command injection | A tool fetches a URL the LLM gave it, or passes its arguments to a shell. | 23 |
| Defences | Treat tool descriptions and outputs as untrusted. A human approves the tool list, and again after any server update. Isolate sensitive servers. Add OS and network constraints: file permissions, a URL allow-list, OAuth 2.1 for remote. | 23 |

## The decision

| Concept | In one line | Week |
|---|---|---|
| Use what already exists | MCP adds the most value when someone else wrote and tested the server and you just connect. | 23 |
| Value-add map | For each capstone tool ask: is it reused across apps, does a connector already exist, is separation really needed? Mark it MCP-helps, MCP-neutral or MCP-hurts. | 23 |
| Build or justified skip | Both are valid M5 paths. Build a server for a tool worth reusing, or skip and write down the reasoning. | 23 |

## Source

Slide deck for Week 23, in the `Slides` folder.
