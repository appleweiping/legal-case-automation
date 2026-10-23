# legal-case-automation · 消费维权案件材料整理

[![tests](https://github.com/appleweiping/legal-case-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/appleweiping/legal-case-automation/actions/workflows/ci.yml)

把一个消费维权案件的原始材料（一个文件夹，或带附件的 `.eml` 邮件）整理成证据目录、时间线、缺证清单和文书初稿（Markdown / Word / Excel），给帮当事人整理材料的律师助理和法律志愿者用。

*English: a command-line tool that turns a folder or `.eml` of Chinese consumer-dispute materials into an evidence index, a timeline, a missing-evidence checklist and draft complaints (Markdown / Word / Excel). It runs locally; OCR and LLM summaries are optional. All output is in Chinese because the documents are Chinese legal filings.*

| 生成的民事起诉状初稿（`civil_complaint.docx`） | 生成的证据目录（`evidence_directory.xlsx`） |
|---|---|
| ![civil complaint draft](docs/img/civil_complaint_docx.png) | ![evidence directory](docs/img/evidence_directory_xlsx.png) |

两张图来自仓库里的虚构示例案件，完整输出在 [`examples/sample-output/`](examples/sample-output/)。图是把生成的 `.docx` / `.xlsx` 转成网页后截的，在 Word / Excel 里打开排版会略有不同。

## 为什么做这个

消费维权咨询里最费时间的往往不是写文书，而是整理材料：当事人发来的是付款截图、聊天记录、合同照片和几封转发邮件，文件名都是 `IMG_0412.jpg` 这种。我想要一个工具先把这一步做掉：

- 原件按类别复制归档（原文件不改动，记录 SHA-256），
- 截图和扫描件在本机做 OCR，
- 按日期抽出时间线，
- 对照案件类型列出还缺哪些证据，并生成给当事人的补证话术，
- 最后才是带"待补充"标记的文书初稿。

文书只是初稿。它不会替你判断法律关系，也不会补出材料里没有的事实，缺什么就写"待补充"。

## 安装

需要 Python 3.10+。

```bash
pip install "legal-case-automation[ocr] @ git+https://github.com/appleweiping/legal-case-automation"
```

不需要识别图片时可以去掉 `[ocr]`，只装核心依赖（python-docx、openpyxl、pypdf）。OCR 用的是 [RapidOCR](https://github.com/RapidAI/RapidOCR)（PaddleOCR 模型的 ONNX 版本），第一次运行时会从 ModelScope 下载约 31 MB 模型，之后完全离线。

## 跑一遍示例

```bash
legalcase init-sample --dir sample_case/inbox     # 生成虚构的示例材料（仓库里已有一份）
legalcase run --input sample_case/inbox --case-id CASE-DEMO \
  --client-name 张三 --opponent-name 某某教育咨询有限公司 \
  --claim-goal "退还课程费 6800 元并赔偿"
```

实际输出（Windows，已装 OCR）：

```text
OCR: on (RapidOCR, local)
LLM: off
  E001  email          eml      case_email.eml
  E002  chat           text     聊天记录_退款沟通.txt
  E003  image          ocr      IMG_20260428_093114.jpg
  E004  payment        ocr      Screenshot_20260501_143012.png
  skip  聊天记录_退款沟通.txt (duplicate of an earlier file)
  E005  contract       ocr      课程服务协议_扫描件.pdf

evidence items : 5 (0 need manual review)
timeline rows  : 8
missing (must) : 身份信息/联系方式
drafts         : administrative_complaint.docx, administrative_reconsideration.docx, civil_complaint.docx, duty_performance_application.docx
output         : workspace\cases\CASE-DEMO_consumer-fraud
```

几个值得注意的地方：

- 付款截图的文件名里没有"付款"二字，是 OCR 读到"支付成功""收款方""交易单号"后才归到付款凭证的；摘要里的金额和收款方也是从截图里读出来的。
- 邮件附件里的聊天记录和文件夹里那份内容相同，按哈希去重了。
- 课程开始日期 2026-05-10 只出现在合同扫描件里，OCR 之后进了时间线。
- 加 `--no-ocr` 再跑一次：三张图片/扫描件会变成"待人工处理"任务，付款凭证也会出现在"必须补充"里。

## 处理自己的案件

```bash
legalcase run --input path/to/materials --case-type consumer_fraud \
  --case-id CASE-2026-001 --client-name 张三 --opponent-name 某某公司 \
  --claim-goal "退款、赔偿、承担维权成本"
```

- `--input` 可以是文件夹（会递归读取，里面的 `.eml` 会拆出附件）或单个 `.eml`。
- `--case-type`：`consumer_fraud`（消费欺诈/虚假宣传）、`product_quality`（产品质量）、`administrative_inaction`（投诉举报后行政机关不履职）。不同类型对应不同的必备证据清单，见 [`rules.py`](src/legal_case/rules.py)。
- 输出写到 `workspace/cases/<案件编号>_<类型>/`；同一个编号再跑会生成 `_2`、`_3`，不会覆盖。

输出目录：

```text
00_original_email/        原始邮件
01_original_materials/    原件副本，按类别分文件夹（付款凭证/聊天记录/合同协议/图片…）
02_extracted_text/        OCR 和文本提取结果，以及 pending_tasks.md（需人工处理的材料）
03_case_analysis/         案件摘要、时间线（.md/.xlsx）、缺证清单和补证话术（.md/.docx）
04_evidence_directory/    证据目录（.md/.xlsx）
05_document_drafts/       民事起诉状、行政复议申请书、履职申请书、行政投诉材料（.md/.docx）
06_final_versions/        空目录，放人工改定后的版本
REVIEW_CHECKLIST.md       人工审核清单
case_manifest.json        全部结构化结果
```

支持的输入：`.txt` `.md` `.csv` `.json` `.docx` `.eml` 直接读文本；带文字层的 PDF 直接读，扫描版 PDF 和 `.jpg` `.png` 等图片走 OCR；录音、视频和旧版 `.doc` 只生成待处理任务。

## 可选：用大模型写证据摘要

默认不调用任何模型，案件材料里常有身份证号、手机号和银行卡号。需要时显式打开：

```bash
pip install "legal-case-automation[llm] @ git+https://github.com/appleweiping/legal-case-automation"
export OPENAI_API_KEY=...          # 或 DEEPSEEK_API_KEY
legalcase run --input ... --llm openai --model gpt-5-mini
```

- 只有传了 `--llm openai|deepseek`（或设置 `LEGALCASE_LLM`）才会发送内容，环境里有 API key 本身不会。
- 模型名用 `--model`，或 `OPENAI_MODEL` / `DEEPSEEK_MODEL`；只读取当前目录下的 `./.env`，模板见 [`config/settings.example.env`](config/settings.example.env)。
- 模型只用来写每份证据的一两句摘要。缺证判断、时间线和文书结构都是规则生成的，请求失败时退回本地摘要，错误信息不会写进文书。

## 和现有工具的区别

- **docassemble** 这类文书自动化平台是"问卷 → 拼装文书"：先回答结构化问题，再生成文书。这里反过来，从一堆没整理过的材料出发，先解决证据归档和缺证问题。两者可以叠加。
- **直接把材料丢给聊天机器人**：快，但不会保留原件和哈希，不会告诉你哪份证据支撑哪条事实，也容易把材料里没有的内容写进文书。

## 局限

- 规则只覆盖上面三类案件，关键词和缺证清单是我按常见消费纠纷写的，不是从判例里统计出来的。
- 时间线只抓带完整年月日的句子，"昨天""下周一"这类相对日期不会进去。
- OCR 对金额、单号、日期最容易认错，审核清单里专门列了逐字核对这一项。
- 生成的文书不是法律意见，提交前必须由律师或熟悉程序的人核对主体、管辖、请求金额和证据。

## 开发

```bash
git clone https://github.com/appleweiping/legal-case-automation && cd legal-case-automation
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[test,ocr]"
pytest -q
```

测试不联网：`tests/conftest.py` 会清掉 API key 等环境变量并替换 `openai` 模块。没装 `[ocr]` 时 OCR 相关测试自动跳过。示例图片由 [`scripts/make_sample_images.py`](scripts/make_sample_images.py) 画出，内容全部虚构。

## License

MIT，见 [LICENSE](LICENSE)。
