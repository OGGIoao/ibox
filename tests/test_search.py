"""检索回归：大白话 → 卡片，以及「有多确定」。

改检索逻辑、卡片标题或别名后，这里必须全部通过；发现新的「搜不准」就加一条进来。
期望写 None 的，是这个库里本来就没有的事——必须老实回答「没有」，而不是硬凑一张。
"""
import unittest

from ibox import cards, search

# 说法 -> 期望排第一的卡（None = 应该回答「没有」）
REGRESSION = {
 "怎么看端口被谁占用":"port-owner","3000端口被占用了":"port-owner","电脑配置":"hw-overview","内存占用多少":"memory",
 "C盘还剩多少空间":"disk-free","哪个程序最占内存":"top-procs","杀掉一个进程":"kill-proc","结束卡死的程序":"kill-proc",
 "我的IP地址是多少":"ip-address","ping不通":"ping","网络通不通":"ping","查看环境变量":"env-list",
 "怎么把文件夹加到PATH":"path-add","python装在哪":"py-where","这个命令在哪个位置":"cmd-path","git撤销上一次提交":"git-undo-commit",
 "查看git历史":"git-log","git 怎么回退":"git-undo-commit","新建文件夹":"make-item","删除文件夹":"remove-item",
 "复制文件":"copy-move","移动文件":"copy-move","重命名文件":"copy-move","文件夹有多大":"folder-size",
 "找出大文件":"big-files","按名字查找文件":"find-files","搜索文件里的内容":"grep-text","压缩成zip":"zip",
 "解压zip":"zip","看隐藏文件":"list-files","计算文件哈希":"file-hash","下载一个文件":"download-file",
 "看wifi密码":"wifi-password","清除DNS缓存":"dns-flush","开机自启动":"autostart","系统版本":"os-version",
 "看CPU型号":"cpu-model","显卡型号":"gpu-model","清屏":"shell-basics","历史命令":"history",
 "当前在哪个目录":"shell-basics","切换目录":"shell-basics","以管理员身份运行":"am-i-admin","ollama有哪些模型":"ollama-list",
 "装了哪些软件":"winget-list","查看服务":"services","定时任务":"schtasks-list","看文件开头几行":"head-tail",
 "看日志最后几行":"head-tail","实时看日志":"tail-follow","网速测试":"speed-test","哪个程序在联网":"net-connections",
 "电池健康":"battery-report","关机":"power-off","重启电脑":"power-off","远程连接":"ssh",
 "ssh登录":"ssh","查看文件属性":"file-info","新建文本文件":"make-item","看文件内容":"head-tail",
 "拷贝路径":"copy-path","命令输出保存到文件":"save-output","上一个命令执行成功没有":"last-exit","环境变量 PATH 是什么":"show-path",
 # 旧 golden
 "查端口占用":"port-owner","哪个文件夹最大":"folder-size","查看磁盘空间":"disk-free","哪个进程吃内存":"top-procs",
 "看系统版本":"os-version","查进程":"list-procs","提交代码":"git-commit","启动ollama":"ollama-serve",
 "强制结束没响应的程序":"kill-proc","怎么把文件传到另一台机器":"scp","让别人ssh连进我电脑":"ssh-server",
 "装个新软件":"install-app","看CPU型号":"cpu-model","lsof":"port-owner","Stop-Process":"kill-proc","winget":"install-app",
 # 工具
 "docker占了多少空间":"docker-df","清理docker":"docker-prune","pip装了哪些包":"pip-list","conda有哪些环境":"conda-envs",
 "显存被谁占了":"gpu-procs","vscode装了哪些扩展":"code-extensions","wsl占内存太大":"wsl-shutdown","git丢掉改动":"git-restore",
 "找回误删的分支":"git-reflog","新建虚拟环境":"venv","npm全局装了什么":"npm-global-list","gh登录了吗":"gh-auth",
 "蓝屏原因":"event-errors","为什么自动重启了":"shutdown-reason","驱动列表":"drivers","修复系统文件":"sfc-dism",
 "文件是不是官方签名的":"signature","禁止运行脚本":"execution-policy","杀毒软件开没开":"defender-status",
 # 留出集（2026-12-03 首次校准后新增，未针对调参）
 "d盘满了":"disk-free","内存不够用了":"memory","8080被谁占着":"port-owner","看下git改了啥":"git-status",
 "pip装包":"pip-install","python虚拟环境怎么建":"venv","装了几个python":"py-where","docker容器列表":"docker-ps",
 "删掉docker里没用的镜像":"docker-prune","显卡温度多少":"gpu-status","cuda能不能用":"cuda-version","vscode配置文件在哪":"code-settings",
 "找一下所有pdf":"find-files","这个文件的sha256":"file-hash","下载的exe打不开被阻止":"download-mark","电脑开机多久了":"uptime",
 "wifi密码忘了":"wifi-password","终端走代理":"proxy-set","切到另一个分支":"git-switch","看看有哪些计划任务":"schtasks-list",
 "是不是管理员":"am-i-admin","ps1脚本运行不了":"execution-policy","压缩文件夹":"zip","卸载软件":"winget-uninstall",
 "升级所有软件":"winget-upgrade","看注册表":"reg-query","清理c盘":"disk-cleanup","帮我订机票":None,"怎么学英语":None,
 # 应当没有
 "做一顿红烧肉":None,"zzqqxx":None,"帮我写个贪吃蛇":None,"把屏幕调亮一点":None,
}


class RegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = cards.load_all()

    def test_regression_set(self):
        for query, expected in REGRESSION.items():
            with self.subTest(query=query):
                r = search.match(self.cards, query, "win")
                if expected is None:
                    self.assertEqual(r.tier, "没有", [c.id for c in r.cards])
                else:
                    self.assertNotEqual(r.tier, "没有")
                    self.assertEqual(r.cards[0].id, expected, [c.id for c in r.cards])

    def test_exact_alias_is_certain(self):
        r = search.match(self.cards, "查端口占用", "win")
        self.assertEqual((r.tier, r.cards[0].id), ("确定", "port-owner"))

    def test_bare_command_name_lists_candidates(self):
        r = search.match(self.cards, "git", "win")
        self.assertEqual(r.tier, "候选")
        self.assertTrue(all("git" in c.tools or "git" in c.commands() for c in r.cards))

    def test_command_from_other_platform_still_found(self):
        self.assertEqual(search.match(self.cards, "lsof", "win").cards[0].id, "port-owner")

    def test_verb_mismatch_is_not_a_match(self):
        # 「新建文件夹」字面像「文件夹大小」，动作不同
        self.assertEqual(search.match(self.cards, "新建文件夹", "win").cards[0].id, "make-item")
        self.assertIn("删除", search.verb_classes("删除文件夹"))
        self.assertNotIn("删除", search.verb_classes("别删除任何文件，只看看"))
        self.assertNotIn("启动", search.verb_classes("开机自启动"))

    def test_learned_phrase_wins_only_when_recorded(self):
        learned = {"那个看空间的": {"disk-free": 1}}
        self.assertEqual(search.match(self.cards, "那个看空间的", "win", learned).cards[0].id, "disk-free")

    def test_suggest_on_typo(self):
        self.assertIn("port-owner", [c.id for c in search.suggest(self.cards, "lsoff")])


if __name__ == "__main__":
    unittest.main()
