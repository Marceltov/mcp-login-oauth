"""OAuth 2.1 browser login for FastMCP servers whose login is a form checked by the service behind them."""

from mcp_login_oauth.middleware import BearerPrefixMiddleware
from mcp_login_oauth.oidc import OidcLogin
from mcp_login_oauth.pages import LoginField, PageTheme
from mcp_login_oauth.provider import LoginClient, LoginOAuthProvider, LoginRejected
from mcp_login_oauth.store import build_store

__all__ = ["BearerPrefixMiddleware", "LoginClient", "LoginField", "LoginOAuthProvider", "LoginRejected", "OidcLogin", "PageTheme",
           "build_store"]
