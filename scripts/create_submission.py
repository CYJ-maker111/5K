from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches as PptInches
from pptx.util import Pt as PptPt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "submission"
BLACK = PptRGBColor(7, 10, 5)
DARK = PptRGBColor(5, 12, 9)
GREEN = PptRGBColor(191, 226, 82)
OFFWHITE = PptRGBColor(209, 206, 201)
MUTED = PptRGBColor(116, 132, 103)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    create_deck(OUT / "图像检索系统汇报PPT_RHINE风格.pptx")
    create_doc(OUT / "图像检索系统设计文档.docx")
    print(OUT / "图像检索系统汇报PPT_RHINE风格.pptx")
    print(OUT / "图像检索系统设计文档.docx")


def create_deck(path: Path) -> None:
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)

    slides = [
        ("WELCOME TO", "IMAGE RETRIEVAL SYSTEM", "INTERNAL DATABASE / OBJECT INSTANCE SEARCH"),
        ("PERMISSION AUTHORIZED", "项目任务与交付范围", "Python 完整系统 / OpenCV 特征提取 / Web 查询界面 / Word 文档 / 汇报 PPT / 演示视频"),
        ("SELECTING FILES", "CONTENT", "01 背景与目标\n02 系统架构\n03 核心算法\n04 工程实现\n05 实验评估\n06 使用流程"),
        ("CHAPTER 1", "实例级目标检索问题", "输入一张查询图像，在 5063 张 Oxford 风格建筑图像中返回包含相同目标的其他图像。难点来自视角变化、尺度变化、遮挡、重复纹理和背景干扰。"),
        ("CHAPTER 2", "系统总体架构", "离线阶段构建视觉词表与 TF-IDF 索引；在线阶段提取查询特征、召回候选图像、执行空间验证并在界面展示 Top-K 结果。"),
        ("CORE MODULE", "OpenCV 局部特征", "默认使用 ORB：速度快、无需额外模型、适合课程展示；保留 SIFT 参数作为精度优先选项。每张图像保存关键点坐标、局部描述子和图像尺寸。"),
        ("CORE MODULE", "视觉词袋与 TF-IDF", "使用 KMeans 将局部描述子聚类为视觉词，把图像表示成视觉词直方图，并使用 IDF 降低高频重复纹理的影响。"),
        ("FAST MATCHING", "空间验证重排", "第一阶段用词袋相似度快速召回；第二阶段用 KNN 匹配、ratio test 和 RANSAC 单应性估计统计内点数，提高同一目标结果的排名。"),
        ("INTERFACE", "Web 检索界面", "FastAPI 提供接口，前端支持数据库样例选择和外部图像上传。结果卡片展示缩略图、综合得分、BoW 得分、空间内点数和共享视觉词。"),
        ("EVALUATION", "实验评价", "基于 groundtruth.json 计算 AP、mAP 和 P@10。小规模测试索引用于验证流程，完整索引用于最终展示与量化评价。"),
        ("RUNBOOK", "完整使用流程", "安装依赖 -> 构建索引 -> 启动 Web 服务 -> 浏览器检索 -> 运行评价脚本 -> 生成提交材料。RTX 4060 默认不参与，主要耗时来自 CPU 特征提取和 KMeans。"),
        ("POWERED BY RHINE LAB", "总结与改进", "系统复现了论文中的大视觉词表、倒排检索思想和快速空间匹配主线。后续可扩展真正倒排文件、深度局部特征、GPU 向量检索和匹配连线可视化。"),
    ]

    for i, (kicker, title, body) in enumerate(slides, 1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        paint_background(slide, i)
        add_header(slide, kicker, i, len(slides))
        if i == 1:
            add_cover(slide, title, body)
        elif i == 3:
            add_content_slide(slide, title, body)
        else:
            add_title_body(slide, title, body)
            if i in {5, 6, 7, 8, 9}:
                add_system_panel(slide, i)
    prs.save(path)


def paint_background(slide, index: int) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BLACK
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(0), PptInches(0), PptInches(13.333), PptInches(0.22))
    band.fill.solid()
    band.fill.fore_color.rgb = GREEN if index % 2 else DARK
    band.line.fill.background()
    for x in [0.42, 12.58]:
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(x), PptInches(0.7), PptInches(0.02), PptInches(5.9))
        line.fill.solid()
        line.fill.fore_color.rgb = PptRGBColor(44, 64, 36)
        line.line.fill.background()
    accent = slide.shapes.add_shape(MSO_SHAPE.RIGHT_TRIANGLE, PptInches(10.9), PptInches(5.2), PptInches(2.2), PptInches(2.2))
    accent.fill.solid()
    accent.fill.fore_color.rgb = PptRGBColor(18, 34, 20)
    accent.line.fill.background()


def add_header(slide, kicker: str, index: int, total: int) -> None:
    box = slide.shapes.add_textbox(PptInches(0.72), PptInches(0.46), PptInches(5.8), PptInches(0.38))
    p = box.text_frame.paragraphs[0]
    p.text = kicker
    p.font.name = "Consolas"
    p.font.size = PptPt(12)
    p.font.bold = True
    p.font.color.rgb = GREEN
    page = slide.shapes.add_textbox(PptInches(11.2), PptInches(0.45), PptInches(1.3), PptInches(0.35))
    pp = page.text_frame.paragraphs[0]
    pp.text = f"{index:02d}/{total:02d}"
    pp.alignment = PP_ALIGN.RIGHT
    pp.font.name = "Consolas"
    pp.font.size = PptPt(12)
    pp.font.color.rgb = MUTED


def add_cover(slide, title: str, body: str) -> None:
    t = slide.shapes.add_textbox(PptInches(0.88), PptInches(1.55), PptInches(11.2), PptInches(1.8))
    p = t.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Arial Black"
    p.font.size = PptPt(47)
    p.font.bold = True
    p.font.color.rgb = OFFWHITE
    sub = slide.shapes.add_textbox(PptInches(0.94), PptInches(3.38), PptInches(8.5), PptInches(0.6))
    sp = sub.text_frame.paragraphs[0]
    sp.text = body
    sp.font.name = "Consolas"
    sp.font.size = PptPt(18)
    sp.font.color.rgb = GREEN
    card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(0.95), PptInches(4.82), PptInches(5.0), PptInches(0.86))
    card.fill.solid()
    card.fill.fore_color.rgb = DARK
    card.line.color.rgb = GREEN
    cp = card.text_frame.paragraphs[0]
    cp.text = "OBJECT RETRIEVAL WITH LARGE VOCABULARIES"
    cp.font.name = "Consolas"
    cp.font.size = PptPt(12)
    cp.font.color.rgb = OFFWHITE


def add_content_slide(slide, title: str, body: str) -> None:
    add_title_body(slide, title, "")
    y = 2.15
    for idx, line in enumerate(body.splitlines(), 1):
        row = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(1.35), PptInches(y), PptInches(10.4), PptInches(0.58))
        row.fill.solid()
        row.fill.fore_color.rgb = DARK if idx % 2 else PptRGBColor(12, 21, 14)
        row.line.color.rgb = PptRGBColor(45, 65, 38)
        p = row.text_frame.paragraphs[0]
        p.text = line
        p.font.name = "Microsoft YaHei"
        p.font.size = PptPt(19)
        p.font.color.rgb = OFFWHITE
        y += 0.72


def add_title_body(slide, title: str, body: str) -> None:
    title_box = slide.shapes.add_textbox(PptInches(0.9), PptInches(1.18), PptInches(10.9), PptInches(0.9))
    p = title_box.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.size = PptPt(34)
    p.font.bold = True
    p.font.color.rgb = OFFWHITE
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(0.94), PptInches(2.14), PptInches(2.2), PptInches(0.05))
    rule.fill.solid()
    rule.fill.fore_color.rgb = GREEN
    rule.line.fill.background()
    body_box = slide.shapes.add_textbox(PptInches(0.96), PptInches(2.55), PptInches(6.6), PptInches(2.8))
    bp = body_box.text_frame.paragraphs[0]
    bp.text = body
    bp.font.name = "Microsoft YaHei"
    bp.font.size = PptPt(22)
    bp.font.color.rgb = OFFWHITE


def add_system_panel(slide, index: int) -> None:
    x = PptInches(8.15)
    y = PptInches(2.3)
    panel = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, PptInches(3.8), PptInches(3.05))
    panel.fill.solid()
    panel.fill.fore_color.rgb = DARK
    panel.line.color.rgb = GREEN
    labels = {
        5: ["Image DB", "Feature", "Index", "Search"],
        6: ["ORB/SIFT", "Keypoints", "Descriptor", "Vector"],
        7: ["KMeans", "Visual Word", "TF-IDF", "Cosine"],
        8: ["KNN", "Ratio Test", "RANSAC", "Inliers"],
        9: ["Upload", "API", "Rank", "Gallery"],
    }.get(index, ["Build", "Query", "Verify", "Show"])
    yy = 2.58
    for label in labels:
        node = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PptInches(8.55), PptInches(yy), PptInches(3.0), PptInches(0.42))
        node.fill.solid()
        node.fill.fore_color.rgb = PptRGBColor(15, 28, 17)
        node.line.color.rgb = PptRGBColor(67, 93, 51)
        p = node.text_frame.paragraphs[0]
        p.text = label
        p.font.name = "Consolas"
        p.font.size = PptPt(13)
        p.font.color.rgb = GREEN
        yy += 0.58


def create_doc(path: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    styles = doc.styles
    styles["Normal"].font.name = "宋体"
    styles["Normal"].font.size = Pt(10.5)
    for style_name in ["Heading 1", "Heading 2", "Heading 3"]:
        styles[style_name].font.name = "黑体"
        styles[style_name].font.color.rgb = RGBColor(7, 10, 5)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("基于 OpenCV 局部特征的图像检索系统设计文档")
    r.bold = True
    r.font.name = "黑体"
    r.font.size = Pt(22)
    sub = doc.add_paragraph("参考论文：Object Retrieval with Large Vocabularies and Fast Spatial Matching")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    topics = {}
    gt = ROOT / "groundtruth.json"
    if gt.exists():
        topics = json.loads(gt.read_text(encoding="utf-8"))
    image_count = len(list((ROOT / "images").glob("*.jpg"))) if (ROOT / "images").exists() else 0

    sections = build_doc_sections(image_count, len(topics))
    for heading, paragraphs in sections:
        doc.add_heading(heading, level=1)
        for text in paragraphs:
            p = doc.add_paragraph(text)
            p.paragraph_format.first_line_indent = Pt(21)
            p.paragraph_format.line_spacing = 1.35

    doc.add_heading("附录 A：运行命令", level=1)
    for cmd in [
        "py -m pip install -r requirements.txt",
        "py scripts/build_index.py --images images --output outputs/index --vocab-size 1024 --max-features 1200",
        "py -m image_retrieval.web_app --index outputs/index --images images --host 127.0.0.1 --port 8000",
        "py scripts/evaluate.py --index outputs/index --images images --groundtruth groundtruth.json --output outputs/evaluation.csv",
    ]:
        doc.add_paragraph(cmd)
    doc.save(path)


def build_doc_sections(image_count: int, topic_count: int) -> list[tuple[str, list[str]]]:
    return [
        ("一、项目背景与研究意义", [
            f"本项目面向实例级目标图像检索任务，要求用户在界面输入一张查询图像后，系统能够从数据库中返回其他包含相同目标的图像。当前数据目录包含约 {image_count} 张 Oxford 风格建筑图像，标注文件包含 {topic_count} 个检索主题。与普通图像分类不同，实例检索并不只判断图像属于哪一类，而是判断两张图像中是否出现同一个具体对象，例如同一栋建筑、同一处立面或同一个局部结构。因此，系统必须在视角变化、尺度变化、光照变化、遮挡、背景干扰和重复纹理存在的情况下，仍然识别出稳定的局部视觉证据。",
            "参考论文 Object Retrieval with Large Vocabularies and Fast Spatial Matching 提出了经典的实例检索范式：首先提取图像局部不变特征，再把局部描述子量化为视觉词，利用类似文本检索的词袋模型和倒排文件进行高效召回，最后通过空间几何一致性验证对候选结果进行重排。该思想的价值在于把图像检索拆成两个互补阶段：词袋模型负责快速找到可能相关的图像，空间匹配负责判断这些图像是否真的包含同一个目标。",
            "本系统在课程项目约束下复现上述主线，并做出工程化简化。系统使用 Python 实现，核心图像处理调用 OpenCV；特征提取默认使用 ORB，也支持 SIFT；视觉词表使用 KMeans 构建；图像表示采用 TF-IDF 加 L2 归一化；候选重排使用 KNN 匹配、ratio test 和 RANSAC 单应性估计。最终通过 FastAPI 和原生前端页面提供可交互查询界面，并通过评价脚本输出 AP、mAP 和 P@10 等指标。",
        ]),
        ("二、需求分析", [
            "系统功能需求分为离线索引、在线检索、界面展示和实验评价四个部分。离线索引负责扫描图片目录、读取图片、提取局部特征、采样描述子、训练视觉词表、生成每张图片的视觉词直方图并保存索引文件。在线检索负责接收查询图像，计算查询向量，召回候选图像，并对候选结果进行空间验证。界面展示负责提供上传图片和选择数据库图片两种输入方式，并以图文卡片方式展示检索结果。实验评价负责读取 groundtruth.json，计算每个查询的平均精度和前十结果精度。",
            "系统非功能需求主要包括稳定性、可解释性、可扩展性和可复现实验。稳定性要求系统能够处理空描述子、损坏图像、索引路径错误、图片路径错误和上传临时文件清理等情况。可解释性要求不仅给出排序，还要展示综合得分、词袋相似度、共享视觉词数量和空间内点数，使结果排序有可说明依据。可扩展性要求特征类型、词表大小、最大特征点数、描述子采样量和返回数量都可以通过命令行参数调整。可复现实验要求索引和评价脚本独立于界面，可在同一套索引文件上反复运行。",
            "从用户角度看，系统应当具备清晰的使用流程。用户首先安装依赖，然后构建索引，再启动本地 Web 服务，最后在浏览器中完成查询。为了降低第一次运行风险，系统提供小规模索引构建命令，用户可以先用 100 张图片和较小词表验证环境，再构建完整索引。完整索引构建完成后，系统可用于正式展示和评价。"
        ]),
        ("三、总体架构设计", [
            "系统采用离线构建与在线服务分离的架构。离线阶段由 scripts/build_index.py 启动，输入是 images 图像目录，输出是 outputs/index 索引目录。索引目录中包含 metadata.json、vocabulary.npy、idf.npy、histograms.npy 和 features.pkl。metadata.json 保存图像列表、特征方法、最大特征点数和词表大小；vocabulary.npy 保存视觉词聚类中心；idf.npy 保存视觉词 IDF 权重；histograms.npy 保存所有图像的归一化 TF-IDF 向量；features.pkl 保存每张图像的关键点坐标和局部描述子，用于后续空间验证。",
            "在线阶段由 image_retrieval/web_app.py 提供服务。应用启动时加载索引文件和图像目录，注册首页、样例列表、图片访问和检索接口。浏览器访问首页后，前端先请求 /api/samples 获取若干数据库样例图像，用户可以直接选择其中一张作为查询，也可以上传外部图片。提交查询后，后端执行完整检索流程并返回 JSON。前端根据 JSON 动态生成结果网格。",
            "该架构的优点是职责边界清晰。耗时较高的图像特征提取、KMeans 聚类和索引构建只在离线阶段执行一次；在线阶段只处理单张查询图像和有限数量候选图像，因此响应时间可控。索引文件采用普通 JSON、NumPy 数组和 pickle 文件，便于调试、复制和重建。Web 服务、评价脚本和命令行测试都复用同一个 ImageRetrievalIndex 类，避免多套检索逻辑不一致。"
        ]),
        ("四、数据模型与文件组织", [
            "LocalFeatures 是系统的基础数据结构，包含 image_name、keypoints、descriptors 和 shape。image_name 用于关联图像文件；keypoints 保存关键点二维坐标；descriptors 保存 ORB 或 SIFT 描述子；shape 保存图像尺寸。由于 OpenCV 的 KeyPoint 对象不便直接序列化，系统只保存后续匹配和几何验证需要的关键点坐标，从而降低索引文件复杂度。",
            "SearchResult 是检索输出的数据结构，包含 image_name、score、bow_score、spatial_inliers 和 shared_words。score 是最终综合得分，bow_score 是词袋阶段相似度，spatial_inliers 是 RANSAC 空间验证内点数，shared_words 是查询图像和候选图像共同出现的视觉词数量。界面展示这些字段可以帮助用户理解排序原因。例如某张图像 BoW 分数较高但空间内点较低，说明它可能只是在局部纹理上相似；某张图像空间内点较高，则更可能包含同一目标。",
            "项目文件组织强调可读性。image_retrieval/features.py 负责特征提取，image_retrieval/index.py 负责索引构建和检索，image_retrieval/evaluation.py 负责评价指标，image_retrieval/web_app.py 负责 Web 界面。scripts 目录保存可直接运行的脚本，包括构建索引、评价和生成提交材料。README.md 记录完整使用流程和常见问题。"
        ]),
        ("五、局部特征提取设计", [
            "局部特征是实例检索的基础。系统默认选择 ORB，原因是 ORB 速度快、描述子紧凑、无需额外模型和 GPU，并且 OpenCV pip 版本通常直接支持。ORB 通过 FAST 关键点检测和 BRIEF 描述子改进获得旋转不变性，描述子为二进制向量，使用 Hamming 距离匹配效率较高。对于课程项目和 5000 张左右图像规模，ORB 能够在较短时间内完成索引构建和在线查询。",
            "系统也保留 SIFT 选项。SIFT 对尺度变化和光照变化更鲁棒，描述能力通常优于 ORB，但计算成本更高，描述子维度也更大。用户可以在构建索引时使用 --method sift 切换。为了保持索引一致性，在线查询会读取 metadata.json 中记录的特征方法，并使用相同方法提取查询特征。",
            "图像读取使用 cv2.imdecode 和 numpy.fromfile，而不是简单的 cv2.imread。这样做可以更好地处理 Windows 中文路径或特殊字符路径。读取后图像转为灰度，并按最长边上限进行缩放。缩放的目的不是改变检索语义，而是避免超大图像产生过多特征点，导致索引构建和匹配时间失控。最大特征点数由 max_features 控制，用户可根据速度和精度需求调整。"
        ]),
        ("六、视觉词表与 TF-IDF 表示", [
            "视觉词表构建借鉴文本检索中的词典思想。系统把所有图像提取出的局部描述子看作高维空间中的样本，通过 KMeans 聚类得到若干聚类中心，每个中心对应一个视觉词。词表大小由 vocab_size 参数控制。词表越大，局部结构区分能力越强，但聚类耗时和量化成本也越高；词表过小，不同结构会被分配到同一视觉词，检索容易受重复纹理干扰。",
            "构建每张图像的直方图时，系统把该图像的每个描述子分配到最近的视觉词，然后统计词频。为了避免特征点数量不同导致直方图不可比较，系统先对词频做归一化；为了降低极高频词的支配作用，系统对词频进行平方根变换；随后乘以 IDF 权重，使在很多图像中频繁出现的视觉词权重降低，使更有区分度的视觉词权重提高。",
            "最终每张图像表示为 L2 归一化后的 TF-IDF 向量。在线查询时，系统对查询图像执行同样的特征提取、视觉词量化和 TF-IDF 加权。由于数据库向量和查询向量都已归一化，二者点积即可视为余弦相似度。该计算方式简单、稳定，并且在几千张图像规模下足够快速。"
        ]),
        ("七、候选召回与空间验证", [
            "词袋模型能够快速召回候选图像，但它忽略了局部特征之间的空间布局。例如两栋不同建筑可能都有大量相似的窗户、砖墙和拱门，如果只看视觉词频，它们可能获得较高相似度。参考论文强调 fast spatial matching 的原因正是如此：实例检索不能只判断局部视觉元素是否相似，还要判断这些元素是否以合理的几何关系同时出现。",
            "本系统对词袋分数最高的一批候选图像执行空间验证。具体过程是使用 BFMatcher 进行 KNN 描述子匹配，然后用 Lowe ratio test 过滤不可靠匹配。若保留匹配点数量足够多，则调用 cv2.findHomography，通过 RANSAC 估计查询图像和候选图像之间的单应矩阵。RANSAC 会反复采样匹配点并寻找支持同一几何变换的内点集合，内点数量越高，说明两张图像越可能包含同一平面目标或相似视角下的同一建筑结构。",
            "最终排序分数由词袋相似度和空间内点奖励组成。系统对空间内点数设置上限，避免极少数候选因为局部重复结构产生过大加分。该策略在工程上较稳健：词袋分数保证召回范围，空间验证提升准确排序。即使某些图像无法估计稳定单应性，系统仍然可以返回词袋相似候选，不会因为空间验证失败而完全中断。"
        ]),
        ("八、Web 界面设计", [
            "Web 界面采用 FastAPI 后端和原生 HTML、CSS、JavaScript 前端。选择这种方案的原因是项目重点在图像检索算法，不需要引入复杂前端框架。FastAPI 提供 /api/samples、/api/search 和 /images/{image_name} 等接口，前端通过 fetch 访问接口并动态渲染结果。界面支持两种查询方式：从数据库样例中选择图像，或上传外部图像。",
            "界面视觉设计参考用户提供的 RHINE LAB 风格 PPT，采用黑绿色高对比配色、内部数据库感的英文标签和卡片式结果区域。页面顶部说明系统方法，左侧是查询控制区，右侧是结果展示区。结果卡片包含缩略图、文件名、综合分数、BoW 分数、空间内点数和共享视觉词数量。布局在桌面端为两栏，在窄屏设备自动变为单栏。",
            "为了提升可用性，后端对常见错误返回明确提示。例如索引目录不存在、图像目录不存在、未选择查询图像、查询图像不存在等情况都会给出可读错误。前端在请求失败时会把错误信息显示在结果区，避免用户只看到按钮无反应。上传外部图片时，后端使用临时文件完成检索后立即清理，避免工作目录积累无用文件。"
        ]),
        ("九、实验评价设计", [
            "系统提供 scripts/evaluate.py 用于实验评价。评价脚本加载索引和 groundtruth.json，对标注中的每个主题和查询图像执行检索。groundtruth.json 中 good 和 ok 被视为相关图像，junk 不计入相关集合。对每个查询，系统计算 Average Precision、Precision@10 和前十结果相关命中数，并把结果保存为 CSV 文件。",
            "Average Precision 衡量完整排序质量。它在每次遇到相关图像时计算当前 precision，并对相关命中求平均。mAP 是所有查询 AP 的平均值，是实例检索常用指标。Precision@10 更关注用户界面第一页效果，因为实际使用时用户通常只查看排名靠前的结果。两类指标结合可以同时评价整体排序能力和界面展示效果。",
            "评价结果受参数影响明显。小词表和少量特征适合快速验证流程，但精度通常较低；完整词表和更多特征点能提升召回质量，但耗时增加。ORB 速度较快，SIFT 精度通常更好但构建更慢。空间验证候选数量 rerank_k 也会影响结果：候选太少可能错过正确图像，候选太多则在线查询时间增加。"
        ]),
        ("十、性能分析与硬件估计", [
            "当前系统不是深度学习训练流程，所谓训练主要指 KMeans 视觉词表训练和索引构建。默认 OpenCV pip 版本主要使用 CPU，RTX 4060 基本不会参与计算。索引构建耗时主要来自三部分：读取和缩放图像、提取 ORB 或 SIFT 特征、对采样描述子执行 KMeans 聚类。在线查询耗时主要来自查询特征提取、向量相似度计算和候选空间验证。",
            "在约 5063 张图像的数据规模下，小规模验证索引通常只需数秒到十几秒；500 张图、256 词、600 特征的快速演示索引预计约 1 到 5 分钟；完整 ORB 索引，1024 词、1200 特征，预计约 10 到 35 分钟；完整 SIFT 索引，2048 词、1600 特征，预计约 30 到 90 分钟。实际耗时取决于 CPU 核心数、内存、硬盘速度、OpenCV 编译优化和参数设置。",
            "如果需要真正利用 RTX 4060，可考虑两条路线。第一，改用深度全局特征或局部特征，例如 CLIP、DINOv2、SuperPoint 等，通过 PyTorch 在 GPU 上提取特征。第二，使用 FAISS GPU 对高维向量进行近似最近邻检索。但这些路线会引入更多依赖和模型文件，对课程项目的可复现性要求更高。当前方案选择 CPU OpenCV，是为了保证普通环境下也能运行。"
        ]),
        ("十一、与参考论文的对应关系", [
            "参考论文的 large vocabularies 思想在本系统中体现为可配置的 vocab_size。课程项目没有实现百万级视觉词表，但通过 256、1024、2048 等不同词表规模可以观察词表大小对检索效果和耗时的影响。系统的设计保留了视觉词量化、词频统计、IDF 加权和候选召回这一核心流程。",
            "参考论文使用倒排文件加速检索。本系统在当前规模下使用稠密 TF-IDF 矩阵和矩阵点积实现第一阶段召回，工程上更简单，也便于初学者理解。若数据规模扩大，可以把每个视觉词映射到包含该词的图像列表，只对共享视觉词的图像累积分数，从而改造成真正的倒排索引。当前代码结构已经把视觉词直方图和相似度计算封装在 index.py 中，后续替换为倒排实现不需要改动 Web 层。",
            "参考论文的 fast spatial matching 在本系统中体现为空间验证重排。系统没有实现论文中的全部优化细节，而是使用 OpenCV 中成熟的 RANSAC 单应性估计。对于建筑立面和平面目标，这种方法能有效过滤仅纹理相似但空间结构不一致的误检。通过在界面展示空间内点数，用户可以直观看到空间验证对排序的贡献。"
        ]),
        ("十二、系统局限与改进方向", [
            "当前系统仍有若干局限。第一，ORB 对大尺度变化、强光照变化和低纹理区域的描述能力有限，复杂场景中可能漏检。第二，KMeans 视觉词表训练耗时随描述子数量和词表大小增长较快，完整参数下需要等待较长时间。第三，系统当前保存稠密直方图矩阵，不适合直接扩展到百万级图像。第四，空间验证只使用单应性模型，对非平面三维物体并不总是合适。",
            "改进方向包括：引入真正倒排文件和稀疏向量表示，提高大规模检索效率；增加 RootSIFT、SuperPoint 或深度全局特征，提高复杂场景精度；增加匹配点连线可视化，让用户看到空间验证过程；引入缓存和批处理，提高上传查询和重复查询速度；在评价报告中加入不同参数组合的对比实验，形成更完整的实验分析。",
            "从工程交付角度看，还可以增加配置文件、日志系统、Docker 环境和自动化测试。配置文件可以记录索引参数，避免命令行过长；日志系统可以记录查询耗时和错误；Docker 能降低环境配置难度；自动化测试可以验证索引加载、查询接口、空图片处理和评价指标计算是否稳定。"
        ]),
        ("十三、结论", [
            "本项目完成了一个从数据读取、特征提取、视觉词表构建、TF-IDF 检索、空间验证、Web 展示到指标评价的完整图像检索系统。系统以参考论文为理论基础，在课程项目范围内复现了大视觉词表、词袋召回和快速空间匹配的核心思想。代码使用 Python 实现，核心图像处理调用 OpenCV，界面可直接在浏览器中运行，具有较好的可演示性。",
            "系统的主要优势是结构清晰、参数可调、结果可解释和交付完整。离线索引与在线检索分离保证了运行效率；SearchResult 中的多个指标提高了可解释性；README 给出了从环境配置到完整演示的流程；生成脚本能够输出设计文档和汇报材料。对于最终展示，可以先用小索引证明环境无误，再构建完整索引进行正式演示。",
            "总体而言，该系统既满足题目要求的 Python 完整实现、OpenCV 特征提取、界面输入图像和结果展示，也为后续扩展到更大规模、更高精度和更强可视化能力提供了基础。"
        ]),
    ]


if __name__ == "__main__":
    main()
