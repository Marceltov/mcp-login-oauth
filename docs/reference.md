# Python API

```python
from mcp_login_oauth import (BearerPrefixMiddleware, LoginClient, LoginField, LoginOAuthProvider,
                             LoginRejected, OidcLogin, PageTheme, build_store)
```

## `LoginOAuthProvider`

The FastMCP auth provider: pass it as `FastMCP(..., auth=...)`.

| Argument | |
|---|---|
| `base_url` | The server's public URL. It is the issuer. |
| `store` | Where clients, login links, codes and tokens live; usually `build_store(...)`. |
| `service_name` | Shown on the login page ("Log in to Trilium Notes"). |
| `fields` | The login form, a list of `LoginField`. Empty with `oidc`. |
| `theme` | Optional: the login pages in the service's own design (`PageTheme`, below). |
| `oidc` | Optional: sign in at an OpenID Connect provider instead of a form (`OidcLogin`, below). |
| `check_login` | Turns the submitted form into the grant (below). |
| `token_prefix` | Prefix of every code and token this server issues, e.g. `"tmcp_"`. |
| `on_revoke` | Optional clean-up when a client revokes (below). |
| `verify_static` | Optional: accept header tokens that aren't OAuth tokens (below). |
| `pending_ttl`, `code_ttl`, `access_ttl`, `refresh_ttl`, `failed_login_delay`, `max_login_attempts` | Lifetimes and limits; defaults on [Lifetimes, flow and limits](behaviour.md#lifetimes-and-limits). |

Tools read the grant from the access token: `get_access_token().claims["grant"]`.

## Callbacks

| Argument | Signature | Purpose |
|---|---|---|
| `check_login` | `async (form: Mapping[str, str]) -> dict`<br>or `async (form, client: LoginClient) -> dict` | Turn the submitted form (with `oidc`: the verified ID token's claims) into the grant, or raise `LoginRejected("shown on the page")`. Any other exception shows "Could not reach <service>" (HTTP 502) and doesn't count as a failed attempt. Take a second argument to learn which client the login is for. |
| `on_revoke` | `async (grant: dict) -> None` | Clean up when a client revokes, for example log out a minted token. Failures are logged; the revocation still happens. |
| `verify_static` | `async (token: str) -> dict \| None` | Accept a header token that isn't an OAuth token (a raw service token, a static password); the returned dict is the grant. Tokens starting with `token_prefix` never reach it. |

`LoginClient` carries `client_id`, `client_name` (what the client registered as, falling back to the id) and `redirect_uri`. Use it to label a credential minted per client, for example an InvoiceNinja API token named `MCP: claude.ai`. The name is chosen by the client, so it is a label, not proof of identity ([ADR 0002](adr/0002-check-login-learns-the-client.md)).

## `LoginField`

```python
LoginField(name, label, type="text", required=False, autocomplete=None, inputmode=None,
           hint=None, group=None, icon=None, link=None, path=(), bullets=None)
```

`type` is `text`, `password` or `email`. `hint` is a sentence shown above the input. Fields with the same `group` go into one collapsed section titled by the group, after the other fields. Use it for a way to log in that most people don't need:

```python
fields = [
    LoginField("username", "Paperless username", autocomplete="username"),
    LoginField("password", "Paperless password", type="password", autocomplete="current-password"),
    LoginField("code", "Two-factor code, if enabled", autocomplete="one-time-code", inputmode="numeric"),
    LoginField("token", "API token", type="password", autocomplete="off",
               group="Signed in through single sign-on, with no Paperless password?",
               hint="Paste the API token from My Profile in Paperless instead, and leave the fields above empty."),
]
```

Four optional parts say where the value comes from, so nobody has to look it up:

| Argument | Shown |
|---|---|
| `icon` | `"key"`, `"lock"`, `"user"` or `"mail"`, before the label |
| `link` | `(text, url)` on the label's line, opening in a new tab; only `http(s)` |
| `path` | The way there in the service's UI, e.g. `("Settings", "Security", "API tokens")`, with chevrons between the steps |
| `bullets` | `(label, items)`, a list of what the value needs, e.g. `("Scopes", ("read", "draft"))` |

The icons are [Lucide](https://lucide.dev)'s, inline: the page still loads nothing from elsewhere.

## `PageTheme`

```python
PageTheme(light={}, dark={}, logo=None, logo_ratio=None, logo_tint=True, logo_name=False)
```

The login and dead-end pages in the service's own design. `light` and `dark` set the page's CSS variables (`THEME_VARIABLES`, without the leading `--`: `accent`, `accent-hover`, `ink`, `muted`, `line`, `hair`, `bg`, `card`, `field`, `danger`, `danger-bg`, `focus`, `on-accent`, `font`, `font-heading`, `font-eyebrow`, `radius`, `radius-sm`, `logo-height`); `dark` applies on top of `light` when the browser prefers dark. Values are plain CSS values: no `;`, braces, angle brackets or `url()`. The button's text is white in light mode and dark in dark mode, so pick accents with 4.5:1 against it.

`logo` is a `data:image/...;base64,` URI and `logo_ratio` its width divided by its height. By default it is a monochrome wordmark, drawn in the ink colour so it follows light and dark, in place of the service name (which stays the heading for screen readers). An app icon in colour sets `logo_tint=False` (drawn as it is) and `logo_name=True` (the name beside it).

```python
font = '"DM Sans", system-ui, sans-serif'
PageTheme(light={"accent": "#5340d6", "accent-hover": "#3f2fb0", "focus": "#5340d6", "font": font, "font-heading": font},
          dark={"accent": "#9b82ff", "accent-hover": "#b9a8ff", "focus": "#9b82ff"},
          logo="data:image/svg+xml;base64,…", logo_ratio=1, logo_tint=False, logo_name=True)
```

## `build_store`

```python
build_store(directory: Path, secret: str, salt: str)
```

A Fernet-encrypted file tree under `directory`. A changed secret turns every stored entry into a miss: clients simply sign in again. It uses `caio`'s thread backend, because its io_uring backend takes locked kernel memory per store and Docker's default seccomp profile blocks io_uring.

## `BearerPrefixMiddleware`

Clients that send a raw token without `Bearer ` (ETAPI clients) need `BearerPrefixMiddleware(app)` around the app. `BearerPrefixMiddleware(app, schemes=("Token",))` also rewrites `Token <token>`, the form Paperless clients send.

## `OidcLogin`

```python
OidcLogin(issuer, client_id, client_secret=None, scopes=("openid", "profile", "email"),
          name="single sign-on", verify_tls=True)
```

Sign in at an OpenID Connect provider (Authentik, Keycloak, …) instead of a form. Pass it as `oidc=` with `fields=[]`. The login page keeps the consent card and shows one button, "Continue with <name>"; the provider's answer comes back to `<base_url>/login/callback`, which you register there as the redirect URI.

| Field | |
|---|---|
| `issuer` | The provider's issuer, exactly as it publishes it. Authentik: `https://<host>/application/o/<slug>/`. Discovery is read from `<issuer>/.well-known/openid-configuration`. |
| `client_id`, `client_secret` | The client registered at the provider. Without a secret the client is public and relies on PKCE alone. |
| `scopes` | Asked for at the provider. Authentik puts `groups` into `profile`. |
| `name` | Shown on the button and in error pages. |
| `verify_tls` | `False` turns certificate checks off for the provider's endpoints; never the default. |
| `pass_access_token` | `True` adds the provider's access token to the claims as `access_token`, for a server that turns the sign-in into a credential of the service behind it (e.g. an app token created in the person's name). It goes to `check_login` only; it is never stored or logged. Off by default. |

`check_login` then receives the ID token's claims, completed from the userinfo endpoint, after the library checked its signature (the provider's JWKS), issuer, audience (`client_id`), expiry and nonce. It decides who gets in: raise `LoginRejected("…")` for someone who may not, and the page shows the message with the button to try again.
