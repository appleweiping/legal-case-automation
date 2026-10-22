from __future__ import annotations

import argparse
import shutil
import sys
from email.message import EmailMessage
from importlib import resources
from pathlib import Path

from . import ocr
from .llm import PROVIDERS, load_local_env, missing_key, settings_from_env
from .models import CaseContext
from .pipeline import run_pipeline
from .rules import list_case_types

SAMPLE_CHAT = (
    "2026年5月1日 14:05 客服小林：课程不满意可以退费的，您放心报名。\n"
    "2026年5月1日 14:06 张三：那我现在付款。\n"
    "2026年5月5日 10:12 张三：老师一直没有安排，我想申请退款。\n"
    "2026年5月5日 10:40 客服小林：课程已经开通，按协议不能退款。\n"
)
SAMPLE_FILES = ["Screenshot_20260501_143012.png", "IMG_20260428_093114.jpg", "课程服务协议_扫描件.pdf"]


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # Chinese file names on a GBK Windows console
        except (AttributeError, ValueError, OSError):
            pass
    parser = argparse.ArgumentParser(prog="legalcase", description="把一个案件的原始材料整理成证据目录、时间线、缺证清单和文书初稿。")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="整理一个案件（输入为文件夹或 .eml 邮件）。")
    run.add_argument("--input", required=True, help="材料文件夹或 .eml 文件。")
    run.add_argument("--output", default="workspace", help="输出根目录（默认 workspace）。")
    run.add_argument("--case-id", default="", help="案件编号，留空则按时间生成。")
    run.add_argument("--case-type", default="consumer_fraud", choices=list_case_types())
    run.add_argument("--client-name", default="当事人")
    run.add_argument("--opponent-name", default="相对方")
    run.add_argument("--claim-goal", default="")
    run.add_argument("--agency-name", default="")
    run.add_argument("--court-name", default="")
    run.add_argument("--facts-hint", default="")
    run.add_argument("--no-ocr", action="store_true", help="不识别图片和扫描件，只生成待处理任务。")
    run.add_argument(
        "--llm",
        choices=PROVIDERS,
        default=None,
        help="用模型写证据摘要（默认 off，不上传任何内容）。也可用环境变量 LEGALCASE_LLM 设置。",
    )
    run.add_argument("--model", default=None, help="模型名，覆盖 OPENAI_MODEL / DEEPSEEK_MODEL。")

    sample = sub.add_parser("init-sample", help="生成一套虚构的示例材料。")
    sample.add_argument("--dir", default="sample_case/inbox", help="示例材料目录（默认 sample_case/inbox）。")

    args = parser.parse_args(argv)
    if args.cmd == "init-sample":
        target = Path(args.dir)
        create_sample(target)
        print(f"示例材料已生成：{target}")
        return 0

    load_local_env()  # ./.env only, never a parent directory
    try:
        llm = settings_from_env(args.llm, args.model)
    except ValueError as exc:
        parser.error(str(exc))
    key_env = missing_key(llm)
    if key_env:
        parser.error(f"--llm {llm.provider} needs {key_env}; set it in the environment or ./.env")

    use_ocr = not args.no_ocr
    print(f"OCR: {'on (RapidOCR, local)' if use_ocr and ocr.ocr_available() else 'off' if not use_ocr else 'not installed'}")
    print(f"LLM: {llm.provider if not llm.enabled else f'{llm.provider} / {llm.model}'}")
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
    case_dir = run_pipeline(Path(args.input), Path(args.output), context, llm=llm, use_ocr=use_ocr, progress=print)
    _print_result(case_dir)
    return 0


def _print_result(case_dir: Path) -> None:
    import json

    manifest = json.loads((case_dir / "case_manifest.json").read_text(encoding="utf-8"))
    analysis = manifest["analysis"]
    pending = sum(1 for item in manifest["evidence"] if item.get("pending_task"))
    print()
    print(f"evidence items : {len(manifest['evidence'])} ({pending} need manual review)")
    print(f"timeline rows  : {len(analysis['timeline'])}")
    print(f"missing (must) : {'、'.join(analysis['missing_required']) or '-'}")
    print(f"drafts         : {', '.join(sorted(p.name for p in (case_dir / '05_document_drafts').glob('*.docx')))}")
    print(f"output         : {case_dir}")


def create_sample(inbox: Path) -> None:
    """Write the fictional sample case: a chat log, two screenshots, a scanned contract and an email."""
    inbox.mkdir(parents=True, exist_ok=True)
    data = resources.files("legal_case") / "sample_data"
    for name in SAMPLE_FILES:
        with resources.as_file(data / name) as src:
            shutil.copyfile(src, inbox / name)
    chat = inbox / "聊天记录_退款沟通.txt"
    chat.write_text(SAMPLE_CHAT, encoding="utf-8")

    msg = EmailMessage()
    msg["Subject"] = "张三消费维权材料提交"
    msg["From"] = "client@example.com"
    msg["To"] = "law@example.com"
    msg["Date"] = "Thu, 21 May 2026 10:00:00 +0800"
    msg.set_content("您好，附件是我目前能找到的付款和聊天材料。商家承诺不过包退，但现在拒绝退款。")
    msg.add_attachment(chat.read_bytes(), maintype="text", subtype="plain", filename=chat.name)
    msg.set_boundary("===============8516420780710698252==")
    (inbox / "case_email.eml").write_bytes(msg.as_bytes())


if __name__ == "__main__":
    raise SystemExit(main())
