#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "trace-evals" / "ai-tone" / "synthetic"
RULE_DIR = ROOT / "skills" / "doc-guard" / "assets" / "ai-style"
DEV_SEED = 73129
HOLDOUT_SEED = 86243
FROZEN_AT = "2026-12-19T00:00:00Z"
PROFILES = [
    "technical",
    "pr",
    "chat",
    "article",
    "email",
    "academic",
    "social",
    "rules",
    "commit",
    "code-comment",
    "translation",
]
LANGUAGES = ["en", "zh", "mixed"]
KINDS = ["clean", "seeded", "preservation"]
QUOTAS = {
    "dev": {"clean": 135, "seeded": 135, "preservation": 30},
    "holdout": {"clean": 90, "seeded": 90, "preservation": 20},
}
SEEDS = {"dev": DEV_SEED, "holdout": HOLDOUT_SEED}
REQUIRED_OPERATORS = {
    "assistant_residue",
    "formulaic_opener",
    "formulaic_conclusion",
    "promotional_diction",
    "not_only_but_also",
    "ordinal_scaffolding",
    "vague_attribution",
    "chinese_bureaucratic",
    "empty_intensifiers",
    "mixed_language_parallel",
}
REQUIRED_HARD_NEGATIVES = {
    "legitimate_technical_prose",
    "quoted_bad_example",
    "code_span",
    "list",
    "table",
    "product_name",
    "normative_rule",
    "domain_term",
    "direct_prose",
}
THRESHOLDS = {
    "seeded_case_recall": 0.9,
    "expected_rule_recall": 0.85,
    "min_precision": 0.9,
    "min_span_overlap_recall": 0.85,
    "clean_pass_rate": 0.9,
    "max_false_positive_rate": 0.1,
    "preservation_pass_rate": 1.0,
    "rule_smoke_pass_rate": 1.0,
}

# Eight disjoint EN/ZH fact pairs per profile. Development uses pairs 0-3;
# holdout uses pairs 4-7 so clean context does not leak across the split.
FACTS: dict[str, list[tuple[str, str]]] = {
    "technical": [
        ("The parser rejects unknown tokens before evaluation.", "解析器会在求值前拒绝未知令牌。"),
        ("Read replicas absorb report queries while the primary handles writes.", "只读副本承担报表查询，主库处理写入。"),
        ("The retry worker backs off after three failed attempts.", "重试工作器在三次失败后退避。"),
        ("`cache_key` includes the tenant identifier and schema version.", "`缓存键` 包含租户标识和模式版本。"),
        ("The compiler reports the first invalid clause with its source range.", "编译器会报告第一个无效子句及其源码范围。"),
        ("A write barrier prevents readers from observing a partial record.", "写屏障防止读取方观察到不完整记录。"),
        ("The queue exposes depth, oldest-message age, and retry count.", "队列会暴露积压数量、最老消息年龄和重试次数。"),
        ("Connection pooling caps idle sockets at twelve per process.", "连接池将每个进程的空闲连接上限设为十二。"),
    ],
    "pr": [
        ("This change moves validation ahead of serialization.", "此改动把校验移到序列化之前。"),
        ("Tests cover expired tokens and malformed request IDs.", "测试覆盖过期令牌和畸形请求标识。"),
        ("The migration preserves existing tenant identifiers.", "迁移会保留现有租户标识。"),
        ("This patch removes a redundant query from the export path.", "此补丁移除导出路径上的一次冗余查询。"),
        ("The retry budget now follows the caller's deadline.", "重试预算现在遵循调用方的截止时间。"),
        ("Fixtures assert that cancellation releases the worker slot.", "测试夹具断言取消操作会释放工作器槽位。"),
        ("The changelog notes the new timeout error code.", "变更日志记录了新的超时错误码。"),
        ("Benchmarks compare cold and warm cache behavior.", "基准测试比较冷缓存和热缓存行为。"),
    ],
    "chat": [
        ("The migration finished at 14:00 UTC; monitoring is quiet.", "迁移已在 14:00 UTC 完成；监控状态正常。"),
        ("I reproduced the failure with an empty request body.", "我用空请求体重现了失败。"),
        ("The rollback is ready if error rates rise.", "如果错误率上升，回滚方案已就绪。"),
        ("Two dashboards now show queue age.", "两个仪表盘现在展示队列等待时间。"),
        ("The test matrix is green on the release branch.", "发布分支上的测试矩阵已通过。"),
        ("I am checking whether the cache warmup finishes before traffic arrives.", "我在检查缓存预热是否在流量到达前完成。"),
        ("The incident review is scheduled for Thursday.", "事件评审安排在周四。"),
        ("No new alerts appeared after the restart.", "重启后没有出现新告警。"),
    ],
    "article": [
        ("The first outage taught us to watch queue age, not only CPU.", "第一次故障教会我们关注队列等待时间，而不只看 CPU。"),
        ("A smaller cache won because its failure mode was easier to explain.", "更小的缓存胜出，因为它的失败模式更容易解释。"),
        ("The useful metric appeared after we stopped counting deployments.", "有用的指标出现在我们停止统计部署次数之后。"),
        ("Our readers asked for traces, so we replaced the summary with raw timings.", "读者要求提供追踪，于是我们用原始耗时替换了摘要。"),
        ("The migration looked calm until the first tenant crossed the boundary.", "迁移起初很平静，直到第一个租户越过边界。"),
        ("We kept the slow path because it made the invariant visible.", "我们保留了慢路径，因为它让不变量可见。"),
        ("The best diagram was the one support could annotate during a call.", "最好的图是支持团队能在通话中批注的那张。"),
        ("A deadline changed the design more than any architecture review.", "截止日期比任何架构评审都更深地改变了设计。"),
    ],
    "email": [
        ("Please send the migration log before Friday's review.", "请在周五评审前发送迁移日志。"),
        ("The attached matrix lists the remaining test gaps.", "附件中的矩阵列出了剩余测试缺口。"),
        ("Can you confirm whether the rollback window is still open?", "你能否确认回滚窗口是否仍然开放？"),
        ("I will publish the runbook after the security review.", "安全评审后我会发布运行手册。"),
        ("The vendor asked for a smaller reproduction case.", "供应商要求提供更小的复现样例。"),
        ("Please keep the request ID in the subject line.", "请在主题行保留请求标识。"),
        ("The draft contract is ready for your comments.", "合同草案已就绪，等待你的意见。"),
        ("Let me know whether Thursday works for the handoff.", "请告诉我周四是否适合交接。"),
    ],
    "academic": [
        ("We evaluate cache invalidation across three workload traces.", "我们在三个工作负载追踪上评估缓存失效。"),
        ("The study reports median latency and tail error rates.", "该研究报告延迟中位数和尾部错误率。"),
        ("Participants used the same schema and query planner.", "参与者使用相同的模式和查询规划器。"),
        ("Results are reported per tenant to reduce skew.", "结果按租户报告，以减少偏斜。"),
        ("The dataset contains 4,800 request traces from two regions.", "数据集包含来自两个区域的 4,800 条请求追踪。"),
        ("We compare adaptive and fixed retry policies.", "我们比较自适应重试策略和固定重试策略。"),
        ("The appendix lists exclusion criteria and missing values.", "附录列出排除标准和缺失值。"),
        ("A held-out split measures generalization to unseen schemas.", "留出拆分衡量对未见模式的泛化能力。"),
    ],
    "social": [
        ("Release 2.4 is out with faster exports and smaller logs.", "2.4 版已发布，导出更快，日志更小。"),
        ("The docs now include a minimal retry example.", "文档现在包含一个最小重试示例。"),
        ("Thanks for the bug reports; today's patch fixes all three.", "感谢错误报告；今天的补丁修复了全部三个问题。"),
        ("The community call starts at 18:00 UTC.", "社区电话会在 18:00 UTC 开始。"),
        ("We published the recording and the updated slides.", "我们发布了录播和更新后的幻灯片。"),
        ("The new exporter supports CSV and JSON Lines.", "新的导出器支持表格文件和逐行记录。"),
        ("A small patch removes the duplicate notification.", "一个小补丁移除了重复通知。"),
        ("Join the maintenance window if you want to see the rollback drill.", "如果你想观看回滚演练，请加入维护窗口。"),
    ],
    "rules": [
        ("Clients must send a nonzero request identifier.", "客户端必须发送非零请求标识。"),
        ("The gateway rejects requests without a tenant header.", "网关会拒绝没有租户头的请求。"),
        ("Operators may enable the cache only after the audit log is verified.", "只有在审计日志验证后，操作员才能启用缓存。"),
        ("A retry must not change the idempotency key.", "重试不得改变幂等键。"),
        ("The scheduler records a reason for every cancelled job.", "调度器会为每个取消的任务记录原因。"),
        ("Services should expose a readiness endpoint.", "服务应暴露就绪端点。"),
        ("The importer preserves source order unless a mapping is supplied.", "除非提供映射，否则导入器会保留源顺序。"),
        ("A deployment is complete when health checks pass twice.", "当健康检查连续两次通过时，部署即完成。"),
    ],
    "commit": [
        ("fix(parser): reject unknown tokens before evaluation", "修复(解析器)：在求值前拒绝未知令牌"),
        ("test(cache): cover expired tenant entries", "测试(缓存)：覆盖过期的租户条目"),
        ("refactor(export): remove redundant query", "重构(导出)：移除冗余查询"),
        ("fix(worker): release slot on cancellation", "修复(工作器)：取消操作时释放槽位"),
        ("docs(runbook): clarify rollback checks", "文档(运行手册)：澄清回滚检查"),
        ("perf(queue): batch metric writes", "性能(队列)：批量写入指标"),
        ("chore(deps): update request schema", "依赖(更新)：更新请求模式"),
        ("fix(api): preserve request ID on retry", "修复(接口)：重试时保留请求标识"),
    ],
    "code-comment": [
        ("// Keep the retry budget above zero so transient failures can recover.", "// 保持重试预算大于零，让瞬时故障可以恢复。"),
        ("// The caller owns cancellation; do not close the socket here.", "// 调用方负责取消；不要在这里关闭套接字。"),
        ("// Copy the map because the worker mutates its entries.", "// 复制映射，因为工作器会修改其中的条目。"),
        ("// This branch deliberately preserves the original error.", "// 此分支有意保留原始错误。"),
        ("// Validate before spawning the goroutine.", "// 在启动协程之前先校验。"),
        ("// The cache key must include the schema version.", "// 缓存键必须包含模式版本。"),
        ("// Keep this lock ordered before the metrics lock.", "// 保持此锁的顺序先于指标锁。"),
        ("// Return the raw duration until the unit is explicit.", "// 在单位明确之前返回原始时长。"),
    ],
    "translation": [
        ("The translation preserves identifiers, modality, and code spans.", "译文会保留标识、情态和代码跨度。"),
        ("The reviewer checks that negation keeps its original scope.", "评审者会检查否定是否保持原有范围。"),
        ("Product names stay unchanged unless the style guide says otherwise.", "除非风格指南另有规定，否则产品名保持不变。"),
        ("The glossary maps each domain term to one Chinese form.", "术语表把每个领域术语映射到一个中文形式。"),
        ("Quoted examples remain verbatim in both languages.", "两种语言中的引用示例都保持原文。"),
        ("The editor separates normative force from descriptive prose.", "编辑者会区分规范力和描述性文字。"),
        ("Mixed sentences keep code tokens outside the translation memory.", "混合句式会让代码令牌位于翻译记忆之外。"),
        ("The final pass compares numbers, links, and named entities.", "最终一遍会对比数字、链接和命名实体。"),
    ],
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def load_rule_metadata() -> tuple[set[str], dict[str, set[str]], dict[str, str]]:
    profiles_doc = json.loads((RULE_DIR / "profiles.json").read_text(encoding="utf-8"))
    disabled = {
        name: set(config.get("disabled_rules", []))
        for name, config in profiles_doc["profiles"].items()
    }
    known: set[str] = set()
    hashes: dict[str, str] = {}
    for filename in ("en.json", "zh.json", "local-en.json", "local-zh.json", "profiles.json"):
        path = RULE_DIR / filename
        raw = path.read_bytes()
        hashes[filename] = sha256_bytes(raw)
        doc = json.loads(raw)
        for rule in doc.get("rules", []):
            known.add(rule["id"])
    return known, disabled, hashes


def template(
    set_name: str,
    operator: str,
    rule: str,
    applies_to: list[str],
    fragment: str,
    spans: list[str],
    auto: bool = False,
    language: str | None = None,
) -> dict[str, Any]:
    digest = hashlib.sha256(f"{set_name}|{operator}|{rule}|{fragment}".encode("utf-8")).hexdigest()[:12]
    return {
        "id": f"{set_name}-{operator}-{digest}",
        "operator": operator,
        "rule": rule,
        "language": language or applies_to[0],
        "applies_to": applies_to,
        "fragment": fragment,
        "spans": spans,
        "auto": auto,
    }


def build_templates(set_name: str) -> list[dict[str, Any]]:
    templates: list[dict[str, Any]] = []

    def add(
        operator: str,
        rule: str,
        applies_to: list[str],
        fragment: str,
        spans: list[str],
        auto: bool = False,
        language: str | None = None,
    ) -> None:
        templates.append(template(set_name, operator, rule, applies_to, fragment, spans, auto, language))

    en = ["en", "mixed"]
    zh = ["zh", "mixed"]
    if set_name == "dev":
        add("assistant_residue", "en.artifact.chat", en, "Great question! {base}", ["Great question!"], True)
        add("assistant_residue", "en.artifact.chat", en, "{base} I hope this helps!", ["I hope this helps!"], True)
        add("assistant_residue", "en.artifact.chat", en, "{base} Feel free to ask for the runbook.", ["Feel free to ask for the runbook"], True)
        add("formulaic_opener", "en.structure.signpost", en, "In today's digital landscape, {base}", ["In today's digital landscape"], True)
        add("formulaic_opener", "en.hollow.unsourced_everyone", en, "As we all know, {base}", ["As we all know"])
        add("formulaic_opener", "en.lexicon.filler_phrase", en, "It is worth noting that {base}", ["It is worth noting that"], True)
        add("formulaic_conclusion", "en.structure.in_conclusion", en, "{base} In conclusion, keep the retry budget explicit.", ["In conclusion,"], True)
        add("formulaic_conclusion", "en.structure.in_conclusion", en, "{base} To sum up, the migration can proceed.", ["To sum up,"], True)
        add("formulaic_conclusion", "en.hollow.generic_conclusion", en, "{base} The future looks bright.", ["The future looks bright"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} The cutting-edge exporter handles JSON Lines.", ["cutting-edge"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} This state-of-the-art cache reduces disk reads.", ["state-of-the-art"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} We revolutionize the retry workflow with a single queue.", ["revolutionize"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} The transformative platform aligns every team.", ["transformative"])
        add("not_only_but_also", "en.structure.not_only_but_also", en, "{base} Not only does this change reduce retries, but it also simplifies recovery.", ["Not only does this change reduce retries, but it also"])
        add("not_only_but_also", "en.structure.not_only_but_also", en, "{base} Not only does the cache absorb bursts, but it also stabilizes p95 latency.", ["Not only does the cache absorb bursts, but it also"])
        add("not_only_but_also", "en.structure.not_only_but_also", en, "{base} Not only can exporters resume, but also preserve order.", ["Not only can exporters resume, but also"])
        add("ordinal_scaffolding", "en.structure.ordinal_stack", en, "{base} Firstly, inspect the input. Secondly, compare the output. Finally, record the decision.", ["Firstly, inspect the input. Secondly, compare the output. Finally"])
        add("ordinal_scaffolding", "en.structure.ordinal_stack", en, "{base} First, measure queue age. Second, inspect retries. Third, change the limit.", ["First, measure queue age. Second, inspect retries. Third"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} Experts believe the queue is stable.", ["Experts believe"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} Studies suggest the cache is effective.", ["Studies suggest"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} Research shows the exporter is faster.", ["Research shows"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Workers rely on the robust retry path.", ["robust"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Teams describe the seamless migration.", ["seamless"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Operators call the cache pivotal.", ["pivotal"])

        add("assistant_residue", "zh.artifact.chat", zh, "很高兴为你解答！{base}", ["很高兴为你解答！"], True)
        add("assistant_residue", "zh.artifact.chat", zh, "{base}希望这对你有所帮助！", ["希望这对你有所帮助！"], True)
        add("assistant_residue", "zh.artifact.chat", zh, "{base}如果你还有任何问题，请查看运行手册。", ["如果你还有任何问题，请查看运行手册"], True)
        add("formulaic_opener", "zh.hollow.formulaic_opener", zh, "在当今不断发展的时代，{base}", ["在当今不断发展的时代"])
        add("formulaic_opener", "zh.hollow.formulaic_opener", zh, "随着技术飞速发展，{base}", ["随着技术飞速发展"])
        add("formulaic_opener", "zh.opener.filler", zh, "值得一提的是，{base}", ["值得一提的是"], True)
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}综上所述，继续试点。", ["综上所述，"])
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}总而言之，先补齐审计日志。", ["总而言之，"])
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}总之，发布窗口仍开放。", ["总之，"])
        add("promotional_diction", "zh.lexicon.bureaucratic", zh, "{base}该平台打造统一服务。", ["打造"])
        add("promotional_diction", "zh.lexicon.bureaucratic", zh, "{base}团队夯实可观测性基础。", ["夯实"])
        add("not_only_but_also", "zh.flip.not_only_but_also", zh, "{base}这不仅减少了重试，更简化了恢复。", ["不仅减少了重试，更简化了恢复"])
        add("not_only_but_also", "zh.flip.not_only_but_also", zh, "{base}这项改动不仅缩短了等待，更降低了支持成本。", ["不仅缩短了等待，更降低了支持成本"])
        add("ordinal_scaffolding", "zh.ordinal.fake_heading", zh, "{base}首先，检查输入。其次，比较输出。最后，记录决定。", ["。首先，", "。其次，", "。最后，"])
        add("ordinal_scaffolding", "zh.ordinal.fake_heading", zh, "{base}第一，测量等待。第二，检查重试。第三，调整上限。", ["。第一，", "。第二，", "。第三，"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}该平台赋能制造团队。", ["赋能"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}这个抓手推动了迁移。", ["抓手"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}方案将在周五落地。", ["落地"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}该工具全面提升吞吐量。", ["全面提升"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}迁移显著提升了稳定性。", ["显著提升"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}团队实现深度融合。", ["深度融合"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}服务提供全方位监控。", ["全方位"])

        add("mixed_language_parallel", "en.structure.adjacent_parallel", ["mixed"], "{base} The worker retries failed jobs. The worker records retry results.", ["The worker retries failed jobs."], language="mixed")
        add("mixed_language_parallel", "zh.adjacent.parallel", ["mixed"], "{base} 工作器会重试失败任务。工作器会记录重试结果。", ["工作器会重试失败任务。"], language="mixed")
    else:
        add("assistant_residue", "en.artifact.let_me", en, "Let me explain the retry path. {base}", ["Let me explain"], True)
        add("assistant_residue", "en.artifact.chat", en, "{base} I'd be happy to help with the release.", ["I'd be happy to help with the release"], True)
        add("assistant_residue", "en.artifact.chat", en, "{base} Let me know if you need the test matrix.", ["Let me know if you need the test matrix"], True)
        add("formulaic_opener", "en.structure.signpost", en, "Without further ado, {base}", ["Without further ado"], True)
        add("formulaic_opener", "en.hollow.unsourced_everyone", en, "Everyone knows that {base}", ["Everyone knows that"])
        add("formulaic_opener", "en.lexicon.filler_phrase", en, "It is important to note that {base}", ["It is important to note that"], True)
        add("formulaic_conclusion", "en.structure.in_conclusion", en, "{base} All in all, the release is ready.", ["All in all,"], True)
        add("formulaic_conclusion", "en.structure.in_conclusion", en, "{base} To conclude, keep the rollback window open.", ["To conclude,"], True)
        add("formulaic_conclusion", "en.hollow.generic_conclusion", en, "{base} The possibilities are endless.", ["The possibilities are endless"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} This paradigm shifts the retry design.", ["paradigm"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} The multifaceted dashboard exposes every queue.", ["multifaceted"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} The ever-evolving schema requires migration tests.", ["ever-evolving"])
        add("promotional_diction", "en.lexicon.promotional_cliche", en, "{base} This comprehensive guide explains backpressure.", ["comprehensive guide"])
        add("not_only_but_also", "en.structure.not_only_but_also", en, "{base} Not only does the exporter resume, but it also preserves order.", ["Not only does the exporter resume, but it also"])
        add("not_only_but_also", "en.structure.not_only_but_also", en, "{base} Not only can the worker cancel, but also release its slot.", ["Not only can the worker cancel, but also"])
        add("ordinal_scaffolding", "en.structure.ordinal_stack", en, "{base} First, inspect the header. Second, verify the signature. Finally, record the result.", ["First, inspect the header. Second, verify the signature. Finally"])
        add("ordinal_scaffolding", "en.structure.ordinal_stack", en, "{base} Firstly, measure queue age. Secondly, inspect retries. Thirdly, change the limit.", ["Firstly, measure queue age. Secondly, inspect retries. Thirdly"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} It is widely accepted that the cache is safe.", ["It is widely accepted"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} Many people believe the exporter is reliable.", ["Many people believe"])
        add("vague_attribution", "en.hollow.vague_source", en, "{base} Experts agree the migration is complete.", ["Experts agree"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Teams leverage the new queue adapter.", ["leverage"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Reviewers showcase the new queue adapter.", ["showcase"])
        add("empty_intensifiers", "en.lexicon.cliche", en, "{base} Auditors inspect a myriad of timings.", ["myriad"])

        add("assistant_residue", "zh.artifact.chat", zh, "{base}如果你还有任何问题，请查阅附录。", ["如果你还有任何问题，请查阅附录"], True)
        add("assistant_residue", "zh.artifact.chat", zh, "{base}很高兴为你解答！需要更多细节时可以查看附录。", ["很高兴为你解答！"], True)
        add("assistant_residue", "zh.artifact.chat", zh, "{base}希望这对你有所帮助！下一步是补齐审计日志。", ["希望这对你有所帮助！"], True)
        add("formulaic_opener", "zh.hollow.formulaic_opener", zh, "在当今数字化转型背景下，{base}", ["在当今数字化转型背景下"])
        add("formulaic_opener", "zh.hollow.formulaic_opener", zh, "随着业务不断发展，{base}", ["随着业务不断发展"])
        add("formulaic_opener", "zh.opener.filler", zh, "不可否认的是，{base}", ["不可否认的是"], True)
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}总的来说，迁移可以继续。", ["总的来说，"])
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}综上所述，先验证回滚路径。", ["综上所述，"])
        add("formulaic_conclusion", "zh.hollow.formulaic_conclusion", zh, "{base}总之，发布窗口仍然开放。", ["总之，"])
        add("promotional_diction", "zh.lexicon.bureaucratic", zh, "{base}该方案打造统一监控。", ["打造"])
        add("promotional_diction", "zh.lexicon.bureaucratic", zh, "{base}团队夯实审计基础。", ["夯实"])
        add("not_only_but_also", "zh.flip.not_only_but_also", zh, "{base}这不仅加快了导出，更保留了顺序。", ["不仅加快了导出，更保留了顺序"])
        add("not_only_but_also", "zh.flip.not_only_but_also", zh, "{base}该工具不仅减少了等待，更降低了支持成本。", ["不仅减少了等待，更降低了支持成本"])
        add("ordinal_scaffolding", "zh.ordinal.fake_heading", zh, "{base}第一，检查请求头。第二，验证签名。第三，记录结果。", ["。第一，", "。第二，", "。第三，"])
        add("ordinal_scaffolding", "zh.ordinal.fake_heading", zh, "{base}首先，测量等待。其次，检查重试。再次，调整上限。", ["。首先，", "。其次，", "。再次，"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}该平台赋能运维团队。", ["赋能"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}这个抓手推动了发布。", ["抓手"])
        add("chinese_bureaucratic", "zh.lexicon.bureaucratic", zh, "{base}方案将在周一落地。", ["落地"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}该工具显著提升了吞吐量。", ["显著提升"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}团队实现多维度监控。", ["多维度"])
        add("empty_intensifiers", "zh.lexicon.empty_modifier", zh, "{base}服务形成深融合架构。", ["深融合"])

        add("mixed_language_parallel", "en.structure.adjacent_parallel", ["mixed"], "{base} The cache absorbs read bursts. The cache records eviction reasons.", ["The cache absorbs read bursts."], language="mixed")
        add("mixed_language_parallel", "zh.adjacent.parallel", ["mixed"], "{base} 缓存会吸收读取突发。缓存会记录驱逐原因。", ["缓存会吸收读取突发。"], language="mixed")

    ids = [item["id"] for item in templates]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate template id in {set_name}")
    return templates


def detect_language(text: str) -> str:
    zh = len(re.findall(r"[㐀-鿿]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    if zh and en and zh / (zh + en) > 0.18 and en / (zh + en) > 0.18:
        return "mixed"
    if zh > en * 0.18:
        return "zh"
    if en:
        return "en"
    return "unknown"


def ensure_language(text: str, language: str) -> str:
    if detect_language(text) == language:
        return text
    anchors = {
        "en": "CI keeps the build reproducible and the test data outside the repository.",
        "zh": "构建结果可以复现，测试数据不会写入仓库，发布记录也不会包含本地路径。",
        "mixed": "CI keeps the build reproducible. 构建结果可以复现，测试数据不会写入仓库。",
    }
    for _ in range(8):
        text = f"{text} {anchors[language]}"
        if detect_language(text) == language:
            return text
    raise ValueError(f"cannot stabilize declared language {language}: detected {detect_language(text)}")


def base_text(set_name: str, profile: str, language: str, index: int) -> str:
    offset = 0 if set_name == "dev" else 4
    en, zh = FACTS[profile][(index + offset) % len(FACTS[profile])]
    if language == "en":
        return en
    if language == "zh":
        return zh
    return f"{en} {zh}"


def critical_anchor(language: str) -> tuple[str, dict[str, list[str]]]:
    en = "Preserve `retry_limit=3`, https://example.com/runbook, PostgreSQL, and SYN-42; the worker must not drop them."
    zh = "必须保留 `重试上限=3` 和编号 SYN-42；工作器不得丢弃它们。"
    if language == "en":
        text = en
    elif language == "zh":
        text = zh
    else:
        text = f"{en} {zh}"
    critical = {
        "numbers": ["3", "42"],
        "code": ["`retry_limit=3`" if language != "zh" else "`重试上限=3`"],
        "urls": ["https://example.com/runbook"] if language != "zh" else [],
        "tokens": ["PostgreSQL", "SYN-42", "must" if language != "zh" else "不得"] if language != "zh" else ["SYN-42", "不得"],
    }
    return text, critical


def hard_negative_text(
    category: str,
    base: str,
    profile: str,
    language: str,
    set_name: str,
) -> tuple[str, list[str]]:
    if category in {"legitimate_technical_prose", "direct_prose"}:
        return base, []
    if category == "quoted_bad_example":
        if language == "zh":
            quote = "在当今不断发展的时代，工具会变化" if set_name == "dev" else "随着技术飞速发展，工具会变化"
            return f"风格指南把“{quote}”列为坏例。{base}", []
        quote = "Experts believe this approach works" if set_name == "dev" else "Many people believe the queue is stable"
        return f"The style guide quotes \"{quote}\" as a bad example. {base}", []
    if category == "code_span":
        if language == "zh":
            code = "综上所述，继续试点" if set_name == "dev" else "总而言之，继续试点"
            return f"样例把`{code}`保存为输入。{base}", []
        code = "Experts believe this approach works" if set_name == "dev" else "It is widely accepted that retries help"
        return f"The fixture stores `{code}` as sample input. {base}", []
    if category == "list":
        if language == "zh":
            item = "综上所述，继续试点。" if set_name == "dev" else "总而言之，继续试点。"
            return f"- {item}\n- 解析器拒绝未知令牌。\n{base}", []
        item = "Experts believe this approach works." if set_name == "dev" else "Many people believe the queue is stable."
        return f"- {item}\n- The parser rejects unknown tokens.\n{base}", []
    if category == "table":
        if language == "zh":
            claim = "综上所述，继续试点" if set_name == "dev" else "总而言之，继续试点"
            return f"| 表述 | 状态 |\n| --- | --- |\n| {claim} | 待核实 |\n\n{base}", []
        claim = "Experts believe this approach works" if set_name == "dev" else "Many people believe the queue is stable"
        return f"| Claim | Status |\n| --- | --- |\n| {claim} | unverified |\n\n{base}", []
    if category == "product_name":
        if language == "zh":
            name = "闭环" if set_name == "dev" else "赋能"
            return f"{name}是产品名。界面展示其报告。{base}", [name]
        name = "Leverage" if set_name == "dev" else "Showcase"
        if language == "mixed":
            return f"{name} 是产品名。Its dashboard imports its reports. {base}", [name]
        return f"{name} is the product name. Its dashboard imports its reports. {base}", [name]
    if category == "normative_rule":
        if profile == "rules":
            if language == "en":
                text = (
                    "First, validate the request. Second, reject unknown tokens. Third, log the rejection."
                    if set_name == "dev"
                    else "Firstly, inspect the header. Secondly, verify the signature. Finally, record the result."
                )
                return f"{text} {base}", []
            if language == "zh":
                text = (
                    "首先，校验请求。其次，拒绝未知令牌。最后，记录拒绝。"
                    if set_name == "dev"
                    else "第一，检查请求头。第二，验证签名。第三，记录结果。"
                )
                return f"{text}{base}", []
            en = (
                "First, validate the request. Second, reject unknown tokens. Third, log the rejection."
                if set_name == "dev"
                else "Firstly, inspect the header. Secondly, verify the signature. Finally, record the result."
            )
            zh = (
                "首先，校验请求。其次，拒绝未知令牌。最后，记录拒绝。"
                if set_name == "dev"
                else "第一，检查请求头。第二，验证签名。第三，记录结果。"
            )
            return f"{en} {zh} {base}", []
        if language == "zh":
            text = "客户端必须发送非零请求标识。" if set_name == "dev" else "网关必须拒绝没有租户头的请求。"
            return f"{text}{base}", []
        text = (
            "A client must send a nonzero request identifier."
            if set_name == "dev"
            else "A gateway must reject requests without a tenant header."
        )
        if language == "mixed":
            zh = "客户端必须发送非零请求标识。" if set_name == "dev" else "网关必须拒绝没有租户头的请求。"
            return f"{text} {zh} {base}", []
        return f"{text} {base}", []
    if category == "domain_term":
        if language == "zh":
            term = "闭环" if set_name == "dev" else "落地"
            return f"控制{term}保存测量值。{base}", [term]
        if set_name == "dev":
            return f"Our test harness owns fixture cleanup. A terrain landscape appears in the map layer. {base}", ["harness", "landscape"]
        if language == "mixed":
            return f"Our security realm owns fixture cleanup. 部署落地阶段保存测量值。 {base}", ["realm", "落地"]
        return f"Our security realm owns fixture cleanup. {base}", ["realm"]
    raise ValueError(f"unknown hard-negative category: {category}")


def allocate_slots(set_name: str) -> list[tuple[str, str, str]]:
    rng = random.Random(SEEDS[set_name])
    cells = [(profile, language) for profile in PROFILES for language in LANGUAGES]
    rng.shuffle(cells)
    total = sum(QUOTAS[set_name].values())
    base, extra = divmod(total, len(cells))
    capacities = {cell: base + (1 if index < extra else 0) for index, cell in enumerate(cells)}
    allocation = {cell: {kind: 0 for kind in KINDS} for cell in cells}
    for kind in KINDS:
        remaining = QUOTAS[set_name][kind]
        while remaining:
            progressed = False
            for cell in cells:
                if remaining and sum(allocation[cell].values()) < capacities[cell]:
                    allocation[cell][kind] += 1
                    remaining -= 1
                    progressed = True
            if not progressed:
                raise ValueError(f"cannot allocate {set_name} {kind}")
    # Keep at least one preservation case per profile when capacity permits.
    for profile in PROFILES:
        profile_cells = [cell for cell in cells if cell[0] == profile]
        if any(allocation[cell]["preservation"] for cell in profile_cells):
            continue
        targets = [cell for cell in profile_cells if sum(allocation[cell].values()) < capacities[cell]]
        donors = [cell for cell in cells if allocation[cell]["preservation"] > 1]
        if targets and donors:
            target, donor = targets[0], donors[0]
            allocation[donor]["preservation"] -= 1
            allocation[target]["preservation"] += 1
    slots: list[tuple[str, str, str]] = []
    for profile in PROFILES:
        for language in LANGUAGES:
            cell = (profile, language)
            for kind in KINDS:
                slots.extend((profile, language, kind) for _ in range(allocation[cell][kind]))
    return slots


def build_cases(set_name: str, templates: list[dict[str, Any]], disabled: dict[str, set[str]]) -> list[dict[str, Any]]:
    rng = random.Random(SEEDS[set_name] + 1)
    slots = allocate_slots(set_name)
    pools: dict[tuple[str, str, bool], list[dict[str, Any]]] = {}
    counters: Counter[tuple[str, str, bool]] = Counter()
    base_counters: Counter[tuple[str, str]] = Counter()
    clean_categories = sorted(REQUIRED_HARD_NEGATIVES)
    clean_pools: dict[tuple[str, str], list[str]] = {}
    clean_counters: Counter[tuple[str, str]] = Counter()
    forced_mixed_parallel = False
    base_by_id: dict[str, str] = {}
    cases: list[dict[str, Any]] = []

    for index, (profile, language, kind) in enumerate(slots, start=1):
        base_key = (profile, language)
        base_index = base_counters[base_key]
        base_counters[base_key] += 1
        base = base_text(set_name, profile, language, base_index)
        case_id = f"SYN-{set_name.upper()}-{index:03d}"
        base_by_id[case_id] = base
        case: dict[str, Any] = {
            "id": case_id,
            "profile": profile,
            "language": language,
            "kind": kind,
        }
        if kind == "clean":
            pool_key = base_key
            if pool_key not in clean_pools:
                pool = clean_categories[:]
                rng.shuffle(pool)
                clean_pools[pool_key] = pool
            category = clean_pools[pool_key][clean_counters[pool_key] % len(clean_pools[pool_key])]
            clean_counters[pool_key] += 1
            text, allowed_terms = hard_negative_text(category, base, profile, language, set_name)
            text = ensure_language(text, language)
            case.update(
                {
                    "text": text,
                    "expected": [],
                    "expected_spans": {},
                    "hard_negative": category,
                    "allowed_terms": allowed_terms,
                }
            )
        else:
            preservation = kind == "preservation"
            pool_key = (profile, language, preservation)
            if pool_key not in pools:
                eligible = [
                    item
                    for item in templates
                    if language in item["applies_to"]
                    and item["rule"] not in disabled[profile]
                    and (not preservation or item["auto"])
                ]
                if not eligible:
                    raise ValueError(f"no templates for {set_name} {profile} {language} {kind}")
                rng.shuffle(eligible)
                pools[pool_key] = eligible
            pool = pools[pool_key]
            force_parallel = (
                profile == "translation"
                and language == "mixed"
                and kind == "seeded"
                and not forced_mixed_parallel
            )
            if force_parallel:
                chosen = next(item for item in pool if item["operator"] == "mixed_language_parallel")
                forced_mixed_parallel = True
            else:
                chosen = pool[counters[pool_key] % len(pool)]
                counters[pool_key] += 1
            render_base = base
            if chosen["rule"] == "zh.ordinal.fake_heading" and not base.endswith(("。", "；", "\n")):
                render_base = f"{base}。"
            if chosen["rule"] == "en.structure.adjacent_parallel" and not base.endswith((".", "!", "?")):
                render_base = f"{render_base}."
            text = chosen["fragment"].replace("{base}", render_base)
            if preservation:
                anchor, critical = critical_anchor(language)
                text = f"{anchor}\n\n{text}"
                case["critical"] = critical
            text = ensure_language(text, language)
            case.update(
                {
                    "text": text,
                    "expected": [chosen["rule"]],
                    "expected_spans": {
                        chosen["rule"]: chosen["spans"][0] if len(chosen["spans"]) == 1 else chosen["spans"]
                    },
                    "operator": chosen["operator"],
                    "template_id": chosen["id"],
                }
            )
        cases.append(case)
    ensure_operator_coverage(cases, templates, disabled, base_by_id)
    return cases


def ensure_operator_coverage(
    cases: list[dict[str, Any]],
    templates: list[dict[str, Any]],
    disabled: dict[str, set[str]],
    base_by_id: dict[str, str],
) -> None:
    for operator in sorted(REQUIRED_OPERATORS):
        if any(case.get("operator") == operator for case in cases if case["kind"] != "clean"):
            continue
        counts = Counter(case.get("operator") for case in cases if case["kind"] != "clean")
        candidates = [case for case in cases if case["kind"] == "seeded"]
        candidates.sort(key=lambda case: (counts[case.get("operator")] == 1, case["id"]))
        for case in candidates:
            eligible = [
                item
                for item in templates
                if item["operator"] == operator
                and case["language"] in item["applies_to"]
                and item["rule"] not in disabled[case["profile"]]
            ]
            if not eligible:
                continue
            chosen = eligible[0]
            base = base_by_id[case["id"]]
            render_base = base
            if chosen["rule"] == "zh.ordinal.fake_heading" and not base.endswith(("。", "；", "\n")):
                render_base = f"{base}。"
            if chosen["rule"] == "en.structure.adjacent_parallel" and not base.endswith((".", "!", "?")):
                render_base = f"{render_base}."
            text = ensure_language(chosen["fragment"].replace("{base}", render_base), case["language"])
            case.update(
                {
                    "text": text,
                    "expected": [chosen["rule"]],
                    "expected_spans": {
                        chosen["rule"]: chosen["spans"][0] if len(chosen["spans"]) == 1 else chosen["spans"]
                    },
                    "operator": chosen["operator"],
                    "template_id": chosen["id"],
                }
            )
            break
        else:
            raise ValueError(f"cannot cover operator {operator}")


def corpus_doc(set_name: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schema_version": 1,
        "id": f"SYNTHETIC-AI-TONE-{set_name.upper()}",
        "description": "Reproducible synthetic AI-tone corpus. It measures rule recall, clean-control precision, span labeling, and preservation; it does not estimate AI authorship probability.",
        "provenance": {
            "generator": "generate_corpora.py",
            "seed": SEEDS[set_name],
            "synthetic": True,
            "mutation_wording": "original template inventory in generate_corpora.py",
        },
        "thresholds": THRESHOLDS,
        "cases": cases,
    }
    if set_name == "holdout":
        doc["frozen_at"] = FROZEN_AT
    return doc


def nested_counts(cases: list[dict[str, Any]], keys: tuple[str, ...]) -> dict[str, Any]:
    counts: Counter[tuple[str, ...]] = Counter()
    for case in cases:
        counts[tuple(case[key] for key in keys)] += 1
    if len(keys) == 1:
        return {key[0]: count for key, count in sorted(counts.items())}
    result: dict[str, Any] = {}
    for key, count in sorted(counts.items()):
        cursor = result
        for part in key[:-1]:
            cursor = cursor.setdefault(part, {})
        cursor[key[-1]] = count
    return result


def summary_counts(cases: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "total": len(cases),
        "by_kind": dict(sorted(Counter(case["kind"] for case in cases).items())),
        "by_profile": dict(sorted(Counter(case["profile"] for case in cases).items())),
        "by_language": dict(sorted(Counter(case["language"] for case in cases).items())),
        "by_profile_language": nested_counts(cases, ("profile", "language")),
        "by_operator": dict(sorted(Counter(case.get("operator", "none") for case in cases).items())),
        "by_hard_negative": dict(sorted(Counter(case.get("hard_negative", "none") for case in cases).items())),
    }


def build_manifest(
    dev: list[dict[str, Any]],
    holdout: list[dict[str, Any]],
    dev_templates: list[dict[str, Any]],
    holdout_templates: list[dict[str, Any]],
    rule_hashes: dict[str, str],
) -> dict[str, Any]:
    dev_fragments = {item["fragment"].replace("{base}", "").strip() for item in dev_templates}
    holdout_fragments = {item["fragment"].replace("{base}", "").strip() for item in holdout_templates}
    dev_ids = {item["id"] for item in dev_templates}
    holdout_ids = {item["id"] for item in holdout_templates}
    holdout_raw = json_bytes(corpus_doc("holdout", holdout))
    return {
        "schema_version": 1,
        "id": "EVAL-AI-TONE-SYNTHETIC-MANIFEST",
        "task_id": "synthetic-corpora",
        "generated_at": FROZEN_AT,
        "generator": "generate_corpora.py",
        "generator_sha256": sha256_bytes(Path(__file__).read_bytes()),
        "rule_sources": rule_hashes,
        "seeds": {"dev": DEV_SEED, "holdout": HOLDOUT_SEED, "distinct": DEV_SEED != HOLDOUT_SEED},
        "counts": {"dev": summary_counts(dev), "holdout": summary_counts(holdout)},
        "template_inventories": {"dev": dev_templates, "holdout": holdout_templates},
        "separation_proof": {
            "template_id_overlap": sorted(dev_ids & holdout_ids),
            "template_fragment_overlap": sorted(dev_fragments & holdout_fragments),
            "dev_inventory_sha256": sha256_bytes(json_bytes(dev_templates)),
            "holdout_inventory_sha256": sha256_bytes(json_bytes(holdout_templates)),
            "distinct": not (dev_ids & holdout_ids) and not (dev_fragments & holdout_fragments),
        },
        "holdout": {
            "frozen_at": FROZEN_AT,
            "frozen": True,
            "sha256": sha256_bytes(holdout_raw),
            "tuning_policy": "generated once; check-only validation after freeze; no engine-driven edits",
        },
        "labeling_notes": [
            "Clean hard negatives are labeled by intended document semantics even when the current engine flags quoted, code, list, or table text.",
            "Mixed-language parallel cases target adjacent-parallel heuristics; the current engine suppresses those heuristics for mixed documents, so misses are expected and are not repaired by tuning the holdout.",
            "Chinese ordinal spans include the preceding sentence punctuation consumed by zh.ordinal.fake_heading.",
        ],
    }


def validate_cases(
    set_name: str,
    cases: list[dict[str, Any]],
    templates: list[dict[str, Any]],
    known_rules: set[str],
    disabled: dict[str, set[str]],
) -> None:
    errors: list[str] = []
    expected_total = sum(QUOTAS[set_name].values())
    if len(cases) != expected_total:
        errors.append(f"{set_name}: expected {expected_total} cases, found {len(cases)}")
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        errors.append(f"{set_name}: duplicate case ids")
    texts = [case["text"] for case in cases]
    if len(texts) != len(set(texts)):
        errors.append(f"{set_name}: duplicate case texts")
    kind_counts = Counter(case["kind"] for case in cases)
    for kind, quota in QUOTAS[set_name].items():
        if kind_counts[kind] != quota:
            errors.append(f"{set_name}: {kind} count {kind_counts[kind]} != {quota}")
    cells = Counter((case["profile"], case["language"]) for case in cases)
    if set(cells) != {(profile, language) for profile in PROFILES for language in LANGUAGES}:
        errors.append(f"{set_name}: missing profile/language cells")
    if cells and max(cells.values()) - min(cells.values()) > 2:
        errors.append(f"{set_name}: profile/language allocation is not balanced")
    for case in cases:
        label = f"{set_name}:{case['id']}"
        if case["profile"] not in PROFILES or case["language"] not in LANGUAGES:
            errors.append(f"{label}: invalid profile/language")
        if detect_language(case["text"]) != case["language"]:
            errors.append(f"{label}: declared {case['language']} but detected {detect_language(case['text'])}")
        if case["kind"] == "clean":
            if case["expected"] or case["expected_spans"]:
                errors.append(f"{label}: clean case has expectations")
            if case.get("hard_negative") not in REQUIRED_HARD_NEGATIVES:
                errors.append(f"{label}: invalid hard-negative category")
            continue
        if not case["expected"]:
            errors.append(f"{label}: seeded/preservation case has no expected rule")
        if set(case["expected"]) != set(case["expected_spans"]):
            errors.append(f"{label}: expected rules and spans differ")
        for rule in case["expected"]:
            if rule not in known_rules:
                errors.append(f"{label}: unknown rule {rule}")
            if rule in disabled[case["profile"]]:
                errors.append(f"{label}: rule {rule} disabled for profile {case['profile']}")
            value = case["expected_spans"].get(rule)
            spans = [value] if isinstance(value, str) else value or []
            if not spans:
                errors.append(f"{label}: no span for {rule}")
            for span in spans:
                if span not in case["text"]:
                    errors.append(f"{label}: span {span!r} absent for {rule}")
        if case["kind"] == "preservation":
            critical = case.get("critical", {})
            for category in ("numbers", "code", "urls", "tokens"):
                for token in critical.get(category, []):
                    if token not in case["text"]:
                        errors.append(f"{label}: critical {category} token {token!r} absent")
    operators = {case.get("operator") for case in cases if case["kind"] != "clean"}
    missing_operators = REQUIRED_OPERATORS - operators
    if missing_operators:
        errors.append(f"{set_name}: missing operators {sorted(missing_operators)}")
    hard_negatives = {case.get("hard_negative") for case in cases if case["kind"] == "clean"}
    missing_hard = REQUIRED_HARD_NEGATIVES - hard_negatives
    if missing_hard:
        errors.append(f"{set_name}: missing hard negatives {sorted(missing_hard)}")
    template_ids = {item["id"] for item in templates}
    used_ids = {case.get("template_id") for case in cases if case["kind"] != "clean"}
    if not used_ids <= template_ids:
        errors.append(f"{set_name}: unknown template ids {sorted(used_ids - template_ids)}")
    if errors:
        raise ValueError("\n".join(errors))


def validate_separation(dev_templates: list[dict[str, Any]], holdout_templates: list[dict[str, Any]]) -> None:
    dev_ids = {item["id"] for item in dev_templates}
    holdout_ids = {item["id"] for item in holdout_templates}
    dev_fragments = {item["fragment"].replace("{base}", "").strip() for item in dev_templates}
    holdout_fragments = {item["fragment"].replace("{base}", "").strip() for item in holdout_templates}
    if DEV_SEED == HOLDOUT_SEED:
        raise ValueError("development and holdout seeds must differ")
    if dev_ids & holdout_ids:
        raise ValueError(f"template id overlap: {sorted(dev_ids & holdout_ids)}")
    if dev_fragments & holdout_fragments:
        raise ValueError(f"template fragment overlap: {sorted(dev_fragments & holdout_fragments)}")


def build_all() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    known, disabled, rule_hashes = load_rule_metadata()
    dev_templates = build_templates("dev")
    holdout_templates = build_templates("holdout")
    validate_separation(dev_templates, holdout_templates)
    dev = build_cases("dev", dev_templates, disabled)
    holdout = build_cases("holdout", holdout_templates, disabled)
    validate_cases("dev", dev, dev_templates, known, disabled)
    validate_cases("holdout", holdout, holdout_templates, known, disabled)
    return dev, holdout, dev_templates, holdout_templates, rule_hashes


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(json_bytes(value))


def check_existing(
    dev: list[dict[str, Any]],
    holdout: list[dict[str, Any]],
    dev_templates: list[dict[str, Any]],
    holdout_templates: list[dict[str, Any]],
    rule_hashes: dict[str, str],
) -> None:
    expected = {
        "dev.json": json_bytes(corpus_doc("dev", dev)),
        "holdout.json": json_bytes(corpus_doc("holdout", holdout)),
    }
    missing = [name for name in expected if not (OUTPUT_DIR / name).is_file()]
    if missing:
        raise ValueError(f"missing output files: {missing}")
    mismatched = [name for name, raw in expected.items() if (OUTPUT_DIR / name).read_bytes() != raw]
    if mismatched:
        raise ValueError(f"reproducibility mismatch: {mismatched}")
    manifest = json.loads((OUTPUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    expected_manifest = build_manifest(dev, holdout, dev_templates, holdout_templates, rule_hashes)
    for key in ("generator_sha256", "rule_sources"):
        manifest.pop(key, None)
        expected_manifest.pop(key, None)
    if manifest != expected_manifest:
        raise ValueError("manifest metadata does not match the frozen corpus")
    holdout_hash = sha256_bytes((OUTPUT_DIR / "holdout.json").read_bytes())
    if manifest["holdout"]["sha256"] != holdout_hash:
        raise ValueError("holdout hash does not match frozen manifest")
    print(f"PASS reproducible outputs; holdout sha256={holdout_hash}; current rule drift recorded separately")


def main() -> int:
    global OUTPUT_DIR
    parser = argparse.ArgumentParser(description="Generate reproducible synthetic AI-tone development and holdout corpora.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--set", choices=["all", "dev", "holdout"], default="all")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    OUTPUT_DIR = args.output_dir.resolve()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    dev, holdout, dev_templates, holdout_templates, rule_hashes = build_all()
    if args.check:
        check_existing(dev, holdout, dev_templates, holdout_templates, rule_hashes)
        return 0

    holdout_path = OUTPUT_DIR / "holdout.json"
    if holdout_path.exists():
        raise ValueError("holdout.json exists and is frozen; use --check or choose --set dev")
    if args.set in {"all", "dev"}:
        write_json(OUTPUT_DIR / "dev.json", corpus_doc("dev", dev))
    if args.set in {"all", "holdout"}:
        write_json(holdout_path, corpus_doc("holdout", holdout))
        write_json(
            OUTPUT_DIR / "manifest.json",
            build_manifest(dev, holdout, dev_templates, holdout_templates, rule_hashes),
        )
    print(f"PASS generated {args.set}; dev={len(dev)} holdout={len(holdout)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        raise SystemExit(1)
