"""
这是一个简单的 Python GUI 程序，允许用户通过按下热键（Ctrl+Alt+L）或点击按钮来锁定和解锁键盘和鼠标输入。
程序使用 ctypes 调用 Windows API 的 BlockInput 函数来实现锁定功能。
"""

import tkinter as tk
import ctypes
import threading
import keyboard

# 以管理员权限并在本地交互式桌面运行此程序
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.BlockInput.argtypes = (ctypes.c_bool,)
user32.BlockInput.restype = ctypes.c_bool
kernel32.GetLastError.restype = ctypes.c_uint

# hotkey 线程只发出请求，主线程（GUI 线程）执行 BlockInput
toggle_event = threading.Event()

def hotkey_callback():
    # 背景线程：仅设置切换事件
    print("hotkey pressed -> request toggle")
    toggle_event.set()

# 注册热键：按一次切换锁定/解锁
keyboard.add_hotkey('ctrl+alt+l', hotkey_callback)

class LockScreenGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("键盘鼠标锁定工具")
        self.root.geometry("360x160")
        self.is_locked = False

        self.label = tk.Label(root, text="以管理员身份运行\n按 Ctrl+Alt+L 切换锁定/解锁", font=("Arial", 11))
        self.label.pack(pady=8)

        self.lock_button = tk.Button(root, text="锁定键盘鼠标", command=self.button_toggle, width=24)
        self.lock_button.pack(pady=6)

        self.status = tk.Label(root, text="状态: 未锁定", fg="green", font=("Arial", 10))
        self.status.pack(pady=6)

        root.protocol("WM_DELETE_WINDOW", self.on_closing)
        # 启动轮询，检测热键请求
        self.root.after(100, self._poll_toggle_event)

    def button_toggle(self):
        # 界面按钮也通过设置事件，让主线程处理真正的 API 调用
        toggle_event.set()

    def _poll_toggle_event(self):
        if toggle_event.is_set():
            toggle_event.clear()
            # 在 GUI 主线程执行 BlockInput 调用
            if not self.is_locked:
                ok = user32.BlockInput(True)
                err = kernel32.GetLastError()
                print("BlockInput(True) returned:", bool(ok), " GetLastError():", err)
                if ok:
                    self.is_locked = True
                    self.lock_button.config(text="解锁键盘鼠标 (或 Ctrl+Alt+L)", bg="lightcoral")
                    self.status.config(text="状态: 已锁定", fg="orange")
                else:
                    self.status.config(text=f"锁定失败，错误码: {err}", fg="red")
            else:
                ok = user32.BlockInput(False)
                err = kernel32.GetLastError()
                print("BlockInput(False) returned:", bool(ok), " GetLastError():", err)
                if ok:
                    self.is_locked = False
                    self.lock_button.config(text="锁定键盘鼠标", bg="SystemButtonFace")
                    self.status.config(text="状态: 未锁定", fg="green")
                else:
                    self.status.config(text=f"解锁失败，错误码: {err}", fg="red")
        # 继续轮询
        self.root.after(100, self._poll_toggle_event)

    def on_closing(self):
        # 退出前确保解除锁定
        try:
            if self.is_locked:
                user32.BlockInput(False)
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = LockScreenGUI(root)
    root.mainloop()