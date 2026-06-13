# Runbook

## 本地运行

```powershell
cd D:\Project\legal-case-automation
$env:PYTHONPATH='src'
python -m legal_case.cli init-sample
python -m legal_case.cli run --input sample_case\inbox --case-type consumer_fraud --client-name 张三 --opponent-name 某某教育咨询有限公司 --case-id CASE-DEMO
```

## 输出位置

```text
workspace/cases/<case-id>_<case-type>/
  01_original_materials/
  02_ai_results/
  03_case_analysis/
  04_evidence_directory/
  05_document_drafts/
  REVIEW_CHECKLIST.md
  case_manifest.json
```

## 无依赖降级

如果未安装 `python-docx` 或 `openpyxl`：

- Word 导出会保留 Markdown。
- Excel 导出会降级为 CSV。

这保证客户电脑先能跑通流程，再逐步补依赖。

## API 模式

复制 `config/settings.example.env` 为 `.env`，填入本地 key。当前代码只在有 key 时尝试模型摘要；图片/音视频批处理将在下一阶段接入。

## 当前测试

当前环境没有安装 pytest 时可用下面的轻量测试：

```powershell
$env:PYTHONPATH='src'
python -c "import importlib.util; spec=importlib.util.spec_from_file_location('tr','tests/test_rules.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.test_classify_payment_and_chat(); m.test_missing_evidence_detects_gap(); print('test_rules passed')"
python -c "import importlib.util, tempfile; from pathlib import Path; spec=importlib.util.spec_from_file_location('tp','tests/test_pipeline.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.test_pipeline_sample(Path(tempfile.mkdtemp())); print('test_pipeline passed')"
```
