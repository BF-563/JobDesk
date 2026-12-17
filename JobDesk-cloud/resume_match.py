"""Local routing for the three imported resume families."""
import re
import unicodedata

LABELS = {"ops": "运维工程师", "qa": "测试工程师", "ai": "AI工程师"}
HEADINGS = {"运维方向": "ops", "测试方向": "qa", "AI工程方向": "ai"}

# A role in the title is stronger evidence than a tool in a requirements list.
ROLES = {
    "ops": ("运维", "运维开发", "系统管理员", "网络管理员", "系统管理工程师", "云平台维护",
            "站点可靠性", "网站可靠性", "系统维护", "SRE", "DevOps", "AIOps", "IT支持",
            "system administrator", "sysadmin", "site reliability", "cloud operations"),
    "qa": ("测试", "测开", "质量保障", "软件质量保证", "质量保证工程师", "QA", "SDET",
           "test engineer", "software tester", "quality assurance", "test automation"),
    "ai": ("AI", "人工智能", "大模型", "智能体", "机器学习", "深度学习", "LLM", "Agent",
           "AIGC", "NLP", "RAG", "生成式AI", "machine learning", "deep learning"),
}
TASKS = {
    "ops": ("服务器维护", "故障排查", "故障处理", "监控告警", "系统巡检", "服务器巡检", "集群管理",
            "容器编排", "集群维护", "系统部署", "持续集成", "CI/CD", "网络维护", "备份恢复"),
    "qa": ("测试用例", "缺陷跟踪", "回归测试", "自动化测试", "功能测试", "接口测试",
           "性能测试", "测试计划", "测试报告", "缺陷管理", "用例设计", "bug跟踪", "复测"),
    "ai": ("模型部署", "模型微调", "模型推理", "模型训练", "提示词工程", "向量检索",
           "检索增强", "知识库问答", "模型API", "自然语言处理", "模型接入"),
}
TOOLS = {
    "ops": ("Linux", "Shell", "K8s", "Kubernetes", "Docker", "Prometheus", "Zabbix", "Nginx"),
    "qa": ("JMeter", "Selenium", "pytest", "Postman", "Appium", "Playwright"),
    "ai": ("LangChain", "Ollama", "Dify", "PyTorch", "LangGraph", "Hugging Face", "OpenClaw"),
}

def hits(text, words):
    found = []
    for word in words:
        pattern = re.escape(word).replace(r"\ ", r"\s+")
        if word[0].isascii() and word[0].isalpha():
            pattern = r"(?<![a-z0-9])" + pattern
        if word[-1].isascii() and word[-1].isalpha():
            pattern += r"(?![a-z0-9])"
        if re.search(pattern, text, re.I):
            found.append(word)
    return [w for w in found if not any(w != v and w in v for v in found)]

def catalog(names):
    versions = {}
    for key, label in LABELS.items():
        files = {}
        for ext in ("pdf", "docx"):
            matches = [n for n in names if n.endswith(label+"简历."+ext)]
            if len(matches) == 1:
                files[ext] = matches[0]
        if files:
            versions[key] = dict(label=label, files=files)
    return versions

def choose(job, versions):
    forced = job.get("resume_override", "")
    if forced:
        if forced not in versions:
            return dict(key="", reason="手选版本已不可用，请重新选择")
        return dict(key=forced, reason="已为此岗位手动指定")
    title, jd = [unicodedata.normalize("NFKC", job[k]) for k in ("title", "jd")]
    if re.search("销售|商务拓展|招聘专员|产品经理|市场营销|运营专员|客服|标注员|sales manager", title, re.I):
        return dict(key="", reason="岗位职责可能超出三版简历的范围，请手选")
    scores, evidence = {}, {}
    for key in LABELS:
        role = hits(title, ROLES[key])
        task = hits(title, TASKS[key])
        duties = hits(jd, TASKS[key])
        context = hits(jd, ROLES[key])
        tools = hits(title+" "+jd, TOOLS[key])
        # AI in a title such as AI测试工程师 often describes the product.
        title_score = 12 if role or task else 0
        if key == "ai" and role and re.search("测试|测开|运维|QA|SRE|DevOps", title, re.I):
            title_score = 2
        scores[key] = (title_score + min(6, 3*len(duties)) +
                       min(4, 2*len(context)) + min(2, len(tools)))
        evidence[key] = list(dict.fromkeys(role+task+duties+context+tools))
    best, runner, _ = sorted(scores, key=scores.get, reverse=True)
    if scores[best] < 4:
        return dict(key="", reason="方向线索不足，请手选简历")
    if scores[best]-scores[runner] < 3:
        return dict(key="", reason=f"{LABELS[best]}和{LABELS[runner]}线索接近，请手选")
    if best not in versions:
        return dict(key="", reason=f"{LABELS[best]}简历不可用，请手选")
    return dict(key=best, reason="匹配到 "+"、".join(evidence[best][:4]))

def tailored_facts(facts, key):
    common, selected = [], []
    section = None
    for line in facts.splitlines():
        line = line.strip()
        heading = re.match(r"^(运维方向|测试方向|AI工程方向)\s*[:：]", line)
        if heading:
            section = HEADINGS[heading[1]]
        if section is None:
            common.append(line)
        elif section == key:
            selected.append(line)
    if not selected:
        raise ValueError("资料缺少对应方向的经历，请先检查「资料与筛选」中的方向标题。")
    return "\n".join(selected+common)[:650]
