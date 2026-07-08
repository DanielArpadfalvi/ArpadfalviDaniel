"""CLI belépési pont.

Parancsok:
  fetch   — figyelt fiókok posztjainak listázása (API-hívás nélkül is, --mock)
  run     — teljes pipeline: állítás-kinyerés → ellenőrzés → vázlat a sorba
  review  — jóváhagyási sor: vázlatok megtekintése, jóváhagyás/elutasítás
  export  — jóváhagyott vázlatok carousel-képeinek renderelése az out/ mappába
  status  — a sor állapotának összefoglalója
"""

import argparse
import sys

from . import monitor, pipeline, storage
from .config import Settings, load_accounts
from .models import DraftRecord
from .render import render_carousel


def cmd_fetch(args, settings: Settings) -> None:
    for account in load_accounts():
        posts = monitor.fetch_posts(settings, account, limit=args.limit, mock=args.mock)
        print(f"\n@{account.username} ({account.name}) — {len(posts)} poszt:")
        for p in posts:
            flag = " [feldolgozva]" if p.id in storage.seen_post_ids() else ""
            print(f"  {p.id}  ♥{p.like_count}  {p.timestamp or '?'}{flag}")
            print(f"    {(p.caption or '').splitlines()[0][:100]}")


def cmd_run(args, settings: Settings) -> None:
    if not settings.anthropic_api_key:
        # az SDK ANTHROPIC_AUTH_TOKEN-t vagy `ant auth login` profilt is felvesz,
        # ezért csak figyelmeztetünk, nem állunk le
        print("Figyelem: ANTHROPIC_API_KEY nincs beállítva — az SDK más hitelesítést keres.", file=sys.stderr)
    created = pipeline.run(settings, mock=args.mock, limit=args.limit)
    print(f"\nKész. {len(created)} új vázlat került a jóváhagyási sorba.")
    if created:
        print("Következő lépés: python -m factcheck review")


def _print_draft(record: DraftRecord) -> None:
    v, d = record.verdict, record.draft
    print("=" * 72)
    print(f"[{record.id}] {record.status.upper()}  ({record.created_at})")
    print(f"Politikus: {record.post.politician_name} (@{record.post.username})")
    print(f"Eredeti poszt: {record.post.permalink or record.post.id}")
    print(f"\nÁllítás: \"{v.claim_text}\"")
    print(f"Ítélet: {v.rating.value}  |  bizonyosság: {v.confidence}")
    print(f"Összefoglaló: {v.summary}")
    print(f"\n--- Vázlat: {d.title} ---")
    for i, slide in enumerate(d.slides, 1):
        print(f"\n[dia {i}]\n{slide}")
    print(f"\n[források]\n{d.sources_text}")
    print(f"\n[caption]\n{d.caption}")
    print("=" * 72)


def cmd_review(args, settings: Settings) -> None:
    drafts = storage.load_drafts()
    pending = [d for d in drafts if d.status == "pending"]
    if not pending:
        print("Nincs jóváhagyásra váró vázlat.")
        return

    for record in pending:
        _print_draft(record)
        while True:
            choice = input("Jóváhagyod? [i]gen / [n]em / [k]ihagy / [q] kilép: ").strip().lower()
            if choice in ("i", "n", "k", "q"):
                break
        if choice == "q":
            break
        if choice == "i":
            record.status = "approved"
            print("→ jóváhagyva")
        elif choice == "n":
            record.status = "rejected"
            print("→ elutasítva")
    storage.save_drafts(drafts)
    print("\nSor mentve. Jóváhagyott vázlatok exportja: python -m factcheck export")


def cmd_export(args, settings: Settings) -> None:
    drafts = storage.load_drafts()
    approved = [d for d in drafts if d.status == "approved"]
    if not approved:
        print("Nincs exportálható (jóváhagyott) vázlat.")
        return
    for record in approved:
        out_dir = render_carousel(record)
        record.status = "exported"
        print(f"{record.id} → {out_dir}  ({len(list(out_dir.glob('slide_*.png')))} dia + caption.txt)")
    storage.save_drafts(drafts)
    print("\nA képek és a caption feltölthetők az Instagramra (kézzel vagy a Content Publishing API-val).")


def cmd_status(args, settings: Settings) -> None:
    drafts = storage.load_drafts()
    print(f"Feldolgozott posztok: {len(storage.seen_post_ids())}")
    print(f"Vázlatok összesen: {len(drafts)}")
    for status in ("pending", "approved", "rejected", "exported"):
        n = sum(1 for d in drafts if d.status == status)
        if n:
            print(f"  {status}: {n}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="factcheck", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="figyelt fiókok posztjainak listázása")
    p_run = sub.add_parser("run", help="teljes pipeline futtatása")
    for p in (p_fetch, p_run):
        p.add_argument("--mock", action="store_true", help="mock mód: sample_data/ posztok")
        p.add_argument("--limit", type=int, default=3, help="posztok száma fiókonként")
    sub.add_parser("review", help="jóváhagyási sor")
    sub.add_parser("export", help="jóváhagyott vázlatok renderelése")
    sub.add_parser("status", help="állapot")

    args = parser.parse_args()
    settings = Settings()
    {
        "fetch": cmd_fetch,
        "run": cmd_run,
        "review": cmd_review,
        "export": cmd_export,
        "status": cmd_status,
    }[args.command](args, settings)


if __name__ == "__main__":
    main()
