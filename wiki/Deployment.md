# 生产部署

本项目采用**无容器**部署：一个 Python 进程 + 前端静态产物 + SQLite/PostgreSQL。

## 部署形态总览

```mermaid
flowchart LR
    Client[浏览器/TG] --> Proxy[Nginx/Caddy<br/>HTTPS + Basic Auth]
    Proxy -->|/| Uvicorn[uvicorn app.main:app]
    Uvicorn -->|读写| DB[(SQLite / PostgreSQL)]
    Uvicorn -->|HTTPS| CCXT[交易所 API]
    Uvicorn -->|HTTPS| AI[OpenAI / Claude]
    Uvicorn -->|HTTPS| TG[Telegram]
    Uvicorn --> Static[静态前端<br/>frontend/.output/public]
```

## 构建步骤

### 1. 构建前端静态产物

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm build
# 产物：frontend/.output/public/
```

### 2. 部署后端

```bash
cd backend
uv sync --frozen
cp .env.example .env
vim .env   # 改 SECRET_KEY + AI_KEY + DEFAULT_TRADING_MODE
uv run ai-quant init-db
```

### 3. 启动

```bash
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

访问 `http://服务IP:8000/` 会看到前端界面（后端自动挂载了 `frontend/.output/public`）。

## 常驻方案

### 方案 A：systemd（推荐 Linux）

`/etc/systemd/system/ai-quant.service`：

```ini
[Unit]
Description=AI Quant
After=network.target

[Service]
Type=simple
User=quant
WorkingDirectory=/opt/ai-quant/backend
EnvironmentFile=/opt/ai-quant/backend/.env
ExecStart=/home/quant/.local/bin/uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ai-quant
sudo journalctl -u ai-quant -f    # 查看日志
```

### 方案 B：pm2（Node 生态，跨平台）

```bash
npm i -g pm2
cd /opt/ai-quant/backend
pm2 start "uv run uvicorn app.main:app --host 0.0.0.0 --port 8000" \
  --name ai-quant --cwd /opt/ai-quant/backend
pm2 save
pm2 startup     # 按提示设置开机自启
```

### 方案 C：launchd（macOS）

`~/Library/LaunchAgents/com.user.ai-quant.plist`：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>  <string>com.user.ai-quant</string>
    <key>ProgramArguments</key>
    <array>
        <string>/opt/homebrew/bin/uv</string>
        <string>run</string><string>uvicorn</string><string>app.main:app</string>
        <string>--host</string><string>127.0.0.1</string>
        <string>--port</string><string>8000</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/USER/Documents/项目/AI量化/backend</string>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>StandardOutPath</key>
    <string>/tmp/ai-quant.out.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/ai-quant.err.log</string>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.user.ai-quant.plist
```

## Nginx 反向代理 + HTTPS

```nginx
server {
    listen 443 ssl http2;
    server_name quant.example.com;
    ssl_certificate /etc/letsencrypt/live/quant.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/quant.example.com/privkey.pem;

    # 可选：Basic Auth 鉴权
    auth_basic "Restricted";
    auth_basic_user_file /etc/nginx/.htpasswd;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
    }

    location /ws {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

## 数据库迁移到 PostgreSQL

```bash
# 1. 装 driver
cd backend
uv add asyncpg

# 2. .env
DATABASE_URL=postgresql+asyncpg://quant:pwd@localhost:5432/quant

# 3. 重启；首次自动建表
```

若有历史 SQLite 数据，使用 `pgloader`：

```bash
pgloader sqlite:///path/to/quant.db postgresql://quant:pwd@localhost/quant
```

## 监控

### 基本健康检查

```bash
curl -fsS http://127.0.0.1:8000/api/health || systemctl restart ai-quant
```

加到 `cron` 每分钟执行，或用 [Uptime Kuma](https://github.com/louislam/uptime-kuma) 做可视化。

### 告警

启用 Telegram：

```bash
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=-1001234567
```

每次策略执行完都会推送；`_run_strategy_job` 捕获异常后也会发"策略执行失败"。

## 备份

### SQLite

```bash
sqlite3 backend/data/quant.db ".backup /backup/quant-$(date +%F).db"
```

或直接 cron：

```
0 3 * * * cp /opt/ai-quant/backend/data/quant.db /backup/quant-$(date +\%F).db
```

### PostgreSQL

```bash
pg_dump -Fc quant > /backup/quant-$(date +%F).dump
```

## 升级流程

```bash
cd /opt/ai-quant
git pull
cd backend && uv sync
cd ../frontend && pnpm install && pnpm build
sudo systemctl restart ai-quant
```

> 当前未使用 Alembic；Schema 变更需要手动处理（或启用 Alembic）。

## 资源占用参考

- 内存：空闲约 180MB，启动一次 AI 调用 +30MB（pandas/ccxt 数据帧）
- CPU：调度频率 1h 时 < 1%
- 磁盘：SQLite 一年约 50-200MB（取决于策略数量和频率）
- 网络：每次决策向 AI 发送 2-8KB，响应 1-4KB

## 安全 checklist

- [ ] 改了 `SECRET_KEY`（64 字节随机）
- [ ] `.env` 文件权限 `chmod 600`
- [ ] 防火墙只放 443（Nginx）和 22（SSH）
- [ ] Nginx Basic Auth 或更强鉴权
- [ ] 交易所 Key 绑定 IP 白名单
- [ ] 交易所 Key 禁用提币
- [ ] 先 Paper 跑一周再切 Real
- [ ] 设置每日亏损熔断（见 [Risk-Management](./Risk-Management.md)）
- [ ] 备份脚本已定时运行
