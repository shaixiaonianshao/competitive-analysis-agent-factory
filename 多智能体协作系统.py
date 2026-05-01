import openai
import os
import json
import re
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")
# 如果你使用其他 API 地址，可以这样设置：
# openai.api_base = "https://your-api-endpoint/v1"

class Agent:
    """通用 Agent 类，负责与大模型交互"""
    def __init__(self, name, role_prompt, model="gpt-4o"):
        self.name = name
        self.role_prompt = role_prompt
        self.model = model
        self.memory = []

    def think(self, instruction, context=""):
        """发送指令并获取回复"""
        messages = [
            {"role": "system", "content": self.role_prompt},
        ]
        # 添加上下文记忆
        for mem in self.memory:
            messages.append(mem)
        # 添加当前指令
        messages.append({"role": "user", "content": instruction})
        if context:
            messages[-1]["content"] += "\n\n【上下文信息】\n" + context

        response = openai.ChatCompletion.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )
        reply = response.choices[0].message.content
        # 记忆更新
        self.memory.append({"role": "user", "content": instruction})
        self.memory.append({"role": "assistant", "content": reply})
        return reply

class CompetitiveAnalysisFactory:
    """多智能体协作工厂"""
    def __init__(self, product_name, competitor_name=None):
        self.product_name = product_name
        self.competitor_name = competitor_name if competitor_name else f"{product_name}竞品"
        self.log = []  # 记录整个流程
        self._init_agents()

    def _init_agents(self):
        # 主管
        self.manager = Agent(
            "项目主管",
            """你是一个经验丰富的产品分析项目主管。你的职责是：
1. 将竞品分析任务拆解为具体可执行的工作包。
2. 协调分析员、写手、设计师三个角色。
3. 对最终交付物进行审核，确保质量。
请始终以结构化、可操作的方式输出任务指令。"""
        )
        # 分析员
        self.analyst = Agent(
            "分析员",
            f"""你是一个市场数据分析师，专门研究{self.product_name}及其竞品。
你需要基于你的知识（或合理的推断）提供以下结构化数据：
- 市场定位与目标用户
- 功能列表对比（用表格）
- 定价策略对比
- 近6个月关键动态
- SWOT分析
输出时尽量使用可被程序解析的JSON格式，但也可以有文字解释。
对于你不确定的数字，请基于合理估计给出，并标明“估算值”。"""
        )
        # 写手
        self.writer = Agent(
            "写手",
            """你是一个商业报告撰写专家，擅长将数据转化为流畅、有洞察力的分析文章。
你需要基于分析员提供的数据，撰写一份3000字左右的竞品分析报告初稿，包含：
- 引言
- 市场格局
- 功能对比
- 定价分析
- 优势与挑战
- 结论与建议
文章风格专业、客观。"""
        )
        # 设计师
        self.designer = Agent(
            "设计师",
            """你是一个精通HTML/CSS的前端设计师兼数据可视化专家。
你需要根据分析员的原始数据和写手的文字报告，生成一份精美的HTML报告页面。
要求：
- 包含目录
- 使用HTML表格展示对比数据
- 使用纯CSS或内嵌SVG绘制简单的图表（如雷达图、柱状图）
- 配色协调（建议使用蓝白商务风格）
- 完全自包含的HTML文件，可直接用浏览器打开
输出时只返回完整的HTML代码，不要多余解释。"""
        )

    def log_step(self, role, action, content, token_info=None):
        self.log.append({
            "timestamp": datetime.now().isoformat(),
            "role": role,
            "action": action,
            "content": content[:200] + "..." if len(content) > 200 else content,
            "token_info": token_info
        })
        print(f"[{role}] {action}")

    def run(self):
        print(f"=== 竞品分析工厂启动：{self.product_name} vs {self.competitor_name} ===\n")

        # 阶段1：主管拆解任务
        self.log_step("项目主管", "拆解任务", "")
        task_breakdown = self.manager.think(
            f"我们需要对{self.product_name}和其竞品{self.competitor_name}进行深度分析，最终产出是一份HTML报告。请将工作拆解并分配给分析员、写手、设计师，明确每个人的输入输出。"
        )
        self.log_step("项目主管", "输出任务拆解", task_breakdown)

        # 阶段2：分析员收集/生成数据
        self.log_step("分析员", "开始数据收集与分析", "")
        data_prompt = f"请提供{self.product_name}与{self.competitor_name}的详细对比数据，包括市场定位、功能列表（至少5项）、定价、SWOT。尽量结构化。"
        raw_data = self.analyst.think(data_prompt)
        self.log_step("分析员", "输出原始数据", raw_data)

        # 尝试提取JSON部分（如果有），否则直接传递文本
        context_for_writer = raw_data

        # 阶段3：写手撰写报告
        self.log_step("写手", "基于数据撰写报告草稿", "")
        report_draft = self.writer.think(
            "请根据以下分析数据撰写完整的竞品分析报告文字部分。",
            context=context_for_writer
        )
        self.log_step("写手", "输出报告草稿", report_draft)

        # 阶段4：设计师生成HTML报告
        self.log_step("设计师", "生成HTML报告", "")
        design_prompt = f"""请生成一份面向管理层的竞品分析报告HTML页面。
报告主题：{self.product_name} vs {self.competitor_name}
需要包含以下内容：
1. 分析员数据（原始数据）：
{raw_data[:3000] if len(raw_data) > 3000 else raw_data}
2. 写手报告文字：
{report_draft[:3000] if len(report_draft) > 3000 else report_draft}
请整合两者，设计完整的HTML页面，包含图表、表格。"""
        html_report = self.designer.think(design_prompt)
        # 提取HTML代码（去除可能的外围解释）
        html_report_clean = self._extract_html(html_report)
        self.log_step("设计师", "输出HTML报告", html_report_clean[:200])

        # 保存HTML报告
        with open("report.html", "w", encoding="utf-8") as f:
            f.write(html_report_clean)
        print("\n✅ 报告已生成：report.html")

        # 阶段5：主管审核并生成操作手册
        self.log_step("项目主管", "审核最终报告并生成操作手册", "")
        final_review = self.manager.think(
            f"请审核以下设计师生成的HTML报告开头部分（代码预览），并基于整个工作流，写一份《多智能体协作操作手册》，方便团队重复使用。报告开头：{html_report_clean[:500]}"
        )
        self.log_step("项目主管", "输出审核意见与操作手册", final_review)

        # 保存完整工作流日志
        with open("workflow_log.md", "w", encoding="utf-8") as f:
            f.write(f"# 竞品分析报告自动工厂 - 工作流日志\n\n")
            f.write(f"产品：{self.product_name} vs {self.competitor_name}\n\n")
            for entry in self.log:
                f.write(f"## {entry['role']} - {entry['action']}\n")
                f.write(f"时间：{entry['timestamp']}\n\n")
                f.write(f"{entry['content']}\n\n")
                f.write("---\n\n")
        print("✅ 工作流日志已生成：workflow_log.md")
        print("\n=== 工厂运行结束 ===")

        return html_report_clean

    @staticmethod
    def _extract_html(text):
        # 尝试提取```html ... ``` 代码块
        match = re.search(r"```html\s*(.*?)\s*```", text, re.DOTALL)
        if match:
            return match.group(1)
        # 否则尝试提取<!DOCTYPE或<html开头的部分
        start = text.find("<!DOCTYPE")
        if start == -1:
            start = text.find("<html")
        if start != -1:
            end = text.rfind("</html>")
            if end != -1:
                return text[start:end+7]
        # 如果都没有，返回原始文本
        return text

if __name__ == "__main__":
    # 修改这里来更换分析对象
    PRODUCT = "Notion"
    COMPETITOR = "飞书文档"

    factory = CompetitiveAnalysisFactory(PRODUCT, COMPETITOR)
    factory.run()