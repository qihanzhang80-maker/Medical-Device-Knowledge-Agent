"""
精简版意图识别 - 预测

运行：python step2_predict.py
（需先运行 step1_train.py）
"""
import pickle
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model/intent_model.pkl")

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

# 加载模型
with open(MODEL_PATH, "rb") as f:
    model = pickle.load(f)

# 测试几条固定用例
print("=" * 45)
print("  测试用例")
print("=" * 45)

test_cases = [
    "怎么下单？",
    "有注册证吗？",
    "几天能到？",
    "收到产品有问题",
    "单极消融电极多少钱？",
    "业务员电话是多少？",
    "包邮吗？",
]

for text in test_cases:
    intent = model.predict([text])[0]
    cn = INTENT_CN.get(intent, intent)
    print(f"  {text:<20} → {cn}")

# 交互预测
print("\n" + "=" * 45)
print("  输入任意句子预测（q 退出）")
print("=" * 45)

while True:
    try:
        text = input("\n问题：").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if not text or text.lower() == "q":
        break
    intent = model.predict([text])[0]
    print(f"意图：{INTENT_CN.get(intent, intent)}（{intent}）")
