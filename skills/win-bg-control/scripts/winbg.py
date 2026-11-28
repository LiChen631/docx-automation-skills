"""winbg - Windows 后台窗口控制/截图工具（不抢占前台、不移动真实鼠标）

用法:
  python winbg.py list [关键字]
  python winbg.py shot  <hwnd|窗口标题关键字> <输出文件> [--crop x,y,w,h]
  python winbg.py max   <hwnd|标题>
  python winbg.py click <hwnd|标题> <x> <y>
  python winbg.py key   <hwnd|标题> <键>...    键: down up left right home end enter tab esc pgup pgdn
  python winbg.py dump  <hwnd|标题>             列出 UIA 树节点文字
"""
import ctypes, sys, time, os
from ctypes import wintypes as wt

u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.SetProcessDPIAware()

WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP = 0x0200, 0x0201, 0x0202
WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
VK = {"down":0x28,"up":0x26,"left":0x25,"right":0x27,"home":0x24,"end":0x23,
      "enter":0x0D,"tab":0x09,"esc":0x1B,"pgup":0x21,"pgdn":0x22,"space":0x20}

def list_windows(sub=""):
    out = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, l):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n+1); u.GetWindowTextW(h, b, n+1)
                if sub.lower() in b.value.lower():
                    out.append((h, b.value))
        return True
    u.EnumWindows(cb, 0)
    return out

def resolve(target):
    if str(target).isdigit(): return int(target)
    cands = list_windows(str(target))
    if not cands: raise SystemExit(f"未找到窗口: {target}")
    if len(cands) > 1:
        for h, t in cands: print(f"  {h}  {t}")
        raise SystemExit("匹配到多个窗口，请改用 hwnd 指定")
    return cands[0][0]

def maximize(h):
    u.ShowWindow(h, 3); time.sleep(0.8); u.UpdateWindow(h); time.sleep(0.4)

def grab(h, crop=None):
    from PIL import Image
    r = wt.RECT(); u.GetWindowRect(h, ctypes.byref(r))
    w, ht = r.right-r.left, r.bottom-r.top
    hdc = u.GetWindowDC(h); mdc = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, w, ht); g.SelectObject(mdc, bmp)
    u.PrintWindow(h, mdc, 2)
    class BIH(ctypes.Structure):
        _fields_=[("biSize",wt.DWORD),("biWidth",wt.LONG),("biHeight",wt.LONG),("biPlanes",wt.WORD),
                  ("biBitCount",wt.WORD),("biCompression",wt.DWORD),("biSizeImage",wt.DWORD),
                  ("biXPelsPerMeter",wt.LONG),("biYPelsPerMeter",wt.LONG),("biClrUsed",wt.DWORD),("biClrImportant",wt.DWORD)]
    class BI(ctypes.Structure):
        _fields_=[("bmiHeader",BIH),("bmiColors",wt.DWORD*3)]
    bi = BI(); bi.bmiHeader.biSize = ctypes.sizeof(BIH); bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -ht; bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32
    buf = ctypes.create_string_buffer(w*ht*4)
    g.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer("RGBA", (w, ht), buf, "raw", "BGRA", 0, 1).convert("RGB")
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(h, hdc)
    if crop:
        x, y, cw, ch = [int(v) for v in crop.split(",")]
        img = img.crop((x, y, x+cw, y+ch))
    return img

def click(h, cx, cy):
    r = wt.RECT(); u.GetWindowRect(h, ctypes.byref(r))
    x, y = cx-r.left, cy-r.top
    lp = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
    u.PostMessageW(h, WM_MOUSEMOVE, 0, lp)
    u.PostMessageW(h, WM_LBUTTONDOWN, 1, lp); time.sleep(0.05)
    u.PostMessageW(h, WM_LBUTTONUP, 0, lp); time.sleep(0.35)

def key(h, name):
    vk = VK.get(name.lower())
    if vk is None: raise SystemExit(f"未知按键: {name}")
    u.PostMessageW(h, WM_KEYDOWN, vk, 0x001C0001); time.sleep(0.05)
    u.PostMessageW(h, WM_KEYUP, vk, 0xC01C0001); time.sleep(0.22)

def dump(h):
    from pywinauto import Application
    app = Application(backend="uia").connect(handle=h, timeout=10)
    win = app.window(handle=h)
    for ctl in win.descendants(control_type="Tree"):
        print(f"[TREE] {ctl.window_text()}")
        for it in ctl.descendants(control_type="TreeItem")[:200]:
            print("   -", it.window_text()[:120])

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd == "list":
        for h, t in list_windows(sys.argv[2] if len(sys.argv) > 2 else ""): print(h, t)
    elif cmd == "shot":
        h = resolve(sys.argv[2]); maximize(h)
        crop = sys.argv[4] if len(sys.argv) > 4 else None
        img = grab(h, crop); img.save(sys.argv[3]); print("saved", sys.argv[3], img.size)
    elif cmd == "max":
        maximize(resolve(sys.argv[2])); print("maximized")
    elif cmd == "click":
        click(resolve(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])); print("clicked")
    elif cmd == "key":
        h = resolve(sys.argv[2])
        for k in sys.argv[3:]: key(h, k)
        print("keys sent")
    elif cmd == "dump":
        dump(resolve(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
