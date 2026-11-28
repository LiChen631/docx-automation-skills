---
name: win-bg-control
description: 后台控制 Windows 原生窗口并截图（不抢占前台、不移动鼠标）。适用于 Wireshark/Word/任意 Win32+Qt 程序的自动化截图与按键导航；当 computer-use 太慢或需要静默截图时使用。
---

# Windows 后台窗口控制与截图

## 何时使用

- 需要给实验报告/文档截取某个程序界面，但不希望窗口抢焦点或鼠标乱跳
- computer-use（cua）逐条交互太慢，需要脚本化、可重复、批量的截图
- 目标程序是 Qt/Win32 应用（Wireshark、Word、记事本、浏览器外的桌面程序）

已实测环境：Windows 11 25H2，Python 3.12，已安装 `pywin32`、`pywinauto`、`Pillow`。
不需要安装任何新软件，不需要管理员权限。

## 核心原理

| 能力 | 实现 | 说明 |
|---|---|---|
| 找窗口 | `EnumWindows` + 标题匹配 | 返回 hwnd |
| 截图 | `PrintWindow(hwnd, hdc, 2)` | 窗口被遮挡/非前台也能截，内容完整 |
| 最大化 | `ShowWindow(hwnd, SW_MAXIMIZE)` | 后台生效，不抢焦点 |
| 鼠标点击 | `PostMessage(WM_LBUTTONDOWN/UP)` 窗口坐标 | 不移动真实光标 |
| 键盘 | `PostMessage(WM_KEYDOWN/UP)` | 不需要窗口在前台 |
| 读界面 | `pywinauto` UIA `descendants(control_type="TreeItem")` | 用于确认当前展开状态 |

注意：Qt 程序的子控件没有独立 hwnd，且 UIA 的 `expand()` 对 Wireshark 的树无效。
必须用「点击树区域建立焦点 → Home → Down×N → Right 展开」的键盘导航。

## 用法

脚本：`scripts/winbg.py`（相对本 SKILL.md 所在目录）

```bash
# 列出窗口
python scripts/winbg.py list pcapng

# 后台截图（自动最大化）。第三参数 hwnd 或标题关键字
python scripts/winbg.py shot 3868758 out.jpg
python scripts/winbg.py shot "part4_frag" out.jpg --crop 0,0,1938,900

# 点击（窗口坐标，不是屏幕坐标）
python scripts/winbg.py click 3868758 400 700

# 按键序列
python scripts/winbg.py key 3868758 home down down down right

# 打印 UIA 树节点，确认展开到了哪一层
python scripts/winbg.py dump 3868758
```

## 展开 Wireshark 协议树的可靠流程

```bash
python scripts/winbg.py max    <hwnd>
python scripts/winbg.py click  <hwnd> 700 700      # 点树内空白建立焦点
python scripts/winbg.py key    <hwnd> home         # 回到第一行
python scripts/winbg.py key    <hwnd> down down down right   # 展开 IPv4
python scripts/winbg.py dump   <hwnd>              # 确认字段已出现
python scripts/winbg.py shot   <hwnd> fig.jpg
```

## 坐标换算

- `click` 接收的是**窗口坐标**（含标题栏），由 `GetWindowRect` 的 left/top 换算成客户区。
- 截图分辨率随窗口大小变化：最大化后 1938×1158（含边框），先 `shot` 一次看尺寸再定裁剪。
- 想裁剪掉下方十六进制窗格，用 `--crop 0,0,W,H`。

## 坑

1. `PrintWindow` 对某些 GPU 加速窗口会返回黑图 → 加 `PW_RENDERFULLCONTENT=2`（本脚本已用）。
2. 会话被重置后需要重新 `connect(handle=...)`，不要复用旧 pywinauto 对象。
3. 窗口最小化时 `PrintWindow` 会失败 → 先 `max` 或 `ShowWindow(h, SW_RESTORE)`。
4. 会话 0 隔离的系统服务无法截图 → 必须是当前登录用户的交互式会话。
