# syr 分支联调记录

在组长交接版本 7ea870d 的合并结果上开发。虚拟机为 openEuler 24.03 SP1、Python 3.11.6、openGauss 7.0.0 PG 模式，端口 5432。交接快照 8 表共 35 行，恢复、行为校验、ORM 探针与复核已通过。虚拟机业务回归 7 项全部通过，21 条弃用警告，耗时 1.21 秒。测试前后 8 张表的快照校验均通过。

## 连接及业务验证

使用已配置的普通用户和项目虚拟环境。已有 psycopg2 2.9.10（使用 openGauss libpq 编译）、SQLAlchemy 2.1.10 和 opengauss-sqlalchemy 2.4.0 时无需重装驱动。新环境按交接说明准备编译环境，安装 requirements-opengauss.txt 和 requirements-migration.txt，然后运行 scripts/build_psycopg2_for_opengauss.sh。

```bash
cd ~/Campus-Secondhand-Platform
source .venv/bin/activate
python -m pip install pytest
bash scripts/check_campus.sh
```

脚本先后验证快照，回归用例使用独立的上传目录和事务保存点。目标限定为 campus_secondhand_og_test，原表由组长的 SQL 维护。回滚保留原始行，但调用序列会消耗编号。运行期间暂停其他写入。检查 evidence/handoff/local-before.json、local-regression.log、local-regression.xml、local-after.json。日志仅留在本机，分享前检查敏感信息。

| 项目 | 实现和验收依据 |
|---|---|
| 连接 | CAMPUS_DB_CONFIG 指向私有 target JSON，URL.create 构建连接，时区 Asia/Shanghai。测试另用 CAMPUS_TEST_CONFIG。 |
| 8 个模型 | ID、浏览量和日志目标为 BIGINT，评分 SMALLINT。非原生枚举以字符串和 CHECK 表达。更新由数据库触发器执行。 |
| B01、B12 | test_registration_case_and_unique 核对注册、重复用户名和大小写。PG 模式登录名精确匹配，搜索忽略大小写。 |
| B02、B04–B08 | test_trade_with_image_and_review 核对真实图片、登录、收藏去重和移除、取消后再下单、确认、完成、评价。 |
| B03 | test_case_wildcards_decimal_pagination 核对百分号、下划线、金额边界和同价分页顺序。 |
| B09–B11 | test_admin_audit_and_trigger 核对封禁、日志和目标库时间刷新，交易测试核对权限和主键。 |
| B13 | test_failed_upload_rolls_back 模拟文件写入失败，确认商品未提交。定价关闭和模拟返回值分别测试。浏览器已验证首页和定价提交。真实数据库断连未测试。 |

Windows 本地使用 SQLite 运行 tests/api、tests/test_verification_fixes.py 和 tests/test_campus_regression.py，共 86 项通过。未运行 tests/ui 的独立 MySQL 套件。SQLite 不验证 openGauss 触发器和 DB4AI。

## 参考挂牌价

仅在测试库首次训练时执行 `bash scripts/price_demo.sh train`，使用 omm。脚本按顺序执行 sql/db4ai 下的 prepare.sql、train.sql 和 evaluate.sql。样本表和模型保留，不自动删除或替换。若中途失败先查 local-price-train.log 和已创建对象。仅重新评估用 `bash scripts/price_demo.sh evaluate`。

从 goods 冻结原价和挂牌价均为正数、成色有效的商品，包含下架商品。商品 7 缺少原价，排除。按 goods_id 除以 5 的余数拆分，训练用 1、2、3、4、6，测试用 5。目标是 goods.price（元）。输入依次为原价除以 1000、成色分数（全新 1、几乎全新 0.85、轻微使用 0.65、明显使用 0.4）。线性回归学习率 0.01，最多 1000 次迭代。价格预测不写回业务表。

训练均价 618 元，留出样本挂牌价 150 元，均价基线绝对误差 468 元。openGauss 实测有效预测 1/1，MAE、RMSE 均为 48.0126 元。原价 299 元、轻微使用的留出商品，Python 和浏览器均返回 198.01 元。核对 valid_predictions 与 test_samples 相等且大于零。单个留出样本只能演示流程，无法证明泛化能力。后续应补齐不同品类、价位和成色，再独立验证。

训练成功后在虚拟机普通用户终端启动，浏览器通过 SSH 转发访问本地 8000 端口的 /pricing/。先用原价 299、轻微使用验证模型调用，再记录输入、输出与关闭状态截图。若应用账户无法使用模型，核对权限，不以 omm 启动 Flask。

```bash
export CAMPUS_DB_CONFIG="$PWD/.private/target.local.json"
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
DB4AI_ENABLED=1 LD_PRELOAD=/usr/lib64/libstdc++.so.6 LD_LIBRARY_PATH=/opt/software/openGauss/lib \
  .venv/bin/python -m flask --app run:app run --host 127.0.0.1 --port 8000
```
