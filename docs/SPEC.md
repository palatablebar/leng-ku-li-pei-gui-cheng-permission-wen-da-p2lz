# 冷库理赔规程权限问答数据与决策约定

业务回执含 `answer-claim` 的结果、各阶段来源版本及隔离计数。

## 请求与状态

查询由 `POST /api/answer-claim` 或 CLI 的 `answer-claim` 命令接收。请求示例位于 `sample_data/request.json`。`at` 是观察时刻，接受带时区 ISO 8601。省略时采用服务器 UTC 当前时间。

每个来源版本为不可变快照。`replace` 全量替换，`delta` 依据 `expected` 指定的上一版本应用记录级修改。`operation=remove` 仅用于增量发布。`effective` 指定生效时间，多次操作同一时点时按提交顺序。撤销将旧版本重新激活，旧的发布活动和回执仍可查询。

`starts`（含）和 `ends`（不含）在版本内部限制单条记录的可见区间。无效区间、错误类型和重复 ID 会隔离。未明确允许部分发布时，存在隔离行会终止整个发布。

请求在同一个 SQLite 读快照内选取所有生效版本。各阶段回执记录直接上游的指纹，指纹由渠道、发布流水、来源内容、上游和当次阶段结果计算。

## 来源与业务规则

| 来源 | 字段（必填，问号为可选） | 使用方式 |
|---|---|---|
| `claim_dialogue` | `thread` text, `actor` text, `team` text, `topic` text, `last_seen` instant | 把当前追问与同一坐席、班组的历史主题结合，明确出现新主题时切断继承。 |
| `manual_editions` | `manual` text, `section` text, `team` text, `version` integer, `state` text, `text` text, `action` text | 按手册与条文确定最新修订，撤销或同版冲突覆盖旧条款。 |
| `adjuster_scope` | `actor` text, `team` text, `manual` text, `permission` text, `minimum` integer, `maximum` integer | 召回前按员工、班组和版本裁剪，显式拒绝优先。 |
| `clause_retrieval` | `term` text, `weight` decimal, `lane` text | 用词项覆盖和三字符近似融合，只在权限允许的条文上构建检索候选。 |
| `loss_citations` | `manual` text, `min_matches` integer, `max_characters` integer | 对逐条原文按命中词数量和字数限制生成引用，模糊命中不足时拒答。 |
| `claim_reply` | `action` text, `instruction` text, `enabled` flag | 带有效原文签发下一动作；多条证据相冲时由值班主管处理。 |

## 输出

`status=served` 表示已完成裁决。业务空集仍返回一份回执。`result.items` 为按业务顺序选出的对象，`result.reasons` 逐项说明排除或降级。缺失生效版本时返回 `unavailable`，写入遇到过期的 `expected` 返回 HTTP 409。

样例中混入缺字段、空区间和同 ID 上下游冲突。查询使用干净的有效行，隔离内容可通过来源历史回查。
