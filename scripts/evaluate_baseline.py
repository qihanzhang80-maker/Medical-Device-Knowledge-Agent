"""
Step 4: 关键词规则基线评估。

在 training_corpus.csv 上做 80/20 分层切分，
用关键词规则预测，输出每类 Precision / Recall / F1 及混淆矩阵。

运行方式：
    python scripts/evaluate_baseline.py
"""
import csv
import re
import random
from collections import defaultdict, Counter

random.seed(42)

# ── 8 类意图的关键词规则 ────────────────────────────────────────────────────

RULES: dict[str, list[str]] = {
    "purchase_order": [
        r"怎么.{0,3}(下单|订货|购买|采购)",
        r"如何.{0,3}(下单|订货|购买|采购)",
        r"(下单|订货|采购|购买).{0,5}(流程|方式|方法|操作)",
        r"(起订|最少.{0,3}(订|买|采购))",
        r"(账期|先款后货|货到付款|分期付款|月结)",
        r"(开.{0,2}发票|增值税|专用发票)",
        r"(签.{0,3}合同|框架协议|年度合同|采购合同)",
        r"(政府采购|集采|代发货|直供)",
        r"(已经转账|订单.{0,5}确认|付款.{0,5}后)",
        r"(批量.{0,5}优惠|折扣|长期合作)",
        r"帮.{0,3}(报个价|开个单)",
    ],
    "product_price_inquiry": [
        r"(多少钱|什么价|价格|报价|价位)",
        r"(有哪些|有没有|有什么).{0,5}(产品|型号|规格|款式)",
        r"(型号|规格|参数|尺码|尺寸).{0,5}(是|有|多少|几种)",
        r"(产品.{0,3}目录|价格表|产品手册)",
        r"(功率|功能|特点|优势|区别|对比)",
        r"(材质|涂层|防护等级|几层)",
        r"(适合|适用).{0,5}(什么|哪些).{0,3}(手术|科室|场景)",
        r"(能不能|有没有).{0,5}(产品|型号|款式)",
        r"你们.{0,5}(主推|有什么|卖什么|经营)",
    ],
    "logistics_query": [
        r"(什么时候|几号|今天).{0,5}(发货|出货|寄出)",
        r"(几天|多久|多长时间).{0,5}(能到|到货|收到)",
        r"(快递单号|物流单号|快递号|运单号)",
        r"(走哪家|用什么|发什么).{0,5}快递",
        r"(能发|可以发).{0,5}(顺丰|京东|邮政|德邦|圆通|中通|韵达)",
        r"(包邮|运费|邮费|快递费)",
        r"(能发|可以配送|发得到).{0,5}(新疆|西藏|内蒙|偏远)",
        r"(我的货|包裹|快递).{0,5}(到哪|在哪|怎么查|没到)",
        r"(加急|急发|今天发|马上发)",
        r"(冷链|恒温|冷藏).{0,3}运输",
        r"(周末|节假日).{0,3}(发货|寄)",
        r"(货到付款|送货上门|指定时间)",
    ],
    "qualification_bidding": [
        r"(注册证|注册号|备案号)",
        r"(生产许可证|营业执照|经营许可)",
        r"(CE认证|ISO|13485|质量体系)",
        r"(招标|投标|集采|挂网|耗材目录)",
        r"(三证|资质|认证|许可).{0,5}(有吗|提供|发一下|能出)",
        r"(有效期|到期|几类医疗)",
        r"(NMPA|注册人|检测报告|YY标准)",
        r"(医保目录|省级目录|医用耗材目录)",
    ],
    "after_sales": [
        r"(退货|退款|换货|退换)",
        r"(有问题|质量.{0,3}问题|不合格|不符)",
        r"(破损|破洞|裂缝|变形|压坏|碎了)",
        r"(发错|错发|少发|数量.{0,3}(少|错|不对))",
        r"(过期|失效|已过期)",
        r"(投诉|赔偿|医疗事故|索赔)",
        r"(整批.{0,3}退|批次.{0,3}问题)",
        r"退款.{0,5}(什么时候|几天|到账)",
    ],
    "contact": [
        r"(业务员|业务.{0,3}(电话|微信|联系方式))",
        r"(客服.{0,3}(电话|号码|联系))",
        r"(联系.{0,3}方式|电话.{0,3}(是|号))",
        r"(转.{0,2}人工|真人|人工客服)",
        r"(公司.{0,3}地址|在哪里|官网)",
        r"(加.{0,3}微信|微信号|负责人|大区经理)",
    ],
    "spam_ad": [
        r"(推广|SEO|引流|刷单)",
        r"(代写|论文|代做)",
        r"(贷款|理财|投资|低息)",
        r"(更便宜|低价同款|替代产品)",
        r"(集赞|扫码|加我|有惊喜)",
        r"(团建|旅游|餐饮|住宿).{0,5}(服务|找我们)",
        r"(ERP|软件|系统).{0,5}(推荐|销售|优惠)",
    ],
    "usage_fault": [
        r"(怎么.{0,3}(用|连接|操作|安装|佩戴))",
        r"(使用.{0,3}(方法|说明|步骤|前|后))",
        r"(说明书|操作手册|使用指南)",
        r"(报警|故障|错误代码|显示异常)",
        r"(可以.{0,3}复用|能反复用|一次性)",
        r"(打磨|氧化|变色).{0,3}(能用|还能|处理)",
        r"(消毒|灭菌|处理).{0,5}(方法|后|完)",
        r"(感觉.{0,3}(太紧|太松|不适)|憋气|不舒服).{0,5}(正常|质量)",
    ],
}

COMPILED = {
    intent: [re.compile(p) for p in patterns]
    for intent, patterns in RULES.items()
}

FALLBACK = "product_price_inquiry"  # 无规则命中时的默认类


def predict(text: str) -> str:
    scores: dict[str, int] = {}
    for intent, patterns in COMPILED.items():
        hits = sum(1 for p in patterns if p.search(text))
        if hits > 0:
            scores[intent] = hits
    if not scores:
        return FALLBACK
    return max(scores, key=lambda k: scores[k])


# ── 加载数据 & 分层切分 ────────────────────────────────────────────────────

def load_and_split(path: str, test_ratio: float = 0.2):
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    by_intent: dict[str, list] = defaultdict(list)
    for r in rows:
        by_intent[r["intent"]].append(r)

    train, test = [], []
    for intent, items in by_intent.items():
        random.shuffle(items)
        cut = max(1, int(len(items) * test_ratio))
        test.extend(items[:cut])
        train.extend(items[cut:])

    return train, test


# ── 评估指标计算 ───────────────────────────────────────────────────────────

def evaluate(test_rows: list[dict]):
    intents = sorted(RULES.keys())
    tp = Counter()
    fp = Counter()
    fn = Counter()
    confusion: dict[str, Counter] = defaultdict(Counter)  # confusion[true][pred]
    errors = []

    for r in test_rows:
        true = r["intent"]
        pred = predict(r["text"])
        confusion[true][pred] += 1
        if pred == true:
            tp[true] += 1
        else:
            fp[pred] += 1
            fn[true] += 1
            errors.append((true, pred, r["text"]))

    print(f"\n{'意图':<25} {'P':>6} {'R':>6} {'F1':>6} {'支持':>5}")
    print("-" * 55)
    macro_f1 = 0.0
    for intent in intents:
        p = tp[intent] / (tp[intent] + fp[intent]) if (tp[intent] + fp[intent]) > 0 else 0
        r = tp[intent] / (tp[intent] + fn[intent]) if (tp[intent] + fn[intent]) > 0 else 0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0
        support = tp[intent] + fn[intent]
        macro_f1 += f1
        flag = "  ← 注意" if f1 < 0.5 else ""
        print(f"{intent:<25} {p:>6.3f} {r:>6.3f} {f1:>6.3f} {support:>5}{flag}")

    total = len(test_rows)
    correct = sum(tp.values())
    print(f"\n整体准确率：{correct}/{total} = {correct/total*100:.1f}%")
    print(f"宏平均 F1：{macro_f1/len(intents):.3f}")

    # 混淆矩阵
    print("\n--- 混淆矩阵（行=真实，列=预测）---")
    short = {
        "purchase_order":        "buy",
        "product_price_inquiry": "prd",
        "logistics_query":       "log",
        "qualification_bidding": "qua",
        "after_sales":           "aft",
        "contact":               "con",
        "spam_ad":               "spm",
        "usage_fault":           "use",
    }
    header = "真实\\预测      " + "  ".join(f"{short[i]:>4}" for i in intents)
    print(header)
    for true in intents:
        row = f"{short[true]:<14}" + "  ".join(
            f"{confusion[true][pred]:>4}" for pred in intents
        )
        print(row)

    # 典型错误案例
    print("\n--- 典型分类错误（最多15条）---")
    print(f"{'真实':<22} {'预测':<22} 文本")
    print("-" * 75)
    for true, pred, text in errors[:15]:
        print(f"{true:<22} {pred:<22} {text[:28]}")

    return errors


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    corpus_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "training_corpus.csv"
    )
    train_rows, test_rows = load_and_split(corpus_path, test_ratio=0.2)
    print(f"训练集：{len(train_rows)} 条  测试集：{len(test_rows)} 条")
    errors = evaluate(test_rows)
