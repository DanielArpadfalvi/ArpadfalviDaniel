"""A teljes feldolgozási lánc: figyelés → állítások → ellenőrzés → vázlat → sor."""

import anthropic

from . import claims, draft, monitor, storage, verify
from .config import Settings, load_accounts
from .models import DraftRecord


def run(settings: Settings, mock: bool = False, limit: int = 3, max_claims_per_post: int = 2) -> list[DraftRecord]:
    """Végigfuttatja a pipeline-t minden figyelt fiókon. A vázlatok a
    jóváhagyási sorba kerülnek — publikálás CSAK emberi jóváhagyás után."""
    client = anthropic.Anthropic()
    seen = storage.seen_post_ids()
    created: list[DraftRecord] = []

    for account in load_accounts():
        posts = monitor.fetch_posts(settings, account, limit=limit, mock=mock)
        print(f"[{account.username}] {len(posts)} poszt")

        for post in posts:
            if post.id in seen:
                continue
            storage.mark_seen(post.id)

            extraction = claims.extract_claims(client, post)
            checkable = [c for c in extraction.claims if c.checkable]
            print(f"  - {post.id}: {len(extraction.claims)} állítás, ebből {len(checkable)} ellenőrizhető")

            for claim in checkable[:max_claims_per_post]:
                print(f"    * ellenőrzés: \"{claim.text[:80]}\"...")
                verdict = verify.verify_claim(client, post, claim)
                print(f"      ítélet: {verdict.rating.value} ({verdict.confidence} bizonyosság)")

                post_draft = draft.make_draft(client, post, verdict)
                record = DraftRecord(
                    id=storage.next_draft_id(),
                    post=post,
                    verdict=verdict,
                    draft=post_draft,
                    created_at=storage.now_iso(),
                )
                storage.add_draft(record)
                created.append(record)
                print(f"      vázlat mentve: {record.id}")

    return created
