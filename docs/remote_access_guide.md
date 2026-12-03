# 📡 Полный гайд: Доступ к телефону из любой сети

## 📊 Текущая конфигурация

| Сервис | Протокол | Адрес | Порт | Статус |
|---|---|---|---|---|
| **SSH** | SSH | `192.168.1.4` | `8022` | ✅ Работает |
| **FileBrowser** | HTTPS | `192.168.1.4` | `8443` | ✅ Работает |

---

## 🔐 Часть 1: Добавление самоподписанного сертификата в доверенные

### На ноутбуке (Windows/Linux/macOS)

#### Windows (Chrome/Edge)
1. Открой Chrome/Edge → адресная строка → `https://192.168.1.4:8443`
2. Нажми **"Небезопасно"** или значок замка с красным крестом
3. Нажми **"Дополнительно"** → **"Перейти на сайт (небезопасно)"**
4. **Чтобы убрать предупреждение навсегда:**
   - Открой `chrome://settings/certificates` (или `edge://settings/certificates`)
   - Вкладка **"Серверные сертификаты"** → **"Импортировать"**
   - Выбери файл `/data/data/com.termux/files/home/.filebrowser/tls.crt` (скопируй его на ноутбук через SSH)
   - Отметь **"Доверять этому сертификату для шифрования трафика"**
   - Готово!

#### Linux (Chrome/Firefox)
```bash
# Скопировать сертификат на ноутбук
scp -P 8022 u0_a255@192.168.1.4:~/filebrowser/tls.crt ~/tls.crt

# Для Chrome (Ubuntu/Debian)
sudo cp ~/tls.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates

# Для Firefox
# Настройки → Приватность и безопасность → Сертификаты → Сертификаты → Импорт
```

#### macOS
1. Открой **Keychain Access** (Связка ключей)
2. Перетащи файл `tls.crt` в **"Система"**
3. Двойной клик → **"Использовать сертификаты"** → **"Доверять всегда"**

---

### На телефоне (Android)

#### Chrome на Android
1. Открой `https://192.168.1.4:8443`
2. Нажми **"Дополнительно"** → **"Перейти на сайт (небезопасно)"**
3. **Чтобы убрать предупреждение:**
   - Настройки Chrome → Приватность → Безопасность → Сертификаты → Доверенные сертификаты пользователя
   - (Android не позволяет импортировать сертификаты без root)

#### Альтернатива: использовать Cloudflare Tunnel (рекомендую)
- Тогда сертификат будет валидным (от Let's Encrypt)
- Никаких предупреждений

---

## 🌐 Часть 2: Cloudflare Tunnel (доступ из интернета)

### Что это даёт?
- ✅ HTTPS с валидным сертификатом (без предупреждений)
- ✅ Доступ из любой сети (не только Wi-Fi)
- ✅ Не нужно пробрасывать порты
- ✅ Скрыт от интернета (только через туннель)
- ✅ Бесплатно

### Что нужно?
1. **Cloudflare аккаунт** (https://cloudflare.com)
2. **Домен** (можно бесплатный через Cloudflare):
   - Купи домен на Namecheap (~$10/год)
   - Или используй бесплатный `trycloudflare.com` (без домена)

### Пошаговая установка

#### Шаг 1. Создаём Cloudflare аккаунт и домен
1. Зарегистрируйся на https://cloudflare.com
2. Добавь домен (например, `myphone.local`)
3. Cloudflare даст DNS-записи (NS-серверы)
4. Настрой NS-записи у регистратора домена

#### Шаг 2. Устанавливаем cloudflared на телефон
```bash
# Установить cloudflared
pkg install cloudflared

# Или скачать вручную
curl -sL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64.tgz | tar xz
mv cloudflared /data/data/com.termux/files/usr/bin/
```

#### Шаг 3. Создаём туннель
```bash
# Инициализировать туннель (нужен Cloudflare аккаунт)
cloudflared tunnel login

# Создать туннель
cloudflared tunnel create myphone-tunnel

# Получить ID туннеля
cloudflared tunnel list
```

#### Шаг 4. Настраиваем DNS-запись
В Cloudflare Dashboard:
- Тип: **TLS**
- Имя: `myphone` (или любое)
- Target: `https://localhost:8443`

#### Шаг 5. Запускаем туннель
```bash
# Создать конфиг
cat > ~/cloudflared.yaml << 'EOF'
tunnel: myphone-tunnel
credentials-file: <REDACTED_CREDENTIALS_PATH>

ingress:
  - hostname: myphone.myphone.local
    service: https://localhost:8443
  - service: http_status:404
EOF

# Запустить туннель
nohup cloudflared --config ~/cloudflared.yaml > ~/cloudflared.log 2>&1 &
```

#### Шаг 6. Проверка
```bash
# Проверить логи
tail -f ~/cloudflared.log

# Туннель должен быть доступен по:
# https://myphone.myphone.local
```

### Автоматический запуск
```bash
# Добавить в .zshrc
echo 'nohup cloudflared --config ~/cloudflared.yaml > ~/cloudflared.log 2>&1 &' >> ~/.zshrc
```

---

## 🛡️ Часть 3: VPN (WireGuard) — доступ через защищённый канал

### Что это даёт?
- ✅ Полная безопасность (шифрование как в корпоративной сети)
- ✅ Свой IP, свой домен
- ✅ Доступ только с устройства с VPN-клиентом
- ✅ Работает через любой интернет

### Что нужно?
1. **VPS сервер** (у тебя уже есть)
2. **Домен** (для VPS)

### Пошаговая установка

#### Шаг 1. Настройка VPS (на сервере)

**Подключись к VPS по SSH:**
```bash
ssh root@<IP_ВАСЕГО_VPS>
```

**Установить WireGuard:**
```bash
# Ubuntu/Debian
apt update && apt install wireguard -y

# Проверить поддержку
modprobe wireguard
```

**Сгенерировать ключи:**
```bash
# На сервере
wg genkey | tee /etc/wireguard/server-privatekey | wg pubkey > /etc/wireguard/server-publickey

# Для клиента (телефона)
wg genkey | tee /tmp/client-privatekey | wg pubkey > /tmp/client-publickey
```

**Создать конфиг сервера:**
```bash
cat > /etc/wireguard/wg0.conf << 'EOF'
[Interface]
Address = 10.0.0.1/24
ListenPort = 51820
PrivateKey = <SERVER_PRIVATE_KEY>

[Peer]
PublicKey = <CLIENT_PUBLIC_KEY>
AllowedIPs = 10.0.0.2/32
EOF
```

**Включить IP Forwarding:**
```bash
echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
sysctl -p
```

**Настроить iptables:**
```bash
iptables -A INPUT -i wg0 -j ACCEPT
iptables -A OUTPUT -o wg0 -j ACCEPT
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
```

**Запустить сервис:**
```bash
systemctl enable wireguard@wg0
systemctl start wireguard@wg0
```

#### Шаг 2. Настройка клиента (телефон)

**Установить WireGuard на телефон:**
```bash
pkg install wireguard-tools
```

**Создать конфиг клиента:**
```bash
cat > ~/.wireguard/wg0.conf << 'EOF'
[Interface]
Address = 10.0.0.2/24
PrivateKey = <CLIENT_PRIVATE_KEY>
DNS = 8.8.8.8

[Peer]
PublicKey = <SERVER_PUBLIC_KEY>
Endpoint = <IP_ВАСЕГО_VPS>:51820
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
EOF
```

**Запустить на телефоне:**
```bash
wg-quick up wg0
```

#### Шаг 3. Подключение с ноутбука

**Установить WireGuard на ноутбук:**
- Windows: https://www.wireguard.com/install/
- macOS: https://www.wireguard.com/install/
- Linux: `sudo apt install wireguard`

**Создать конфиг на ноутбуке:**
```bash
# Скопировать конфиг с телефона
scp -P 8022 u0_a255@192.168.1.4:~/.wireguard/wg0.conf ~/wg0.conf

# Отредактировать (указать IP VPS)
nano ~/wg0.conf
```

**Подключиться:**
```bash
# Windows (PowerShell)
netsh interface ip set dns "WLAN" static 8.8.8.8

# Linux/macOS
sudo wireguardctl up wg0
```

**Проверить подключение:**
```bash
# На ноутбуке
ping 10.0.0.1  # Должен пинговаться сервер
curl ifconfig.me  # Должен показать IP VPS
```

#### Шаг 4. Доступ к телефону через VPN

Теперь, когда VPN включён на обоих устройствах:
- Телефон: `10.0.0.2`
- Ноутбук: `10.0.0.3` (или другой)

**Подключение к FileBrowser:**
```
https://10.0.0.2:8443
```

**Подключение к SSH:**
```bash
ssh -p 8022 u0_a255@10.0.0.2
```

---

## 🎯 Рекомендация: что выбрать?

| Вариант | Сложность | Безопасность | Скорость | Рекомендация |
|---|---|---|---|---|
| **Локальная сеть (Wi-Fi)** | ⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Для домашней сети |
| **Cloudflare Tunnel** | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | Для доступа из любой сети |
| **VPN (WireGuard)** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | Для максимальной безопасности |

### Мой совет:
1. **Для everyday использования** — Cloudflare Tunnel (просто, быстро, безопасно)
2. **Для чувствительных данных** — VPN + Cloudflare Tunnel (двойная защита)

---

## 📝 Команды для быстрой настройки

### Cloudflare Tunnel (быстрый старт)
```bash
# Установить
pkg install cloudflared

# Создать туннель
cloudflared tunnel create myphone

# Запустить (нужен Cloudflare аккаунт)
nohup cloudflared tunnel run myphone > ~/cloudflared.log 2>&1 &

# Туннель будет доступен по: https://<random>.trycloudflare.com
```

### VPN (быстрый старт)
```bash
# На VPS
apt install wireguard -y
wg genkey | tee /etc/wireguard/server-privatekey | wg pubkey > /etc/wireguard/server-publickey

# На телефоне
pkg install wireguard-tools
wg genkey | tee ~/.wireguard/client-privatekey | wg pubkey > ~/.wireguard/client-publickey

# Настроить и запустить
wg-quick up wg0
```

---

## 🔧 Полезные команды

```bash
# Проверить статус сервисов
ps aux | grep -E 'sshd|filebrowser|cloudflared|wg-quick' | grep -v grep

# Логи
cat ~/filebrowser.log
cat ~/cloudflared.log

# Перезапуск FileBrowser
pkill filebrowser && setsid filebrowser --address 0.0.0.0 --port 8443 --cert ~/filebrowser/tls.crt --key ~/filebrowser/tls.key --root /storage/emulated/0 > ~/filebrowser.log 2>&1 &

# Перезапуск Cloudflare
pkill cloudflared && nohup cloudflared --config ~/cloudflared.yaml > ~/cloudflared.log 2>&1 &

# Перезапуск VPN
wg-quick down wg0 && wg-quick up wg0
```

---

## ⚠️ Важные замечания

1. **Termux убивает процессы** — используй `termux-wake-lock` или termux-services
2. **Батарея** — держи телефон включённым, или установи "Keep Screen On"
3. **Firewall** — на VPS настрой iptables для защиты WireGuard
4. **Обновления** — FileBrowser получает обновления, но Cloudflare Tunnel стабильнее

---

## 📞 Поддержка

Если что-то не работает:
1. Проверь логи: `cat ~/filebrowser.log`, `cat ~/cloudflared.log`
2. Проверь порт: `curl -sk https://127.0.0.1:8443/`
3. Проверь VPN: `ip addr show wg0`

Удачи! 🚀
