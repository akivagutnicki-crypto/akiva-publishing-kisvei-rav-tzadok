# SeferStudio private open-tab MCP bridge

This release adds a separate `/studio-mcp` endpoint to the existing Akiva Publishing Cloudflare Worker. The public library `/mcp`, its research tools, and the OCR service are unchanged.

## What is authorized

The identity being authorized is one explicitly paired SeferStudio browser tab, not a GitHub account. A tab starts read-only unless its user enables editing before creating the connection. Its browser credential is retained only in Sefer Pro’s saved connection on that computer and is never included in a public URL, plugin manifest, or model tool argument. The one-use setup code expires after ten minutes. The saved workspace connection expires after thirty days without opening Sefer Pro; regular use extends that expiry. Disconnect immediately removes the mailbox, payloads, and all access credentials.

Claude, ChatGPT and native Codex authenticate with OAuth authorization code + PKCE S256. The service publishes protected-resource and authorization-server metadata and supports dynamic registration of exact Claude (`https://claude.ai/api/mcp/auth_callback`, `https://claude.com/api/mcp/auth_callback`) and ChatGPT callback URLs. Native Codex can register `http://127.0.0.1/callback` or its callback-ID-specific path. Only the IP-loopback listener port may vary at authorization time; the issued code remains bound to the exact approved callback, including that port. The RFC 8707 `resource` parameter defaults to this server when a client omits it. OAuth consent names the client, callback origin, requested scopes, expiry, and document access. The scopes are `studio:read` and `studio:write`; read is required and is the default. Opaque access tokens are hashed in storage and last at most fifteen minutes. Rotating refresh tokens cannot outlive their workspace connection; replay of a spent refresh token revokes that grant and cancels its queued commands.

## One-time setup

The private MCP endpoint requires a valid read token during initialization and tool discovery, returning HTTP 401 with an OAuth metadata challenge when sign-in is needed. The desktop MCP server controls can then offer **Authenticate**, rather than treating an anonymous initialization as ready. A connection already open before this change needs an MCP restart to repeat initialization. ChatGPT tool-level authorization errors also carry the linking metadata described below.

In Sefer Pro, start one-time setup and choose **Copy setup code**. Start authentication in the AI app, paste that code into the connection window, review the access, and approve once. The app then shows **Connection saved** and restores the saved connection when reopened. Token refreshes do not require another pairing. A green saved-connection status in Sefer Pro means at least one app has a grant; it does not establish that the current ChatGPT conversation has authenticated.

An already paired workspace offers **Connect another app** so ChatGPT can be approved without disconnecting an existing Claude grant. Code expiry allows a replacement code to be created without discarding the workspace. A new approval is needed after revocation, workspace expiry, or a request for broader permissions.

## Browser contract

All browser routes require an allowed SeferStudio `Origin`. After creation, they also require the in-memory `Authorization: Bearer <ownerToken>`.

| Route | Request | Result |
| --- | --- | --- |
| `POST /studio-api/session/create` | `{allowEditing: false}` | `sessionId`, `ownerToken`, one-use `pairingCode`, expiries, `mcpUrl` |
| `POST /studio-api/session/:id/poll` | `{}` | `session` and one `command` or `null` |
| `POST /studio-api/session/:id/result` | `{jobId, result, isError}` | Acknowledgment, with identical retries accepted |
| `POST /studio-api/session/:id/pairing` | `{}` | A new one-use connection code |
| `POST /studio-api/session/:id/disconnect` | `{}` | Revocation and private-data purge |

`session.authorized` means at least one live OAuth grant exists. Each AI app receives its own approval; an existing Claude grant does not authorize ChatGPT. `session.pairingAvailable` reports whether a fresh setup code can still be used, without returning the code or its hash. `session.browserOnline` describes the separate browser heartbeat. `connected` is true only when both are true. A command carries `{jobId, name, arguments, createdAt, expiresAt, canWrite}`. The browser executes commands sequentially, validates them against its own typed API, and must check the expiry and local editing permission before each edit.

## Tools and receipts

The fifteen tools cover manuscript state, bounded paragraph reads/search, existing footnotes, exact text-run edits, targeted undo, navigation, export preparation, PDF state/page images, OCR text review/edit/undo, and job receipts. Each browser operation first returns a job ID. `studio_get_job` returns the actual acknowledged result. A queued or running job must never be reported as a completed edit.

Text edits require a current document identity, revision, exact complete text preimage, and a unique request UUID. They do not add/remove paragraphs or footnote anchors. Identical retries share a job; reusing a request UUID with different content is rejected. Jobs are delivered once and expire after thirty seconds. The service does not automatically replay commands after a disconnect, lost acknowledgment, expired deadline, or credential revocation.

For ChatGPT, a rejected protected tool call returns an MCP tool error with `mcp/www_authenticate` metadata, the resource metadata URL, an error description, and the scopes required by that tool. This supplies the host's tool-level linking signal while returning no manuscript data and queueing no command. Browser and OAuth endpoint authentication failures retain their existing HTTP status handling. Consent form policy permits only the selected callback origin, including the selected native loopback listener when applicable.

The browser must remain open and actively able to poll. A missed heartbeat is reported as offline; a suspended/background browser may need to be brought back into view. No claim is made that a closed browser can be remotely edited.

PDF page responses are bounded JPEGs of at most 1 MiB. A completed page-image receipt is returned as MCP `ImageContent`, with only metadata in JSON/text. No OCR provider credential is exposed or required for ChatGPT to inspect the page. Changing OCR editor text does not itself add a PDF text layer or change the source pixels.

`studio_prepare_export` only opens the relevant browser export controls. Browser Print/Save as PDF and a final layout review remain necessary; a prepared dialog is not a generated PDF.

## Storage and limits

One SQLite-backed Durable Object holds each session. Document snippets and images are transient command payloads, not public library content. Payloads use separate 48 KiB chunks; the session record contains only bounded metadata. Receipts expire after fifteen minutes; alarms purge expired payloads and remove the whole session after thirty days without use. Disconnect uses `deleteAll` and clears its alarm. No third-party content URL is fetched by this bridge.

Ordinary requests/results are limited to 256 KiB. The PDF image acknowledgment route accepts at most 1.5 MiB JSON, while enforcing a decoded JPEG limit of 1 MiB. Each session permits at most twelve pending jobs and one hundred total jobs. Connection creation, client registration and OAuth start requests use Cloudflare's configured rate limiter.

## Deployment

Publish these three code/config changes together through the existing repository build:

- `cloudflare/studio.mjs`
- The `studio` import, `SeferStudioSession` export, and isolated route dispatch in `cloudflare/worker.mjs`
- The `STUDIO_SESSIONS` binding, `sefer-studio-session-v1` SQLite migration and `STUDIO_RATE_LIMITER` in `wrangler.jsonc`

The existing Worker deployment provisions the Durable Object namespace. No OCR token or new server secret is needed. Keep the migration entry in later releases. The public research MCP must continue to route to the original handler.

The private plugin points to `/studio-mcp` with OAuth DCR, base/default scope `studio:read`. The browser's one-time pairing code is entered only on this service's OAuth consent form.

## Validation

Run `node --test cloudflare/test/studio.test.mjs` from this release directory. The focused suite covers protocol discovery, OAuth/CSRF/PKCE/resource/client/redirect validation, single-use codes, cross-session isolation, permissions, heartbeat versus authorization, mutation idempotency, dispatch/receipt expiry, refresh replay revocation, request/queue limits, chunk persistence, bounded image content, disconnect and alarm cleanup. A separate independent route suite is maintained under `qa/studio-independent-security-check.mjs` in the working tree.

## Claude inside Sefer Pro

`POST /v1/assistant` (SoferStudio access key) lets the studio's Claude panel (`studio-claude.js`) talk to Claude without an Anthropic key in the browser. The browser sends the conversation plus the tools it can run locally (the same studio tools, the workspace paragraph/footnote tools when editing is on, and the public library `/mcp` tools); the Worker validates it, adds `ANTHROPIC_API_KEY` and returns Claude's next turn. Tool calls run only in the browser, against the open tab, with editing off unless the user turns on “Let Claude edit”.

To use Claude from claude.ai instead, add `/studio-mcp` as a custom connector (Settings → Connectors → Add custom connector) and pair it with the code from “Connect Claude / ChatGPT”.

