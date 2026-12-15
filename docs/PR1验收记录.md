# PR #1 验收记录

验收日期：2026 年 12 月 15 日（Asia/Shanghai）。

验收对象：[PR #1](https://github.com/zhuanyu168/Campus-Secondhand-Platform/pull/1)，`syr` → `xcy`，提交 `8baa736d4f15f52606c5d38230bd9b36c2e8c4ff`。结论：完成下述修复后通过，按课程迁移与模型流程演示范围验收。

## 发现与修复

1. **管理员仪表盘在 openGauss 上报错。** 完整应用回归复现 `CURRENT_DATE = date(order_info.created_at)` 的语法错误。改为按上海日期计算当天起止时间，以 `created_at >= 当天零点 AND created_at < 次日零点` 查询；新增昨日末秒、当天零点、当天末秒、次日零点的统计边界回归。
2. **定价页面的非有限输入导致异常。** `sNaN` 可使 WTForms 范围校验抛出 ValueError。范围校验前拒绝非有限 Decimal；新增 sNaN、NaN、Infinity、-Infinity 四项测试，确认页面返回校验提示且不会调用模型。
3. **旧测试与交接数据冲突。** 分类筛选测试固定新建“电子产品”，与已恢复快照的唯一分类名重复。改用随机独立分类，不改动快照。
4. **回归入口覆盖不足。** `scripts/check_campus.sh` 原先只运行 7 项组员回归，遗漏仪表盘路径；扩展为 API、原修复回归及组员回归全套。

## 独立验证

本地使用隔离 Python 环境和 SQLite；真实目标库验证使用现有课程虚拟机的完整磁盘副本、openEuler、Python 3.11.6、openGauss 7.0.0 PG 模式及已验证的官方 libpq 驱动。原虚拟机因挂起 CPU 功能不兼容无法恢复，未丢弃其挂起状态；临时尝试的配置已还原。全部数据库测试和模型训练仅在副本中进行。

| 检查 | 结果 | 证据 |
| --- | --- | --- |
| 本地 API、原修复回归、组员回归及快照工具 | 101 项通过，0 失败 | `evidence/pr1-acceptance/local-tests.xml` |
| openGauss 完整应用回归 | 91 项通过，0 失败 | `application-tests.xml`、`application-tests.txt` |
| 约束、自增、触发器及级联等数据库行为 | 40 项全部通过 | `database-behavior.json` |
| 测试前、业务测试后、模型验证后快照 | 8 张表共 35 条记录逐字段哈希一致 | `snapshot-before.json`、`snapshot-after-business.json`、`snapshot-final.json` |
| DB4AI 训练与留出评估 | 5 条训练、1 条测试；有效预测 1/1 | `db4ai-prepare.txt`、`db4ai-train.txt`、`db4ai-evaluation.txt` |
| 普通数据库账号实际推断 | 原价 299.00 元、轻微使用，预测 198.01 元 | `acceptance-summary.json` |
| 页面与异常处理 | 开启 CSRF 的真实模型提交通过；缺失 CSRF 返回 400；模型缺失时返回友好提示 | `acceptance-summary.json` |

表内未写完整路径的证据均位于 `evidence/pr1-acceptance/`。测试事务回滚，序列可能消耗编号；这些变更均限于可丢弃的验证副本。没有重建原演示库或原测试库。

模型留出 MAE、RMSE 均为 **48.0126018244836 元**，训练均价基线 MAE 为 **468 元**。这些是单条留出样本的流程验证结果，不能说明泛化能力。实际页面通过 Flask 测试客户端调用数据库验证；此次未复跑旧 MySQL Playwright UI 套件，未将其计入通过项。SQLAlchemy 旧 Query API 的弃用警告仍存在，不影响本次通过结果。

## 后续复跑

在独立 openGauss 测试库恢复交接快照并配置私有 `.private/target.local.json` 后，从项目根目录运行：

```bash
bash scripts/check_campus.sh
```

该入口检查前后快照并运行完整应用回归，不重建目标库结构。DB4AI 首次训练使用 `bash scripts/price_demo.sh train`；已有模型仅评估时使用 `bash scripts/price_demo.sh evaluate`。模型训练脚本不自动替换已有对象。最终共同演示、Word 报告和宣讲材料另行整理。
