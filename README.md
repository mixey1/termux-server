# Termux Server Backup

Backup of the SSH and FileBrowser server configuration for the Termux host at `192.168.1.4`.

## Contents

- `.termux-services/` - Termux service startup scripts
- `.filebrowser/tls.crt` - public TLS certificate
- `cloudflared.yaml` - Cloudflare Tunnel ingress configuration
- `docs/` - SSH, FileBrowser, and remote-access instructions

## Excluded secrets

The repository intentionally excludes private keys, credentials databases, logs, GitHub tokens, tunnel credential JSON files, and passwords. Store these separately in an encrypted location.

## Services

- SSH: TCP `8022`
- FileBrowser HTTPS: TCP `8443`
- Cloudflare Tunnel: configured in `cloudflared.yaml`
