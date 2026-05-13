"""
Step 2: 用 Qwen API 批量扩充意图训练语料。

输入：每类意图的种子问题（来自意图标签体系文档）
输出：data/training_corpus.csv
      列：id, text, intent, source（seed/generated）

使用方式：
    python scripts/generate_training_data.py
    python scripts/generate_training_data.py --dry-run   # 不调用 API，只输出种子数据
"""
import asyncio
import argparse
import csv
import json
import time
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config import settings

# ── 种子问题（来自意图标签体系_丹美医疗.xlsx）────────────────────────────────

SEEDS = {
    "purchase_order": [
        "怎么下单？",
        "如何购买你们的产品？",
        "在哪里可以订货？",
        "我要采购一批单极消融电极，怎么操作？",
        "最少起订多少？",
        "有没有起订量限制？",
        "能开增值税专用发票吗？",
        "需要签合同吗？",
        "支持账期付款吗？",
        "先款后货还是先货后款？",
        "我们医院采购需要走什么流程？",
        "买多了有折扣吗？",
        "100双手套多少钱，能优惠吗？",
        "已经转账了，订单什么时候确认？",
        "上次的订单还没发货？",
        "能做集采吗？",
        "有没有框架协议可以签？",
        "我们是医院，走政府采购流程，你们能配合吗？",
        "年度采购合同怎么谈？",
        "批量长期合作有什么政策？",
        "帮我报个价，大概需要手术衣50件、手套200双",
        "支持代发货吗？",
    ],
    "product_price_inquiry": [
        "你们有哪些产品？",
        "有没有单极消融电极？",
        "钨金精准刀有哪些型号？",
        "SWDJ-A1和SWDJ-A2有什么区别？",
        "手术衣有几个尺码？",
        "这款电极适合什么手术？",
        "手套有几个规格？",
        "消融电极的功率范围是多少？",
        "灭菌橡胶外科手套是什么材质的？",
        "你们的口罩符合几层标准？",
        "LED带灯型电极和普通型有什么优势？",
        "单极消融电极多少钱一根？",
        "手套的价格区间是多少？",
        "能发一下产品目录和价格表吗？",
        "手术衣的防护等级是多少？",
        "纱布敷料有几种规格？",
        "你们电极和XX品牌比有什么优势？",
        "双极镊适合哪些科室使用？",
        "贵司有没有适合神经外科的电极产品？",
        "有没有带绝缘涂层的双极镊？",
        "需要查一下你们能提供哪些手术室耗材",
    ],
    "logistics_query": [
        "什么时候发货？",
        "几天能到？",
        "快递单号是多少？",
        "走哪家快递？",
        "能发顺丰吗？",
        "包邮吗？",
        "运费多少？",
        "今天下单能今天发吗？",
        "我的货到哪了？",
        "怎么查物流？",
        "能发到新疆吗？",
        "偏远地区要加运费吗？",
        "周末发货吗？",
        "急用，能加急发货吗？",
        "货发出去几天了还没到",
        "支持货到付款吗？",
        "能送货上门吗？可以送到手术室吗？",
        "上次的货物流显示已签收但没收到",
        "我在西藏，能配送吗？运费怎么算？",
        "需要冷链运输吗？",
        "医院要求白天上班时间送货，可以指定时间吗？",
    ],
    "qualification_bidding": [
        "有注册证吗？",
        "能提供产品注册证吗？",
        "注册证号是多少？",
        "有生产许可证吗？",
        "营业执照能发一下吗？",
        "有没有CE认证？",
        "通过ISO13485认证了吗？",
        "医院要求提供三证，你们有吗？",
        "注册证有效期到什么时候？",
        "产品是几类医疗器械？",
        "在哪些省份有招标资质？",
        "参加过政府集采吗？",
        "手套是否在医保目录内？",
        "能提供质量管理体系认证吗？",
        "这个产品备案号是多少？",
        "我们招标需要供应商资质证明，你们能提供哪些？",
        "参加省级集中采购需要哪些资质文件？",
        "你们的产品在哪个省份的医用耗材目录里？",
        "我们医院要求产品符合YY标准，你们有吗？",
        "能出具产品检测报告吗？",
        "这款电极是否通过了NMPA注册？注册人是谁？",
    ],
    "after_sales": [
        "收到的产品有问题",
        "包装破损了",
        "产品质量不合格",
        "想退货",
        "能换货吗？",
        "发错型号了",
        "数量少了",
        "手套有破洞",
        "电极外包装有裂缝",
        "产品已过期",
        "收到货和描述不符",
        "我要投诉",
        "用了你们的产品手术出问题了",
        "产品导致医疗事故，要赔偿",
        "已经退货了，退款什么时候到账？",
        "质检报告显示你们的产品不合格",
        "批次号XXXXX的产品有质量问题，整批要退",
    ],
    "contact": [
        "业务员电话是多少？",
        "能给我一个联系方式吗？",
        "有没有客服电话？",
        "转人工",
        "我要和真人说话",
        "公司地址在哪里？",
        "有没有微信号？",
        "负责我们区域的业务是谁？",
        "你们官网是什么？",
        "能加一下你们业务的微信吗？",
    ],
    "spam_ad": [
        "我们公司提供SEO推广服务，有需要吗？",
        "专业代写论文，价格优惠",
        "贷款利率低，有需要联系我",
        "加我微信有惊喜",
        "我们有更便宜的同类产品",
    ],
    "usage_fault": [
        "这个电极怎么连接？",
        "消融电极使用前需要测试吗？",
        "手套戴上感觉太紧，正常吗？",
        "产品说明书在哪里下载？",
        "单极消融电极用完可以复用吗？",
        "监护仪报警了怎么处理？",
        "电极使用过程中温度过高",
        "手术衣穿完怎么处理？可以清洗复用吗？",
        "口罩戴了感觉憋气，是质量问题吗？",
        "设备显示错误代码E03，是什么意思？",
    ],
}

# 每类意图需要额外生成的数量（保证总量足够训练）
GENERATE_COUNT = {
    "purchase_order":        130,  # 22 seeds → ~150 total
    "product_price_inquiry":  80,  # 21 seeds → ~100 total
    "logistics_query":        80,  # 21 seeds → ~100 total
    "qualification_bidding":  80,  # 21 seeds → ~100 total
    "after_sales":            60,  # 17 seeds → ~77 total
    "contact":                40,  # 10 seeds → ~50 total
    "spam_ad":                30,  # 5 seeds → ~35 total
    "usage_fault":            50,  # 10 seeds → ~60 total
}

INTENT_DESC = {
    "purchase_order":        "客户表达购买意向、询问下单方式、付款方式、发票、合同、起订量等采购流程",
    "product_price_inquiry": "客户询问产品种类、型号、规格参数、功能特点，或询问产品价格、报价",
    "logistics_query":       "客户询问发货时间、快递方式、物流状态、配送范围、运费等物流问题",
    "qualification_bidding": "客户索取注册证、生产许可证、营业执照、CE/ISO认证，或询问招投标资质",
    "after_sales":           "客户反映产品质量问题、破损、错发、数量错误，或申请退换货、投诉",
    "contact":               "客户要求获取业务员联系方式、公司电话、转人工客服，或询问公司地址",
    "spam_ad":               "推销、广告、骚扰等与医疗器械无关的消息",
    "usage_fault":           "客户询问产品使用方法、注意事项，或反映使用过程中出现的故障问题",
}


async def generate_for_intent(
    client: httpx.AsyncClient,
    intent: str,
    n: int,
) -> list[str]:
    """调用 Qwen 为指定意图生成 n 条样本问题。"""
    seeds = SEEDS[intent]
    desc = INTENT_DESC[intent]
    seed_str = "\n".join(f"- {s}" for s in seeds[:12])  # 最多展示12条作为示例

    prompt = f"""你是医疗器械公司（丹美医疗）的客服数据标注专家。
任务：为意图类别「{intent}」生成{n}条客户咨询消息样本。

意图定义：{desc}

参考示例（真实客户消息风格）：
{seed_str}

生成要求：
1. 风格：模拟真实微信/企业微信消息，口语化、简短（5-30字为主）
2. 多样性：覆盖不同表达方式，避免重复种子示例的句式
3. 难度：30%简单（单一明确意图）、50%中等、20%困难（含边界情况或多意图混合）
4. 领域词汇：可涉及的产品有「钨金精准刀、单极消融电极、双极镊、灭菌橡胶外科手套、医用外科口罩、手术衣、纱布」

输出格式：每行一条，不加序号、不加引号、不加任何说明，直接输出消息内容。
"""

    resp = await client.post(
        "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.qwen_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.qwen_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.9,
            "max_tokens": 2000,
        },
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"].strip()

    # 解析：按行分割，过滤空行和明显的说明文字
    lines = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        # 过滤掉序号前缀（"1. " "- " 等）
        if line[:3] in ("1. ", "2. ", "3. ") or line.startswith("- "):
            line = line.lstrip("0123456789.- ").strip()
        # 过滤掉明显不是问句的说明行
        if len(line) < 3 or line.startswith("以下") or line.startswith("好的") or line.startswith("注："):
            continue
        lines.append(line)

    return lines[:n]  # 最多返回 n 条


async def main(dry_run: bool = False):
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "training_corpus.csv"
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    rows = []
    uid = 1

    # 先写入所有种子数据
    for intent, seeds in SEEDS.items():
        for text in seeds:
            rows.append({"id": uid, "text": text, "intent": intent, "source": "seed"})
            uid += 1

    if dry_run:
        print("[dry-run] 跳过 API 调用，仅输出种子数据")
    else:
        if not settings.qwen_api_key:
            print("错误：未配置 QWEN_API_KEY，请检查 .env 文件")
            return

        async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
            for intent, count in GENERATE_COUNT.items():
                print(f"生成 [{intent}]：目标 {count} 条...", end=" ", flush=True)
                try:
                    generated = await generate_for_intent(client, intent, count)
                    for text in generated:
                        rows.append({"id": uid, "text": text, "intent": intent, "source": "generated"})
                        uid += 1
                    print(f"实际生成 {len(generated)} 条")
                except Exception as e:
                    print(f"失败：{e}")
                # 避免触发限流
                time.sleep(1.5)

    # 写入 CSV
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "text", "intent", "source"])
        writer.writeheader()
        writer.writerows(rows)

    # 统计输出
    print(f"\n语料已保存：{output_path}")
    print(f"总计 {len(rows)} 条\n")

    from collections import Counter
    counter = Counter(r["intent"] for r in rows)
    print(f"{'意图':<25} {'种子':>5} {'生成':>6} {'合计':>6}")
    print("-" * 45)
    seed_counter = Counter(r["intent"] for r in rows if r["source"] == "seed")
    gen_counter  = Counter(r["intent"] for r in rows if r["source"] == "generated")
    for intent in SEEDS:
        s = seed_counter.get(intent, 0)
        g = gen_counter.get(intent, 0)
        print(f"{intent:<25} {s:>5} {g:>6} {s+g:>6}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="不调用 API，只输出种子数据")
    args = parser.parse_args()
    asyncio.run(main(dry_run=args.dry_run))
