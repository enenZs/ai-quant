# AI 量化交易系统 Wiki

完整文档入口：**[Home](./Home.md)**

## 目录

- [Home](./Home.md) - 总览
- [Getting-Started](./Getting-Started.md) - 5 分钟快速开始
- [Architecture](./Architecture.md) - 系统架构与数据流
- [Backend-Overview](./Backend-Overview.md) - 后端代码分层
- [Frontend-Overview](./Frontend-Overview.md) - 前端代码分层
- [API-Reference](./API-Reference.md) - REST + WebSocket 接口
- [Strategy-Guide](./Strategy-Guide.md) - 策略与提示词编写
- [AI-Providers](./AI-Providers.md) - AI Provider 配置
- [Trading-Modes](./Trading-Modes.md) - Paper vs Real
- [Risk-Management](./Risk-Management.md) - 风控闸门
- [Database-Schema](./Database-Schema.md) - 表结构
- [Configuration](./Configuration.md) - 环境变量
- [Deployment](./Deployment.md) - 生产部署
- [Development](./Development.md) - 开发与调试
- [FAQ](./FAQ.md) - 常见问题

## 同步到 GitHub Wiki

如果项目托管在 GitHub，可以把 `wiki/` 目录复制到 `.wiki.git` 仓库：

```bash
git clone https://github.com/USER/REPO.wiki.git
cp wiki/*.md REPO.wiki/
cd REPO.wiki && git add . && git commit -m "sync wiki" && git push
```

GitHub Wiki 要求文件名不含路径分隔符，本目录下的命名（`Home.md` / `Getting-Started.md` 等）已兼容。
