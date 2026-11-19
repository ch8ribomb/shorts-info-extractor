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
  v2.9.1 圖示改為去背（透明底）並放大；視窗圖示內嵌多種尺寸（128/64/48/32/16）；設定工作列
        應用程式識別碼，釘選到工作列更穩定；exe 檔名固定為 ShortsInfoExtractor.exe（版本
        只顯示在視窗標題與下載檔名），避免釘選的捷徑因檔名隨版本改變而失效
  v2.9.2 exe 內嵌 Windows 版本資訊（檔案內容的「詳細資料」可看到版本，工作列提示名稱也
        改為 Shorts Info Extractor）；圖示檔改用最通用的格式（小尺寸 BMP、256 為 PNG）
  v3.0  新增「缺字幕」檢查：每一集是否有同名的 .srt，沒有的以橘紅色提醒；所有橘紅色提醒
        （缺集、缺字幕、疑似重複）只顯示在畫面上，「複製結果」不會複製這些內容
  v3.1  新增全域快捷鍵（僅 Windows）：在檔案總管選取檔案或資料夾後按快捷鍵，自動載入該資料夾；
        快捷鍵可自訂，設定時會偵測是否與其他程式／系統的全域快捷鍵衝突；另支援以命令列
        參數指定資料夾（可搭配「傳送到」使用）
  v3.2  修正解析度誤判：影片若內嵌封面圖（縮圖），且封面圖排在檔案結構最前面，會被誤當成影片
        而讀到封面圖的尺寸。改為排除封面圖（attached_pic／單張圖片串流）後，再挑選真正的影片
        串流；含多個影像串流的集數會在「提示」中列出
"""
VERSION = "v3.2"

import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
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
ICON_PNGS_B64 = [
    (
    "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"
    ),  # 128px
    (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAZqklEQVR42tV7aZRc1XXut8+5Q1V1VVcPUndLCEtYAoEEQnKAhwnQ"
    "SoKNQ8AGP4pgbByCsR3HL3lxcLK8vN5LWzgDmQzPz3aAAMZgg6TGxn5MAURQI9CEhBBIQkJIIKGp56rumu5w9n4/7q3qahnJkrCz"
    "oHr1Kqnuraqzp29/+zungQ/eg3K55TqXW66Pco865g/74Njdo3K5+dTbe42pvXLjjf+Y2bdn3yc937+sLdtcqpSLj65at2p9qbSl"
    "P7ZNPuAO6FHd3SvVypUrDRHVjNHXXtvzMddNXckhLvX9YBZLgL17d6EwNopSqXjQrxS/2D+08XGgRwFL+APngJ6eHgUAS5ZMLH7e"
    "2bmFp8+d83vNzS2f9arhIgjQ1prGaXM6zeLuc/HTRx7DP/3z92XGSdOtscL4voFBfwHwWj5+u7zvHdDT06Pmz59P11wzkeKXXPLl"
    "U4Mg7NaOfblS+oq2tqnKsoFTZ58k5593Fp+94DTKZlpUqRjCdWz87T/8K753x51mSttUPTxcuLRc3vo0kNNArznS91rvh7qeNy8n"
    "S5ZQPdrf+MZdp63buP6vfA6vndLRmVYglCsl7N/3ltm1ewcl7YvUpf/rJn1wn4cD+4tgFnBYxc1/cTPK1UAeuP8hyWSaLyiX8TQw"
    "QO+3EqBcLqfmzZsnjSl+8813nZJsSl7neeEVoQlP01q1FseGsGnzK8arlJEvjKrAD8i2LPQPDOAPc5/CrX//9xgZLgEiUIoAErS2"
    "pc1f/fU39fLlP3vWD3dfwsz0viiBnp4etW3bNurtnUjHD3/4kg9d/qnLf+vkGR/OjY2NXy5QmWw2hZknT8Wpc6abU2Z1qq/d/De0"
    "dPmjmN7VAd8LYEwIrRX6+w/i89d/Drd869sYGR6DZQHptIuOriS/uOpVXH7F1ZvL3psfAQCRIzeD32wJiNDy3l61devWerRnzuxu"
    "6Zw+fXEikfic47iXDAwMZQkac+fOwnnnzjOdU9oplWqiMGTt+4LbvvN3KIyV8NSTK9DW1gpjAjArdHZOx08efBipZAZLvvUNBEEg"
    "u3fv4R8/uEp++vATlmUnhqUq+FXtkP6rAO0TV/zZ+f0DBz6dzTTnkonUrISbQBj6GBw6xG+/vVvOmjdb3X//HcRBCsViBW7CgtIE"
    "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"
    "TkC8bx//H92Qz922bArWAAAAAElFTkSuQmCC"
    ),  # 64px
    (
    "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"
    "Oa//O3+c6/8Bm7mylMq6PiwAAAAASUVORK5CYII="
    ),  # 48px
    (
    "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAJP0lEQVR42q1XbXBU5RV+zvu+e3fvZpNAQITwJRT8IJaWUpDR0S2i"
    "KGhrW2dTbBGrKC2DzNTqdKR1JhNbqg7iH9taxVZHxY9kRKHIl9i4KIhCAhEIXyEOSCABks1uNrv37r3ve/pjF0j40E7t+2dn3ru7"
    "zznPec5zzgX+T4eZKRqtUsxMp+8mYl5g7OjYbZMnzpleV1WnCtfU+3f0DXEpFqsRsRhQWVmpT1/eOatqfGlJSaXJeXdcdeXwqzds"
    "eB9bP/103cyZlXfU1lZ7APgboVZVVYloNKp6302ZMrds/MRZC2fc/tCmG2/6Nc+e8xh/0ZLgxCk2de83mYqKGWzboyZTPmXxv5BM"
    "NTU1sjfFl156c9HTT6+atviJt19esnTF8bdqN/HUaffw4MGTuayswvvtQ0/qI4c8n3OcXbu6novsUQ8SAVGcDV59PcUxMW7cOK6u"
    "JlNZCQ0Aw8ZOnzz0koF3DRw44Mdr1q287N5fVuKHM6dDCOh+JSHMnbuAjFZYtuxVEQiEMbR8iFzx9uqOQDDyOWeBOAbxV2qgqqpK"
    "VFdXc+9ardl6qqSxbvNPHTczZ9iIflM/2bIZGzZ8AKNdEwgQv/D35+iayZM4aAHvrPy3fPiRP8CybE4kEh+nUm1vAm3vADhewLxo"
    "AH0eTpgwc2T58NFROxS6rTvdPWX6zVNHVN75E0jF0H7Wv++BhWL7tgaEQmFT2q+ferxqEfbsaUZdXV3L/gPNK7XDr3Wk6huIAGaA"
    "ue//nxvAmYd3xB757ojBw1u2bImXB2zrFeN7k9rajgDG1UuXLsG0adOF78F4nk9z7pkjdu3ei6Bl+6lkZkMy9eVLQOdaAD0AMG/e"
    "84EhQ/rT6tUbub7+eR+gCwZAAGP27KfDGsnaSHHpjBPtrV807Wn8oO3YkZd8dhYM6H/Jz7U2PhGwdMkTakj5KLz77mrU1W082Nzc"
    "UlNSUrriRPuOBhKAMQxjLtpp55cgGo2qeDzuT7r2rvtHDB+5zHV7dMuhvdK2w3CyTtrJOAvS6ZPTQ3bRL3xfI+c6vqXC61qP1y8D"
    "sB6Aew6IGDPm1vIvj7deef+cuRXhcCTa2npsV+vxtufi8b+19Q6iwEBUAXF/xOhr/1pSXPyrjo4TZmp0irr3ntn6gfm/U2E7xI7T"
    "s6E7mRjGZF4/deLgSwVBIVZTI9fc+3hFefnQitjP5owZOeyyCXUfrrly8+aPhn9vwsTIU39cjGzGxYsvL8f69e8fgede19y6rrWA"
    "bfq0oZvtPpwyrhRkeO++g7T4iaUq3Z3kgBJk25FbNOtrDx/atufWmxZNGj/+8vsbd2+Z8PFDSyuKIqGxv1n4IM2edTv2NrXjH/9s"
    "hiABSwbNk0/9xexp2kfpdLcJWZER3VkeC+AoEBNAbV8fCIZCrVbAMkRMqVQGJ0+ewo1Tr6O9+5o5m81yKplYNX/+4tK7Z80LlJUV"
    "4dHHGkGQuHzMGGg3pB9d9Cxv3/EptZ/ooEjRANq5s0n42hMhKwSlLBKkjLSE16dW+Y84A4DjOu3G+IKZiYTAsKHD8Oc/LcLgwYMo"
    "kegQkyZeM/C+u+cHenrS5vkXn/O3bf9MR4pKTVeXw888+4xc+d4K1ZnolEXhiGDWZFkKReEiCCELFWchVZAu0gXAyNLvlPol5k2l"
    "rFtCoTAzMykpkMlk4fkeJk+6jgk2mpqayMlmEbaLwSxhjIEUBIKAYQNmgIgAEIgEiAkEMoIs4Xj6+gMtb3wMxCRQq08PBQai8nCy"
    "sUtAvJnNZtDVdcq4roNkKgnDGrYdxs7GnVS/YysJKAQDpchlBSQCCCkbgiwwJAAJQTIPDFHIjcAgFkJBEpfnO+8E9ZkF0SgQj4MG"
    "XnrZBJJAZ8dxlkIiGLQBMJgZASWhhA3WAdzw/RtQFCpGw+dN6OxKgKSGFWAY9mGMD4YBE0AgEBGIBQgErXUwX/ULDyM2IK/YjiBj"
    "JeF5DozRYGYABEEGbs7D6KFD8fuFC2ApicNfdmDrtkZsqW9A8+EWuF4alhWEkD6M0YX6CpAQIBKA6WvF509Doh7f12DW4LxwwAUT"
    "J0FgBorsMNwMkOzxUBoagB/ddCNuvv4G7D14CFt3NGDb7h1I9pyClB6MMYUyCAghYVlWgfI8C+ctBtlMqp2IQUIVzIrPyCQvLkYy"
    "lUKq04P2JBzHR1dXDjkHuGrUFZgXuwuL5j2MfpFBACtIoSBJQpCAIAUh+nbBGQYGDcrPaCEDnYAAgckYDSEkmBkMAowBs0HGSSPr"
    "5BAOBmEMwCCwZqQ9B0EVgtQWJAlIUgDpgvHmOyKglL6AD5w9lpIJZgMQiDlPPxdmaV4LgOd7cP0cPI/gOAw3A/SkDSSH0NmVwItv"
    "v4J0TwpSSBAERJ4BFhBgg/55pB/0ZaC2dhwDQE8ydTJoWQCImA2zofz8JMrrgPK9nu72ocKA7zGMBuxgEMdPtWP56rfQ3nEMKiDh"
    "Ga/QkoApCEp73iVfLUIYlxkQQhAzMxMXxJjXEhHgeQ6SCRdFBDieRnHYxuG2I3h97Rvo7umCsHx42iu0YAFISCYS5LHen7/58MIB"
    "KBXpYSaHSITy+/6ZxR/GMEgyfO2jJ+MgF9EIWzYOHG5GzQfL4ebSgNDwtAPAMADDzEwEEQxGAl7Obe1yUhsAUDwe1+dooJoBYP/+"
    "PSnf9zJEAqc3qLNaMCBwQXQSIZJoONCA19YvQ9ZNginHnnY0s9GCiKxASIasiBIkRTbb/ZnnZ24/duzdDqDqzD5wHgNlZSGfiV0u"
    "ZM2nxwUV/J0JmnP4aPcqHGodhU273mNFQSOlgGEthZRSQMH3XY/Z3S4h3/M8vbZ+3wsNZwtZbb5yJ7x6/IzdID2uK3GCiUgAAoIE"
    "iBQkKShpGzYBQxQQxaH+QokQCAK+znUbw5uZ6V+snbodB1/de86+LXqDn8sAn55Q3enkUdu2K4hkDmCLiPIOBDYAFJEQth0RkkLI"
    "+e4x13U+kqxWaZhNu5qXH+2dVDRaJeNxmHyJ+4JfYC2PSaDWlJWNnWYXF6+SQthcsFIlA5AymDcUo5qkCG5UVLQ+ozs3t7RsTPbO"
    "MhqFKICar325vNjW2r//Fd8WATwWkPJWEiqgpNpNQq02vlx79OgnDQDOOFosFpNnveTrQf+bc6Y7SkqGf6usbMy4c78QjUZVAfgb"
    "vWH/B8Nyiqhzxw6vAAAAAElFTkSuQmCC"
    ),  # 32px
    (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAADP0lEQVR42m2TT0ycVRTFz33vfd90hoEWcAqt1QRbTYUCiQmGhc0Y"
    "TNPUNAZNq0l14d+YtI0aXHThAptIVyxMMcF/EFtrWZBWG41tSNphWjK0QwjaqaAFxSJ/2pFhhpkhzMz3vXddFAgaT3I3J/fm3MXv"
    "AP+j1tZWEQqF1HqvuflEeXv7d6+/9upHZ4DyhhVbrFthArA6Kwqq7u6B3Z2f/fDJrrrn/jx69ATHZ5kPvPDu9wAQCoXUagoBxABA"
    "RDjT+/Mjy+l7h7q6v3zxbM8Xted7v4IiRkvLMSwvFQalkKcBUH9/v1nLOnKkozwYPFz5REPzqWf2vJKfurPEkcgEBzbX8759b/zV"
    "8l57eyBQU7/uZQIACQC797xZ5TrLw8Ysvjw3N3V34vbYtuhQ1BjN387c+ePYQOT8O4PX+y41ND2v2z442RSoqPEOD/fdZWZSADA3"
    "+dujs4Ira3c9Vun1+h/yF2+8PBa73WWpisx0PFV34VzsrfDVa3VXB8IPzk0nPLGRX3Pbypp2CEEzEgCsotINxOZwoeDqx3dut+fn"
    "U1s6Pu7an82m3p6dTezNpvM7o0PR0mwmp25Eo9otGNv2FH/6d/LWAgEQ1dXVKpUW4eKS0kYpoG3LJ0v8W/D7+JSxLJ9x3Rz5/UUk"
    "hCJBkoglG6Nqfhn/ekwArRgdHS0EKqryxjCWlwtIppK8mFzktvfbxEt7D6mqrbXSdSwBFgQmFqRIm5wPANTBg6PU2wtIaRUsywPt"
    "OgBAm0pK8WRNI56qb8T+4LMYunkTPZe+Qc7JQEobtmsZAFDxePw+OMTzzAbGaAYImWwa0zNJeFUR/N6N2Fr2MARsKOFhSYrJYvtf"
    "KBJ4gZmhtQYAONpFaqEAcm1cG4pxx9lO7eica0mLbOkV7BgCgDXejeE0IJgNg4lRcPKcX7JMZGqEz4VPKxJaej0+sNHQOn8h4Tg/"
    "ASscAIB23AwAYoYmCMHsip7QSbmwmIDhgkMsouzyRUH2j9dvdY7cvzpFKhzezACQTiUiTNqVSnmEUGB24+Mz0UGfVXZRyA2XR2Kf"
    "T/wHY15t4Jqx6YEdQZ/He0BZ3qgkf9/k5JV769saDH4onw7DHMfxtRL9Az/9huJ+VXKsAAAAAElFTkSuQmCC"
    ),  # 16px
]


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


IMAGE_CODECS = {"mjpeg", "png", "bmp", "webp", "tiff", "jpegls", "jpeg2000"}


def pick_video_stream(streams):
    """從所有影像串流中挑出真正的影片：排除內嵌的封面圖（attached_pic，或只有一張畫面的圖片
    串流）；剩下多個時取畫面最大者。回傳 (串流, 被忽略的其他影像串流數)"""
    vids = [s for s in streams if s.get("width") and s.get("height")]
    if not vids:
        raise ValueError("找不到影像串流")

    def is_cover(s):
        if (s.get("disposition") or {}).get("attached_pic") == 1:
            return True
        return s.get("codec_name") in IMAGE_CODECS and s.get("nb_frames") in (None, "N/A", "0", "1")

    real = [s for s in vids if not is_cover(s)] or vids
    best = max(real, key=lambda s: int(s["width"]) * int(s["height"]))   # 平手取最前面的
    return best, len(vids) - 1


def _run_probe(ffprobe, filepath, extra):
    cmd = [
        ffprobe, "-v", "error", *extra, "-select_streams", "v",
        "-show_entries", "stream=index,codec_name,width,height,nb_frames:stream_disposition=attached_pic"
                         ":format=duration",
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
    stream, extra_streams = pick_video_stream(data["streams"])
    return float(data["format"]["duration"]), int(stream["width"]), int(stream["height"]), extra_streams


def probe(ffprobe, filepath):
    """回傳 (秒數, 寬, 高, 被忽略的其他影像串流數)；秒數為 ffprobe 回報的精確值（含毫秒）。
    先用小探測量快速讀取；若結果不完整或失敗，退回預設的完整探測，確保結果一致。"""
    try:
        sec, w, h, extra_streams = _run_probe(ffprobe, filepath, FAST_PROBE)
        if sec > 0 and w > 0 and h > 0:
            return sec, w, h, extra_streams
    except Exception:  # noqa
        pass
    return _run_probe(ffprobe, filepath, [])


def cached_probe(ffprobe, filepath):
    st = os.stat(filepath)
    key = (filepath, st.st_size, st.st_mtime_ns)
    hit = _CACHE.get(key)
    if hit is None:
        hit = _CACHE[key] = (*probe(ffprobe, filepath), st.st_size)  # (秒數, 寬, 高, 其他影像串流數, 檔案大小)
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
    for ep, (sec, _w, _h, _x, size) in results.items():
        buckets[(size, round(sec, 3))].append(ep)
    return [(sorted(eps), key) for key, eps in buckets.items() if len(eps) > 1]


def find_missing_srt(folder, episodes):
    """沒有同名 .srt 的集數（以影片檔名主檔名比對，不分大小寫）"""
    try:
        names = {n.lower() for n in os.listdir(folder)}
    except OSError:
        return []
    return sorted(ep for ep, fname in episodes.items()
                  if os.path.splitext(fname)[0].lower() + ".srt" not in names)


def warn_line_flags(lines):
    """以「【」開頭的行起，到空白行止，視為警示區塊；回傳每一行是否屬於警示區塊"""
    flags, in_warn = [], False
    for line in lines:
        if line.startswith("【"):
            in_warn = True
        elif not line.strip():
            in_warn = False
        flags.append(in_warn)
    return flags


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
    for ep, (_, w, h, _x, _size) in results.items():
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
    no_srt = find_missing_srt(folder, episodes)
    if no_srt:
        if len(no_srt) == len(episodes):
            lines += ["", f"【缺字幕】全部 {len(episodes)} 集都沒有同名的 .srt"]
        else:
            lines += ["", f"【缺字幕】共 {len(no_srt)} 集沒有同名的 .srt：{compress_ranges(no_srt)}"]
    dups = find_duplicates(results)
    if dups:
        lines += ["", "【疑似重複】長度與檔案大小皆完全相同，可能是同一集重複："]
        for eps, (size, sec) in dups:
            lines.append(f"第{compress_ranges(eps)}集（{fmt_time_ms(sec)}，{size / 1048576:.2f} MB）")
    tips = []
    multi = sorted(ep for ep, r in results.items() if r[3])
    if multi:
        tips.append(f"{len(multi)} 集含多個影像串流（如封面圖），解析度以主影像串流為準：{compress_ranges(multi)}")
    tips += notes or []
    if tips:
        lines += ["", "【提示】"] + tips
    if errors:
        lines += ["", "【錯誤】"] + [msg for _, msg in sorted(errors)]
    return "\n".join(lines)


# ---------------------------------------------------------------- 全域快捷鍵（僅 Windows）
IS_WINDOWS = os.name == "nt"
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT = 0x0001, 0x0002, 0x0004, 0x4000
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
MOD_ORDER = ("ctrl", "alt", "shift")
MOD_NAMES = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift"}
# 只在特定程式視窗內有效的常見快捷鍵：Windows 無法偵測，先列入黑名單
HOTKEY_BLACKLIST = {
    "Ctrl+Shift+C": "檔案總管的「複製路徑」（本功能會使用它）",
    "Ctrl+Shift+N": "檔案總管／瀏覽器的「新增資料夾／無痕視窗」",
    "Ctrl+Shift+E": "檔案總管的「展開所有資料夾」",
    "Ctrl+Shift+T": "瀏覽器的「重新開啟關閉的分頁」",
    "Ctrl+Shift+W": "瀏覽器的「關閉視窗」",
    "Ctrl+Shift+V": "「貼上純文字」",
    "Ctrl+Shift+P": "瀏覽器／編輯器的「無痕視窗／命令列」",
    "Ctrl+Shift+I": "瀏覽器的「開發人員工具」",
    "Ctrl+Shift+B": "瀏覽器的「顯示書籤列」",
    "Ctrl+Alt+Z": "常見螢幕錄影／截圖軟體的快捷鍵",
}


def combo_label(mods, key):
    return "+".join([MOD_NAMES[m] for m in MOD_ORDER if m in mods] + [key])


def mods_from_state(state, windows=None):
    """由 Tk 事件的 state 取得修飾鍵（Windows 的 Alt 為 0x20000；其他系統為 Mod1=0x8）"""
    windows = IS_WINDOWS if windows is None else windows
    mods = set()
    if state & 0x4:
        mods.add("ctrl")
    if state & (0x20000 if windows else 0x8):
        mods.add("alt")
    if state & 0x1:
        mods.add("shift")
    return mods


def key_from_event(keycode, keysym, windows=None):
    """取得支援的主按鍵（A-Z、0-9、F1-F12）；不支援回傳 None。Windows 以虛擬鍵碼判斷，
    不受 Shift 與輸入法影響。"""
    windows = IS_WINDOWS if windows is None else windows
    if windows:
        if 65 <= keycode <= 90 or 48 <= keycode <= 57:
            return chr(keycode)
        if 112 <= keycode <= 123:
            return f"F{keycode - 111}"
        return None
    if len(keysym) == 1 and keysym.isascii() and keysym.isalnum():
        return keysym.upper()
    return keysym if re.fullmatch(r"F([1-9]|1[0-2])", keysym) else None


def key_to_vk(key):
    return ord(key) if len(key) == 1 else 0x70 + int(key[1:]) - 1   # A-Z、0-9 同 ASCII；F1=0x70


def mods_to_mask(mods):
    return ((MOD_CONTROL if "ctrl" in mods else 0) | (MOD_ALT if "alt" in mods else 0)
            | (MOD_SHIFT if "shift" in mods else 0) | MOD_NOREPEAT)


def validate_combo(mods, key):
    """回傳 (是否可用, 說明)"""
    if not key:
        return False, "請在修飾鍵之外，再按一個字母、數字或 F1～F12"
    if len(mods) < 2 or not ({"ctrl", "alt"} & set(mods)):
        return False, "需要至少兩個修飾鍵且包含 Ctrl 或 Alt（建議 Ctrl+Alt+字母），以免影響打字與其他程式"
    label = combo_label(mods, key)
    if label in HOTKEY_BLACKLIST:
        return False, f"{label} 是{HOTKEY_BLACKLIST[label]}，請換一組"
    return True, ""


def probe_hotkey(mods, key):
    """測試能否註冊為全域快捷鍵（立即取消）。回傳 (可用, 錯誤碼)；1409 代表已被其他程式註冊"""
    if not IS_WINDOWS:
        return True, 0
    import ctypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    if not u.RegisterHotKey(None, 0x5A5A, mods_to_mask(mods), key_to_vk(key)):
        return False, ctypes.get_last_error()
    u.UnregisterHotKey(None, 0x5A5A)
    return True, 0


class HotkeyManager:
    """在獨立執行緒註冊並接收全域快捷鍵（RegisterHotKey 綁定註冊的執行緒，需要自己的訊息迴圈）"""

    def __init__(self, out_queue):
        self.q, self.thread, self.tid, self.error = out_queue, None, None, 0

    def start(self, mods, key):
        """回傳 (成功與否, 錯誤碼)"""
        self.stop()
        if not IS_WINDOWS:
            return False, -1
        ready, self.error = threading.Event(), 0
        self.thread = threading.Thread(target=self._run, daemon=True,
                                       args=(mods_to_mask(mods), key_to_vk(key), ready))
        self.thread.start()
        ready.wait(2)
        if self.error:
            self.thread = None
            return False, self.error
        return True, 0

    def stop(self):
        if self.thread and self.tid and IS_WINDOWS:
            import ctypes
            ctypes.WinDLL("user32").PostThreadMessageW(self.tid, WM_QUIT, 0, 0)
            self.thread.join(1)
        self.thread = self.tid = None

    def _run(self, mask, vk, ready):
        import ctypes
        from ctypes import wintypes
        u = ctypes.WinDLL("user32", use_last_error=True)
        u.GetForegroundWindow.restype = ctypes.c_void_p
        self.tid = ctypes.WinDLL("kernel32").GetCurrentThreadId()
        if not u.RegisterHotKey(None, 1, mask, vk):
            self.error = ctypes.get_last_error() or -2
            ready.set()
            return
        ready.set()
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self.q.put(("hotkey", u.GetForegroundWindow()))   # 按下瞬間的前景視窗
        u.UnregisterHotKey(None, 1)


def is_explorer_window(hwnd):
    if not IS_WINDOWS or not hwnd:
        return False
    import ctypes
    buf = ctypes.create_unicode_buffer(256)
    ctypes.WinDLL("user32").GetClassNameW(ctypes.c_void_p(hwnd), buf, 256)
    return buf.value in ("CabinetWClass", "ExploreWClass")


def send_copy_as_path(timeout=1.5):
    """等使用者放開快捷鍵後，對前景的檔案總管送出 Ctrl+Shift+C（複製所選項目的路徑）"""
    import ctypes
    u = ctypes.WinDLL("user32")
    deadline = time.time() + timeout
    while time.time() < deadline and any(u.GetAsyncKeyState(vk) & 0x8000
                                         for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C)):
        time.sleep(0.02)
    for vk in (0x11, 0x10, 0x43):          # Ctrl、Shift、C 按下
        u.keybd_event(vk, 0, 0, 0)
    for vk in (0x43, 0x10, 0x11):          # 放開
        u.keybd_event(vk, 0, 2, 0)


def resolve_folder(text):
    """文字（可能帶引號、多行、檔案或資料夾路徑）轉成資料夾路徑；無法判讀回傳 None"""
    for line in (text or "").splitlines():
        p = line.strip().strip("\"'").strip()
        if not p:
            continue
        p = os.path.expandvars(os.path.expanduser(p))
        if os.path.isfile(p):
            p = os.path.dirname(p)
        return os.path.normpath(p) if os.path.isdir(p) else None
    return None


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
        self.clean_text = ""  # 供「複製結果」使用：不含橘紅色提醒區塊
        self.hk_queue = queue.Queue()
        self.hk = HotkeyManager(self.hk_queue)
        self.hk_state = "off"  # off 未啟用／on 啟用中／conflict 與其他程式衝突
        self._hk_busy = False
        self.hk_autorun = tk.BooleanVar(value=bool(self.cfg.get("hotkey_autorun", False)))
        self._set_icon()
        self._style()
        self._build()
        self._resize(initial=True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll_hotkey)
        self.after(600, lambda: self.apply_hotkey())

    # --- 外觀
    def _set_icon(self):
        try:  # 提供多種尺寸，Windows 會依工作列／標題列需要自動挑選
            self._icons = [tk.PhotoImage(data=b64) for b64 in ICON_PNGS_B64]
            self.iconphoto(True, *self._icons)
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
        if self.state() == "iconic" or not self.winfo_viewable():
            x = (self.winfo_screenwidth() - t.winfo_width()) // 2
            y = self.winfo_screenheight() - t.winfo_height() - 140
        else:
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
        self.menu.add_separator()
        self.menu.add_command(label="", state="disabled")                          # 8 快捷鍵狀態（顯示用）
        self.menu.add_command(label="設定快捷鍵…", command=self.open_hotkey_dialog)   # 9
        self.menu.add_command(label="停用快捷鍵", command=self.disable_hotkey)        # 10
        self.menu.add_checkbutton(label="按快捷鍵載入後自動開始統計",
                                  variable=self.hk_autorun, command=self.on_autorun)  # 11
        mb["menu"] = self.menu

    @staticmethod
    def _short(path, n=46):
        return path if len(path) <= n else path[:18] + "…" + path[-(n - 19):]

    def _refresh_menu(self):
        d = self.cfg.get("default_folder", "")
        self.menu.entryconfig(1, label=f"目前預設：{self._short(d)}" if d else "目前預設：尚未設定")
        self.menu.entryconfig(2, state="normal" if d else "disabled")
        hk = self.cfg.get("hotkey")
        if not IS_WINDOWS:
            text = "快捷鍵：僅支援 Windows"
        elif not hk:
            text = "快捷鍵：尚未設定"
        else:
            status = {"on": "啟用中", "conflict": "與其他程式衝突，未啟用", "off": "已停用"}[self.hk_state]
            text = f"快捷鍵：{combo_label(hk['mods'], hk['key'])}（{status}）"
        self.menu.entryconfig(8, label=text)
        self.menu.entryconfig(10, state="normal" if self.hk_state == "on" else "disabled")

    # --- 全域快捷鍵
    def apply_hotkey(self):
        """依設定檔註冊（或取消）全域快捷鍵"""
        hk = self.cfg.get("hotkey")
        self.hk.stop()
        self.hk_state = "off"
        if not IS_WINDOWS or not hk or not self.cfg.get("hotkey_enabled", True):
            return
        ok, _err = self.hk.start(hk["mods"], hk["key"])
        if ok:
            self.hk_state = "on"
        else:
            self.hk_state = "conflict"
            self.toast(f"快捷鍵 {combo_label(hk['mods'], hk['key'])} 已被其他程式或系統使用，"
                       "未啟用（請到「設定」更換）", 3500)

    def set_hotkey(self, mods, key):
        self.cfg["hotkey"] = {"mods": [m for m in MOD_ORDER if m in mods], "key": key}
        self.cfg["hotkey_enabled"] = True
        save_config(self.cfg)
        self.apply_hotkey()
        if self.hk_state == "on":
            self.toast(f"已啟用快捷鍵 {combo_label(mods, key)}")

    def disable_hotkey(self):
        self.cfg["hotkey_enabled"] = False
        save_config(self.cfg)
        self.apply_hotkey()
        self.toast("已停用快捷鍵")

    def on_autorun(self):
        self.cfg["hotkey_autorun"] = bool(self.hk_autorun.get())
        save_config(self.cfg)

    def open_hotkey_dialog(self):
        if IS_WINDOWS:
            HotkeyDialog(self)
        else:
            self.toast("快捷鍵功能僅支援 Windows", 2000)

    def _poll_hotkey(self):
        try:
            while True:
                kind, hwnd = self.hk_queue.get_nowait()
                if kind == "hotkey":
                    self.on_hotkey(hwnd)
        except queue.Empty:
            pass
        self.after(100, self._poll_hotkey)

    def on_hotkey(self, hwnd):
        """按下快捷鍵：對前景的檔案總管送出「複製路徑」，讀取剪貼簿後載入該資料夾"""
        if self._hk_busy:
            return
        if not is_explorer_window(hwnd):
            self.toast("請在「檔案總管」視窗中選取檔案或資料夾後再按快捷鍵", 2600)
            return
        self._hk_busy = True
        try:
            old = self.clipboard_get()           # 先記住原本的文字剪貼簿，結束後還原
        except tk.TclError:
            old = None
        sentinel = f"__SIE_{time.time_ns()}__"   # 以暗號判斷檔案總管是否已寫入新內容
        self.clipboard_clear()
        self.clipboard_append(sentinel)
        threading.Thread(target=send_copy_as_path, daemon=True).start()
        self._hk_wait(old, sentinel, time.time())

    def _hk_wait(self, old, sentinel, t0):
        try:
            cur = self.clipboard_get()
        except tk.TclError:
            cur = None
        if cur and cur != sentinel:
            self._hk_finish(old, cur)
        elif time.time() - t0 > 2.5:
            self._hk_finish(old, None)
        else:
            self.after(80, lambda: self._hk_wait(old, sentinel, t0))

    def _hk_finish(self, old, text):
        self._hk_busy = False
        if old is not None:                       # 還原原本的文字剪貼簿
            self.clipboard_clear()
            self.clipboard_append(old)
        if text is None:
            self.toast("沒有取得路徑：請先在檔案清單中點選檔案或資料夾（不要停在網址列）", 3200)
            return
        folder = resolve_folder(text)
        if not folder:
            self.toast("無法判讀所選項目的路徑", 2600)
            return
        self.load_folder(folder)

    def show_window(self):
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(300, lambda: self.attributes("-topmost", False))
        self.focus_force()

    def load_folder(self, folder):
        """載入資料夾（供快捷鍵與命令列參數使用）；若已開啟「自動開始統計」則直接統計"""
        self.folder_var.set(folder)
        self.rescan()
        self.show_window()
        if self.cfg.get("hotkey_autorun") and self.groups and "disabled" not in self.btn_run.state():
            self.run()

    def open_path(self, text):
        folder = resolve_folder(text)
        if folder:
            self.load_folder(folder)
        else:
            self.toast("找不到指定的資料夾", 2600)

    def _on_close(self):
        self.hk.stop()
        self.destroy()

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
        self.clean_text = ""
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
        lines = report.split("\n")
        flags = warn_line_flags(lines)
        for i, is_warn in enumerate(flags, 1):          # 警示區塊標橘紅色
            if is_warn:
                self.text.tag_add("warn", f"{i}.0", f"{i}.end")
        self.clean_text = "\n".join(l for l, w in zip(lines, flags) if not w).strip()
        self._fit_text()
        self.status_var.set("")
        self.btn_run.state(["!disabled"])

    def copy(self):
        content = self.clean_text.strip()  # 橘紅色提醒（缺集、缺字幕、疑似重複等）不複製
        if not content:
            self.toast("沒有可複製的內容")
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        self.update()
        self.toast("已複製到剪貼簿")


class HotkeyDialog(tk.Toplevel):
    """按下想用的組合鍵 → 檢查規則與是否與其他程式／系統的全域快捷鍵衝突"""

    MODIFIER_KEYSYMS = {"Control_L", "Control_R", "Alt_L", "Alt_R", "Shift_L", "Shift_R",
                        "Meta_L", "Meta_R", "Super_L", "Super_R", "Caps_Lock", "Num_Lock"}

    def __init__(self, app):
        super().__init__(app)
        self.app, self.result = app, None
        app.hk.stop()  # 設定期間先暫停目前的快捷鍵，才能偵測與重新輸入同一組
        self.title("設定快捷鍵")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(app)
        pad = ttk.Frame(self, padding=18)
        pad.pack()
        ttk.Label(pad, text="請按下想使用的組合鍵", style="Title.TLabel").pack(anchor="w")
        ttk.Label(pad, text="需包含 Ctrl 或 Alt，並再加一個修飾鍵，例如 Ctrl+Alt+E",
                  style="Muted.TLabel").pack(anchor="w", pady=(2, 10))
        self.combo_var = tk.StringVar(value="（等待按鍵…）")
        tk.Label(pad, textvariable=self.combo_var, font=("Consolas", 16, "bold"), bg="white", fg=FG,
                 width=24, pady=10, highlightthickness=1, highlightbackground=BORDER).pack(fill="x")
        self.msg_var = tk.StringVar()
        self.msg = tk.Label(pad, textvariable=self.msg_var, bg=BG, wraplength=360, justify="left")
        self.msg.pack(anchor="w", pady=(8, 12))
        row = ttk.Frame(pad)
        row.pack(fill="x")
        self.btn_ok = ttk.Button(row, text="確定", style="Accent.TButton", command=self.ok, state="disabled")
        self.btn_ok.pack(side="right")
        ttk.Button(row, text="取消", command=self.cancel).pack(side="right", padx=(0, 8))
        self.bind("<KeyPress>", self.on_key)
        self.bind("<Escape>", lambda _e: self.cancel())
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.winfo_reqwidth()) // 2
        y = app.winfo_rooty() + 60
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.focus_force()

    def _say(self, text, color):
        self.msg_var.set(text)
        self.msg.config(fg=color)

    def on_key(self, event):
        if event.keysym in self.MODIFIER_KEYSYMS:
            return "break"
        mods = mods_from_state(event.state)
        key = key_from_event(event.keycode, event.keysym)
        self.result = None
        self.btn_ok.state(["disabled"])
        self.combo_var.set(combo_label(mods, key) if key else "（不支援的按鍵）")
        ok, msg = validate_combo(mods, key)
        if not ok:
            self._say(msg, "#b91c1c")
            return "break"
        free, err = probe_hotkey(mods, key)
        if not free:
            why = ("已被其他程式或系統註冊為全域快捷鍵" if err == 1409 else f"無法註冊（錯誤碼 {err}）")
            self._say(f"✗ {combo_label(mods, key)} {why}，請換一組", "#b91c1c")
            return "break"
        self.result = (mods, key)
        self.btn_ok.state(["!disabled"])
        self._say("✓ 目前沒有與其他程式或系統的全域快捷鍵衝突\n"
                  "（無法偵測只在特定程式視窗內有效的快捷鍵）", "#15803d")
        return "break"

    def ok(self):
        if self.result:
            mods, key = self.result
            self.destroy()
            self.app.set_hotkey(mods, key)

    def cancel(self):
        self.destroy()
        self.app.apply_hotkey()  # 還原原本的快捷鍵


def set_app_id():
    """指定固定的應用程式識別碼，讓工作列釘選、分組與圖示穩定（僅 Windows 有作用）"""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ShortsInfoExtractor.App")
        except Exception:  # noqa
            pass


if __name__ == "__main__":
    set_app_id()
    app = App()
    if len(sys.argv) > 1:  # 命令列參數：資料夾或檔案路徑（可搭配「傳送到」）
        app.after(300, lambda: app.open_path(sys.argv[1]))
    app.mainloop()
