# Legal Case Automation

面向消费维权、法律咨询、民事诉讼材料整理与行政/民事文书初稿生成的本地优先工具。

当前版本先解决最核心痛点：客户材料从邮箱来、证据缺东少西、人工整理耗时。系统不承诺替代法律判断，而是把材料标准化、证据结构化、缺失证据规则化、文书模板化，供人工审核定稿。

## MVP 能力

- 从 `.eml` 邮件文件导入正文和附件，或从普通材料文件夹导入。
- 保留原始材料只读副本，按案件生成固定归档结构。
- 自动分类图片、录音、视频、聊天记录、付款凭证、合同协议、行政材料、其他材料。
- 提取 `.txt/.md/.docx/.eml` 文本；图片、音视频生成待识别任务，并预留 OpenAI 转写/视觉接口。
- 生成案件摘要、案件时间线、证据目录、缺失证据清单、客户补证话术。
- 生成四类文书初稿：民事起诉状、行政复议申请书、举报履职申请书、行政起诉状。
- 导出 Markdown、Word、Excel、JSON，保留证据到文书的可追溯关系。

## 快速开始

```powershell
cd D:\Project\legal-case-automation
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m legal_case.cli init-sample
.\.venv\Scripts\python -m legal_case.cli run --input sample_case\inbox --case-type consumer_fraud --client-name 张三 --opponent-name 某某教育咨询有限公司
```

输出目录默认在 `workspace/cases/<案件编号>_<案件类型>/`。目录名保持 ASCII，客户姓名保存在 manifest 和文书内容里。

## API Key

- `OPENAI_API_KEY`：用于图片理解、音频/视频转写、强模型文书草稿。
- `DEEPSEEK_API_KEY`：用于文本总结、争议焦点和文书草稿的备用模型。

没有 key 时，工具仍会用规则和模板跑通本地流程，但多模态理解会生成 `pending_tasks.md`，提醒人工或后续 API 补处理。

## 重要边界

- AI 只做辅助整理和草稿，不能替代律师/法律工作者最终判断。
- 不能凭空补充客户没提供的关键事实或证据。
- 原始证据不被修改；所有整理结果都写入独立目录。
- 默认不上传任何材料，只有显式配置 API 后才会调用外部模型。
