from __future__ import annotations

import asyncio
import json
import math
import subprocess
from pathlib import Path
from typing import Any

import edge_tts

FPS = 30
VOICE = "zh-TW-HsiaoChenNeural"
RATE = "+0%"
LEAD_IN_SEC = 0.30
GAP_SEC = 0.15

VIDEO_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = VIDEO_DIR / "public" / "audio"
TMP_DIR = AUDIO_DIR / "tmp"
TIMELINE_TS = VIDEO_DIR / "src" / "generated" / "timeline.ts"
CHAPTERS_TXT = VIDEO_DIR / "CHAPTERS.txt"

SCENES: list[dict[str, Any]] = [
    {
        "id": "scene_01",
        "chapterIndex": 0,
        "chapterTitle": "開場與整體流程總覽",
        "sceneTitle": "工具簡介與痛點對比",
        "paddingSec": 1.0,
        "lines": [
            "大家好，這支影片會帶你從零開始",
            "完整上手 TGOS 批次門牌地址定位自動化工具組。",
            "以往做全國門牌批次比對，每次都要手動開網頁登入",
            "貼 APIKEY、上傳 CSV、等通知信、點連結下載",
            "最後還要自己拆解分號分隔的多筆候選座標。",
            "這套工具組把整個流程做成兩支免安裝的 Windows 執行檔",
            "今天只要約十分鐘，就會帶你走完事前準備",
            "前端自動上傳、後端自動收信入庫，以及常見排錯技巧。",
        ],
    },
    {
        "id": "scene_02",
        "chapterIndex": 0,
        "chapterTitle": "開場與整體流程總覽",
        "sceneTitle": "整體作業流程與兩支執行檔",
        "paddingSec": 0.7,
        "lines": [
            "整套流程分為兩大模組：",
            "第一支是前端上傳工具 TGOS_Address_Uploader.exe",
            "負責開啟本機 Chrome 或 Edge 協助登入",
            "並自動填入 APIKEY、設定 EPSG:4326 坐標系統",
            "自動上傳 CSV 與保存操作前後截圖。",
            "第二支是後端擷取工具 TGOS_Result_Extractor.exe",
            "當 TGOS 寄出結果通知信後，會從 Gmail 或 Outlook 自動抓信",
            "下載成果檔、分類解析，並寫入報表與 SQLite、Access 資料庫。",
        ],
    },
    {
        "id": "scene_03",
        "chapterIndex": 1,
        "chapterTitle": "事前準備與環境檢查",
        "sceneTitle": "系統環境與門牌 CSV 格式",
        "paddingSec": 0.7,
        "lines": [
            "開始操作前，請先確認四件事。",
            "第一，電腦是 Windows 10 或 11，並已安裝 Chrome 或 Edge",
            "同時已經向 TGOS 申請好批次比對用的 APIKEY。",
            "第二，準備好門牌輸入 CSV 檔",
            "標題列必須包含 id 和 Address 兩個欄位",
            "編碼建議使用 UTF-8，並注意 TGOS 每日上限是一萬筆。",
            "小技巧：如果將檔案命名為 Address_100.csv",
            "放在前端執行檔同層資料夾，開啟程式時就會自動預選好。",
        ],
    },
    {
        "id": "scene_04",
        "chapterIndex": 1,
        "chapterTitle": "事前準備與環境檢查",
        "sceneTitle": "收信來源設定與 Access 驅動",
        "paddingSec": 0.7,
        "lines": [
            "第三，確認後端的收信來源，支援 Gmail 和本機 Outlook 二選一。",
            "如果用 Gmail，請務必先開啟 Google 兩步驟驗證",
            "再申請一組 16 碼的應用程式密碼",
            "千萬不要填一般登入密碼，並確認 Gmail 已啟用 IMAP。",
            "如果用公司電腦的本機 Outlook，請確認使用的是傳統版 Classic Outlook",
            "新版 New Outlook 不支援本機自動化；好處是免填帳密",
            "但工具和 Outlook 要用相同權限執行，不要一邊開系統管理員。",
            "第四，若需同步寫入 Access，請安裝 64 位元 Access 驅動",
            "不需要的話，在設定裡把 Access 關掉即可。",
        ],
    },
    {
        "id": "scene_05",
        "chapterIndex": 2,
        "chapterTitle": "前端操作：批次門牌自動上傳",
        "sceneTitle": "APIKEY 設定與 CSV 驗證",
        "paddingSec": 0.7,
        "lines": [
            "現在進入前端實戰，雙擊打開 TGOS_Address_Uploader.exe。",
            "第一區是 APIKEY 設定。第一次使用請按「開啟 .env」",
            "把預設提示文字換成你的真實 TGOS APIKEY 並存檔",
            "接著按「重新讀取」，看到左邊變綠字就代表金鑰就緒",
            "而且程式會自動遮罩部分字元保護安全。",
            "第二區點擊「選擇 CSV 檔案...」，選好門牌檔後",
            "下方會立刻幫你驗證欄位、編碼和總筆數",
            "如果超過一萬筆，系統也會跳出橘色提醒避免超出每日額度。",
        ],
    },
    {
        "id": "scene_06",
        "chapterIndex": 2,
        "chapterTitle": "前端操作：批次門牌自動上傳",
        "sceneTitle": "測試模式與開啟瀏覽器登入",
        "paddingSec": 0.7,
        "lines": [
            "往下看第三區，坐標系統已固定為國際通用的 EPSG:4326。",
            "第一次操作，非常建議先勾選「測試模式」",
            "它只會自動填表與截圖，不會真的送出浪費配額。",
            "接著按下方第一個按鈕「1. 開啟瀏覽器並登入」",
            "工具會透過除錯埠 9333 開啟你電腦原本的 Chrome 或 Edge",
            "這樣 Google 第三方登入才不會被擋。",
            "請在瀏覽器裡手動完成登入，注意：登入後千萬不要關閉瀏覽器！",
            "回到工具按「2. 開始上傳並進行批次比對」",
            "程式就會沿用同一個視窗，自動填表並掛載 CSV。",
        ],
    },
    {
        "id": "scene_07",
        "chapterIndex": 2,
        "chapterTitle": "前端操作：批次門牌自動上傳",
        "sceneTitle": "正式送出與核對截圖",
        "paddingSec": 0.7,
        "lines": [
            "確認填表沒問題後，我們取消勾選測試模式",
            "再按一次「2. 開始上傳並進行批次比對」正式送出。",
            "工具會自動幫你按掉確認視窗",
            "等 TGOS 伺服器回應後，再自動處理結果彈窗",
            "下方執行日誌看到「上傳成功」就完成了。",
            "最後可以按「開啟截圖資料夾」",
            "裡面會自動留存送出前與送出後的兩張截圖方便稽核",
            "用完記得按「關閉瀏覽器」收尾，接著就等 TGOS 寄出通知信。",
        ],
    },
    {
        "id": "scene_08",
        "chapterIndex": 3,
        "chapterTitle": "後端操作：自動收信與解析入庫",
        "sceneTitle": "環境設定 (.env) — Gmail 與 Outlook",
        "paddingSec": 0.7,
        "lines": [
            "收到 TGOS 通知信後，打開第二支程式 TGOS_Result_Extractor.exe。",
            "第一次使用，請先切換到第四個分頁「環境設定 (.env)」",
            "這裡把所有 22 項參數做成表單，完全不用手寫設定檔。",
            "左欄先選收信來源：選 gmail 就填入帳號和 16 碼應用程式密碼",
            "如果選 outlook，可以按下方「偵測本機 Outlook 信箱」自動帶入帳號",
            "信件有分類的話，也能在 Outlook 資料夾指定路徑。",
            "右欄可以決定要不要同時寫入 SQLite 跟 Access",
            "確認沒問題後，按下「儲存至 .env」就完成設定。",
        ],
    },
    {
        "id": "scene_09",
        "chapterIndex": 3,
        "chapterTitle": "後端操作：自動收信與解析入庫",
        "sceneTitle": "預覽搜尋、單次同步與定時輪詢",
        "paddingSec": 0.7,
        "lines": [
            "設定好後回到第一個分頁「信件同步與輪詢」",
            "右上角會即時顯示目前的收信來源與資料庫狀態。",
            "建議先點「預覽搜尋 (--dry-run)」",
            "它只會連線檢查找不找得到信和連結，不會寫入資料庫，非常安全。",
            "確認找得到信後，直接按「執行一次同步 (--once)」",
            "工具會依序備份原始信件、下載成果 CSV、解析每筆門牌並入庫。",
            "跑完後中間這排統計卡片會立刻顯示成功與過期筆數。",
            "如果平常有大量批次在跑，也能點「開始定時輪詢 (--watch)」",
            "讓程式在背景定期自動收件處理，要結束再按「停止輪詢」。",
        ],
    },
    {
        "id": "scene_10",
        "chapterIndex": 3,
        "chapterTitle": "後端操作：自動收信與解析入庫",
        "sceneTitle": "資料庫檢視與產出檔案總覽",
        "paddingSec": 0.7,
        "lines": [
            "同步完成後，點進第三個分頁「資料庫檢視」",
            "不用另外開資料庫軟體，就能直接查詢所有成果。",
            "上方可以切換 SQLite 或 Access，點選批次後下方就會列出明細",
            "你可以用狀態篩選 matched 成功、multiple 多筆或 not_found 找不到。",
            "針對多筆候選的資料，只要雙擊那一列",
            "就會跳出視窗顯示所有候選地址與 X、Y 座標",
            "系統預設把第一筆放進主座標，其餘候選也都完整保留。",
            "點「開啟 data 資料夾」，裡面已幫你整理好原始信件、下載 CSV",
            "標準化後的 10 欄報表，以及 SQLite 與 Access 資料庫檔。",
        ],
    },
    {
        "id": "scene_11",
        "chapterIndex": 4,
        "chapterTitle": "進階救援、常見排錯與結語",
        "sceneTitle": "本機救援、四大 FAQ 與進階資源",
        "paddingSec": 1.0,
        "lines": [
            "最後來看第二分頁的兩個救援功能，以及上線常見地雷。",
            "TGOS 下載連結約保留 7 天，過期時可用 A 區「本機成果檔解析」",
            "直接選取本機備份 CSV 還原入庫。",
            "如果 Access 被誤刪，到 B 區一鍵「從 SQLite 同步匯入 Access」就能補齊",
            "記得同步前要先關閉 Access 視窗避免檔案鎖定。",
            "另外四個重點：刪資料庫重跑卻變空的，請勾選「強制重跑 (--force)」",
            "免安裝版與原始碼版的 data 資料夾各自獨立，別找錯目錄",
            "收信失敗請核對應用程式密碼或 Classic Outlook 權限",
            "前端若報 9333 連線失敗，關閉殘留的 Chrome 或 Edge 背景程序即可。",
            "以上就是完整操作教學，如需 CLI 排程或重新打包說明",
            "歡迎查閱專案 README 與 docs 資料夾文件，感謝收看！",
        ],
    },
]


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def probe_duration(path: Path) -> float:
    out = run_cmd([
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ])
    return float(out)


async def synth_line(sem: asyncio.Semaphore, text: str, out_path: Path) -> None:
    if out_path.exists() and out_path.stat().st_size > 1000:
        return
    async with sem:
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
                await comm.save(str(out_path))
                return
            except Exception as exc:
                last_err = exc
                await asyncio.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"TTS failed for '{text}': {last_err}")


def create_silence(path: Path, duration_sec: float) -> None:
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "anullsrc=r=24000:cl=mono",
        "-t", f"{duration_sec:.3f}",
        "-c:a", "libmp3lame",
        "-b:a", "64k",
        str(path),
    ], capture_output=True, check=True)


def concat_scene_audio(inputs: list[Path], out_mp3: Path) -> None:
    # Build filter_complex concat to normalize all segments cleanly into 44.1kHz stereo MP3
    cmd = ["ffmpeg", "-y"]
    for p in inputs:
        cmd.extend(["-i", str(p)])
    n = len(inputs)
    filter_str = "".join(f"[{i}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1[outa]"
    cmd.extend([
        "-filter_complex", filter_str,
        "-map", "[outa]",
        "-c:a", "libmp3lame",
        "-ar", "44100",
        "-ac", "2",
        "-b:a", "192k",
        str(out_mp3),
    ])
    subprocess.run(cmd, capture_output=True, check=True)


def fmt_mmss(seconds: float) -> str:
    total = int(round(seconds))
    m, s = divmod(total, 60)
    return f"{m:02d}:{s:02d}"


async def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    TIMELINE_TS.parent.mkdir(parents=True, exist_ok=True)

    silence_lead = TMP_DIR / "silence_lead.mp3"
    silence_gap = TMP_DIR / "silence_gap.mp3"
    create_silence(silence_lead, LEAD_IN_SEC)
    create_silence(silence_gap, GAP_SEC)

    sem = asyncio.Semaphore(4)
    tasks = []
    for sc in SCENES:
        sid = sc["id"]
        for i, line in enumerate(sc["lines"]):
            out_path = TMP_DIR / f"{sid}_{i:02d}.mp3"
            tasks.append(synth_line(sem, line, out_path))

    print(f"Synthesizing {len(tasks)} TTS lines with {VOICE}...")
    await asyncio.gather(*tasks)

    scene_metas: list[dict[str, Any]] = []
    cumulative_frames = 0
    seen_chapters: dict[int, float] = {}

    for sc in SCENES:
        sid = sc["id"]
        lines = sc["lines"]
        inputs: list[Path] = [silence_lead]
        cues: list[dict[str, Any]] = []
        cursor_sec = LEAD_IN_SEC

        for i, text in enumerate(lines):
            clip = TMP_DIR / f"{sid}_{i:02d}.mp3"
            dur = probe_duration(clip)
            start_frame = round(cursor_sec * FPS)
            end_frame = round((cursor_sec + dur) * FPS)
            cues.append({
                "text": text,
                "startFrame": start_frame,
                "endFrame": end_frame,
            })
            inputs.append(clip)
            cursor_sec += dur
            if i < len(lines) - 1:
                inputs.append(silence_gap)
                cursor_sec += GAP_SEC

        final_mp3 = AUDIO_DIR / f"{sid}.mp3"
        concat_scene_audio(inputs, final_mp3)
        audio_sec = probe_duration(final_mp3)
        dur_frames = math.ceil((audio_sec + sc["paddingSec"]) * FPS)

        ch_idx = sc["chapterIndex"]
        if ch_idx not in seen_chapters:
            seen_chapters[ch_idx] = cumulative_frames / FPS

        scene_metas.append({
            "id": sid,
            "chapterIndex": ch_idx,
            "chapterTitle": sc["chapterTitle"],
            "sceneTitle": sc["sceneTitle"],
            "audioFile": f"audio/{sid}.mp3",
            "audioSec": round(audio_sec, 3),
            "durationInFrames": dur_frames,
            "startFrameInVideo": cumulative_frames,
            "cues": cues,
        })
        cumulative_frames += dur_frames
        print(f"  {sid}: {audio_sec:.2f}s -> {dur_frames} frames ({len(cues)} cues)")

    total_sec = cumulative_frames / FPS
    print(f"Total video duration: {cumulative_frames} frames ({fmt_mmss(total_sec)} / {total_sec:.1f}s)")

    ts_lines = [
        "// Auto-generated by scripts/generate_audio.py — do not edit manually",
        f"export const FPS = {FPS};",
        f"export const TOTAL_DURATION_FRAMES = {cumulative_frames};",
        "",
        "export interface SubtitleCue {",
        "  text: string;",
        "  startFrame: number;",
        "  endFrame: number;",
        "}",
        "",
        "export interface SceneMeta {",
        "  id: string;",
        "  chapterIndex: number;",
        "  chapterTitle: string;",
        "  sceneTitle: string;",
        "  audioFile: string;",
        "  audioSec: number;",
        "  durationInFrames: number;",
        "  startFrameInVideo: number;",
        "  cues: SubtitleCue[];",
        "}",
        "",
        f"export const SCENES: SceneMeta[] = {json.dumps(scene_metas, ensure_ascii=False, indent=2)};",
        "",
        "export function getSceneMeta(id: string): SceneMeta {",
        "  const found = SCENES.find((s) => s.id === id);",
        "  if (!found) throw new Error(`Unknown scene id: ${id}`);",
        "  return found;",
        "}",
        "",
    ]
    TIMELINE_TS.write_text("\n".join(ts_lines), encoding="utf-8")

    chapter_lines = ["# TGOS 完整操作教學影片章節時間軸", ""]
    for sc in scene_metas:
        t = fmt_mmss(sc["startFrameInVideo"] / FPS)
        chapter_lines.append(f"{t} [{sc['chapterTitle']}] {sc['sceneTitle']}")
    CHAPTERS_TXT.write_text("\n".join(chapter_lines) + "\n", encoding="utf-8")
    print(f"Wrote {TIMELINE_TS} and {CHAPTERS_TXT}")


if __name__ == "__main__":
    asyncio.run(main())
