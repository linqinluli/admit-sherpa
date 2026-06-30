# admit-sherpa
Your personal graduate school application assistant.

个人研究生申请助手 — 基于 OpenAI GPT 的 CLI Agent，提供选校建议和申请答疑。

## 功能

- **选校建议**: 根据申请者背景（GPA/TOEFL/GRE/专业方向）推荐匹配的研究生项目
- **申请答疑**: 回答项目录取要求、申请截止日期、学费等问题
- **可靠来源**: 所有回答均基于工具检索结果，附带参考来源链接

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 OPENAI_API_KEY

# 3. 运行
python main.py                    # 交互式 REPL
python main.py "CMU MSCS的TOEFL要求是多少？"  # 单次问答
```

## CLI 指令

| 指令 | 说明 |
|------|------|
| `/help` | 显示帮助 |
| `/sources` | 查看本次会话参考来源 |
| `/reset` | 清空对话上下文 |
| `/exit` | 退出 |

## 架构

- **Agent**: OpenAI function calling 主循环，支持并行工具调用
- **SourceRegistry**: 来源注册与校验机制，防止 LLM 幻觉来源
- **工具**:
  - `search_programs` — 本地 SQLite 项目数据库 (20 个热门 CS/DS 项目)
  - `search_web` — DuckDuckGo 网络搜索（带来源分级：edu/ranking/forum）
  - `fetch_webpage` — 网页内容提取（带 token 截断）

## 来源可靠性分层

| 等级 | 类型 | 说明 |
|------|------|------|
| 1 | edu | 大学官网 — 权威 |
| 2 | ranking | 排名网站 — 参考 |
| 3 | local_db | 本地数据库 — 待复核 |
| 4 | forum | 论坛/社区 — 仅线索 |

## 测试

```bash
python -m pytest tests/ -v
```
