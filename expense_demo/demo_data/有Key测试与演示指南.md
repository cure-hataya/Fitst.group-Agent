# 有 Key 测试与演示指南

> 目标：配置一个有效的通义千问（DashScope）API Key，把演示素材真正跑通模型识别，
> 留下「输入 → 输出」的现场演示效果。本文与 `key_demo_check.py` 自检脚本配套。

---

## 0. 当前状态（已实测，2026-12-10）

| 检查项 | 结果 |
| :--- | :--- |
| 本机是否存在 `DASHSCOPE_API_KEY` | **没有**（环境变量、shell 配置、`.env` 均未配置） |
| DashScope 模型端点是否可达 | **可达**（`https://dashscope.aliyuncs.com/compatible-mode/v1` 返回 401，即连通正常、只差鉴权） |
| 当前服务模式 | **无 Key 模式**（查账走 local-rule，OCR/ASR 返回 NO_KEY，文字记账与统计正常） |

**结论：链路和环境都已就绪，只差一个有效 Key。** 拿到 Key 填入即可完整实测。

---

## 1. 获取 Key（约 2 分钟）

1. 打开阿里云百炼控制台：<https://bailian.console.aliyun.com/>
2. 登录阿里云账号 → 左侧「API-Key 管理」→「创建 API-Key」。
3. 复制生成的 Key（形如 `sk-xxxxxxxxxxxxxxxxxxxxxxxx`）。
4. 确认账号已开通以下模型（新账号一般有免费额度）：
   - 文本：`qwen-plus`（自然语言记账 / 查账解析）
   - 视觉：`qwen3-vl-plus`（小票 / 支付截图识别）
   - 语音：`qwen3-asr-flash`（录音转写）

> 若模型报「服务未开通 / 404」，到百炼「模型广场」开通对应模型即可，不影响文字链路。
> 密钥只写入本地 `.env`（已被 `.gitignore` 排除），**不要提交到仓库**。

## 2. 配置 Key

在项目根目录创建 / 编辑 `.env`，填入：

```dotenv
DASHSCOPE_API_KEY=sk-你的真实Key
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

> 可选：如需更换模型，在 `.env` 追加 `VISION_MODEL=`、`ASR_MODEL=`、`TEXT_MODEL=`。
> 默认即上面三个模型，与 README / PPT 口径一致。

## 3. 用「带 Key 的环境」重启服务

Key 是在服务启动时读取的，**改完 `.env` 必须重启**，否则仍是无 Key 模式。

**方式 A：本地一键启动（推荐，改动即时生效）**

```bash
# 若之前用 Docker 启动过，先停掉避免端口占用
docker compose down

# 在项目根目录
python run_all.py
```

`app.py` / `run_all.py` 会加载根目录 `.env`，无需手动 export。

**方式 B：Docker 启动**

```bash
docker compose down
docker compose up -d          # compose 自动读取根目录 .env 注入容器
```

> 注意：如果容器之前已创建，`up -d` 会重建容器以带入新的环境变量；
> 可用 `docker compose up -d --force-recreate` 确保生效。

## 4. 一键自检（验证是否真的走通模型）

服务重启后执行：

```bash
python expense_demo/demo_data/key_demo_check.py
```

脚本会依次打印每一步的「输入 → 输出」：

1. **小票 OCR**：`receipt_coffee.png` / `receipt_market.png` / `receipt_payment.png` → 金额、商户、类别、日期
2. **语音 ASR**：`voice_demo.wav` / `voice_taxi.wav` / `voice_coffee.wav` → 中文转写 + 结构化草稿
3. **自然语言记账**：「今天午饭25，和同事AA」→ 结构化条件
4. **自然语言查账**：「这个月吃饭花了多少」等 → 查询条件 + 本地计算答复
5. **统计输出**：`/api/stats` → 总额、笔数、主要类别

若第 1 步探测显示「有 Key 模式」，说明识别链路已真正打通。
加 `--import-demo` 可顺带把 31 笔演示 CSV 导入账本，让统计与查账有真实数据：

```bash
python expense_demo/demo_data/key_demo_check.py --import-demo
```

---

## 5. 现场演示流程（3 分钟，与发言稿第八部分对应）

打开工作台 <http://127.0.0.1:8080/>，按顺序演示：

| 步骤 | 现场操作 | 评委看到的输出 | 对应 Key 能力 |
| :--- | :--- | :--- | :--- |
| 1 · 一句话记账 | 对话页输入「今天午饭25，和同事AA」 | 解析出金额 25 / 类别餐饮，写入 `transactions` 表；刷新仍在 | `qwen-plus` 文本解析（无 Key 走 local-rule） |
| 2 · 小票识别 | OCR 上传 `receipt_coffee.png` | 弹出**可编辑草稿**：星巴克 / ¥28 / 餐饮 / 日期，确认后入库 | `qwen3-vl-plus` 视觉识别 |
| 3 · 语音录入 | 上传 `voice_taxi.wav` | 转写「昨天打车三十二块五」→ 草稿：滴滴出行 / ¥32.5 / 交通 | `qwen3-asr-flash` + `qwen-plus` |
| 4 · 自动统计 | 分析台切「月」 | 柱状图 / 环形图 / 趋势图刷新，数字来自 `/api/stats` 本地聚合 | 本地计算（不依赖 Key） |
| 5 · 自然语言查账 | 输入「上个月吃饭花了多少」 | 解析时间范围 + 类别，答出与数据库一致的金额 | `qwen-plus` 查账解析 + 本地 SQL |

**演示话术要点**（与发言稿一致）：
- 识别结果**不直接入库**，弹草稿供确认 / 修正，防止模型识别错误污染账本；
- 金额、笔数、排行、环比**全部本地计算**，模型只把自然语言变成查询条件；
- 有 Key 走完整模型链路，无 Key 自动降级（查账 local-rule、OCR 返回 NO_KEY），**两条路径主链路都不受影响**。

## 6. 常见问题

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| OCR 仍返回 `NO_KEY` | 改完 `.env` 没重启，或 Key 不在项目根目录 `.env` | 重启服务；确认 `.env` 位置正确 |
| 报「认证失败 / 401」 | Key 无效或复制不全 | 重新复制完整 Key（含 `sk-` 前缀） |
| 报「模型未开通 / 404」 | 账号未开通对应模型 | 百炼「模型广场」开通 `qwen3-vl-plus` / `qwen3-asr-flash` |
| 报「请求超时」 | 网络波动 | 重试一次；脚本内已设较长超时 |
| Docker 里改了 `.env` 不生效 | 容器未重建 | `docker compose up -d --force-recreate` |
