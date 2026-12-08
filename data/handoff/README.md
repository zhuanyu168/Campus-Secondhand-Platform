# 组员本机恢复用演示数据

本目录提供课程项目的演示快照与实际上传图片，供另一台电脑独立重建测试库。数据来自仓库原有 `init_data.sql`，加上组长通过原系统完成的演示交易和管理操作；合计 8 张表、35 条记录。它不是校园真实用户数据或数据库账号配置。

`demo_snapshot.json` 保存每张表的列顺序、完整字段、历史时间、金额小数、NULL、原始主键、下一次主键值及逐字段 SHA-256。`uploads/` 中保存商品 7 的演示图片。普通 `/static/img/default-goods.svg` 随原应用代码提供。

快照包含原项目演示登录账号的密码哈希，用于重现原系统登录。admin、zhangsan、lisi、wangwu 的初始演示密码沿用原项目 `123456`；这里没有组长的 MySQL、openGauss、SSH 或 GitHub 真实凭据。

先按 [另一台电脑开发快速开始](../../docs/另一台电脑开发快速开始.md) 建立空 openGauss PG 模式测试库并填写自己的私有配置，再运行：

```bash
export MIGRATION_CONFIG="$PWD/.private/target.local.json"
.venv/bin/python scripts/restore_handoff_snapshot.py
.venv/bin/python scripts/verify_handoff_snapshot.py
```

这条恢复路线不需要 MySQL 服务。它只接收校验通过的八表快照，并拒绝向非空目标表导入。完成开发写入后，目标库自然会与初始快照不同；需要重置时请新建专用测试库，恢复程序不会自动清库。
