# Word 文档与窗口自动化技能包

纯 OOXML 精确编辑 Word（锚点定位、表格、页眉页脚、批注、修订）+ 无打扰后台窗口截图。

## 内容

共 **2** 个技能：

| 技能 | 说明 |
|---|---|
| `word-docx-professional` | Use whenever a .docx/.dotx must be read, analysed, edited, created, formatted or audited (academic papers, school assignments, Chinese official documents 公文, ba |
| `win-bg-control` | 后台控制 Windows 原生窗口并截图（不抢占前台、不移动鼠标）。适用于 Wireshark/Word/任意 Win32+Qt 程序的自动化截图与按键导航；当 computer-use 太慢或需要静默截图时使用。 |

## 安装

技能是纯 Markdown + 脚本的目录（`SKILL.md` + 可选 `scripts/`），任何支持 Agent Skills 的客户端都能用。

### Codex

```bash
# 用户级（所有项目可用）
git clone https://github.com/<your-org>/docx-automation-skills.git /tmp/docx-automation-skills
cp -r /tmp/docx-automation-skills/skills/* ~/.agents/skills/

# Windows PowerShell
git clone https://github.com/<your-org>/docx-automation-skills.git $env:TEMP\docx-automation-skills
Copy-Item $env:TEMP\docx-automation-skills\skills\* $env:USERPROFILE\.agents\skills\ -Recurse
```

### Claude Code

把 `skills/<name>/` 复制到 `~/.claude/skills/`（或项目的 `.claude/skills/`）。

## Python 依赖

部分脚本需要以下第三方包（纯 Markdown 技能无需安装即可阅读使用）：

```bash
pip install pillow pywinauto
```

## 技能之间如何协作

技能通过 `SKILL.md` 里的 description 自动匹配触发；也可以显式点名（如 `$paper-workflow-orchestrator`）。
编排型技能（`*-orchestrator`）会调用其它技能，建议整包安装，不要只装单个。

## 许可

MIT，见 `LICENSE`。
