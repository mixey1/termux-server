# SSH + FileBrowser доступ к телефону (TECNO LI6 / Pova 6 Neo)
# Настроен: 2026-12-04

## 🔐 Сервисы работают одновременно

| Сервис | Протокол | Адрес | Порт | Описание |
|---|---|---|---|---|
| **SSH** | SSH (без кодир.) | `192.168.1.4` | `8022` | Терминал, SFTP |
| **FileBrowser** | **HTTPS** | `192.168.1.4` | `8443` | Веб-файловый менеджер |

## 🌐 Подключение через браузер (FileBrowser — HTTPS)

```
https://192.168.1.4:8443
```

> ⚠️ Браузер покажет предупреждение **"Подключение не защищено"** — это нормально, самоподписанный сертификат. Нажми "Дополнительно → Продолжить".

| Параметр | Значение |
|---|---|
| **Адрес** | `https://192.168.1.4:8443` |
| **Логин** | `admin` |
| **Пароль** | `<REDACTED>` |

### 📁 Структура файлов (весь телефон)

FileBrowser показывает **весь телефон** (`/storage/emulated/0/`):

```
📁 /storage/emulated/0/
├── 📁 Downloads/           ← Загрузки
├── 📁 DCIM/                ← Камера (фото/видео)
├── 📁 Documents/           ← Документы
├── 📁 Music/               ← Музыка
├── 📁 Pictures/            ← Картинки
├── 📁 Videos/              ← Видео
├── 📁 Android/             ← Приложения
└── ...
```

### Как использовать
1. Открой на ноутбуке **любой браузер** (Chrome, Firefox, Edge...)
2. Перейди по адресу: **https://192.168.1.4:8443**
3. Введи логин и пароль выше
4. Получишь полный доступ ко всем файлам телефона

### ⚠️ "Здесь пусто..." — что делать?

Если видишь пустую папку:
1. **Обнови страницу** (F5) — FileBrowser сканирует файлы асинхронно
2. **Проверь symlink**: `ls -la ~/storage/` — должен быть `phone → /storage/emulated/0/`
3. **Перезапусти FileBrowser**:
   ```bash
   pkill filebrowser && setsid filebrowser --address 0.0.0.0 --port 8443 --cert ~/filebrowser/tls.crt --key ~/filebrowser/tls.key --root /storage/emulated/0 > ~/filebrowser.log 2>&1 &
   ```

## 🖥 Подключение с ноутбука через терминал

```bash
# SSH терминал
ssh -p 8022 u0_a255@192.168.1.4

# Подключить папку как диск (Linux/macOS)
mkdir -p ~/phone && sshfs -p 8022 u0_a255@192.168.1.4:/data/data/com.termux/files/home ~/phone

# Скачать файл на ноутбук
scp -P 8022 u0_a255@192.168.1.4:~/test.txt ./test.txt

# Загрузить файл на телефон
scp -P 8022 ./local.txt u0_a255@192.168.1.4:~/
```

## 📂 SFTP-клиенты (графические файловые менеджеры)

### FileZilla (Windows / Linux / macOS)
- Протокол: **SFTP**
- Хост: `192.168.1.4`
- Порт: `8022`
- Логин: `u0_a255`
- Пароль: <REDACTED> что ты задал через passwd>

### WinSCP (Windows)
- Протокол: SFTP
- Хост: `192.168.1.4`
- Порт: `8022`
- Логин: `u0_a255`

## 🔑 Смена паролей

```bash
# SSH пароль
passwd

# FileBrowser пароль
filebrowser users modify admin --password НОВЫЙ_ПАРОЛЬ
```

## ⚙️ Управление сервисами

```bash
# Перезапустить sshd
pkill sshd && sleep 0.5 && sshd

# Перезапустить FileBrowser
pkill filebrowser && nohup filebrowser --address 0.0.0.0 --port 8443 --cert /data/data/com.termux/files/home/.filebrowser/tls.crt --key /data/data/com.termux/files/home/.filebrowser/tls.key > ~/filebrowser.log 2>&1 &

# Проверить статус обоих
ps aux | grep -E 'sshd|filebrowser' | grep -v grep

# Логи
cat ~/filebrowser.log
```

## 🔒 Безопасность

| Риск | Статус | Решение |
|---|---|---|
| Нет HTTPS | ✅ Решено | FileBrowser на порту 8443 с TLS |
| HTTP старый порт | ✅ Убран | Port 3000 больше не используется |
| Слабый пароль | ⚠️ Твой ход | Используй `filebrowser users modify admin --password ...` |
| Открытая сеть | ⚠️ Только Wi-Fi | Не пробрасывай порты наружу без VPN |
| Termux убивает процессы | ⚠️ Нужен wake-lock | `termux-wake-lock` или termux-services |
| Шаринг ссылок | ⚠️ Вкл./Выкл. в UI | Настройки пользователя в браузере |

## 📦 termux-services (автозапуск при перезагрузке телефона)

Termux-services — это система инициализации внутри Termux. Она позволяет запустить SSH и FileBrowser автоматически при каждом открытии Termux.

**Установка термуx-services:**
```bash
pkg install termux-services
pkg install termux-starter
```

**Сервисы уже подготовлены** (скрипты в `~/.termux-services/services/{sshd,filebrowser}/start.sh`). После установки просто запускаем:
```bash
ts-rc start sshd
ts-rc start filebrowser
```

> ⚠️ Установка требует хорошей сети. Если `pkg install` зависает — попробуй позже. Файлы сервисов уже созданы, нужно только установить пакет.

Также установлен **FileBrowser** — полноценный веб-интерфейс для просмотра и редактирования файлов прямо в браузере.

| Параметр | Значение |
|---|---|
| **Адрес** | `http://192.168.1.4:3000` |
| **Логин** | `admin` |
| **Пароль** | `<REDACTED>` |

### Как использовать
1. Открой на ноутбуке **любой браузер** (Chrome, Firefox, Edge...)
2. Перейди по адресу: **http://192.168.1.4:3000**
3. Введи логин и пароль выше
4. Получишь удобный файловый менеджер — навигация, просмотр, редактирование файлов, загрузка/выгрузка

> 💡 Если нужно изменить пароль или другие настройки:
> ```bash
> filebrowser config set --port 3000 --root /data/data/com.termux/files/home --address 0.0.0.0
> ```
> 
> Остановить: `kill $(pgrep filebrowser)`
> Перезапустить: `nohup filebrowser > ~/filebrowser.log 2>&1 &`

### ⚠️ Важно
Both SSH (порт 8022) и FileBrowser (порт 3000) должны работать одновременно — они используют разные порты и не конфликтуют.
**Протокол:** SSH / SFTP
**Адрес:**   192.168.1.4
**Порт:**    8022
**Логин:**   u0_a255
**Пароль:<REDACTED>  <установлен вами на шаге passwd>

## Варианты подключения с ноутбука

### 1. Terminal (Linux / macOS / Windows WSL / Git Bash)
```bash
ssh -p 8022 u0_a255@192.168.1.4
```

### 2. FileZilla (SFTP — графический файловый менеджер)
- Протокол: **SFTP**
- Хост: `192.168.1.4`
- Порт: `8022`
- Логин: `u0_a255`
- Пароль: <REDACTED> пароль>

### 3. WinSCP (Windows)
- Протокол: SFTP
- Хост: `192.168.1.4`
- Порт: `8022`
- Логин: `u0_a255`
- Пароль: <REDACTED> пароль>

### 4. Монтирование папки через sshfs (Linux / macOS)
```bash
mkdir -p ~/phone
sshfs -p 8022 u0_a255@192.168.1.4:/data/data/com.termux/files/home ~/phone
```

## Полезные команды
- Перезапустить sshd: `pkill sshd && sshd`
- Проверить статус: `ps aux | grep sshd`
- Заблокировать спящий режим (чтобы sshd не убивался): `termux-wake-lock`
