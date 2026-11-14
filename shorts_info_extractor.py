# -*- coding: utf-8 -*-
"""
Shorts Info Extractor（影片資訊統計工具）
掃描資料夾內的 .mp4：檔名中除了「一個會變動的數字（集數）」之外，其餘文字必須完全一樣
才視為同一部影片，統計總集數、總時長與各集解析度。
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
  v2.3  複製後改為自動消失的浮動提示（不再跳出需按確認的視窗）；新圖示（影片＋資訊，
        視窗與 exe 皆套用）；介面改為簡潔扁平風格；ffprobe 改為 4 條並行讀取以縮短
        統計時間；總時長以各集精確秒數（毫秒）加總後再四捨五入
  v2.4  圖示改用使用者提供的 ShortsInfoExtractor.ico（視窗與 exe 皆套用）
  v2.5  不再限定「-第N集」格式：改以「檔名除了一個變動數字外完全相同」判斷同一部與集數
        （例：第06集_片名、片名_E041 皆可）；片名比對區分大小寫，大小寫不同視為不同影片
  v2.6  所有集數解析度都相同時，簡化顯示為「解析度：1080x1920」（不再列集數區間）
  v2.6.1 修正視窗高度較小時「複製結果」按鈕被擠出畫面：按鈕改為固定在視窗底部，
        結果區使用剩餘空間
  v2.6.2 結果區高度改為依內容自動調整（視窗隨之伸縮），只有內容超過 18 行（解析度種類
        特別多）才會自動拉長到上限並出現捲軸；複製按鈕固定在視窗底部
  v2.7  視窗自動貼合內容、盡量一頁顯示（以螢幕高度為上限，超過才出現捲軸）；「複製結果」
        移到「開始統計」正下方（位置固定不會被推動）；縮小標題；效率優化：ffprobe 改用
        小探測量（讀取資料更少，失敗自動退回完整探測）、同資料夾重跑使用記憶體快取、
        ffprobe 以低優先權執行、並行數依 CPU 核心數調整；移除「依資料夾名稱自動合併中英文
        片名」：片名（樣板）不完全相同就是不同影片，各自列在下拉選單（需合併請勾選強制合併）
  v2.7.1 路徑欄可直接貼上路徑後按 Enter 載入（自動去除引號；若貼的是檔案則取其所在資料夾）；
        路徑無效時才跳出選擇資料夾視窗，並從最接近的上層資料夾開始
  v2.7.2 「選擇資料夾」視窗改從合理位置開啟：路徑欄目前的資料夾（開在其上一層，方便選同層
        的其他資料夾）；路徑欄空白時改用上次使用的資料夾（關閉程式後仍會記住）
  v2.8  版本號旁新增「設定 ▾」下拉選單：可設定「預設資料夾」，並選擇「選擇資料夾」視窗要
        從「上次使用的資料夾」或「預設資料夾」開啟（設定會記住，不佔用主畫面版面）
  v2.9  新增「缺集」偵測（集數編號中間有空缺）與「疑似重複」偵測（不同集數的影片長度與
        檔案大小完全相同），在結果中以橘紅色特別標記
"""
VERSION = "v2.9"

import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import traceback
import tkinter as tk
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

VIDEO_EXTS = (".mp4",)
PLACEHOLDER = "{#}"
NUM_RE = re.compile(r"\d+")
MAX_WORKERS = min(6, max(2, os.cpu_count() or 2))  # 並行讀取數：視 CPU 核心數，上限 6
FAST_PROBE = ["-probesize", "524288", "-analyzeduration", "500000"]  # 只讀少量資料
CONFIG_PATH = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                           "ShortsInfoExtractor", "config.json")
_CACHE = {}  # (路徑, 大小, 修改時間) -> (秒數, 寬, 高)，同一次執行內重複統計免重讀

# 視窗圖示（影片＋資訊），內嵌於程式內，不需額外檔案
ICON_PNG_B64 = (
    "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"
    "TkSuQmCC"
)


def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa
        return {}


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False)
    except Exception:  # noqa  設定存不了不影響主要功能
        pass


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


def _run_probe(ffprobe, filepath, extra):
    cmd = [
        ffprobe, "-v", "error", *extra, "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json", filepath,
    ]
    flags = 0
    if os.name == "nt":
        # 不開視窗＋低優先權（BELOW_NORMAL），避免拖慢其他工作
        flags = subprocess.CREATE_NO_WINDOW | 0x00004000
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


def probe(ffprobe, filepath):
    """回傳 (秒數, 寬, 高)；秒數為 ffprobe 回報的精確值（含毫秒）。
    先用小探測量快速讀取；若結果不完整或失敗，退回預設的完整探測，確保結果一致。"""
    try:
        sec, w, h = _run_probe(ffprobe, filepath, FAST_PROBE)
        if sec > 0 and w > 0 and h > 0:
            return sec, w, h
    except Exception:  # noqa
        pass
    return _run_probe(ffprobe, filepath, [])


def cached_probe(ffprobe, filepath):
    st = os.stat(filepath)
    key = (filepath, st.st_size, st.st_mtime_ns)
    hit = _CACHE.get(key)
    if hit is None:
        hit = _CACHE[key] = (*probe(ffprobe, filepath), st.st_size)  # (秒數, 寬, 高, 檔案大小)
    return hit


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


def _ctx_score(stem, start, end):
    """數字前後的文字越像「集數」，分數越高（只用於無法以數量判斷時的平手情況）"""
    before, after = stem[max(0, start - 12):start], stem[end:end + 1]
    if before.endswith("第") or after in ("集", "话", "話"):
        return 3
    if re.search(r"(?:ep(?:isode)?|e|#)[\s._-]*$", before, re.I):
        return 2
    if before == "" or before[-1] in "_-. ":
        return 1
    return 0


def scan_folder(folder, merge_all=False):
    """
    回傳 (groups, notes)
    判斷方式：把檔名中的某一段數字換成佔位符，得到「樣板」；樣板完全相同（含大小寫、
    標點）的檔案視為同一部影片，被換掉的數字就是集數。樣板不同就是不同影片，各自成為
    一個項目（例如中文片名與英文片名的檔案會分成兩部）。
    若檔名有多段數字，選擇「共用該樣板的檔案最多」的那一段當作集數。
    merge_all=True 時，所有樣板合併成一部（手動強制合併）。
    groups: {顯示片名: {集數: 檔名}}
    notes:  {顯示片名: [提示訊息]}（例如集數重複）
    """
    cands, counts = {}, Counter()
    for name in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(name)
        if ext.lower() not in VIDEO_EXTS:
            continue
        found = [(stem[:m.start()] + PLACEHOLDER + stem[m.end():], int(m.group()),
                  _ctx_score(stem, m.start(), m.end()), m.start())
                 for m in NUM_RE.finditer(stem)]
        if found:
            cands[name] = found
            counts.update({c[0] for c in found})

    raw, dup = defaultdict(dict), defaultdict(list)  # 樣板 -> {集數: 檔名}
    for name, found in cands.items():
        key, ep, _, _ = max(found, key=lambda c: (counts[c[0]], c[2], c[3]))
        if ep in raw[key]:
            dup[key].append(f"第{ep}集重複：{raw[key][ep]} 與 {name}（僅計算前者）")
        else:
            raw[key][ep] = name

    groups, notes = {}, {}

    def add(keys):
        eps, msgs = {}, []
        for k in keys:
            msgs += dup[k]
            for ep, fname in raw[k].items():
                if ep in eps:
                    msgs.append(f"第{ep}集重複：{eps[ep]} 與 {fname}（僅計算前者）")
                else:
                    eps[ep] = fname
        label = " / ".join(k.replace(PLACEHOLDER, "[#]") for k in keys)
        groups[label] = eps
        notes[label] = msgs

    if merge_all and raw:
        add(list(raw))
    else:
        for k in raw:
            add([k])
    return groups, notes


def fmt_time_ms(seconds):
    """HH:MM:SS.mmm（疑似重複時用毫秒精度顯示）"""
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d}.{ms % 1000:03d}"


def find_missing(eps):
    """集數編號最小～最大之間缺少的集數"""
    eps = set(eps)
    return [n for n in range(min(eps), max(eps) + 1) if n not in eps] if eps else []


def find_duplicates(results):
    """長度（到毫秒）與檔案大小（位元組）皆相同的不同集數 -> 很可能是同一集重複"""
    buckets = defaultdict(list)
    for ep, (sec, _w, _h, size) in results.items():
        buckets[(size, round(sec, 3))].append(ep)
    return [(sorted(eps), key) for key, eps in buckets.items() if len(eps) > 1]


def build_report(folder, episodes, ffprobe, progress=None, notes=None):
    items = sorted(episodes.items())
    total = len(items)
    results, errors = {}, []
    if progress:
        progress(0, total, "")

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = {pool.submit(cached_probe, ffprobe, os.path.join(folder, fname)): (ep, fname)
                   for ep, fname in items}
        for done, fut in enumerate(as_completed(futures), 1):
            ep, fname = futures[fut]
            try:
                results[ep] = fut.result()
            except Exception as e:  # noqa
                errors.append((ep, f"第{ep}集（{fname}）讀取失敗：{e}"))
            if progress:
                progress(done, total, fname)

    total_sec = math.fsum(r[0] for r in results.values())  # 精確加總（含毫秒）
    res_map = defaultdict(list)
    for ep, (_, w, h, _) in results.items():
        res_map[f"{w}x{h}"].append(ep)

    lines = [f"{len(episodes)}集", f"總時長：{fmt_time(total_sec)}"]
    if len(res_map) == 1:  # 全部解析度相同：一行帶過
        lines.append(f"解析度：{next(iter(res_map))}")
    else:
        lines.append("解析度：")
        for res, eps in sorted(res_map.items(), key=lambda kv: (-len(kv[1]), min(kv[1]))):
            lines.append(f"{res}:{compress_ranges(eps)}")

    # 以「標題行以【開頭、空白行結束」的區塊呈現，介面會以橘紅色標記這些區塊
    missing = find_missing(episodes)
    if missing:
        lines += ["", f"【缺集】共 {len(missing)} 集：{compress_ranges(missing)}"]
    dups = find_duplicates(results)
    if dups:
        lines += ["", "【疑似重複】長度與檔案大小皆完全相同，可能是同一集重複："]
        for eps, (size, sec) in dups:
            lines.append(f"第{compress_ranges(eps)}集（{fmt_time_ms(sec)}，{size / 1048576:.2f} MB）")
    if notes:
        lines += ["", "【提示】"] + notes
    if errors:
        lines += ["", "【錯誤】"] + [msg for _, msg in sorted(errors)]
    return "\n".join(lines)


# ---------------------------------------------------------------- 介面
BG = "#f4f5f7"
FG = "#1f2937"
MUTED = "#6b7280"
ACCENT = "#2563eb"
ACCENT_DARK = "#1d4ed8"
BORDER = "#d1d5db"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Shorts Info Extractor {VERSION}")
        self.minsize(560, 200)
        self.configure(bg=BG)
        self.cfg = load_config()
        self.start_mode = tk.StringVar(value="default" if self.cfg.get("start_mode") == "default" else "last")
        self.groups, self.notes, self._titles = {}, {}, []
        self.q = queue.Queue()
        self.merge_all = tk.BooleanVar(value=False)
        self._toast = None
        self._set_icon()
        self._style()
        self._build()
        self._resize(initial=True)

    # --- 外觀
    def _set_icon(self):
        try:
            self._icon = tk.PhotoImage(data=ICON_PNG_B64)
            self.iconphoto(True, self._icon)
        except tk.TclError:
            pass

    def _style(self):
        st = ttk.Style(self)
        if "clam" in st.theme_names():
            st.theme_use("clam")
        families = set(tkfont.families())
        for cand in ("Microsoft JhengHei UI", "Microsoft JhengHei", "PingFang TC", "Noto Sans CJK TC"):
            if cand in families:
                for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
                    tkfont.nametofont(name).configure(family=cand, size=10)
                break
        st.configure(".", background=BG, foreground=FG)
        st.configure("TFrame", background=BG)
        st.configure("TLabel", background=BG, foreground=FG)
        st.configure("Muted.TLabel", foreground=MUTED)
        st.configure("Muted.TMenubutton", background=BG, foreground=MUTED, borderwidth=0,
                     relief="flat", padding=(6, 1), arrowsize=0)
        st.map("Muted.TMenubutton", foreground=[("active", ACCENT)], background=[("active", BG)])
        st.configure("Title.TLabel", font=(tkfont.nametofont("TkDefaultFont").actual("family"), 11, "bold"))
        st.configure("TCheckbutton", background=BG, foreground=FG)
        st.configure("TEntry", fieldbackground="white", bordercolor=BORDER, padding=5)
        st.configure("TCombobox", fieldbackground="white", bordercolor=BORDER, padding=5)
        st.configure("TButton", background="#e5e7eb", foreground=FG, bordercolor=BORDER,
                     padding=(14, 6), relief="flat")
        st.map("TButton", background=[("active", "#d1d5db")])
        st.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT,
                     padding=(16, 6), relief="flat")
        st.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", "#a5b4fc")],
               foreground=[("disabled", "white")])
        st.configure("Horizontal.TProgressbar", troughcolor="#e5e7eb", background=ACCENT,
                     bordercolor="#e5e7eb", lightcolor=ACCENT, darkcolor=ACCENT, thickness=6)

    def _build(self):
        pad = ttk.Frame(self, padding=(16, 10, 16, 14))
        pad.pack(fill="both", expand=True)

        head = ttk.Frame(pad)
        head.pack(fill="x", pady=(0, 8))
        ttk.Label(head, text="Shorts Info Extractor", style="Title.TLabel").pack(side="left")
        ttk.Label(head, text=VERSION, style="Muted.TLabel").pack(side="left", padx=(6, 0))
        self._build_settings_menu(head)

        # 上方操作區：右側三顆按鈕垂直排列、等寬，位置固定
        top = ttk.Frame(pad)
        top.pack(fill="x")
        top.columnconfigure(1, weight=1)
        top.columnconfigure(2, minsize=112)

        self.folder_var = tk.StringVar()
        self.entry = ttk.Entry(top, textvariable=self.folder_var)
        self.entry.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.entry.bind("<Return>", self.on_enter)
        self.entry.bind("<KP_Enter>", self.on_enter)
        ttk.Button(top, text="選擇資料夾", command=self.choose).grid(
            row=0, column=2, sticky="ew", padx=(8, 0))

        ttk.Label(top, text="影片名稱").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.title_var = tk.StringVar()
        self.combo = ttk.Combobox(top, textvariable=self.title_var, state="readonly")
        self.combo.grid(row=1, column=1, sticky="ew", pady=(8, 0))
        self.btn_run = ttk.Button(top, text="開始統計", style="Accent.TButton", command=self.run)
        self.btn_run.grid(row=1, column=2, sticky="ew", padx=(8, 0), pady=(8, 0))

        ttk.Checkbutton(top, text="資料夾內所有影片視為同一部（強制合併不同片名）",
                        variable=self.merge_all, command=self.rescan).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(top, text="複製結果", command=self.copy).grid(
            row=2, column=2, sticky="ew", padx=(8, 0), pady=(8, 0))

        self.bar = ttk.Progressbar(pad, mode="determinate")
        self.bar.pack(fill="x", pady=(10, 0))
        self.status_var = tk.StringVar()
        ttk.Label(pad, textvariable=self.status_var, style="Muted.TLabel").pack(anchor="w", pady=(3, 6))

        box = tk.Frame(pad, bg="white", highlightthickness=1, highlightbackground=BORDER,
                       highlightcolor=BORDER)
        box.pack(side="top", fill="x")
        self.sb = ttk.Scrollbar(box, orient="vertical")
        self.text = tk.Text(box, font=("Consolas", 12), bg="white", fg=FG, relief="flat",
                            padx=12, pady=8, wrap="word", height=3, yscrollcommand=self.sb.set,
                            highlightthickness=0, borderwidth=0)
        self.text.pack(side="left", fill="x", expand=True)
        self.sb.config(command=self.text.yview)
        self.text.tag_configure("warn", foreground="#c2410c")  # 缺集／疑似重複等警示區塊

    def _resize(self, initial=False):
        """視窗貼合內容；保留目前寬度與位置，並確保不超出螢幕底部"""
        self.update_idletasks()
        w = 640 if initial or self.winfo_width() <= 1 else self.winfo_width()
        h = self.winfo_reqheight()
        if initial:
            self.geometry(f"{w}x{h}")
            return
        x, y = self.winfo_x(), self.winfo_y()
        limit = self.winfo_screenheight() - 80  # 預留工作列與標題列
        y = max(0, min(y, limit - h))
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _fit_text(self):
        """結果區依內容一頁顯示；內容超過螢幕可用高度時才限制高度並出現捲軸"""
        self.update_idletasks()
        try:
            lines = self.text.count("1.0", "end-1c", "displaylines")[0] + 1
        except (tk.TclError, TypeError, IndexError):
            lines = int(self.text.index("end-1c").split(".")[0])
        lines = max(3, lines)
        self.text.config(height=1)
        self.update_idletasks()
        base_h = self.winfo_reqheight()                      # 結果區僅 1 行時的視窗高度
        line_px = tkfont.Font(font=self.text["font"]).metrics("linespace")
        room = int((self.winfo_screenheight() - 80 - base_h) / line_px) + 1
        max_lines = max(6, room)
        self.text.config(height=min(lines, max_lines))
        if lines > max_lines:
            self.sb.pack(side="right", fill="y", before=self.text)
        else:
            self.sb.pack_forget()
        self._resize()

    # --- 浮動提示（自動消失，不需按確認）
    def toast(self, msg, ms=1300):
        if self._toast is not None:
            try:
                self._toast.destroy()
            except tk.TclError:
                pass
        t = tk.Toplevel(self)
        self._toast = t
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        try:
            t.attributes("-alpha", 0.94)
        except tk.TclError:
            pass
        tk.Label(t, text=msg, bg="#111827", fg="white", padx=22, pady=9).pack()
        self.update_idletasks()
        t.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - t.winfo_width()) // 2
        y = self.winfo_rooty() + self.winfo_height() - t.winfo_height() - 64
        t.geometry(f"+{x}+{y}")
        t.after(ms, lambda: (t.destroy(), setattr(self, "_toast", None)))

    # --- 功能
    # --- 設定選單
    def _build_settings_menu(self, parent):
        mb = ttk.Menubutton(parent, text="設定 ▾", style="Muted.TMenubutton", direction="below")
        mb.pack(side="left", padx=(6, 0))
        self.menu = tk.Menu(mb, tearoff=0, postcommand=self._refresh_menu)
        self.menu.add_command(label="設定預設資料夾…", command=self.set_default_folder)
        self.menu.add_command(label="", state="disabled")                      # 目前預設（顯示用）
        self.menu.add_command(label="清除預設資料夾", command=self.clear_default_folder)
        self.menu.add_separator()
        self.menu.add_command(label="「選擇資料夾」視窗開啟位置：", state="disabled")
        self.menu.add_radiobutton(label="上次使用的資料夾", variable=self.start_mode,
                                  value="last", command=self.on_mode)
        self.menu.add_radiobutton(label="預設資料夾", variable=self.start_mode,
                                  value="default", command=self.on_mode)
        mb["menu"] = self.menu

    @staticmethod
    def _short(path, n=46):
        return path if len(path) <= n else path[:18] + "…" + path[-(n - 19):]

    def _refresh_menu(self):
        d = self.cfg.get("default_folder", "")
        self.menu.entryconfig(1, label=f"目前預設：{self._short(d)}" if d else "目前預設：尚未設定")
        self.menu.entryconfig(2, state="normal" if d else "disabled")

    def set_default_folder(self):
        cur = self.cfg.get("default_folder", "")
        start = cur if cur and os.path.isdir(cur) else self._dialog_start(ignore_default=True)
        folder = filedialog.askdirectory(initialdir=start, title="選擇預設資料夾")
        if not folder:
            return False
        self.cfg["default_folder"] = os.path.normpath(folder)
        save_config(self.cfg)
        self.toast("已設定預設資料夾")
        return True

    def clear_default_folder(self):
        self.cfg.pop("default_folder", None)
        save_config(self.cfg)
        self.toast("已清除預設資料夾")

    def on_mode(self):
        """切到「預設資料夾」但尚未設定時，先請使用者設定；取消則退回「上次使用」"""
        if self.start_mode.get() == "default" and not self.cfg.get("default_folder"):
            if not self.set_default_folder():
                self.start_mode.set("last")
        self.cfg["start_mode"] = self.start_mode.get()
        save_config(self.cfg)

    def _dialog_start(self, ignore_default=False):
        """選擇資料夾視窗的起始位置：
        路徑欄有有效資料夾 → 開在它的上一層（方便選同層的其他資料夾）；
        路徑欄無效 → 最接近的、實際存在的上層資料夾；
        路徑欄空白 → 上次使用的資料夾（同樣開在上一層）。
        若在設定中選了「預設資料夾」且該資料夾存在，一律從預設資料夾開始。"""
        if not ignore_default and self.start_mode.get() == "default":
            d = self.cfg.get("default_folder", "")
            if d and os.path.isdir(d):
                return d
        raw = self.folder_var.get().strip().strip("\"'").strip()
        path = os.path.expandvars(os.path.expanduser(raw)) if raw else ""
        if path and os.path.isfile(path):
            path = os.path.dirname(path)
        if not path:
            path = self.cfg.get("last_folder", "")
        if not path:
            return None
        p = os.path.normpath(path)
        if os.path.isdir(p):
            parent = os.path.dirname(p)
            return parent if parent != p and os.path.isdir(parent) else p
        while p and not os.path.isdir(p):
            nxt = os.path.dirname(p)
            if nxt == p:
                return None
            p = nxt
        return p or None

    def choose(self, initialdir=None):
        folder = filedialog.askdirectory(initialdir=initialdir or self._dialog_start())
        if not folder:
            return
        self.folder_var.set(folder)
        self.rescan()

    def on_enter(self, _event=None):
        """路徑欄按 Enter：路徑有效就直接載入；無效才跳出選擇資料夾視窗"""
        raw = self.folder_var.get().strip().strip("\"'").strip()
        path = os.path.expandvars(os.path.expanduser(raw)) if raw else ""
        if path and os.path.isfile(path):          # 貼成檔案路徑時，改用它所在的資料夾
            path = os.path.dirname(path)
        if path and os.path.isdir(path):
            self.folder_var.set(os.path.normpath(path))
            self.rescan()
        else:
            self.choose()
        return "break"

    def rescan(self):
        folder = self.folder_var.get()
        if not folder or not os.path.isdir(folder):
            return
        self.groups, self.notes = scan_folder(folder, self.merge_all.get())
        if self.cfg.get("last_folder") != folder:
            self.cfg["last_folder"] = folder
            save_config(self.cfg)
        if not self.groups:
            messagebox.showwarning("提示", "找不到可辨識集數的 .mp4 影片（檔名中需含集數數字）。")
            self.combo["values"] = ()
            self.title_var.set("")
            self._titles = []
            return
        self._titles = sorted(self.groups, key=lambda t: (-len(self.groups[t]), t))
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
        self._fit_text()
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
                    self.bar.config(maximum=max(n, 1), value=i)
                    self.status_var.set(f"{i} / {n}  {f}")
                else:
                    self.done(msg[1])
                    return
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def done(self, report):
        self.text.delete("1.0", "end")
        self.text.insert("end", report)
        in_warn = False  # 以「【」開頭的標題行起，到空白行止，整區塊標色
        for i, line in enumerate(report.split("\n"), 1):
            if line.startswith("【"):
                in_warn = True
            elif not line.strip():
                in_warn = False
            if in_warn:
                self.text.tag_add("warn", f"{i}.0", f"{i}.end")
        self._fit_text()
        self.status_var.set("")
        self.btn_run.state(["!disabled"])

    def copy(self):
        content = self.text.get("1.0", "end").strip()
        if not content:
            self.toast("沒有可複製的內容")
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        self.update()
        self.toast("已複製到剪貼簿")


if __name__ == "__main__":
    App().mainloop()
