"""
Step 6：用训练好的 BERT 模型对任意文本做意图预测。

学习要点：
- 推理（Inference）和训练的区别：不需要 loss、不更新梯度
- softmax 把 logits 转成概率分布
- 置信度的含义：模型"确定性"的度量
- 与其他方法结果对比（直觉验证）

运行：python step6_predict.py
（需先运行 step4_finetune.py 生成 saved_model/）
"""

import os
import torch
import torch.nn.functional as F
from transformers import BertForSequenceClassification, BertTokenizer

# ── 配置 ──────────────────────────────────────────────────────────────────────

MAX_LENGTH = 64
SAVE_DIR   = os.path.join(os.path.dirname(__file__), "saved_model")

INTENT_TO_ID = {
    "purchase_order": 0, "product_price_inquiry": 1,
    "logistics_query": 2, "qualification_bidding": 3,
    "after_sales": 4, "contact": 5, "spam_ad": 6, "usage_fault": 7,
}
ID_TO_INTENT = {v: k for k, v in INTENT_TO_ID.items()}
INTENT_CN = {
    "purchase_order":        "购买与订单",
    "product_price_inquiry": "产品价格咨询",
    "logistics_query":       "物流与配送",
    "qualification_bidding": "招标与资质",
    "after_sales":           "售后与服务",
    "contact":               "联系电话",
    "spam_ad":               "广告骚扰",
    "usage_fault":           "使用与故障",
}


def predict(text: str, model, tokenizer, device) -> dict:
    """
    对单条文本做意图分类。

    推理流程：
      1. tokenize → tensor
      2. model forward → logits（原始分数，未归一化）
      3. softmax → 概率分布（和为1）
      4. argmax → 预测类别
    """
    model.eval()
    with torch.no_grad():   # 推理时关闭梯度，节省内存和计算
        enc = tokenizer(
            text,
            max_length=MAX_LENGTH,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        logits = model(
            input_ids=enc["input_ids"].to(device),
            attention_mask=enc["attention_mask"].to(device),
        ).logits  # shape: (1, 8)

        # softmax 把 logits 转成概率（每个值 0~1，加和=1）
        probs = F.softmax(logits, dim=-1).squeeze(0)  # shape: (8,)

    pred_id    = probs.argmax().item()
    confidence = probs[pred_id].item()
    intent     = ID_TO_INTENT[pred_id]

    return {
        "intent":     intent,
        "intent_cn":  INTENT_CN[intent],
        "confidence": confidence,
        "all_probs":  {ID_TO_INTENT[i]: round(probs[i].item(), 4)
                       for i in range(len(INTENT_TO_ID))},
    }


def pretty_print(text: str, result: dict):
    print(f"\n问：{text}")
    print(f"  预测意图：{result['intent_cn']}（{result['intent']}）")
    print(f"  置信度  ：{result['confidence']*100:.1f}%")
    print(f"  完整概率分布：")
    # 按概率降序展示
    sorted_probs = sorted(result["all_probs"].items(), key=lambda x: -x[1])
    for intent, prob in sorted_probs:
        bar = "█" * int(prob * 30)
        cn  = INTENT_CN[intent]
        print(f"    {cn:<10} {prob*100:>5.1f}%  {bar}")


def main():
    print("Step 6：BERT 意图预测\n")

    if not os.path.exists(SAVE_DIR):
        print("错误：找不到 saved_model/，请先运行 step4_finetune.py")
        return

    print(f"加载模型：{SAVE_DIR}/")
    tokenizer = BertTokenizer.from_pretrained(SAVE_DIR)
    model     = BertForSequenceClassification.from_pretrained(SAVE_DIR)
    device    = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    print(f"模型加载完成，使用设备：{device}\n")

    # 预设测试用例（覆盖8类，以及一些边界情况）
    test_cases = [
        # 明确意图
        ("怎么下单？",          "purchase_order"),
        ("有注册证吗？",        "qualification_bidding"),
        ("几天能到？",          "logistics_query"),
        ("收到的产品有问题",    "after_sales"),
        ("单极消融电极多少钱？", "product_price_inquiry"),
        ("业务员电话是多少？",   "contact"),
        ("我们提供SEO推广服务",  "spam_ad"),
        ("电极使用前需要测试吗？","usage_fault"),
        # 边界情况
        ("100双手套多少钱，能打折吗？", "purchase_order/product_price_inquiry"),
        ("发货后多久能出物流单号？",    "logistics_query/purchase_order"),
    ]

    print("=" * 60)
    print("  预设测试用例")
    print("=" * 60)
    correct = 0
    for text, expected in test_cases:
        result = predict(text, model, tokenizer, device)
        mark = "✓" if result["intent"] == expected.split("/")[0] else "✗"
        print(f"\n{mark} 问：{text}")
        print(f"  预测：{result['intent_cn']}（置信度 {result['confidence']*100:.0f}%）"
              f"  期望：{expected}")

    # 完整概率分布示例
    print("\n" + "=" * 60)
    print("  完整概率分布示例")
    print("=" * 60)
    demo_texts = ["有注册证吗？", "急用，今天能发货吗？"]
    for text in demo_texts:
        result = predict(text, model, tokenizer, device)
        pretty_print(text, result)

    # 交互模式
    print("\n" + "=" * 60)
    print("  交互预测（输入 q 退出）")
    print("=" * 60)
    while True:
        try:
            text = input("\n输入客户消息：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in ("q", "quit", "exit", ""):
            break
        result = predict(text, model, tokenizer, device)
        pretty_print(text, result)

    print("\n学习完成！")
    print("可以删除整个 bert_learning/ 目录。")
    print("""
【总结：BERT 意图识别完整流程】

  数据准备   step1  xlsx → CSV（文本 + 标签ID）
  分词理解   step2  文本 → token ID + attention_mask
  数据集     step3  PyTorch Dataset + DataLoader + 分层切分
  微调训练   step4  BertForSequenceClassification
                   forward → CrossEntropyLoss → backward → AdamW
  评估       step5  Precision / Recall / F1 / 混淆矩阵
  推理       step6  softmax(logits) → 概率分布 → 置信度

【关键超参数的影响】
  learning_rate  太大：模型震荡不收敛；太小：收敛慢或陷入局部最优
  batch_size     太大：需要更多显存，梯度更平稳；太小：噪声大但泛化可能更好
  epochs         太少：欠拟合；太多：过拟合（在小数据集尤为明显）
  max_length     超过实际句子长度无意义；太短会截断信息
""")


if __name__ == "__main__":
    main()
