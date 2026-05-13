"""
从知识库.docx 解析并导入产品数据到 MySQL，同时重建 FAISS 索引。
运行：python scripts/import_docx_data.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.config import settings

engine = create_engine(settings.sync_database_url, echo=False)

# ──────────────────────────────────────────────
# 数据定义
# ──────────────────────────────────────────────
PRODUCTS = [
    # ── 电极系列 ──
    {
        "name": "钨金精准刀",
        "standard_name": "钨金单极消融电极",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "整形外科,口腔颌面外科,耳鼻喉科,骨科,头颈外科,乳腺外科,甲状腺外科",
        "description": "针尖材质为钨金（熔点超3400°C），针尖裸露长度3mm，尖端直径0.06mm，精细抛光圆锥形针尖。减少手术组织焦灼物黏连，可随时360°改变走刀路线，可伸缩弯折（40-140mm），可选角度0°/30°/45°/90°。",
        "scenarios": "精细手术如整形外科、口腔颌面整形、头颈外科、耳鼻喉、骨科微创、心胸外科等所有开放性外科精细手术",
        "variants": [
            {"model_name": "SWDJ-B2", "specs": {"针尖材质": "钨金", "针尖裸露长度": "3mm", "尖端直径": "0.06mm", "可选角度": "0°/30°/45°/90°", "伸缩范围": "40-140mm"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "通用型单极消融电极",
        "standard_name": "通用型单极消融电极",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "普通外科,骨科,心胸外科,泌尿外科,儿科外科,耳鼻喉科,眼科,口腔科,烧伤外科,整形外科,脊柱外科,乳腺外科",
        "description": "增阻防滑硅胶手柄，符合人体工学设计；可选针状/刀状；旋转可控制固定长度；A5型长度可调40-140mm；防止异常放电，工作时长可达8-12小时。可配合国产及进口各类高频电刀使用。",
        "scenarios": "除神经外科以外所有非腔镜手术中组织的切割和凝血",
        "variants": [
            {"model_name": "SWDJ-A1", "specs": {"电极长度": "35mm", "类型": "固定长度"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-A2", "specs": {"电极长度": "40mm", "类型": "固定长度"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-A3", "specs": {"电极长度": "90mm", "类型": "固定长度"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-A5", "specs": {"电极长度": "40-140mm（可调）", "类型": "伸缩型"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "刮吸型单极消融电极",
        "standard_name": "刮吸型单极消融电极",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "普通外科,肿瘤科,肝胆外科,腹腔镜手术",
        "description": "可控制刀头开关；尖头设计易做皮瓣分离；电极可360°旋转；吸烟管采用专业复合型材料；集组织消融、切割、刮扒、凝血、剥离、吸引六大功能。配有吸引装置能吸除手术中的烟雾、血液。",
        "scenarios": "普外、内脏、肿瘤等复杂手术，尤其适用于淋巴结清扫术、肝肿瘤切除术、腹膜后肿瘤切除术等",
        "variants": [
            {"model_name": "SWDJ-C1a", "specs": {"电极长度": "40mm"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-C1b", "specs": {"电极长度": "60/90mm"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-C1c", "specs": {"电极长度": "140mm"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "多功能LED带灯型单极消融电极",
        "standard_name": "多功能定制化单极消融电极",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "普通外科,胸外科,肝胆科,肛肠科,肿瘤科",
        "description": "辅助照明：提供术中双灯照明支持；可折弯可伸缩40-140mm；C2为不锈钢刀头，C3M为特氟龙绝缘涂层，C3F为三通管设计；吸烟功能可拉长；防止异常放电，工作时长可达8-12小时。",
        "scenarios": "适合深部操作的胸腔手术或盆腔手术，需要术中照明支持的复杂手术",
        "variants": [
            {"model_name": "SWDJ-C2", "specs": {"类别": "LED带灯型", "刀头材质": "不锈钢", "电极长度": "40-140mm", "特点": "可伸缩+术中照明"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-C3M", "specs": {"类别": "LED带灯型", "刀头材质": "特氟龙绝缘涂层", "电极长度": "40-140mm", "特点": "可伸缩+吸烟装置"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-C3F", "specs": {"类别": "LED带灯型", "刀头材质": "三通管", "电极长度": "40-140mm", "特点": "可伸缩+照明+吸烟"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "非粘性双极镊系列",
        "standard_name": "一次性使用不粘可控双极电凝镊",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "神经外科,脊柱外科,头颈外科,妇瘤科,儿科",
        "description": "人体工学设计久持不发烫；100%镊尖对齐零误差；一体化成型导电散热迅速；脚踏板开关无需使用负极板；可装配滴水装置控双侧滴水；独特镊尖散热回路设计；复合型合金材料镊尖不易粘连组织；工作时长可达8-12小时。",
        "scenarios": "神经外科手术，组织精细剥离和凝血操作，粘连要求高的科室",
        "variants": [
            {"model_name": "SWDJ-D1y", "specs": {"镊尖材质": "金/镀银", "电极长度": "195mm", "镊尖宽度": "0.2-0.9mm", "特点": "可配滴水装置"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-D2y", "specs": {"镊尖材质": "合金镀银", "电极长度": "235mm", "镊尖宽度": "0.2-0.9mm", "特点": "可配滴水装置"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-D3y", "specs": {"镊尖材质": "合金镀银", "电极长度": "215mm", "镊尖宽度": "0.2-0.9mm", "特点": "可配滴水装置"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-D4dy", "specs": {"镊尖材质": "合金/镀银", "电极长度": "152mm", "镊尖宽度": "0.2-0.9mm", "特点": "直镊"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-D5dy", "specs": {"镊尖材质": "合金/镀银", "电极长度": "125mm", "镊尖宽度": "0.2-1.2mm", "特点": "直镊"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "标准双极镊系列",
        "standard_name": "标准双极电凝镊",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "手足外科,耳鼻喉科,腺外科,乳腺外科,肿瘤妇科,显微外科,心胸外科,整形科,骨科",
        "description": "不锈钢精细抛光工程尖端；导电和散热迅速止血确切；可选配滴水装置降低组织粘结；可选配限时装置保证一次性使用；增强弹性强度使组织更易分离。",
        "scenarios": "外科手术中组织精细剥离和凝血操作，显微外科、心胸外科、耳鼻喉科、整形科、骨科等手术科室",
        "variants": [
            {"model_name": "SWDJ-E1", "specs": {"镊尖材质": "不锈钢", "电极长度": "195mm", "特点": "可配单侧滴水"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-E2", "specs": {"镊尖材质": "不锈钢", "电极长度": "235mm", "特点": "可配单侧滴水"}, "packaging": "80支/箱"},
            {"model_name": "DJ-E4e",  "specs": {"镊尖材质": "不锈钢", "电极长度": "152mm"}, "packaging": "80支/箱"},
            {"model_name": "SWDJ-E5e","specs": {"镊尖材质": "不锈钢", "电极长度": "125mm"}, "packaging": "80支/箱"},
        ],
        "qualifications": [],
    },
    {
        "name": "小切口电钩",
        "standard_name": "腹腔镜小切口电钩",
        "category": "电外科器械",
        "brand": "丹美医疗",
        "department": "腹腔镜外科,普通外科,妇科,泌尿外科",
        "description": "刀头可旋转随时改变电极方向；带不粘涂层电极头有效避免组织粘连；专业复合型材料吸烟管可拉长；吸烟管可控阀门；可更换电极杆；防止异常放电工作时长可达8-12小时。",
        "scenarios": "各种腹腔镜手术中对组织的切割、凝血、剥离、吸引",
        "variants": [
            {"model_name": "SWDJ-电钩", "specs": {"电极长度": "150-330mm", "直径": "3-5mm", "特点": "带吸烟功能+不粘涂层"}, "packaging": "40支/箱"},
        ],
        "qualifications": [],
    },
    # ── 手套系列 ──
    {
        "name": "一次性使用医用橡胶检查手套",
        "standard_name": "一次性使用医用橡胶检查手套",
        "category": "医用耗材 - 手套",
        "brand": "丹美医疗",
        "department": "全科,急诊科,门诊,检验科",
        "description": "主要材质天然橡胶胶乳，环氧乙烷灭菌，有效期2年。提供加厚麻面无粉、加厚麻面有粉、光面有粉三种表面形式。贴合手型，提供灵活操作触感，加厚设计增强耐磨防穿刺性能。",
        "scenarios": "医用检查、诊断、治疗、护理等操作，防止交叉感染",
        "variants": [
            {"model_name": "检查手套-6.5(S)", "specs": {"尺码": "6.5小号(S)", "表面": "可选麻面无粉/麻面有粉/光面有粉"}, "packaging": "50双/盒"},
            {"model_name": "检查手套-7.5(M)", "specs": {"尺码": "7.5中号(M)", "表面": "可选麻面无粉/麻面有粉/光面有粉"}, "packaging": "50双/盒"},
            {"model_name": "检查手套-8(L)",   "specs": {"尺码": "8大号(L)", "表面": "可选麻面无粉/麻面有粉/光面有粉"}, "packaging": "50双/盒"},
        ],
        "qualifications": [{"registration_number": "赣械注准20192140333", "expiry_date": None}],
    },
    {
        "name": "一次性使用灭菌橡胶外科手套",
        "standard_name": "一次性使用灭菌橡胶外科手套",
        "category": "医用耗材 - 手套",
        "brand": "丹美医疗",
        "department": "手术室,外科,牙科",
        "description": "天然橡胶材质，环氧乙烷灭菌，有效期2年。分左右手设计，贴合手型。加厚耐磨不易破损，密封性好。符合灭菌标准，适用于外科手术、牙科、诊疗、实验等场景。",
        "scenarios": "所有需要无菌操作的医疗、外科及防护场合",
        "variants": [
            {"model_name": "外科手套-S(6.5)", "specs": {"尺码": "S(6.5)"}, "packaging": "50副/盒"},
            {"model_name": "外科手套-M(7)",   "specs": {"尺码": "M(7)"}, "packaging": "50副/盒"},
            {"model_name": "外科手套-L(7.5)", "specs": {"尺码": "L(7.5)"}, "packaging": "50副/盒"},
            {"model_name": "外科手套-XL(8)",  "specs": {"尺码": "XL(8)"}, "packaging": "50副/盒"},
        ],
        "qualifications": [{"registration_number": "赣械注准20162140332", "expiry_date": None}],
    },
    {
        "name": "医用薄膜手套",
        "standard_name": "一次性使用医用防护手套",
        "category": "医用耗材 - 手套",
        "brand": "丹美医疗",
        "department": "全科,门诊,检验科",
        "description": "采用PE聚乙烯材质，表面带有防滑纹理，非灭菌。防护率高达99.99%，防滑设计贴合手掌，材质强韧耐拉扯，具有防油污功能。",
        "scenarios": "医疗检查、诊疗操作等需要卫生隔离和手部防护的场景",
        "variants": [
            {"model_name": "薄膜手套-中号", "specs": {"材质": "PE聚乙烯", "尺码": "中号", "灭菌": "非灭菌"}, "packaging": "100只/袋"},
        ],
        "qualifications": [{"registration_number": "械备2020012"}],
    },
    # ── 手术系列 ──
    {
        "name": "医用外科口罩",
        "standard_name": "医用外科口罩",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "全科,手术室,门诊,ICU",
        "description": "三层结构：亲肤无纺布内层+高效熔喷布过滤层+无纺布外层。细菌过滤效率（BFE）≥95%，执行标准YY 0469-2011。隐形可塑软鼻夹，提供经环氧乙烷灭菌的无菌型和非无菌型。有效期2年，注册证有效期至2030年12月21日。",
        "scenarios": "临床医务人员有创操作过程中佩戴，日常通勤、医疗美容、门诊护理等",
        "variants": [
            {"model_name": "外科口罩-A型(绑带式)", "specs": {"佩戴方式": "绑带式", "尺寸": "大/中/小/特小"}, "packaging": "10个/包"},
            {"model_name": "外科口罩-B型(耳挂式)", "specs": {"佩戴方式": "耳挂式", "尺寸": "大/中/小"}, "packaging": "10个/包"},
        ],
        "qualifications": [{"registration_number": "赣械注准20202140650", "expiry_date": "2030-12-21"}],
    },
    {
        "name": "一次性使用手术衣",
        "standard_name": "一次性使用手术衣",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "手术室,外科",
        "description": "SMS（纺粘-熔喷-纺粘）非织造布，防水透气防飞沫，厚实耐用。系带式领口与腰间系带可自由调节，螺旋纹/针织袖口舒适贴合。环氧乙烷灭菌，独立密封包装即拆即用。执行标准YY/T0506.2-2016。",
        "scenarios": "各种外科手术操作、门诊检查等需要无菌或洁净防护的场景",
        "variants": [
            {"model_name": "手术衣-大号(130cm)", "specs": {"尺寸": "130cm×130cm"}, "packaging": "1套/袋,100套/箱"},
            {"model_name": "手术衣-中号(125cm)", "specs": {"尺寸": "125cm×125cm"}, "packaging": "1套/袋,100套/箱"},
            {"model_name": "手术衣-小号(120cm)", "specs": {"尺寸": "120cm×120cm"}, "packaging": "1套/袋,100套/箱"},
        ],
        "qualifications": [{"registration_number": "赣械注准20192140334"}],
    },
    {
        "name": "一次性使用手术单",
        "standard_name": "一次性使用手术单（灭菌级）",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "手术室,外科,换药室",
        "description": "薄型粘合法非织造布复合防水层，环氧乙烷灭菌，有效期2年。质地柔软有立体压痕，防水防油不易漏液，有效隔菌防污。独立包装撕开即用，可定制尺寸。",
        "scenarios": "所有需要无菌隔离的医疗操作场景，各类外科手术、检查、换药等",
        "variants": [
            {"model_name": "手术单-40×50", "specs": {"规格": "40×50cm"}, "packaging": "100件/箱"},
            {"model_name": "手术单-80×120", "specs": {"规格": "80×120cm"}, "packaging": "100件/箱"},
            {"model_name": "手术单-100×200", "specs": {"规格": "100×200cm"}, "packaging": "100件/箱"},
        ],
        "qualifications": [{"registration_number": "赣械注准20202140116"}],
    },
    {
        "name": "医用纱布敷料",
        "standard_name": "医用纱布敷料",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "全科,换药室,急诊,家庭",
        "description": "脱脂棉纱布，柔软亲肤透气性好，吸液量大。经纬线紧密编织不易跑纱。A型经环氧乙烷灭菌，B型未灭菌。有效期2年，独立包装方便取用。",
        "scenarios": "吸渗护创、无菌防护、洁净擦拭、医疗机构和家庭作敷料使用",
        "variants": [
            {"model_name": "纱布敷料-A型(已灭菌)", "specs": {"类型": "A型", "灭菌": "已灭菌"}, "packaging": "2片/袋或10片/袋"},
            {"model_name": "纱布敷料-B型(未灭菌)", "specs": {"类型": "B型", "灭菌": "未灭菌"}, "packaging": "2片/袋或10片/袋"},
        ],
        "qualifications": [
            {"registration_number": "赣械注准20162140331", "production_license": "赣药监械生产许20160142号"}
        ],
    },
    {
        "name": "一次性使用医用手术帽",
        "standard_name": "一次性使用医用手术帽",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "手术室,外科,ICU,门诊,实验室",
        "description": "非织造布材料，亲肤透气，长时间佩戴不易闷热。圆帽和条帽两种款式，条帽带可自动调节松紧带，适应不同头围。能有效阻隔操作者头发、皮屑脱落，严控环境洁净度。",
        "scenarios": "手术室、临床护理、实验室、食品加工等多种需要控制洁净环境的场景",
        "variants": [
            {"model_name": "手术帽-圆帽", "specs": {"类型": "圆帽", "材质": "非织造布"}, "packaging": "10只/包,250包/箱"},
            {"model_name": "手术帽-条帽", "specs": {"类型": "条帽", "材质": "非织造布", "特点": "可调节松紧带"}, "packaging": "10只/包,300包/箱"},
        ],
        "qualifications": [{"registration_number": "赣洪械备20220012"}],
    },
    {
        "name": "医疗隔离衣",
        "standard_name": "一次性使用隔离衣",
        "category": "医用耗材 - 手术系列",
        "brand": "丹美医疗",
        "department": "门诊,病房,检验室,急诊",
        "description": "SMS非织造布，防水透气厚实耐用。系带领口可调节，螺旋纹/针织袖口，腰部系带。普通式/褂式/反穿式三种款式，尺寸175/180/185cm。非无菌提供，独立包装，一次性使用。有效期2年。",
        "scenarios": "医疗机构门诊、病房、检验室等普通隔离使用",
        "variants": [
            {"model_name": "隔离衣-175cm", "specs": {"尺寸": "175cm", "款式": "普通式/褂式/反穿式"}, "packaging": "1套/袋,100套/箱"},
            {"model_name": "隔离衣-180cm", "specs": {"尺寸": "180cm"}, "packaging": "1套/袋,100套/箱"},
            {"model_name": "隔离衣-185cm", "specs": {"尺寸": "185cm"}, "packaging": "1套/袋,100套/箱"},
        ],
        "qualifications": [{"registration_number": "赣洪械备20200050"}],
    },
]

FAQS = [
    {"question": "你们的消融电极可以兼容哪些高频电刀主机？", "answer": "我们的消融电极（通用型SWDJ-A系列、刮吸型SWDJ-C系列等）可配合国产及进口各类高频电刀主机使用，兼容性强，无需更换主机即可使用。"},
    {"question": "SWDJ-B2钨金精准刀和普通不锈钢电极有什么区别？", "answer": "SWDJ-B2采用钨金材质（熔点超3400°C），比普通不锈钢耐受更高温度，在高温环境下不易变形、溶解气化或产生粘连。针尖直径仅0.06mm，切割更精细，适合整形、口腔颌面、耳鼻喉等精细手术。"},
    {"question": "非粘性双极镊和标准双极镊有什么区别？", "answer": "非粘性双极镊（SWDJ-D系列）采用复合型合金材料，配备滴水装置，不易粘连组织，特别适合神经外科等粘连要求高的科室。标准双极镊（SWDJ-E系列）采用不锈钢材质，性价比更高，适合手足外科、耳鼻喉科、乳腺外科等常规手术。"},
    {"question": "消融电极有注册证吗？资质齐全吗？", "answer": "我们的产品均持有相应的医疗器械注册证，如检查手套（赣械注准20192140333）、外科手套（赣械注准20162140332）、外科口罩（赣械注准20202140650）、手术衣（赣械注准20192140334）、纱布敷料（赣械注准20162140331）等。电极系列资质信息可联系客服获取最新证书。"},
    {"question": "手术帽和隔离衣有哪些款式？", "answer": "手术帽分圆帽和条帽两种，条帽带可自动调节松紧带。隔离衣有普通式、褂式、反穿式三种款式，尺寸175/180/185cm可选，SMS材质防水透气，一次性使用，注册证号：赣洪械备20200050。"},
    {"question": "外科手套和检查手套有什么区别？", "answer": "外科手套（赣械注准20162140332）经环氧乙烷灭菌，达到无菌级标准，适用于外科手术等无菌操作。检查手套（赣械注准20192140333）同样灭菌，用于一般检查和诊疗操作，提供多种尺码（S/M/L）和表面处理（麻面无粉/麻面有粉/光面有粉）。"},
    {"question": "医用口罩的过滤效率是多少？", "answer": "我们的医用外科口罩（赣械注准20202140650）执行YY 0469-2011标准，细菌过滤效率（BFE）≥95%，三层结构（亲肤无纺布+熔喷布+无纺布），注册证有效期至2030年12月21日，提供绑带式(A型)和耳挂式(B型)两种。"},
    {"question": "丹美医疗是什么公司？", "answer": "丹美医疗成立于2001年，专注医疗器械二十余年。拥有自主研发生产的源头工厂，配备智能化洁净车间和先进生产线。连续8年成为当地纳税先进企业，江西省医疗器械行业协会副会长单位。产品覆盖全国超千家医院，并出口东南亚、中东及欧美。官网：www.danmei-medical.com，联系电话：0791-85638187。"},
    {"question": "双极镊需要负极板吗？", "answer": "使用双极镊时不需要负极板，脚踏板开关激活即可，这是双极电凝的显著优势。而单极消融电极则需要配合使用中性电极（负极板）。"},
    {"question": "SWDJ-A5伸缩型电极的优点是什么？", "answer": "SWDJ-A5长度可调整40-140mm，术中无需频繁更换电极。深部、浅部手术可由一支电极完成，增加临床灵活性并提高效率。电极杆可根据医生使用习惯弯折调整角度，线路板全密封安全设计，防止液体渗漏和意外漏电。"},
]

# ──────────────────────────────────────────────
# 导入逻辑
# ──────────────────────────────────────────────
import json

def run():
    with engine.connect() as conn:
        # 清空旧数据（按外键顺序）
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        conn.execute(text("DELETE FROM faqs"))
        conn.execute(text("DELETE FROM qualifications"))
        conn.execute(text("DELETE FROM models"))
        conn.execute(text("DELETE FROM products"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        conn.commit()
        print("已清空旧数据")

        for prod in PRODUCTS:
            # 插入产品
            result = conn.execute(text("""
                INSERT INTO products (name, standard_name, category, brand, department, description, scenarios, status, created_at, updated_at)
                VALUES (:name, :standard_name, :category, :brand, :department, :description, :scenarios, 'active', NOW(), NOW())
            """), {
                "name": prod["name"],
                "standard_name": prod["standard_name"],
                "category": prod["category"],
                "brand": prod["brand"],
                "department": prod["department"],
                "description": prod["description"],
                "scenarios": prod["scenarios"],
            })
            product_id = result.lastrowid

            # 插入型号
            for v in prod["variants"]:
                conn.execute(text("""
                    INSERT INTO models (product_id, model_name, specs, packaging, stock_status)
                    VALUES (:pid, :model_name, :specs, :packaging, 'in_stock')
                """), {
                    "pid": product_id,
                    "model_name": v["model_name"],
                    "specs": json.dumps(v.get("specs", {}), ensure_ascii=False),
                    "packaging": v.get("packaging", ""),
                })

            # 插入资质
            for q in prod.get("qualifications", []):
                conn.execute(text("""
                    INSERT INTO qualifications (product_id, registration_number, production_license, expiry_date)
                    VALUES (:pid, :reg, :lic, :exp)
                """), {
                    "pid": product_id,
                    "reg": q.get("registration_number", ""),
                    "lic": q.get("production_license", ""),
                    "exp": q.get("expiry_date") or None,
                })

            print(f"  导入: {prod['name']}（{len(prod['variants'])}个型号）")

        conn.commit()

        # 插入 FAQ
        for faq in FAQS:
            conn.execute(text("""
                INSERT INTO faqs (question, standard_question, answer, related_products, tags, updated_at)
                VALUES (:q, :sq, :a, '[]', '[]', NOW())
            """), {"q": faq["question"], "sq": faq["question"], "a": faq["answer"]})
        conn.commit()
        print(f"已导入 {len(FAQS)} 条 FAQ")

    print(f"\n共导入 {len(PRODUCTS)} 个产品")

if __name__ == "__main__":
    run()
