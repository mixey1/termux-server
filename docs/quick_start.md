# ⚡ Быстрый старт: Доступ из любой сети

## 🎯 Что мы настроим?

1. ✅ **Cloudflare Tunnel** — доступ из интернета через HTTPS
2. ✅ **WireGuard VPN** — защищённый канал через VPS

---

## 🌐 Вариант 1: Cloudflare Tunnel (проще)

### Шаг 1. Установи cloudflared
```bash
pkg install cloudflared
```

### Шаг 2. Создай туннель
```bash
# Авторизуйся в Cloudflare (нужен аккаунт)
cloudflared tunnel login

# Создай туннель
cloudflared tunnel create myphone

# Получи ID
cloudflared tunnel list
```

### Шаг 3. Запусти туннель
```bash
# Создай конфиг
cat > ~/cloudflared.yaml << 'EOF'
tunnel: myphone-tunnel
credentials-file: <REDACTED_CREDENTIALS_PATH>

ingress:
  - hostname: myphone.trycloudflare.com
    service: https://localhost:8443
  - service: http_status:404
EOF

# Запусти
nohup cloudflared --config ~/cloudflared.yaml > ~/cloudflared.log 2>&1 &

# Проверь
tail -f ~/cloudflared.log
```

### ✅ Готово!
Теперь доступ по адресу: **https://myphone.trycloudflare.com**

> ⚠️ `trycloudflare.com` — бесплатный, но URL меняется при перезапуске.
> Для стабильного URL нужно купить домен и настроить в Cloudflare Dashboard.

---

## 🛡️ Вариант 2: WireGuard VPN (безопаснее)

### Шаг 1. Настройка VPS (на сервере)

**Подключись к VPS:**
```bash
ssh root@<IP_ВАСЕГО_VPS>
```

**Установи WireGuard:**
```bash
apt update && apt install wireguard -y
```

**Сгенерируй ключи:**
```bash
# На сервере
wg genkey | tee /tmp/server-privatekey | wg pubkey > /tmp/server-publickey

# Для клиента (телефона)
wg genkey | tee /tmp/client-privatekey | wg pubkey > /tmp/client-publickey
```

**Создай конфиг сервера:**
```bash
cat > /etc/wireguard/wg0.conf << EOF
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = $(cat /tmp/server-privatekey)

[Peer]
PublicKey = $(cat /tmp/client-publickey)
AllowedIPs = 10.0.0.2/32
EOF

# Включи IP forwarding
echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
sysctl -p

# Настрой firewall
iptables -A INPUT -i wg0 -j ACCEPT
iptables -A OUTPUT -o wg0 -j ACCEPT
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# Запусти
systemctl enable wireguard@wg0
systemctl start wireguard@wg0
```

### Шаг 2. Настройка телефона

**Установи WireGuard:**
```bash
pkg install wireguard-tools
```

**Создай конфиг клиента:**
```bash
mkdir -p ~/.wireguard

cat > ~/.wireguard/wg0.conf << EOF
[Interface]
Address = 10.0.0.2/24
PrivateKey = $(cat /tmp/client-privatekey)
DNS = 8.8.8.8

[Peer]
PublicKey = $(cat /tmp/server-publickey)
Endpoint = <IP_ВАСЕГО_VPS>:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
EOF

# Запусти
wg-quick up wg0
```

### Шаг 3. Настройка ноутбука

**Установи WireGuard:**
- Windows: https://www.wireguard.com/install/
- macOS: https://www.wireguard.com/install/
- Linux: `sudo apt install wireguard`

**Создай конфиг:**
```bash
# Скопируй с телефона
scp -P 8022 u0_a255@192.168.1.4:~/.wireguard/wg0.conf ~/wg0.conf

# Отредактируй (укажи IP VPS)
nano ~/wg0.conf
```

**Подключись:**
```bash
# Linux/macOS
sudo wireguardctl up wg0

# Windows (PowerShell)
netsh interface ip set dns "WLAN" static 8.8.8.8
```

### ✅ Готово!

Теперь:
- Телефон: `10.0.0.2`
- Ноутбук: `10.0.0.3`

**Подключение к FileBrowser:**
```
https://10.0.0.2:8443
```

**Подключение к SSH:**
```bash
ssh -p 8022 u0_a255@10.0.0.2
```

---

## 🎯 Что выбрать?

| Задача | Решение |
|---|---|
| Быстрый доступ из любой сети | **Cloudflare Tunnel** |
| Максимальная безопасность | **WireGuard VPN** |
| И то, и другое | **VPN + Cloudflare** |

---

## 🔧 Команды для проверки

```bash
# Проверить Cloudflare
curl -sk https://myphone.trycloudflare.com/

# Проверить VPN
ip addr show wg0

# Логи
cat ~/cloudflared.log
cat /var/log/wireguard/wg0.log
```

---

## 📚 Подробная инструкция

Полный гайд: `~/remote_access_guide.md`

---

## ⚠️ Важно

1. **Termux убивает процессы** — добавь в `.zshrc`:
   ```bash
   termux-wake-lock
   ```

2. **Батарея** — держи телефон включённым или установи "Keep Screen On"

3. **Обновления** — FileBrowser получает обновления, но Cloudflare стабильнее

---

## 🆘 Если что-то не работает

**Cloudflare:**
- Проверь логи: `cat ~/cloudflared.log`
- Убедись что аккаунт Cloudflare активен
- Проверь DNS-запись в Dashboard

**VPN:**
- Проверь конфиг: `cat ~/.wireguard/wg0.conf`
- Проверь ключи: `wg show wg0`
- На VPS: `systemctl status wireguard@wg0`

---

Удачи! 🚀
