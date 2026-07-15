---
name: voiceforge
description: Use when the user asks to open or use VoiceForge - AI 语音工作室. AI 语音合成工具，支持多引擎 TTS（Fish Audio 云端 + ChatTTS 本地）、预处理管道（Markdown清洗+术语替换+智能切分）、音色卡管理、术语发音词典和多角色配音。
---

VoiceForge 是多引擎 AI 语音工作室。支持 Fish Audio（云端）和 ChatTTS（本地）双引擎 TTS，文本预处理管道，音色卡管理，术语发音词典和多角色配音。

Runtime: `embedded`.

## Activation

On activation, call `GET /` (aapp_id: `voiceforge`) to show the dashboard.

## Quick Start

1. **配置 API Key** - 先到 `GET /settings_ui` 设置 Fish Audio API Key（在 [fish.audio](https://fish.audio) 获取）
2. **配置 ChatTTS**（可选）- 在设置页填写 ChatTTS API 地址（默认 http://127.0.0.1:19980，需 SSH 隧道）
3. **创建音色卡** - 在 `GET /voices_ui` 创建音色卡（需要 Fish Audio Voice Model ID）
4. **合成语音** - 在 `GET /tts_ui` 选择引擎、输入文本、选音色、可选情感标签、一键合成
5. **管理术语** - 在 `GET /terms_ui` 添加品牌/技术术语的发音映射
6. **多角色配音** - 在 `GET /narrate_ui` 编写脚本（`@音色名: 台词` 格式），自动逐段合成拼接

## TTS 引擎

VoiceForge 支持两个 TTS 引擎，在 TTS 合成 UI 中切换：

| 引擎 | 特点 | 适用场景 |
|------|------|---------|
| **Fish Audio** (默认) | 云端 API，真人声线，速度快(RTF ~0.48) | 日常口播、成品配音 |
| **ChatTTS** | PC 本地运行，真人感最强，支持韵律控制，速度慢(RTF 1.4) | 质量优先、对话/播客场景 |

ChatTTS 运行在 PC 上（port 9980），Mac 需通过 SSH 隧道访问：
```
ssh -f -N -L 19980:127.0.0.1:9980 yege8@192.168.50.157
```

ChatTTS 自带文本优化（oral/laugh/break 标签），预处理管道仅做 Markdown 清洗 + 术语替换，不切分。

## 文本预处理管道

TTS 合成和 from-note 端点默认启用预处理管道（preprocess=true）。Fish Audio 引擎分四步：

1. **Markdown 语义清洗** - 去除 `# ** []() \`\`\` > |` 等标记，保留文字内容
2. **术语词典替换** - 按词条长度降序匹配，拉丁字母边界断言（CJK 兼容），将术语替换为发音友好写法
3. **智能切分** - 优先段落边界 -> 句号/问号/叹号，目标 200-500 字/段，自动合并 <50 字碎片
4. **段间静音** - 段与段之间插入 300ms 静音帧，避免连读粘连

ChatTTS 引擎仅执行步骤 1-2（清洗+术语替换），不切分（ChatTTS 自带文本优化）。

关闭预处理：TTS 合成时传 preprocess=false，走旧的硬切路径（1500字/段）。

预览预处理效果（不实际合成）：使用 preprocess 端点。

## Endpoints

- `GET /` [UI] - 首页仪表盘
- `GET /_menu` [data] - 底部菜单
- `GET /tts_ui` [UI] - TTS 合成表单（含引擎选择）
- `POST /tts` [data] - 执行 TTS 合成。Params: `text`(required), `engine`(fish-audio/chattts, 默认 fish-audio), `preprocess`(默认 true), `max_chars`(默认 400), `voice_id`, `model`, `format`, `speed`, `emotion`
- `POST /from-note` [data] - 从 remio note 配音（自动启用预处理管道）。Params: `note_id`(required), `engine`(fish-audio/chattts), `voice_id`, `model`, `emotion`
- `POST /preprocess` [data] - 文本预处理预览。Params: `text`(required), `enable_markdown`(默认 true), `enable_terms`(默认 true), `enable_split`(默认 true), `max_chars`(默认 400)
- `GET /voices_ui` [UI] - 音色库管理
- `GET /voices` [data] - 列出音色卡
- `POST /voices` [data] - 创建音色卡。Params: `name`(required), `reference_id`(required), `description`, `language`, `model`, `tags`
- `DELETE /voices/:id` [data] - 删除音色卡。Params: `id`(required)
- `POST /voices/:id/preview` [data] - 试听音色。Params: `id`(required), `emotion`(optional)
- `GET /narrate_ui` [UI] - 多角色配音表单
- `POST /narrate` [data] - 执行多角色配音。Params: `script`(required), `model`, `format`
- `GET /terms_ui` [UI] - 术语发音词典管理
- `GET /terms` [data] - 获取术语词典列表
- `POST /terms` [data] - 添加术语词条。Params: `term`(required), `replacement`(required), `category`, `case_sensitive`
- `DELETE /terms/:id` [data] - 删除术语词条。Params: `id`(required, 为 term 字符串)
- `GET /settings_ui` [UI] - 设置页（Fish Audio + ChatTTS 配置）
- `POST /settings` [data] - 保存设置。Params: `fish_audio_api_key`, `default_model`, `chattts_url`, `chattts_seed`, `chattts_temperature`, `chattts_top_p`, `chattts_top_k`

## User Interactions

- Open VoiceForge: `GET /`
- Synthesize speech: `GET /tts_ui` -> select engine + fill text + voice + submit -> `POST /tts`
- Create voice card: `GET /voices_ui` -> fill form -> `POST /voices`
- Delete voice card: `GET /voices_ui` -> click delete -> `DELETE /voices/:id`
- Preview voice: `GET /voices_ui` -> click preview -> `POST /voices/:id/preview`
- Multi-role narration: `GET /narrate_ui` -> fill script -> `POST /narrate`
- Manage terms: `GET /terms_ui` -> fill form -> `POST /terms`
- Configure API Key: `GET /settings_ui` -> fill API key + ChatTTS config -> `POST /settings`

## Narration Script Format

```
@温柔女声: 你好，欢迎来到这里。
@沉稳男声: 谢谢，很高兴见到你。
# 井号开头为注释，会被忽略
@温柔女声: 让我们开始吧。
```

## Output

音频文件输出到 `~/Documents/Remio-Output/Projects/voiceforge/audio/`.

## Engine Configuration

**Fish Audio**:
- API: `https://api.fish.audio/v1/tts`
- 模型: s2.1-pro / s2.1-pro-free / s2-pro / s1
- 格式: mp3 / wav / opus / pcm
- 数字/日期归一化委托 Fish Audio normalize 处理

**ChatTTS**:
- API: 本地 `http://127.0.0.1:19980`（via SSH tunnel to PC port 9980）
- 音色: voice_seed 随机生成（默认 2222）
- 参数: temperature=0.3, top_p=0.7, top_k=20
- 输出: WAV 24kHz mono
- 自带 refine_text（oral/laugh/break 韵律控制）

## Term Dictionary

存储于 `data/terms.json`，每次调用实时读取（天然热更新）。文件缺失或损坏时静默跳过术语替换。
当前版本 v2.0，包含 40 个词条（品牌/技术/AI模型/平台）。
