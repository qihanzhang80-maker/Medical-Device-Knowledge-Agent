"""
生成意图标签体系文档（Excel），包含：
- 总览：8 类意图定义、占比、是否人工跟进
- 每类意图：20~30 条典型问法 + 边界说明
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ── 数据定义 ──────────────────────────────────────────────

INTENTS = [
    {
        "code": "purchase_order",
        "name": "购买与订单",
        "real_pct": "46.1%",
        "followup": "部分需要",
        "definition": "客户表达购买意向、询问下单方式、确认订单、询问付款/发票/合同等采购流程相关问题",
        "keywords": "下单、采购、订货、付款、发票、合同、起订量、账期、报价单",
        "boundary": "仅问价格→产品/价格咨询；仅问发货→物流与配送",
        "samples": [
            ("怎么下单？", "简单"),
            ("如何购买你们的产品？", "简单"),
            ("在哪里可以订货？", "简单"),
            ("我要采购一批单极消融电极，怎么操作？", "简单"),
            ("最少起订多少？", "简单"),
            ("有没有起订量限制？", "简单"),
            ("能开增值税专用发票吗？", "简单"),
            ("需要签合同吗？", "简单"),
            ("支持账期付款吗？", "中等"),
            ("先款后货还是先货后款？", "中等"),
            ("我们医院采购需要走什么流程？", "中等"),
            ("买多了有折扣吗？", "中等"),
            ("100双手套多少钱，能优惠吗？", "中等"),   # 含价格，主意图仍是采购
            ("已经转账了，订单什么时候确认？", "中等"),
            ("上次的订单还没发货？", "中等"),
            ("能做集采吗？", "中等"),
            ("有没有框架协议可以签？", "中等"),
            ("我们是医院，走政府采购流程，你们能配合吗？", "困难"),
            ("年度采购合同怎么谈？", "困难"),
            ("批量长期合作有什么政策？", "困难"),
            ("帮我报个价，大概需要手术衣50件、手套200双", "困难"),  # 多产品
            ("支持代发货吗？", "困难"),
        ],
    },
    {
        "code": "product_price_inquiry",
        "name": "产品价格咨询",
        "real_pct": "18.2%",
        "followup": "价格→需人工",
        "definition": "客户询问产品种类、型号、功能、规格参数、适用场景，或询问产品价格、报价单",
        "keywords": "有没有、什么产品、型号、规格、多少钱、价格、报价、参数、功能、适用",
        "boundary": "明确表达要买→购买与订单；询问注册证→招标与资质",
        "samples": [
            ("你们有哪些产品？", "简单"),
            ("有没有单极消融电极？", "简单"),
            ("钨金精准刀有哪些型号？", "简单"),
            ("SWDJ-A1和SWDJ-A2有什么区别？", "简单"),
            ("手术衣有几个尺码？", "简单"),
            ("这款电极适合什么手术？", "简单"),
            ("手套有几个规格？", "简单"),
            ("消融电极的功率范围是多少？", "中等"),
            ("灭菌橡胶外科手套是什么材质的？", "中等"),
            ("你们的口罩符合几层标准？", "中等"),
            ("LED带灯型电极和普通型有什么优势？", "中等"),
            ("单极消融电极多少钱一根？", "中等"),
            ("手套的价格区间是多少？", "中等"),
            ("能发一下产品目录和价格表吗？", "中等"),
            ("手术衣的防护等级是多少？", "中等"),
            ("纱布敷料有几种规格？", "中等"),
            ("你们电极和XX品牌比有什么优势？", "困难"),
            ("双极镊适合哪些科室使用？", "困难"),
            ("贵司有没有适合神经外科的电极产品？", "困难"),
            ("有没有带绝缘涂层的双极镊？", "困难"),
            ("需要查一下你们能提供哪些手术室耗材", "困难"),
        ],
    },
    {
        "code": "logistics_query",
        "name": "物流与配送",
        "real_pct": "15.5%",
        "followup": "异常→需人工",
        "definition": "客户询问发货时间、快递方式、物流状态、配送范围、运费等物流相关问题",
        "keywords": "发货、快递、物流、到货、运费、包邮、顺丰、单号、几天到、配送",
        "boundary": "货品有问题→售后与服务；问有没有货→购买与订单",
        "samples": [
            ("什么时候发货？", "简单"),
            ("几天能到？", "简单"),
            ("快递单号是多少？", "简单"),
            ("走哪家快递？", "简单"),
            ("能发顺丰吗？", "简单"),
            ("包邮吗？", "简单"),
            ("运费多少？", "简单"),
            ("今天下单能今天发吗？", "简单"),
            ("我的货到哪了？", "中等"),
            ("怎么查物流？", "中等"),
            ("能发到新疆吗？", "中等"),
            ("偏远地区要加运费吗？", "中等"),
            ("周末发货吗？", "中等"),
            ("急用，能加急发货吗？", "中等"),
            ("货发出去几天了还没到", "中等"),
            ("支持货到付款吗？", "中等"),
            ("能送货上门吗？可以送到手术室吗？", "困难"),
            ("上次的货物流显示已签收但没收到", "困难"),  # 边界：偏售后
            ("我在西藏，能配送吗？运费怎么算？", "困难"),
            ("需要冷链运输吗？", "困难"),
            ("医院要求白天上班时间送货，可以指定时间吗？", "困难"),
        ],
    },
    {
        "code": "qualification_bidding",
        "name": "招标与资质",
        "real_pct": "14.4%",
        "followup": "需人工",
        "definition": "客户索取产品注册证、生产许可证、企业营业执照、CE/ISO认证，或询问招投标资质、集采资格等",
        "keywords": "注册证、资质、认证、许可证、营业执照、招标、集采、CE、ISO、备案",
        "boundary": "仅问产品功能→产品咨询；问价格→产品/价格咨询",
        "samples": [
            ("有注册证吗？", "简单"),
            ("能提供产品注册证吗？", "简单"),
            ("注册证号是多少？", "简单"),
            ("有生产许可证吗？", "简单"),
            ("营业执照能发一下吗？", "简单"),
            ("有没有CE认证？", "简单"),
            ("通过ISO13485认证了吗？", "简单"),
            ("医院要求提供三证，你们有吗？", "中等"),
            ("注册证有效期到什么时候？", "中等"),
            ("产品是几类医疗器械？", "中等"),
            ("在哪些省份有招标资质？", "中等"),
            ("参加过政府集采吗？", "中等"),
            ("手套是否在医保目录内？", "中等"),
            ("能提供质量管理体系认证吗？", "中等"),
            ("这个产品备案号是多少？", "中等"),
            ("我们招标需要供应商资质证明，你们能提供哪些？", "困难"),
            ("参加省级集中采购需要哪些资质文件？", "困难"),
            ("你们的产品在哪个省份的医用耗材目录里？", "困难"),
            ("我们医院要求产品符合YY标准，你们有吗？", "困难"),
            ("能出具产品检测报告吗？", "困难"),
            ("这款电极是否通过了NMPA注册？注册人是谁？", "困难"),
        ],
    },
    {
        "code": "after_sales",
        "name": "售后与服务",
        "real_pct": "5.0%",
        "followup": "必须人工",
        "definition": "客户反映收到产品有质量问题、破损、不符、数量错误，或申请退换货、投诉、要求赔偿",
        "keywords": "有问题、破损、退货、换货、投诉、赔偿、不对、质量、错发、少发",
        "boundary": "物流未到→物流与配送；仅问售后政策→产品/价格咨询",
        "samples": [
            ("收到的产品有问题", "简单"),
            ("包装破损了", "简单"),
            ("产品质量不合格", "简单"),
            ("想退货", "简单"),
            ("能换货吗？", "简单"),
            ("发错型号了", "简单"),
            ("数量少了", "简单"),
            ("手套有破洞", "中等"),
            ("电极外包装有裂缝", "中等"),
            ("产品已过期", "中等"),
            ("收到货和描述不符", "中等"),
            ("我要投诉", "中等"),
            ("用了你们的产品手术出问题了", "困难"),  # 高风险，必须人工
            ("产品导致医疗事故，要赔偿", "困难"),
            ("已经退货了，退款什么时候到账？", "困难"),
            ("质检报告显示你们的产品不合格", "困难"),
            ("批次号XXXXX的产品有质量问题，整批要退", "困难"),
        ],
    },
    {
        "code": "contact",
        "name": "联系电话",
        "real_pct": "0.7%",
        "followup": "转人工",
        "definition": "客户要求获取业务员联系方式、公司电话、转人工客服，或询问公司地址等基本联系信息",
        "keywords": "电话、联系方式、业务员、客服、地址、官网、转人工、真人",
        "boundary": "投诉→售后与服务；问采购流程→购买与订单",
        "samples": [
            ("业务员电话是多少？", "简单"),
            ("能给个联系方式吗？", "简单"),
            ("有没有人工客服？", "简单"),
            ("能找真人说话吗？", "简单"),
            ("公司地址在哪？", "简单"),
            ("官网是什么？", "简单"),
            ("你们的客服热线是多少？", "简单"),
            ("我想直接联系销售", "中等"),
            ("有没有负责我们区域的业务员？", "中等"),
            ("能加一下微信吗？", "中等"),
        ],
    },
    {
        "code": "spam_ad",
        "name": "广告",
        "real_pct": "0.1%",
        "followup": "忽略/过滤",
        "definition": "群内出现的与医疗器械无关的广告推销、无关链接、骚扰信息",
        "keywords": "（无固定关键词，通常与产品完全无关）",
        "boundary": "推销竞品→可能是distributor；发错群→按内容判断",
        "samples": [
            ("[广告] 全国医疗耗材批发，量大从优", "简单"),
            ("有意向合作的老板加我微信XXXXXX", "简单"),
            ("招代理，月入过万", "中等"),
            ("推荐一款新型医用产品……（非本公司产品）", "中等"),
            ("各类医疗器械低价出售，联系XXX", "中等"),
        ],
    },
    {
        "code": "usage_fault",
        "name": "使用与故障",
        "real_pct": "0.0%",
        "followup": "需人工",
        "definition": "客户询问产品使用方法、操作规范、注意事项，或反映使用过程中出现的故障问题",
        "keywords": "怎么用、操作、使用方法、说明书、故障、不工作、失效",
        "boundary": "产品本身有问题→售后与服务；仅问适用场景→产品咨询",
        "samples": [
            ("这个电极怎么使用？", "简单"),
            ("有没有操作说明书？", "简单"),
            ("使用前需要注意什么？", "简单"),
            ("手套怎么正确佩戴？", "简单"),
            ("电极使用过程中出现了火花，正常吗？", "中等"),
            ("这款产品可以重复使用吗？", "中等"),
            ("使用后如何处理（医疗废物）？", "中等"),
            ("产品的灭菌有效期怎么判断？", "中等"),
            ("电极连接到设备后没有反应", "困难"),
            ("手术中电极突然失效怎么处理？", "困难"),  # 高风险
        ],
    },
]

# ── 样式定义 ──────────────────────────────────────────────

COLORS = {
    "header_bg": "1F4E79",
    "header_font": "FFFFFF",
    "intent_bg": "2E75B6",
    "intent_font": "FFFFFF",
    "easy": "E2EFDA",
    "medium": "FFF2CC",
    "hard": "FCE4D6",
    "border": "BDD7EE",
    "overview_alt": "DEEAF1",
}

def cell_style(ws, row, col, value, bold=False, bg=None, font_color="000000",
               align="left", wrap=False):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, color=font_color,
                     name="微软雅黑", size=10)
    if bg:
        cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal=align, vertical="center",
                                wrap_text=wrap)
    thin = Side(style="thin", color="CCCCCC")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    return cell


def build_workbook() -> openpyxl.Workbook:
    wb = openpyxl.Workbook()

    # ── Sheet 1：总览 ──────────────────────────────────────
    ws1 = wb.active
    ws1.title = "意图总览"
    ws1.column_dimensions["A"].width = 8
    ws1.column_dimensions["B"].width = 18
    ws1.column_dimensions["C"].width = 12
    ws1.column_dimensions["D"].width = 10
    ws1.column_dimensions["E"].width = 12
    ws1.column_dimensions["F"].width = 45
    ws1.column_dimensions["G"].width = 30
    ws1.column_dimensions["H"].width = 35

    headers = ["编号", "意图名称", "英文代码", "真实占比", "人工跟进",
               "定义（一句话）", "核心关键词", "与其他意图的边界"]
    for col, h in enumerate(headers, 1):
        cell_style(ws1, 1, col, h, bold=True,
                   bg=COLORS["header_bg"], font_color=COLORS["header_font"],
                   align="center")
    ws1.row_dimensions[1].height = 22

    for i, intent in enumerate(INTENTS, 1):
        bg = COLORS["overview_alt"] if i % 2 == 0 else None
        cell_style(ws1, i+1, 1, i, align="center", bg=bg)
        cell_style(ws1, i+1, 2, intent["name"], bold=True, bg=bg)
        cell_style(ws1, i+1, 3, intent["code"], bg=bg)
        cell_style(ws1, i+1, 4, intent["real_pct"], align="center", bg=bg)
        cell_style(ws1, i+1, 5, intent["followup"], align="center", bg=bg)
        cell_style(ws1, i+1, 6, intent["definition"], bg=bg, wrap=True)
        cell_style(ws1, i+1, 7, intent["keywords"], bg=bg, wrap=True)
        cell_style(ws1, i+1, 8, intent["boundary"], bg=bg, wrap=True)
        ws1.row_dimensions[i+1].height = 40

    # 注释行
    note_row = len(INTENTS) + 3
    ws1.cell(row=note_row, column=1,
             value="说明：真实占比来自4.18~5.8共16天客户群消息统计（总量737条）")
    ws1.cell(row=note_row, column=1).font = Font(italic=True, color="666666",
                                                  name="微软雅黑", size=9)

    # ── Sheet 2~9：每个意图详情 ────────────────────────────
    diff_color = {"简单": COLORS["easy"], "中等": COLORS["medium"],
                  "困难": COLORS["hard"]}

    for intent in INTENTS:
        ws = wb.create_sheet(title=intent["name"])
        ws.column_dimensions["A"].width = 6
        ws.column_dimensions["B"].width = 50
        ws.column_dimensions["C"].width = 10
        ws.column_dimensions["D"].width = 20

        # 标题
        ws.merge_cells("A1:D1")
        title_cell = ws.cell(row=1, column=1,
                             value=f"意图：{intent['name']}（{intent['code']}）")
        title_cell.font = Font(bold=True, size=13, color="FFFFFF",
                               name="微软雅黑")
        title_cell.fill = PatternFill("solid", fgColor=COLORS["intent_bg"])
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        # 元信息
        meta = [
            ("真实消息占比", intent["real_pct"]),
            ("是否需人工跟进", intent["followup"]),
            ("意图定义", intent["definition"]),
            ("核心关键词", intent["keywords"]),
            ("与其他意图的边界", intent["boundary"]),
        ]
        for r, (k, v) in enumerate(meta, 2):
            cell_style(ws, r, 1, k, bold=True, bg="EBF3FB", align="right")
            ws.merge_cells(f"B{r}:D{r}")
            c = ws.cell(row=r, column=2, value=v)
            c.font = Font(name="微软雅黑", size=10)
            c.alignment = Alignment(vertical="center", wrap_text=True)
            ws.row_dimensions[r].height = 30

        # 样本表头
        header_row = len(meta) + 3
        ws.cell(row=header_row-1, column=1,
                value=f"▼ 典型问法样本（共 {len(intent['samples'])} 条）")
        ws.cell(row=header_row-1, column=1).font = Font(
            bold=True, color=COLORS["intent_bg"], name="微软雅黑", size=11)

        for col, h in enumerate(["序号", "客户问法", "难度", "标注说明"], 1):
            cell_style(ws, header_row, col, h, bold=True,
                       bg=COLORS["header_bg"], font_color="FFFFFF",
                       align="center")
        ws.row_dimensions[header_row].height = 20

        for j, (sample, diff) in enumerate(intent["samples"], 1):
            r = header_row + j
            bg = diff_color.get(diff, None)
            cell_style(ws, r, 1, j, align="center", bg=bg)
            cell_style(ws, r, 2, sample, bg=bg)
            cell_style(ws, r, 3, diff, align="center", bg=bg)
            cell_style(ws, r, 4, "", bg=bg)  # 留给人工填写标注说明
            ws.row_dimensions[r].height = 18

        # 图例
        legend_row = header_row + len(intent["samples"]) + 2
        ws.cell(row=legend_row, column=1, value="难度说明：")
        ws.cell(row=legend_row, column=1).font = Font(bold=True,
                                                       name="微软雅黑", size=9)
        legends = [("简单", COLORS["easy"]), ("中等", COLORS["medium"]),
                   ("困难", COLORS["hard"])]
        for k, (label, color) in enumerate(legends, 2):
            c = ws.cell(row=legend_row, column=k, value=label)
            c.fill = PatternFill("solid", fgColor=color)
            c.font = Font(name="微软雅黑", size=9)
            c.alignment = Alignment(horizontal="center")

    return wb


if __name__ == "__main__":
    import os
    out_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "意图标签体系_丹美医疗.xlsx"
    )
    wb = build_workbook()
    wb.save(out_path)
    print(f"文档已生成：{out_path}")
    total = sum(len(i["samples"]) for i in INTENTS)
    print(f"共 {len(INTENTS)} 个意图，{total} 条样本问题")
