from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
import time
from pathlib import Path

from src.config import DEFAULT_ENV_PATH, Settings, load_settings
from src.pipeline import SyncReport, run_local_parse, run_mail_sync, run_sync_sqlite_to_access


def setup_logging(settings: Settings) -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(settings.logs_dir / "backend.log", encoding="utf-8"),
    ]
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
        force=True,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="TGOS 回覆信件自動擷取、下載與解析工具")
    mode = p.add_argument_group("執行模式（擇一）")
    mode.add_argument("--dry-run", action="store_true", help="只預覽信件與連結，不下載、不寫入")
    mode.add_argument("--once", action="store_true", help="執行一次完整流程")
    mode.add_argument("--watch", action="store_true", help="定時輪詢執行")
    mode.add_argument("--parse-file", metavar="CSV", help="直接解析本機 TGOS 成果 CSV（不需 Gmail）")
    mode.add_argument("--gui", action="store_true", help="開啟 TTK 圖形介面（可操作全部功能）")
    mode.add_argument("--sync-to-access", action="store_true",
                      help="把 SQLite 內所有批次同步匯入 Access（可重複執行）")
    p.add_argument("--source", choices=["gmail", "outlook"],
                   help="覆寫 .env 中的收信來源（gmail / outlook）")
    p.add_argument("--interval", type=int, help="--watch 輪詢間隔秒數（預設取自 .env）")
    p.add_argument("--force", action="store_true", help="強制重新處理已處理過的信件/任務")
    p.add_argument("--env-file", default=str(DEFAULT_ENV_PATH), help="指定 .env 路徑")
    return p


def print_report(report: SyncReport) -> int:
    if report.error:
        print(f"\n[錯誤] {report.error}")
        return 1
    print(f"\n完成：信件 {report.emails_found} 封（略過 {report.emails_skipped}）｜連結 {report.links_found}｜"
          f"成功 {report.completed}｜過期 {report.expired}｜失敗 {report.failed}")
    return 1 if report.failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.gui:
        from app import main as run_gui

        run_gui(Path(args.env_file))
        return 0

    if not (args.dry_run or args.once or args.watch or args.parse_file or args.sync_to_access):
        parser.print_help()
        print("\n請指定一種模式：--gui / --dry-run / --once / --watch / --parse-file / --sync-to-access")
        return 2

    settings = load_settings(Path(args.env_file))
    if args.source:
        settings = dataclasses.replace(settings, mail_source=args.source)
    setup_logging(settings)

    if args.sync_to_access:
        rep = run_sync_sqlite_to_access(settings)
        if rep.error:
            print(f"[錯誤] {rep.error}")
            return 1
        print(f"同步完成：批次 {rep.batches_synced}｜地址結果 {rep.results_synced}｜候選 {rep.candidates_synced}")
        print(f"  SQLite：{rep.sqlite_path}\n  Access：{rep.access_path}")
        return 0

    if args.parse_file:
        try:
            out = run_local_parse(settings, Path(args.parse_file), force=args.force)
        except (FileNotFoundError, ValueError) as e:
            print(f"[錯誤] {e}")
            return 1
        s = out.parse_result.summary
        print(f"解析完成：{s.source_file}（編碼 {s.encoding}）")
        print(f"  總筆數 {s.total_count}｜成功 {s.matched_count}｜多筆候選 {s.multiple_count}｜"
              f"找不到 {s.not_found_count}｜成功率 {s.success_rate}%")
        print(f"  CSV：{out.paths.csv_path}\n  JSON：{out.paths.json_path}\n  摘要：{out.paths.summary_path}")
        if settings.sqlite_enabled:
            print(f"  SQLite：{settings.sqlite_path}（batch_id={out.sqlite_batch_id}）")
        if settings.access_enabled:
            print(f"  Access：{settings.access_path}（batch_id={out.access_batch_id}）")
        for err in out.db_errors:
            print(f"  [警告] {err}")
        return 0

    if args.watch:
        interval = args.interval or settings.watch_interval
        print(f"進入輪詢模式，每 {interval} 秒執行一次（Ctrl+C 結束）")
        try:
            while True:
                print_report(run_mail_sync(settings, force=args.force))
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\n已停止輪詢。")
            return 0

    report = run_mail_sync(settings, dry_run=args.dry_run, force=args.force)
    return print_report(report)


if __name__ == "__main__":
    sys.exit(main())
