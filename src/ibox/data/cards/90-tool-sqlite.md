# SQLite 数据库

## 看数据库里有哪些表
- id: sqlite-tables
- 别名: sqlite表,看数据库表,sqlite3 tables,db文件里有什么
- 作用: 以只读方式打开一个 .db 文件，列出表和表结构
- 风险: 只读
- 工具: sqlite3
- 格: 状态

### 通用
- 命令: sqlite3
- 用法: `sqlite3 -readonly <文件.db> ".tables"` / `".schema <表名>"`
- 示例: `sqlite3 -readonly <文件.db> ".tables"`
- 拆解: `-readonly` 只读打开，不会误改; `.tables` 列出所有表; `.schema 表名` 建表语句
- 踩坑: 浏览器、微信等程序正在用的数据库可能被锁住，先复制一份再看

## 查询数据
- id: sqlite-query
- 别名: sqlite查询,执行sql,select语句,sqlite3查询
- 作用: 对 .db 文件跑一条 SELECT，按表格显示
- 风险: 只读
- 工具: sqlite3
- 格: 日常

### 通用
- 命令: sqlite3
- 用法: `sqlite3 -readonly -header -column <文件.db> "SELECT * FROM <表> LIMIT 10"`
- 示例: `sqlite3 -readonly -header -column <文件.db> "SELECT * FROM <表> LIMIT 10"`
- 拆解: `-header` 显示列名; `-column` 对齐成表格; `LIMIT 10` 只要前 10 行
- 踩坑: 不加 -readonly 时 UPDATE、DELETE 会直接写进文件，没有撤销

## 备份数据库
- id: sqlite-backup
- 别名: 备份数据库,sqlite备份,导出sql,sqlite dump
- 作用: 安全地复制一份数据库（正在被写入也不会复制出坏文件）
- 风险: 修改
- 工具: sqlite3
- 格: 撤销

### 通用
- 命令: sqlite3
- 用法: `sqlite3 <文件.db> ".backup <备份.db>"` / 导出 SQL：`sqlite3 <文件.db> .dump > <备份.sql>`
- 示例: `sqlite3 <文件.db> ".backup <备份.db>"`
- 拆解: `.backup` 用 SQLite 自己的备份接口，一致性有保证; `.dump` 导出成 SQL 文本
- 撤销: 产物是新文件；恢复时用备份文件替换原文件
- 踩坑: 直接复制 .db 时别忘了旁边的 -wal、-shm 文件

## SQLite 版本
- id: sqlite-version
- 别名: sqlite版本,sqlite3在哪
- 作用: 看 sqlite3 命令行的版本和位置
- 风险: 只读
- 工具: sqlite3
- 格: 定位

### 通用
- 命令: sqlite3
- 用法: `sqlite3 --version` / `where.exe sqlite3`
- 示例: `sqlite3 --version`
- 拆解: `3.x.y` 输出的第一段就是版本号，后面是编译日期和源码编号
- 踩坑: Anaconda、Git 都可能自带 sqlite3，版本各不相同
