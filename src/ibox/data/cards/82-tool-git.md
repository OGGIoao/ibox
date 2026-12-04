# Git 与 GitHub

## git 版本、装在哪、走哪个 ssh
- id: git-version
- 别名: git版本,git装在哪,git在哪,哪个git
- 作用: 看 git 的版本和位置（装了 Git for Windows 又装了别的 git 时先查这个）
- 风险: 只读
- 工具: git
- 格: 定位

### 通用
- 命令: git, where.exe
- 用法: `git --version` / `where.exe git`
- 示例: `git --version; where.exe git`
- 拆解: `--version` 版本号; `where.exe git` PATH 里所有 git，第一个生效
- 踩坑: VS Code、GitHub Desktop 可能各带一份 git；升级 Git for Windows 用 `winget upgrade --id Git.Git -e`

## 看我改了哪些文件（git）
- id: git-status
- 别名: 看改动,当前状态,改了啥,git状态,git status
- 作用: 看仓库当前状态：哪些文件改了、哪些是新文件（动手前先跑它）
- 风险: 只读
- 工具: git
- 格: 状态
- 常用: 是

### 通用
- 命令: git
- 用法: git status ; git status -s
- 示例: `git status -s -b`
- 拆解: `-s` 紧凑两列：左边是暂存区，右边是工作区; `-b` 第一行显示当前分支和与远程差几个提交; `??` 未跟踪的新文件，`M` 改过
- 踩坑: 中文文件名显示成 `\345\…` 时设 `git config --global core.quotepath false`

## 看提交历史
- id: git-log
- 别名: 看提交历史,提交记录,查看git历史,git log
- 作用: 看提交时间线：发生过什么、谁改的
- 风险: 只读
- 工具: git
- 格: 状态

### 通用
- 命令: git
- 用法: git log ; git log --oneline ; git log -p <文件>
- 示例: `git log --oneline --graph --decorate -15`
- 拆解: `--oneline` 一次提交一行; `--graph` 画出分支合并的线; `--decorate` 标出分支和标签指在哪; `-15` 最近 15 条
- 踩坑: 在自己终端里会进分页器，按 q 退出；看某个文件的历史 `git log -p -- <文件>`

## 看具体改了什么
- id: git-diff
- 别名: 看差异,对比改动,git diff,改了哪些行
- 作用: 看每个文件具体改了哪几行
- 风险: 只读
- 工具: git
- 格: 状态

### 通用
- 命令: git
- 用法: git diff ; git diff --staged ; git diff <版本1> <版本2>
- 示例: `git diff --stat`
- 拆解: `git diff` 还没暂存的改动; `--staged` 已暂存、等着提交的; `--stat` 只看每个文件增删了几行
- 踩坑: 已经 add 的改动单写 `git diff` 看不到；Windows 上整个文件都显示改了，多半是换行符被改了

## 保存一次改动（提交）
- id: git-commit
- 别名: 提交代码,保存改动,commit,交代码,git commit
- 作用: 把改动暂存再提交成一次历史记录
- 风险: 修改
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: git add <文件> ; git commit -m "说明"
- 示例: `git commit -m "<说明>"`
- 拆解: `git add <文件>` 把改动放进暂存区; `git commit -m` 把暂存区存成一次提交; `-m` 后面是这次的说明
- 撤销: 刚提交完反悔：`git reset --soft HEAD~1`，改动会回到暂存区
- 踩坑: `git add .` 会连密钥、大文件一起加，先 `git status` 确认；忘写 -m 会打开编辑器

## 撤销上一次提交（保留改动）
- id: git-undo-commit
- 别名: 撤销提交,git撤销上一次提交,回退提交,提交错了,git reset
- 作用: 取消最近一次提交，但改动还留着，可以改完重新提交
- 风险: 修改
- 工具: git
- 格: 撤销

### 通用
- 命令: git
- 用法: `git reset --soft HEAD~1`
- 示例: `git reset --soft HEAD~1`
- 拆解: `reset` 把当前分支挪到别的提交; `--soft` 只挪分支，改动全部留在暂存区; `HEAD~1` 当前提交的上一个
- 撤销: 反悔了：`git reset --soft ORIG_HEAD`（ORIG_HEAD 记着 reset 之前的位置）
- 踩坑: 已经 push 过的提交别这样撤，用 `git revert <提交>` 生成一个反向提交；`--hard` 会连改动一起扔掉

## 撤销已推送的提交（生成反向提交）
- id: git-revert
- 别名: git revert,回滚提交,撤回已推送的提交,反向提交
- 作用: 生成一个新提交来抵消某次旧提交（不改写历史，适合已推送的分支）
- 风险: 修改
- 工具: git
- 格: 撤销

### 通用
- 命令: git
- 用法: `git revert <提交>`
- 示例: `git revert --no-edit <提交>`
- 拆解: `revert` 计算出反向改动并提交; `--no-edit` 用默认说明，不打开编辑器; `<提交>` 用 git log 看到的那串编号
- 撤销: revert 本身也是普通提交，再 revert 它一次就回来了
- 踩坑: revert 合并提交要加 `-m 1`

## 丢掉某个文件的改动
- id: git-restore
- 别名: 丢弃改动,还原文件,放弃修改,git restore,取消暂存
- 作用: 把文件恢复到上次提交时的样子，或把文件从暂存区拿出来
- 风险: 危险
- 工具: git
- 格: 撤销

### 通用
- 命令: git
- 用法: 取消暂存：`git restore --staged <文件>`；丢掉改动：`git restore <文件>`
- 示例: `git restore <文件>`
- 拆解: `--staged` 只把文件移出暂存区，改动还在; 不带 --staged 用上次提交的版本覆盖工作区里的文件
- 撤销: 被覆盖的改动没进过 git，找不回来。先备份：`git stash push -- <文件>`，后悔了 `git stash pop`
- 踩坑: `git checkout .` 和 `git restore .` 会丢掉所有文件的改动

## 找回丢掉的提交
- id: git-reflog
- 别名: 找回提交,reflog,误删分支,reset错了,救回代码
- 作用: 看 HEAD 走过的每一步，reset、删分支之后找回原来的提交
- 风险: 只读
- 工具: git
- 格: 撤销

### 通用
- 命令: git
- 用法: `git reflog`，找到想要的位置后 `git branch <新分支> <编号>`
- 示例: `git reflog -20`
- 拆解: `reflog` 本地仓库记录的 HEAD 移动日志; `HEAD@{2}` 两步之前; 找到后用 `git branch 救回 HEAD@{2}` 建分支指向它
- 踩坑: reflog 只在本地、默认保留 90 天；从没提交过的改动 reflog 也救不回

## 查看分支
- id: git-branch
- 别名: 查看分支,有哪些分支,当前分支,git branch
- 作用: 列出本地和远程分支，看当前在哪个分支
- 风险: 只读
- 工具: git
- 格: 状态

### 通用
- 命令: git
- 用法: `git branch -vv` / `git branch -a`
- 示例: `git branch -vv`
- 拆解: `*` 当前分支; `-vv` 显示每个分支跟踪哪个远程分支、领先落后几个提交; `-a` 连远程分支一起列
- 踩坑: 远程分支列表要先 `git fetch` 才是最新的

## 新建 / 切换分支
- id: git-switch
- 别名: 新建分支,切换分支,建分支,git switch,git checkout
- 作用: 新建一个分支并切过去，或切回已有分支
- 风险: 修改
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: git switch -c <新分支> ; git switch <分支>
- 示例: `git switch -c <新分支>`
- 拆解: `switch` 切换分支（新版 git 用它代替 checkout）; `-c` 先创建再切过去; 不带 -c 切到已有分支
- 撤销: `git switch -` 切回上一个分支；建错的分支 `git branch -d <分支>` 删掉
- 踩坑: 切换前先提交或 stash，否则没提交的改动会跟过去

## 删除分支
- id: git-branch-delete
- 别名: 删除分支,删分支,清理分支
- 作用: 删掉不再需要的本地分支
- 风险: 修改
- 工具: git
- 格: 清理

### 通用
- 命令: git
- 用法: `git branch -d <分支>`（已合并才能删）；`git branch -D <分支>` 强删
- 示例: `git branch -d <分支>`
- 拆解: `-d` 安全删除，没合并的会拒绝; `-D` 强制删除，未合并的提交可能丢失（ibox 只给复制）
- 撤销: 删掉后用 `git reflog` 找到它最后的提交，`git branch <分支> <编号>` 重建
- 踩坑: 删远程分支是 `git push origin --delete <分支>`，影响所有人

## 和远程仓库同步（拉取 / 推送）
- id: git-sync
- 别名: 同步代码,推送到远程,拉取代码,git push,git pull
- 作用: 拉取别人的更新，或把自己的提交推上去
- 风险: 修改
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: git fetch ; git pull ; git push
- 示例: `git pull --rebase`
- 拆解: `fetch` 只下载远程更新，不动你的文件; `pull` = fetch + 合并; `--rebase` 把你的提交接到最新代码后面，历史是一条直线; `push -u origin <分支>` 首次推送并建立跟踪
- 撤销: pull 合并出问题：`git reset --hard ORIG_HEAD` 回到 pull 之前（会丢掉未提交的改动，先 stash）
- 踩坑: 别用 `push --force`，要强推用 `--force-with-lease`；冲突时按提示改完文件再 `git add` 和继续

## 临时收起没提交的改动
- id: git-stash-push
- 别名: 收起改动,暂存改动,git stash,先收起来
- 作用: 把没提交的改动先收起来，腾空工作区（紧急切分支、拉代码时用）
- 风险: 修改
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: `git stash push -u -m "<备注>"` / 取回 `git stash pop`
- 示例: `git stash push -u -m "<备注>"`
- 拆解: `push` 收起; `-u` 连未跟踪的新文件一起收; `-m` 写个备注，过几天还认得出; `pop` 取回最近一次并从列表删掉
- 撤销: `git stash pop` 取回；pop 冲突时 stash 不会被删，解决后再 `git stash drop`
- 踩坑: 不加 -u 新文件不会被收起

## 查看收起的改动
- id: git-stash
- 别名: 看stash,stash列表,收起了哪些改动
- 作用: 列出 stash 里收起的改动
- 风险: 只读
- 工具: git
- 格: 状态

### 通用
- 命令: git
- 用法: `git stash list` / `git stash show -p stash@{0}`
- 示例: `git stash list`
- 拆解: `stash@{0}` 最近一次; `show -p` 看具体内容
- 踩坑: `git stash drop` 和 `clear` 会删掉记录，ibox 只给复制

## 把仓库下载到本地
- id: git-clone
- 别名: 克隆仓库,拉仓库,下载仓库,git clone
- 作用: 第一次把远程仓库完整下载到本地
- 风险: 修改
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: `git clone <地址> [目录名]`
- 示例: `git clone --depth 1 <地址>`
- 拆解: `clone` 下载整个仓库并建好远程关联; `--depth 1` 只要最新一次提交，快、省空间，以后需要完整历史再 `git fetch --unshallow`
- 撤销: 克隆出来的是一个新文件夹，不要了删掉即可
- 踩坑: 默认在当前目录下建同名子目录；HTTPS 地址每次推送要登录，配 SSH 密钥更省事

## 查看远程仓库地址
- id: git-remote
- 别名: 远程地址,远程仓库,origin是哪,git remote
- 作用: 看当前仓库连着哪些远程、地址是什么
- 风险: 只读
- 工具: git
- 格: 配置

### 通用
- 命令: git
- 用法: `git remote -v`
- 示例: `git remote -v`
- 拆解: `origin` 克隆时默认的远程名; `(fetch)` 拉取地址; `(push)` 推送地址
- 踩坑: 改地址用 `git remote set-url origin <新地址>`（修改）

## 查看 git 配置（来自哪个文件）
- id: git-config
- 别名: git配置,git用户名,git邮箱,gitconfig在哪,git config
- 作用: 看所有生效的 git 配置，以及每一项写在哪个配置文件里
- 风险: 只读
- 工具: git
- 格: 配置

### 通用
- 命令: git
- 用法: `git config --list --show-origin`
- 示例: `git config --list --show-origin`
- 拆解: `--list` 列出所有生效的配置; `--show-origin` 每一项来自哪个文件（系统 / 全局 ~/.gitconfig / 仓库 .git/config）
- 踩坑: 同一项出现多次时最后一个生效；设置用户名 `git config --global user.name "<名字>"`（修改）

## 一个文件为什么被忽略
- id: git-ignored
- 别名: 为什么被忽略,gitignore不生效,check-ignore,文件没被跟踪
- 作用: 查一个文件被哪个 .gitignore 的哪一行忽略了
- 风险: 只读
- 工具: git
- 格: 坑

### 通用
- 命令: git
- 用法: `git check-ignore -v <文件>`
- 示例: `git check-ignore -v <文件>`
- 拆解: `check-ignore` 检查忽略规则; `-v` 输出是哪个文件第几行的哪条规则
- 踩坑: 已经被跟踪的文件，写进 .gitignore 也不会被忽略，要先 `git rm --cached <文件>`

## 看一行代码是谁改的
- id: git-blame
- 别名: 谁改的,git blame,这行是谁写的,代码作者
- 作用: 逐行显示最后修改它的提交、作者和时间
- 风险: 只读
- 工具: git
- 格: 日常

### 通用
- 命令: git
- 用法: `git blame <文件>` / `git blame -L 10,20 <文件>`
- 示例: `git blame -L 1,20 <文件>`
- 拆解: `-L 1,20` 只看第 1 到 20 行; 每行前面是提交编号、作者、时间
- 踩坑: 格式化提交会让 blame 全指向它，用 `--ignore-rev <提交>` 跳过

## 查看 GitHub 登录状态（gh）
- id: gh-auth
- 别名: github登录,gh登录状态,gh auth,github token
- 作用: 看 GitHub CLI 登录的是哪个账号、用 HTTPS 还是 SSH
- 风险: 只读
- 工具: gh
- 格: 状态

### 通用
- 命令: gh
- 用法: `gh auth status`
- 示例: `gh auth status`
- 拆解: `Logged in to github.com account …` 当前账号; `Git operations protocol` git 走 https 还是 ssh; `Token scopes` 这个令牌被允许做什么
- 踩坑: 登录要在自己终端里 `gh auth login`（会打开浏览器）；配置在 `%APPDATA%\GitHub CLI`

## 查看 Pull Request 和 Issue（gh）
- id: gh-pr
- 别名: 查看pr,pull request列表,github issue,gh pr
- 作用: 在终端里看当前仓库的 PR、Issue 和 CI 状态
- 风险: 只读
- 工具: gh
- 格: 日常

### 通用
- 命令: gh
- 用法: `gh pr list` / `gh pr view <编号>` / `gh pr checks` / `gh issue list`
- 示例: `gh pr list`
- 拆解: `pr list` 打开中的 PR; `pr view` 详情; `pr checks` CI 结果; `issue list` 打开中的 Issue
- 踩坑: 要在仓库目录里运行；新建 PR 是 `gh pr create`（修改，会对外发布）

## 新建 GitHub 仓库并推送（gh）
- id: gh-repo-create
- 别名: 新建github仓库,创建仓库,gh repo create,发布到github
- 作用: 把本地仓库一步建成 GitHub 仓库并推上去
- 风险: 修改
- 工具: gh
- 格: 日常

### 通用
- 命令: gh
- 用法: `gh repo create <名字> --private --source . --push`
- 示例: `gh repo create <名字> --private --source . --push`
- 拆解: `--private` 私有仓库（公开用 --public）; `--source .` 用当前目录; `--push` 建完立刻推送
- 撤销: 删除远程仓库要在网页「Settings → Delete」里操作，或 `gh repo delete`（危险）
- 踩坑: 推之前检查有没有把密钥、.env 一起提交
