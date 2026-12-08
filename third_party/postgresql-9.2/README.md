# PostgreSQL 9.2 客户端头文件

`libpq/libpq-fs.h` 为 psycopg2 构建使用的 large-object 标志定义，来自 PostgreSQL 的 REL9_2_STABLE 分支。本文件仅定义 INV_WRITE 与 INV_READ，不包含数据库驱动或可执行程序。

- 来源：https://raw.githubusercontent.com/postgres/postgres/REL9_2_STABLE/src/include/libpq/libpq-fs.h
- SHA-256：`e7096e068e22f2300d259b8bbd8cf83de9120b14f8d4c9b8d11c6fa1e63e4a89`
- 许可：本目录 `COPYRIGHT`，来自同一上游分支。

保留副本以便组员在独立电脑上构建，不依赖组长机器的 `.artifacts` 目录，也不需要在构建时下载此头文件。
