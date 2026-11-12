# -*- coding: utf-8 -*-
"""
Shorts Info Extractor（影片資訊統計工具）
掃描資料夾內「片名-第0xx集.mp4」的檔案，統計總集數、總時長與各集解析度。
需求：Python 3.8+（內建 tkinter）、ffprobe（隨 FFmpeg 提供，需在 PATH 內）

版本紀錄
  v1    初版：統計集數、總時長、解析度（集數區間壓縮），可一鍵複製
  v2    中英文片名自動合併（依資料夾名稱／圖片檔名）、可強制合併、
        僅處理 .mp4、可用 build_exe.bat 打包成 exe
  v2.1  修正 exe 版統計時卡在「統計中…」：ffprobe 改用 DEVNULL 輸入並加逾時、
        背景執行緒改用佇列回報（不再從執行緒直接操作視窗）、顯示目前處理檔案與
        進度、發生例外時顯示完整錯誤訊息
  v2.2  程式更名為 Shorts Info Extractor；原始碼檔名固定為
        shorts_info_extractor.py（版本號寫在程式內，exe 檔名帶版本）
"""
VERSION = "v2.2"

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import traceback
import tkinter as tk
from collections import defaultdict
from tkinter import filedialog, messagebox, scrolledtext, ttk

VIDEO_EXTS = (".mp4",)
EP_PATTERN = re.compile(r"^(?P<title>.+?)-第\s*(?P<ep>\d+)\s*集\.mp4$", re.I)


def find_ffprobe():
    """依序尋找：打包進 exe 內的 → exe/程式同資料夾 → 系統 PATH"""
    exe_name = "ffprobe.exe" if os.name == "nt" else "ffprobe"
    candidates = []
    if getattr(sys, "_MEIPASS", None):  # PyInstaller 打包後的暫存目錄
        candidates.append(os.path.join(sys._MEIPASS, exe_name))
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), exe_name))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), exe_name))
    for c in candidates:
        if os.path.exists(c):
            return c
    return shutil.which("ffprobe")


def probe(ffprobe, filepath):
    """回傳 (秒數, 寬, 高)"""
    cmd = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json", filepath,
    ]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    # --windowed 的 exe 沒有標準輸入，必須明確指定 stdin，否則可能卡住或出現 WinError 6
    out = subprocess.run(cmd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace",
                         creationflags=flags, stdin=subprocess.DEVNULL,
                         timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "ffprobe 執行失敗")
    data = json.loads(out.stdout)
    stream = data["streams"][0]
    return float(data["format"]["duration"]), int(stream["width"]), int(stream["height"])


def compress_ranges(nums):
    """[1,3,4,5,9] -> '1,3-5,9'"""
    nums = sorted(set(nums))
    parts, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            parts.append(str(start) if start == prev else f"{start}-{prev}")
            start = prev = n
    if start is not None:
        parts.append(str(start) if start == prev else f"{start}-{prev}")
    return ",".join(parts)


def fmt_time(seconds):
    s = int(round(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def norm(text):
    """移除空白與標點、轉小寫，用於比對片名"""
    return re.sub(r"[\W_]+", "", text, flags=re.U).lower()


def folder_aliases(folder):
    """從資料夾名稱（中英文）與同資料夾圖片檔名取得片名別名"""
    aliases = []
    base = os.path.basename(os.path.normpath(folder))
    for part in (re.sub(r"[^\x00-\x7f]+", " ", base),   # 英文部分
                 re.sub(r"[\x00-\x7f]+", " ", base)):   # 中文部分
        n = norm(part)
        if len(n) >= 2:
            aliases.append(n)
    for name in os.listdir(folder):
        stem, ext = os.path.splitext(name)
        if ext.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            n = norm(stem)
            if len(n) >= 2:
                aliases.append(n)
    return aliases


def title_matches(title, aliases):
    t = norm(title)
    for a in aliases:
        if t == a or (len(a) >= 4 and len(t) >= 4 and (a in t or t in a)):
            return True
    return False


def scan_folder(folder, merge_all=False):
    """
    回傳 (groups, notes)
    groups: {顯示片名: {集數: 檔名}}，中英文片名若屬同一部會合併
    notes:  {顯示片名: [提示訊息]}（例如中英文版本集數重複）
    """
    raw = defaultdict(dict)  # 原始片名 -> {集數: 檔名}
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(VIDEO_EXTS):
            continue
        m = EP_PATTERN.match(name)
        if m:
            raw[m.group("title")][int(m.group("ep"))] = name

    aliases = folder_aliases(folder)
    merged_titles, others = [], []
    for title in raw:
        if merge_all or title_matches(title, aliases):
            merged_titles.append(title)
        else:
            others.append(title)

    groups, notes = {}, {}

    def merge(titles):
        eps, msgs = {}, []
        for t in titles:
            for ep, fname in raw[t].items():
                if ep in eps:
                    msgs.append(f"第{ep}集重複：{eps[ep]} 與 {fname}（僅計算前者）")
                else:
                    eps[ep] = fname
        key = " / ".join(titles)
        groups[key] = eps
        notes[key] = msgs

    if merged_titles:
        merge(merged_titles)
    for t in others:
        merge([t])
    return groups, notes


def build_report(folder, episodes, ffprobe, progress=None, notes=None):
    total_sec = 0.0
    res_map = defaultdict(list)
    errors = []
    items = sorted(episodes.items())
    for i, (ep, fname) in enumerate(items, 1):
        if progress:
            progress(i - 1, len(items), fname)
        try:
            sec, w, h = probe(ffprobe, os.path.join(folder, fname))
            total_sec += sec
            res_map[f"{w}x{h}"].append(ep)
        except Exception as e:  # noqa
            errors.append(f"第{ep}集（{fname}）讀取失敗：{e}")
        if progress:
            progress(i, len(items), fname)

    lines = [f"{len(episodes)}集", f"總時長：{fmt_time(total_sec)}", "解析度："]
    for res, eps in sorted(res_map.items(), key=lambda kv: (-len(kv[1]), min(kv[1]))):
        lines.append(f"{res}:{compress_ranges(eps)}")
    if notes:
        lines += ["", "【提示】"] + notes
    if errors:
        lines += ["", "【錯誤】"] + errors
    return "\n".join(lines)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Shorts Info Extractor {VERSION}")
        self.geometry("600x520")
        self.groups = {}
        self.notes = {}
        self._titles = []
        self.q = queue.Queue()
        self.merge_all = tk.BooleanVar(value=False)

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        self.folder_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.folder_var).pack(side="left", fill="x", expand=True)
        ttk.Button(top, text="選擇資料夾", command=self.choose).pack(side="left", padx=(6, 0))

        mid = ttk.Frame(self, padding=(10, 0))
        mid.pack(fill="x")
        ttk.Label(mid, text="影片名稱：").pack(side="left")
        self.title_var = tk.StringVar()
        self.combo = ttk.Combobox(mid, textvariable=self.title_var, state="readonly")
        self.combo.pack(side="left", fill="x", expand=True)
        self.btn_run = ttk.Button(mid, text="開始統計", command=self.run)
        self.btn_run.pack(side="left", padx=(6, 0))

        ttk.Checkbutton(self, text="資料夾內所有影片視為同一部（強制合併不同片名）",
                        variable=self.merge_all, command=self.rescan
                        ).pack(anchor="w", padx=10, pady=(6, 0))

        self.bar = ttk.Progressbar(self, mode="determinate")
        self.bar.pack(fill="x", padx=10, pady=(8, 0))
        self.status_var = tk.StringVar()
        ttk.Label(self, textvariable=self.status_var).pack(anchor="w", padx=10)

        self.text = scrolledtext.ScrolledText(self, font=("Consolas", 12), height=12)
        self.text.pack(fill="both", expand=True, padx=10, pady=(4, 0))

        ttk.Button(self, text="複製", command=self.copy).pack(pady=10)

    def choose(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        self.folder_var.set(folder)
        self.rescan()

    def rescan(self):
        folder = self.folder_var.get()
        if not folder or not os.path.isdir(folder):
            return
        self.groups, self.notes = scan_folder(folder, self.merge_all.get())
        if not self.groups:
            messagebox.showwarning("提示", "找不到符合「片名-第0xx集」格式的影片。")
            self.combo["values"] = ()
            self.title_var.set("")
            self._titles = []
            return
        self._titles = sorted(self.groups, key=lambda t: -len(self.groups[t]))
        self.combo["values"] = [f"{t}（{len(self.groups[t])}集）" for t in self._titles]
        self.combo.current(0)

    def run(self):
        folder = self.folder_var.get()
        if not folder or not self.groups:
            messagebox.showwarning("提示", "請先選擇資料夾。")
            return
        ffprobe = find_ffprobe()
        if not ffprobe:
            messagebox.showerror("錯誤", "找不到 ffprobe，請安裝 FFmpeg 並加入 PATH。")
            return
        title = self._titles[self.combo.current()]
        episodes = self.groups[title]
        notes = self.notes.get(title, [])
        self.btn_run.state(["disabled"])
        self.text.delete("1.0", "end")
        self.text.insert("end", f"統計中…\n使用 ffprobe：{ffprobe}")
        self.status_var.set("")
        self.bar.config(value=0)

        def work():
            try:
                report = build_report(
                    folder, episodes, ffprobe,
                    lambda i, n, f: self.q.put(("progress", i, n, f)), notes)
                self.q.put(("done", report))
            except BaseException:  # noqa
                self.q.put(("done", "發生錯誤：\n" + traceback.format_exc()))

        threading.Thread(target=work, daemon=True).start()
        self.after(100, self.poll)

    def poll(self):
        """在主執行緒讀取背景工作回報，更新畫面"""
        try:
            while True:
                msg = self.q.get_nowait()
                if msg[0] == "progress":
                    _, i, n, f = msg
                    self.bar.config(maximum=n, value=i)
                    self.status_var.set(f"({i}/{n}) {f}")
                else:
                    self.done(msg[1])
                    return
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def done(self, report):
        self.text.delete("1.0", "end")
        self.text.insert("end", report)
        self.status_var.set("")
        self.btn_run.state(["!disabled"])

    def copy(self):
        content = self.text.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(content)
        self.update()
        messagebox.showinfo("已複製", "資訊已複製到剪貼簿。")


if __name__ == "__main__":
    App().mainloop()
