# 安装「Claude 账号总览」

这份说明写给 AI 助手看。你在用户的 Windows 电脑上执行命令，按顺序做完下面 5 步。

## 开始前，先告诉用户会改什么

用两三句话说清楚，用户同意后再动手：

- 新建 `%LOCALAPPDATA%\claude-vps`，放插件和切换程序
- 每个账号写一份配置：用户文件夹的 `.claude-vps1`、`.claude-vps2`、`.claude-vps3`（有几个账号写几份）
- 把 `.claude\settings.json` 里的接口地址和密钥换成本机的切换程序，其他设置不动，原文件会备份
- 切换程序加入开机启动

## 规矩

- 密钥只由用户填进弹出的记事本。不要让用户发到对话里，不要替用户填。
- 不要读取或打印这些文件，里面有密钥：`填写密钥.txt`、`plugin-import.json`、各个 `settings.json`。需要的检查脚本都做了。
- 命令失败时，把「没有完成：」后面的原因告诉用户，按原因处理后重跑同一条命令，重复运行是安全的。不要改脚本，也不要手动改配置来绕过。

## 1. 检查环境

```
node -v
orca --version
```

- Node.js 要 22.15 以上。没有或太旧：先问用户，同意后运行 `winget install OpenJS.NodeJS.LTS`，再开一个新终端。
- Orca 要 1.4.291 以上。没有或太旧：请用户自己安装或更新，然后再继续。

## 2. 下载并准备

在一个新建的空临时文件夹里运行：

```
curl.exe -fsSL https://rako.im/claude-accounts/setup.mjs -o setup.mjs
node setup.mjs prepare
```

它会检查网关能不能连上，下载文件，然后弹出记事本。请用户在记事本里填好密钥、保存，填的时候你继续第 3 步。
最后一行打印的「插件文件夹」下一步要用。

## 3. 安装插件

```
orca plugin install "插件文件夹"
```

第一次运行会停下来（退出码 3），列出插件要的权限，这是正常的。把权限用中文讲给用户听，**等用户明确同意**，再运行它给出的那条带 `--approve` 的命令。用户不同意就停止安装。

如果提示 Orca 的插件功能没有打开，问过用户后运行 `orca plugin system on`，再重试。

## 4. 写入配置

用户说「填好了」以后，回到第 2 步的文件夹运行，最多要一分多钟：

```
node setup.mjs apply
```

它会核对密钥、写配置、启动切换程序，把账号交给插件，最后才改默认的 Claude。全部成功会显示「安装完成」。

## 5. 确认结果

```
orca plugin logs local.claude-vps-accounts
orca plugin open local.claude-vps-accounts
```

日志里每个账号都应该有一行「导入账号 N：成功」。然后告诉用户：

- 「Claude 账号总览」面板已经在 Orca 右侧打开，换账号点「使用这个账号」
- 已经打开的 Claude 要重新打开一次才会走切换程序
- 上一步输出里 `!` 开头的提醒

## 想恢复原样

```
node setup.mjs undo
orca plugin uninstall local.claude-vps-accounts
```

更多说明：https://rako.im/claude-accounts
