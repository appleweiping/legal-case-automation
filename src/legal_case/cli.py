from __future__ import annotations

import argparse
from email.message import EmailMessage
from pathlib import Path

from .models import CaseContext
from .pipeline import run_pipeline
from .rules import list_case_types


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="legalcase", description="Email-first legal evidence organizer and document drafter.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="Run the case processing pipeline.")
    run.add_argument("--input", required=True, help="Input .eml file or folder.")
    run.add_argument("--output", default="workspace", help="Output workspace root.")
    run.add_argument("--case-id", default="", help="Optional case id.")
    run.add_argument("--case-type", default="consumer_fraud", choices=list_case_types())
    run.add_argument("--client-name", default="当事人")
    run.add_argument("--opponent-name", default="相对方")
    run.add_argument("--claim-goal", default="")
    run.add_argument("--agency-name", default="")
    run.add_argument("--court-name", default="")
    run.add_argument("--facts-hint", default="")

    sub.add_parser("init-sample", help="Create a realistic redacted sample case under sample_case/inbox.")

    args = parser.parse_args(argv)
    if args.cmd == "init-sample":
        create_sample(Path("sample_case/inbox"))
        print("Sample case created under sample_case/inbox")
        return

    if args.cmd == "run":
        context = CaseContext(
            case_id=args.case_id,
            case_type=args.case_type,
            client_name=args.client_name,
            opponent_name=args.opponent_name,
            claim_goal=args.claim_goal,
            agency_name=args.agency_name,
            court_name=args.court_name,
            facts_hint=args.facts_hint,
        )
        case_dir = run_pipeline(Path(args.input), Path(args.output), context)
        print(f"Case workspace generated: {case_dir}")


def create_sample(inbox: Path) -> None:
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "聊天记录_退款沟通.txt").write_text("2026年5月1日，商家客服承诺课程不满意可退费。2026年5月5日，客户申请退款，客服表示不能退款。", encoding="utf-8")
    (inbox / "付款凭证_微信支付.txt").write_text("2026年5月1日 微信支付 6800元 收款方：某某教育咨询有限公司 交易单号：TX123456", encoding="utf-8")
    (inbox / "宣传页面截图说明.txt").write_text("宣传页面称：不过包退、名师一对一指导。需补充原始截图或链接。", encoding="utf-8")
    msg = EmailMessage()
    msg["Subject"] = "张三消费维权材料提交"
    msg["From"] = "client@example.com"
    msg["To"] = "law@example.com"
    msg["Date"] = "Thu, 21 May 2026 10:00:00 +0800"
    msg.set_content("您好，附件是我目前能找到的付款和聊天材料。商家承诺不过包退但现在拒绝退款。")
    msg.add_attachment((inbox / "聊天记录_退款沟通.txt").read_bytes(), maintype="text", subtype="plain", filename="聊天记录_退款沟通.txt")
    msg.set_boundary("===============8516420780710698252==")
    (inbox / "case_email.eml").write_bytes(msg.as_bytes())


if __name__ == "__main__":
    main()
