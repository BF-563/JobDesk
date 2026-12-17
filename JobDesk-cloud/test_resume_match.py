import unittest
from resume_match import LABELS, catalog, choose, tailored_facts


class ResumeTests(unittest.TestCase):
    versions = catalog([f"样例-{label}简历.{ext}" for label in LABELS.values()
                        for ext in ("docx", "pdf")])

    def test_roles(self):
        examples = [
            ("系统运维工程师", "熟悉AI产品，参与接口测试", "ops"),
            ("DevOps Engineer", "", "ops"),
            ("SRE", "Python、Linux", "ops"),
            ("软件测试工程师", "熟悉Linux、Docker", "qa"),
            ("AI产品测试工程师", "负责大模型测试和回归测试", "qa"),
            ("QA Engineer", "Linux", "qa"),
            ("AI应用开发", "熟悉系统部署、Docker和Linux", "ai"),
            ("大模型工程师", "熟悉自动化测试", "ai"),
            ("LLM Agent Developer", "Python", "ai"),
            ("技术工程师", "负责监控告警、系统巡检、故障排查", "ops"),
            ("技术专员", "编写测试用例，完成缺陷跟踪", "qa"),
            ("开发工程师", "围绕RAG做向量检索和模型接入", "ai"),
            ("运维/测试工程师", "", ""),
            ("行政", "熟悉Python", ""),
            ("AI销售顾问", "智能体", ""),
            ("Retail Manager", "email", ""),
            ("后端开发", "Linux、Docker、Python、MySQL", ""),
        ]
        for title, jd, key in examples:
            with self.subTest(title=title):
                result = choose(dict(title=title, jd=jd), self.versions)
                self.assertEqual(result["key"], key, result)

    def test_override(self):
        job = dict(title="测试工程师", jd="", resume_override="ops")
        self.assertEqual(choose(job, self.versions)["key"], "ops")
        self.assertFalse(choose(job, {"qa":self.versions["qa"]})["key"])
        job["resume_override"] = ""
        self.assertEqual(choose(job, self.versions)["key"], "qa")
        self.assertFalse(choose(job, {})["key"])

    def test_facts(self):
        facts = "共同背景\n运维方向：巡检\n测试方向：用例\nAI工程方向：模型部署"
        self.assertEqual(tailored_facts(facts, "qa"), "测试方向：用例\n共同背景")
        with self.assertRaises(ValueError):
            tailored_facts("只有通用资料", "ai")


if __name__ == "__main__":
    unittest.main()
