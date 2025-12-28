# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "openai",
# ]
# ///

import os
import json
import sys
import time
from openai import OpenAI

# ==========================================
# 配置区域
# ==========================================
API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
# 允许从环境变量覆盖模型名称，默认为 deepseek-chat
MODEL_NAME = os.getenv("DEEPSEEK_MODEL_NAME", "deepseek-chat")

if not API_KEY:
    print("❌ Error: 请设置环境变量 DEEPSEEK_API_KEY")
    sys.exit(1)

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

class LongArticleAgent:
    def __init__(self, topic):
        self.topic = topic
        self.outline = []
        self.articles = []

    def step1_generate_outline(self):
        """Step 1: 生成章节大纲"""
        print(f"📋 正在规划主题: {self.topic}...")
        
        # TODO: 编写 Prompt 让模型生成纯 JSON 列表
        prompt = f"""请为主题《{self.topic}》生成一个包含3个章节的大纲，要求：
返回纯JSON数组格式，无任何多余文字，标题简洁适配每章100字左右的撰写篇幅。"""
        
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,  # 使用配置的模型名
                messages=[
                    {"role": "system", "content": "你是一个专业的写作规划师，只输出 JSON Array。"},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            content = response.choices[0].message.content
            
            # TODO: 解析返回的 JSON 内容到 self.outline
            data = json.loads(content)
            self.outline = []
            
            # 简单的容错逻辑示例（候选人需要完善）
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, str):
                        self.outline.append(item)
                    elif isinstance(item, dict) and 'chapter' in item:
                        self.outline.append(item['chapter'])
            elif isinstance(data, dict):
                for val in data.values():
                    if isinstance(val, list):
                        for item in val:
                            if isinstance(item, str):
                                self.outline.append(item)
                            elif isinstance(item, dict) and 'chapter' in item:
                                self.outline.append(item['chapter'])
            if not self.outline:
                raise ValueError("未找到有效的大纲列表")

            print(f"✅ 大纲已生成: {self.outline}")

        except Exception as e:
            print(f"❌ 大纲生成失败: {e}")
            print(f"Raw Content: {content if 'content' in locals() else 'None'}")
            sys.exit(1)

    def step2_generate_content_loop(self):
        """Step 2: 循环生成内容，并维护 Context"""
        if not self.outline:
            return

        # 初始化上下文摘要
        previous_summary = "文章开始。"
        
        print("\n🚀 开始撰写正文...")
        for i, chapter in enumerate(self.outline):
            print(f"[{i+1}/{len(self.outline)}] 正在撰写: {chapter}...")
            
            # TODO: 构造 Prompt，核心在于 Context 的注入
            prompt = f"""
            你是一位专业作家。请撰写章节："{chapter}"。
            
            【前情提要】：
            {previous_summary}
            
            要求：
            1. 内容充实，字数约 300 字。
            2. 必须承接【前情提要】的逻辑，不要重复。
            3.硬性要求：正文内容严格控制在【280-320字】，共计约300字，段落清晰、论述完整、语句通顺，纯书面正式文风，内容承接前文逻辑且无重复，只输出正文内容，无需额外标题和多余标点。
            """
            
            try:
                response = client.chat.completions.create(
                    model=MODEL_NAME,  # 使用配置的模型名
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7
                )
                content = response.choices[0].message.content
                self.articles.append(f"## {chapter}\n\n{content}")
                
                # TODO: 更新 Context (核心考察点)
                # 简单策略：截取最后 200 字
                previous_summary = f"已撰写《{self.topic}》章节「{chapter}」，核心内容：{content[-220:].strip()}"
                
            except Exception as e:
                print(f"⚠️ 章节 {chapter} 生成失败: {e}")

    def save_result(self):
        if not self.articles:
            print("⚠️ 没有生成任何内容")
            return
            
        filename = "final_article.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"# {self.topic}\n\n")
            f.write("\n\n".join(self.articles))
        print(f"\n🎉 文章已保存至 {filename}")

if __name__ == "__main__":
    print(f"🔌 Endpoint: {BASE_URL}")
    print(f"🧠 Model: {MODEL_NAME}\n")
    
    agent = LongArticleAgent("2025年 DeepSeek 对 AI 行业的影响")
    agent.step1_generate_outline()
    agent.step2_generate_content_loop()
    agent.save_result()