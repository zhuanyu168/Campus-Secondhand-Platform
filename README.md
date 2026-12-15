# 校园二手交易平台

数据库课程期末大作业，基于 Flask + MySQL 的校园二手交易 Web 应用。

## openGauss 迁移实验

**组员在另一台电脑开发，请先阅读 [另一台电脑开发快速开始](docs/另一台电脑开发快速开始.md)。共享分支为 `xcy`，仓库附带可独立恢复的 35 条演示数据和图片，无需连接组长电脑。**

2026 年 12 月 15 日已完成组员 PR #1 验收：应用 ORM 与查询适配、目标库业务回归及 DB4AI 商品参考价演示通过。独立复跑本地 101 项、openGauss 应用 91 项及数据库行为 40 项检查全部通过，8 表共 35 条交接记录前后保持一致。详见 [PR #1 验收记录](docs/PR1验收记录.md)。价格模型只有 5 条训练样本和 1 条测试样本，仅用于课程流程演示。

- [组长实施进度](docs/组长实施进度.md)
- [全部交接资料清单](docs/交接资料清单.md)
- [环境与部署说明](docs/环境与部署说明.md)
- [迁移点对照与问题记录](docs/迁移点对照与问题记录.md)
- [组员数据库交接说明](docs/组员数据库交接说明.md)
- [组员开发回传模板](docs/组员开发回传模板.md)
- [独立恢复用演示数据](data/handoff/README.md)
- [组长实测素材与宣讲提纲](docs/实验报告与宣讲/组长实测素材与宣讲提纲.md)

目标 SQL 在 `sql/opengauss/`，迁移、比对和测试工具在 `scripts/`，真实记录在 `evidence/migration/`。已有目标演示库请勿重复初始化，密码和源库备份单独存放。

## 前置准备

### 1. 环境要求

- Python 3.10+
- MySQL 8.0+
- pip

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 创建数据库

登录 MySQL 执行建表脚本：

```bash
mysql -u root -p < schema.sql
```

这会创建 `campus_secondhand` 数据库和全部 8 张表。

如果本机 MySQL 的 `root` 用户设置了密码，启动前需配置数据库连接地址：

```bash
export DATABASE_URL="mysql+pymysql://root:你的密码@localhost:3306/campus_secondhand"
```

### 4. （可选）灌入种子数据

```bash
mysql -u root -p < init_data.sql
```

包含默认分类（教材书籍、电子产品、生活用品等）和示例商品数据，方便快速体验。

## 启动应用

```bash
python run.py
```

浏览器打开 `http://127.0.0.1:8000`。

## 默认账号

| 角色 | 用户名 | 密码 |
|:---|:---|:---|
| 管理员 | `admin` | `123456` |

（仅当执行了 `init_data.sql` 时生效；否则自行注册）

## 项目结构

```
├── app/
│   ├── __init__.py          # Flask 工厂函数
│   ├── config.py            # 配置
│   ├── decorators.py        # @login_required / @admin_required
│   ├── utils.py             # 文件上传工具
│   ├── models/              # 8 张表的 ORM 模型
│   ├── auth/                # 注册/登录/资料编辑/改密码
│   ├── goods/               # 发布/编辑/上下架/图片管理/搜索
│   ├── order/               # 下单/确认/完成/取消
│   ├── favorite/            # 收藏
│   ├── review/              # 评价
│   ├── admin/               # 管理后台
│   ├── templates/           # Jinja2 模板
│   └── static/              # CSS/JS/上传文件
├── tests/                   # 测试（见下方说明）
├── schema.sql               # 建表脚本
├── init_data.sql            # 种子数据
├── requirements.txt         # Python 依赖
└── run.py                   # 入口
```

## 运行测试

运行测试前需安装测试依赖；UI 测试还需安装 Playwright 浏览器：

```bash
pip install pytest pytest-flask pytest-playwright
playwright install
```

```bash
# 创建测试库
mysql -u root -e "CREATE DATABASE IF NOT EXISTS campus_secondhand_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 跑测试
pytest tests/api/ -v
pytest tests/ui/ -v      # UI 层 10 条（需 Playwright）
```
