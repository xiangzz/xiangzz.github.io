"""RAG 初探：先检索知识库，再回答（关键词重合度版）"""
from llm import chat

KNOWLEDGE_BASE = [
    "示例公司的年假制度：入职满一年有 5 天年假，满三年 10 天，满五年 15 天。",
    "报销制度：差旅费需在返程后 7 个工作日内提交，单笔超过 2000 元需主管联签。",
    "WiFi：办公区网络为 Office-5G，密码每季度在内部公告更新。",
    "打印：3 楼打印机支持双面打印，卡纸时联系 IT 值班分机 8080。",
]


def retrieve(question: str, docs: list, k: int = 2) -> list:
    """关键词重合度检索：问题与文档的公共字符越多越相关（教学版）"""
    def score(doc):
        return len(set(question) & set(doc))       # 公共字符数
    return sorted(docs, key=score, reverse=True)[:k]


def rag_answer(question: str) -> str:
    hits = retrieve(question, KNOWLEDGE_BASE)
    context = "\n".join(f"[{i + 1}] {h}" for i, h in enumerate(hits))
    prompt = (f"请只根据下面的资料回答问题；"
              f"资料里没有的信息就明确说「资料中未提及」。\n\n"
              f"资料：\n{context}\n\n问题：{question}")
    return chat([{"role": "user", "content": prompt}], temperature=0)


if __name__ == "__main__":
    for q in ["我刚入职一年，有几天年假？", "打印机卡纸找谁？", "公司生日福利是什么？"]:
        print(f"问：{q}")
        print(f"答：{rag_answer(q)}\n")
