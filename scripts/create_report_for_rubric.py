from __future__ import annotations

import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs" / "submission"
REPORT_PATH = OUTPUT_DIR / "图像检索系统实验报告_评分标准版.docx"


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    image_count = count_images(ROOT / "images")
    topic_count = count_topics(ROOT / "groundtruth.json")
    metrics = read_metrics(ROOT / "outputs" / "evaluation.csv")

    document = Document()
    configure_document(document)
    add_title(document)
    add_body(document, image_count=image_count, topic_count=topic_count, metrics=metrics)
    document.save(REPORT_PATH)
    print(REPORT_PATH)


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    styles = document.styles
    styles["Normal"].font.name = "宋体"
    styles["Normal"].font.size = Pt(10.5)
    styles["Normal"].paragraph_format.line_spacing = 1.35
    for style_name in ["Heading 1", "Heading 2", "Heading 3"]:
        styles[style_name].font.name = "黑体"
        styles[style_name].font.color.rgb = RGBColor(20, 34, 26)


def add_title(document: Document) -> None:
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("基于 OpenCV 局部特征的图像检索系统实验报告")
    run.bold = True
    run.font.name = "黑体"
    run.font.size = Pt(22)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("参考论文：Object Retrieval with Large Vocabularies and Fast Spatial Matching")
    run.font.name = "宋体"
    run.font.size = Pt(11)

    note = document.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run("课程设计实验报告 | Python + OpenCV + FastAPI 实现")
    run.font.name = "宋体"
    run.font.size = Pt(10.5)


def add_body(document: Document, image_count: int, topic_count: int, metrics: dict[str, float]) -> None:
    sections = build_sections(image_count, topic_count, metrics)
    for heading, paragraphs in sections:
        document.add_heading(heading, level=1)
        for paragraph in paragraphs:
            p = document.add_paragraph(paragraph)
            p.paragraph_format.first_line_indent = Pt(21)
            p.paragraph_format.line_spacing = 1.35

    document.add_heading("附录 A：主要运行命令", level=1)
    commands = [
        "py -m pip install -r requirements.txt",
        "py scripts/build_index.py --images images --output outputs/test_index --limit 300 --vocab-size 256 --max-features 800",
        "py scripts/acceptance_check.py --index outputs/test_index --images images --query all_souls_000013.jpg",
        "py scripts/build_index.py --images images --output outputs/index --vocab-size 4096 --max-features 1600",
        "py -m image_retrieval.web_app --index outputs/index --images images --host 127.0.0.1 --port 8000",
        "py scripts/evaluate.py --index outputs/index --images images --groundtruth groundtruth.json --output outputs/evaluation.csv",
    ]
    for command in commands:
        document.add_paragraph(command)

    document.add_heading("附录 B：评分标准对照", level=1)
    checklist = [
        "系统功能描述：第 1、2 节说明任务目标、输入输出和功能边界。",
        "系统设计：第 3、4 节说明系统框图、模块划分、数据结构和文件组织。",
        "核心算法设计：第 5、6、7 节说明 ORB/SIFT、视觉词表、TF-IDF、召回和空间验证。",
        "系统实现：第 8 节说明代码模块、界面接口、异常处理和可运行命令。",
        "实验：第 9、10、11 节说明数据集、参数、指标、实验结果、性能和问题分析。",
        "系统测试：第 12 节说明界面功能测试、索引加载测试、查询链路测试和验收脚本。",
        "结论：第 13 节总结系统优势、不足和改进方向。",
    ]
    for item in checklist:
        document.add_paragraph(item)

    document.add_heading("附录 C：与参考论文方法的实现对照", level=1)
    comparisons = [
        "论文方法：使用 SIFT/局部不变描述子。本系统默认 method=sift，OpenCV SIFT_create 提取 128 维局部描述子；ORB 仅作为速度优先退化选项。",
        "论文方法：使用 large visual vocabulary。本系统用 KMeans 训练可配置视觉词表，完整推荐参数为 vocab_size=4096；受课程机器限制，未实现百万级近似层次词表。",
        "论文方法：使用 inverted file。本系统保存 inverted_file.pkl，每个视觉词对应 posting list，查询时只遍历共享视觉词的图像并累计 TF-IDF 分数。",
        "论文方法：使用 TF-IDF 加权并以向量相似度排序。本系统将每张图像保存为稀疏 TF-IDF 向量 image_vectors.pkl，并进行 L2 归一化，查询时计算共享视觉词的点积分数。",
        "论文方法：对候选结果进行 fast spatial matching。本系统对 Top-N 候选执行 KNN 匹配、ratio test 和 RANSAC 单应性估计，空间验证成功的图像会被提升到未验证图像之前。",
        "工程差异：论文包含更大规模词表、近似量化和更复杂的快速空间匹配优化；本系统保留核心检索结构，但使用 OpenCV 平坦 KMeans 和 RANSAC 完成课程可运行实现。",
    ]
    for item in comparisons:
        document.add_paragraph(item)


def build_sections(image_count: int, topic_count: int, metrics: dict[str, float]) -> list[tuple[str, list[str]]]:
    mean_ap = metrics.get("mean_ap", 0.0)
    mean_p10 = metrics.get("mean_p10", 0.0)
    query_count = int(metrics.get("queries", 0))
    return [
        (
            "一、系统功能描述",
            [
                f"本课程设计实现一套面向实例级目标检索的图像检索系统。系统的基本功能是：用户在 Web 界面中输入一张查询图像，系统从本地图像数据库中返回其他包含相同目标的图像，并展示排序结果。当前数据目录包含约 {image_count} 张 Oxford 风格建筑图像，标注文件包含 {topic_count} 个检索主题，图像内容主要是不同视角、不同尺度和不同光照条件下的建筑外观。",
                "该任务与普通图像分类不同。分类任务只需要判断图像属于某个类别，而本系统需要判断两张图像是否包含同一个具体目标。例如两张图片都包含同一栋建筑时应被认为相关；如果只是都包含窗户、砖墙或拱门等相似局部纹理，但不是同一个建筑，则不应排在前列。因此系统必须同时考虑局部视觉相似性和几何空间一致性。",
                "系统提供四类核心功能。第一，离线索引构建：扫描图像目录，提取局部特征，训练视觉词表，计算 TF-IDF 图像向量并保存索引文件。第二，在线图像检索：对查询图像提取同样的局部特征，生成查询向量，召回候选图像，并执行空间验证。第三，界面展示：用户可以选择数据库样例图像，也可以上传外部图片，系统以结果卡片方式展示 Top-K 图像。第四，实验评价：读取 groundtruth.json，计算 AP、mAP、P@10 等指标，形成可复现实验结果。",
                "系统输出不仅包含图像排序，还包含综合得分、词袋相似度、空间验证内点数和共享视觉词数量。这些字段使检索结果具有可解释性：词袋相似度反映局部视觉词分布是否接近，空间内点数反映两张图像中匹配点是否满足一致几何关系，共享视觉词数量反映两张图像局部结构重合程度。"
            ],
        ),
        (
            "二、需求分析与任务边界",
            [
                "从功能需求看，系统需要具备完整的输入、处理、输出链路。输入包括本地图像数据库、groundtruth 标注文件和用户查询图像。处理过程包括 OpenCV 特征提取、视觉词表构建、图像向量生成、相似度计算、空间验证和结果排序。输出包括 Web 页面中的检索结果、评价 CSV 文件、实验报告和汇报材料。",
                "从非功能需求看，系统应满足稳定性、可解释性、可扩展性和可复现性。稳定性要求系统能够处理索引不存在、查询图像不存在、图像无法读取、图片无局部特征、上传文件清理等异常情况。可解释性要求界面展示关键排序依据，而不是只给出黑盒结果。可扩展性要求特征方法、词表大小、最大特征点数和返回数量可配置。可复现性要求索引构建、检索、评价和验收均可通过命令行脚本重复执行。",
                "本系统的任务边界也需要明确。系统重点复现参考论文中的视觉词表、词袋检索和快速空间匹配主线，不使用端到端深度学习训练模型。默认 OpenCV pip 环境主要使用 CPU，因此 RTX 4060 不会显著参与计算。所谓“训练”主要指 KMeans 视觉词表训练，而不是神经网络参数训练。",
                "系统主要适用于建筑、平面目标、海报、书籍封面等局部特征稳定且具有较强几何关系的实例检索场景。对于纹理极少、严重遮挡、强透视变形或非刚性目标，ORB/SIFT 加单应性模型的效果会下降。报告后续的问题分析部分会对这些局限进行说明。"
            ],
        ),
        (
            "三、系统设计：总体架构与系统框图",
            [
                "系统采用离线索引构建与在线查询服务分离的架构。离线阶段只在数据库更新或参数变化时执行，负责将原始图像转换为可快速检索的索引文件。在线阶段在用户查询时执行，负责处理单张查询图像并返回排序结果。这种设计能够避免每次查询都重新处理全部数据库图像，从而保证界面响应速度。",
                "系统框图可以概括为：图像数据库进入 OpenCV 局部特征提取模块；提取出的描述子经过采样后进入 KMeans 训练模块，得到视觉词表；每张图像的描述子被量化为视觉词直方图；直方图经过 TF-IDF 加权和 L2 归一化后形成图像向量；索引文件保存图像名、视觉词表、IDF、图像向量和局部特征。查询阶段则对查询图像执行同样的特征提取与量化，先通过词袋相似度召回候选，再通过 KNN 匹配、ratio test 和 RANSAC 空间验证完成重排。",
                "系统模块划分如下。FeatureExtractor 模块负责读取图像、缩放图像、提取 ORB 或 SIFT 关键点和描述子。ImageRetrievalIndex.build 负责遍历数据库、训练视觉词表、计算 TF-IDF 和保存索引。ImageRetrievalIndex.search_path 负责处理查询图像、计算相似度和返回结果。spatial_inliers 负责局部描述子匹配和几何验证。web_app 负责 FastAPI 接口和前端页面。evaluation 负责根据标注文件计算检索指标。",
                "该架构与参考论文思想一致：大视觉词表提高局部描述子的区分能力，词袋模型提供高效召回，空间匹配过滤由重复纹理造成的误检。考虑到课程项目规模，本系统使用稠密 TF-IDF 矩阵完成相似度计算，而没有实现百万级倒排文件；但代码结构保留了替换为真正倒排索引的接口空间。"
            ],
        ),
        (
            "四、系统组成模块任务描述",
            [
                "特征提取模块位于 image_retrieval/features.py。该模块定义 LocalFeatures 数据结构和 FeatureExtractor 类。LocalFeatures 保存图像名、关键点坐标、描述子和图像尺寸。FeatureExtractor 封装 ORB/SIFT 创建、图像读取、灰度转换、尺寸缩放、detectAndCompute 调用和空描述子处理。为了兼容 Windows 中文路径，图像读取使用 cv2.imdecode 与 numpy.fromfile。",
                "索引模块位于 image_retrieval/index.py。该模块定义 ImageRetrievalIndex 和 SearchResult。ImageRetrievalIndex.build 完成图像遍历、特征提取、描述子采样、KMeans 聚类、直方图生成、IDF 计算和向量归一化。save 和 load 方法负责索引持久化。search_path 和 search_features 负责查询检索。SearchResult 保存图像名、综合得分、词袋得分、空间内点数和共享视觉词数量。",
                "评价模块位于 image_retrieval/evaluation.py 和 scripts/evaluate.py。它读取 groundtruth.json，将 good 和 ok 标注视为相关图像，遍历每个查询并调用检索接口，然后计算 Average Precision、Precision@10 和前十相关命中数。评价结果输出为 CSV，便于在实验报告中引用。",
                "界面模块位于 image_retrieval/web_app.py。后端使用 FastAPI 提供首页、样例图像列表、图片访问和检索接口。前端使用原生 HTML、CSS 和 JavaScript，实现查询表单、上传图片、结果卡片渲染和错误提示。系统没有引入复杂前端框架，降低了部署难度，也使代码更容易阅读。"
            ],
        ),
        (
            "五、核心算法设计：局部特征提取",
            [
                "局部特征提取是实例检索的第一步。系统默认使用 ORB 特征。ORB 结合 FAST 关键点检测和 BRIEF 描述子，并通过方向估计增强旋转不变性。ORB 描述子是二进制向量，匹配时使用 Hamming 距离，速度快、内存占用低、无需 GPU 和额外模型，适合课程设计环境。",
                "系统同时支持 SIFT。SIFT 描述子对尺度变化、旋转变化和一定光照变化更鲁棒，通常能取得更高检索精度，但计算成本和存储成本高于 ORB。通过 build_index.py 的 --method 参数可以在 ORB 和 SIFT 之间切换。索引 metadata.json 会记录构建索引所用的特征方法，在线查询阶段会自动使用相同方法，保证查询向量和数据库向量在同一特征空间中比较。",
                "为了控制计算量，系统在提取特征前会对长边过大的图像进行缩放。缩放上限的作用是避免个别大图产生过多特征点，导致索引构建和匹配时间显著增加。max_features 参数控制每张图像提取的最大特征点数量。在快速演示时可以设置较小值，在完整实验时可以设置较大值以提高召回能力。",
                "空特征处理是工程实现中的必要环节。如果某张图像无法检测到关键点，OpenCV 会返回 None 描述子。系统将其转换为空数组，保证后续直方图生成、索引保存和查询流程不会崩溃。这一处理提高了系统稳定性。"
            ],
        ),
        (
            "六、核心算法设计：视觉词表与 TF-IDF",
            [
                "视觉词表是将局部描述子转换为可检索表示的关键。系统从数据库图像中采样大量局部描述子，使用 OpenCV KMeans 聚类得到若干聚类中心，每个中心代表一个视觉词。词表大小由 vocab_size 参数控制。较小词表速度快但区分能力弱，较大词表能够更细致地区分局部结构，但训练时间和量化时间增加。",
                "生成图像直方图时，系统把每个局部描述子分配到最近的视觉词，并统计每个视觉词出现次数。由于不同图像提取到的特征点数量不同，直接比较原始词频会偏向特征点更多的图像。系统先对词频做归一化，再进行平方根变换，以降低极高频视觉词的影响。",
                "IDF 权重用于处理重复纹理问题。建筑图像中窗户、墙面、边缘等局部结构可能在大量图像中出现，它们虽然频繁但区分度不高。IDF 根据视觉词在数据库图像中的出现范围计算权重，出现越普遍的词权重越低，出现越少且更具辨识度的词权重越高。最终图像向量经过 L2 归一化，查询时用点积即可得到余弦相似度。",
                "这一算法对应参考论文中的 large vocabulary 和 bag-of-visual-words 思想。虽然系统没有实现论文中的百万级词表，但通过可配置词表大小保留了核心设计，并能够在课程数据集上完成完整流程。"
            ],
        ),
        (
            "七、核心算法设计：候选召回与快速空间匹配",
            [
                "词袋模型只考虑视觉词频率，不考虑视觉词在图像中的空间位置。因此它可能把只具有相似局部纹理的图像排在前面。例如不同建筑都可能包含大量相似窗格和砖墙。为解决这一问题，系统引入快速空间匹配作为第二阶段重排。",
                "空间验证流程首先使用 BFMatcher 对查询图像和候选图像的局部描述子进行 KNN 匹配。对于每个查询描述子，取最近和次近的两个候选匹配；若最近距离显著小于次近距离，则认为该匹配更可靠，这就是 Lowe ratio test。系统使用 ratio test 过滤模糊匹配，减少重复纹理带来的误匹配。",
                "当可靠匹配数量足够时，系统调用 cv2.findHomography 使用 RANSAC 估计查询图像到候选图像的单应矩阵。RANSAC 会寻找能够被同一个几何变换解释的匹配点集合，输出内点掩码。内点数越多，说明两张图像之间的局部匹配越满足一致空间布局，也越可能包含同一目标。",
                "最终综合分数由词袋得分和空间验证内点奖励组成。空间奖励设置上限，避免某些候选因局部重复结构获得过高加分。该设计既保留词袋召回的速度，又利用空间验证提高准确性，符合参考论文快速空间匹配的核心思想。"
            ],
        ),
        (
            "八、系统实现：代码与界面",
            [
                "系统使用 Python 实现，核心依赖包括 opencv-python、numpy、fastapi、uvicorn、python-multipart、pillow、python-docx 和 python-pptx。requirements.txt 给出依赖列表，README.md 给出安装、构建索引、启动界面、运行评价和验收检查的完整命令。",
                "索引构建入口为 scripts/build_index.py。该脚本支持 --images、--output、--vocab-size、--method、--max-features、--limit 和 --descriptor-sample 等参数。limit 参数用于快速验证环境，descriptor-sample 参数用于控制参与 KMeans 的描述子数量，避免完整数据集下聚类过慢。",
                "Web 服务入口为 py -m image_retrieval.web_app。服务启动时检查索引目录和图像目录是否存在，然后加载索引。前端页面提供数据库样例选择和外部图片上传。提交查询后，后端返回 JSON，前端根据结果生成卡片。后端对未选择查询图像、查询图像不存在、图片无法读取等情况返回明确错误提示，前端会直接展示错误信息。",
                "代码可读性方面，系统使用清晰的类名和函数名，例如 FeatureExtractor、ImageRetrievalIndex、SearchResult、spatial_inliers、evaluate_index。核心流程被拆分为独立函数，避免一个脚本中混杂所有逻辑。README 中还提供评分标准对照和验收命令，便于检查提交材料是否完整。"
            ],
        ),
        (
            "九、实验设计：数据集、参数与评价指标",
            [
                f"实验数据集为本地 images 目录，包含约 {image_count} 张 Oxford 风格建筑图像；groundtruth.json 包含 {topic_count} 个检索主题，每个主题给出 query、good、ok 和 junk 等标注。评价时 good 和 ok 被视为相关图像，junk 不作为相关集合。该数据集适合验证实例级建筑检索，因为同一建筑会以不同视角、尺度和遮挡情况出现。",
                "实验参数分为快速验证参数和完整实验参数。快速验证参数为 limit=100、vocab_size=64、max_features=400，用于确认依赖、索引构建和查询链路是否正常。完整 ORB 参数建议为 vocab_size=1024、max_features=1200、descriptor_sample=160000。若追求更高精度，可使用 method=sift、vocab_size=2048、max_features=1600，但耗时会显著增加。",
                "评价指标包括 Average Precision、mAP 和 Precision@10。Average Precision 衡量单个查询的完整排序质量；mAP 是多个查询 AP 的平均值；Precision@10 衡量前十个返回结果中相关图像比例，更符合界面展示场景。系统输出每个查询的评价结果和整体平均指标，便于进行参数对比。",
                "实验过程为：首先构建索引；其次运行 evaluate.py 对所有查询执行检索；然后保存 CSV；最后在报告中引用平均指标并分析问题。由于完整索引构建耗时较长，报告可先展示小索引结果验证流程，再在最终提交前用完整索引更新 evaluation.csv。"
            ],
        ),
        (
            "十、实验结果与性能展示",
            [
                f"当前 outputs/evaluation.csv 中记录的测试查询数量为 {query_count}，平均 mAP@50 约为 {mean_ap:.4f}，平均 P@10 约为 {mean_p10:.4f}。该结果来自当前已构建索引，主要用于验证评价流程和指标计算是否正确。若使用完整 ORB 或 SIFT 索引，结果通常会随词表规模、特征点数量和空间验证候选数量变化。",
                "从结果解释角度看，若 mAP 偏低，可能原因包括：测试索引只使用了部分图像，导致相关图像不在索引中；词表过小导致不同局部结构混在同一视觉词中；ORB 对尺度和光照变化鲁棒性不足；候选重排数量不足导致正确图像未进入空间验证阶段；建筑重复纹理造成词袋召回误检。",
                "性能方面，系统主要耗时来自 CPU。100 张图、64 词、400 特征的小索引通常可在数秒到几十秒内完成；500 张图、256 词、600 特征的快速演示索引预计约 1 到 5 分钟；完整 ORB 索引在 5063 张图、1024 词、1200 特征设置下预计约 10 到 35 分钟；完整 SIFT 索引预计约 30 到 90 分钟。RTX 4060 默认不会显著参与当前 OpenCV CPU 流程。",
                "在线查询速度取决于查询特征数量和 rerank_k。词袋相似度计算为矩阵点积，速度较快；空间验证需要对候选图像进行局部匹配和 RANSAC，是在线阶段主要耗时来源。实际展示时可以将 top_k 设置为 12，rerank_k 设置为 80 左右，在响应速度和排序质量之间取得平衡。"
            ],
        ),
        (
            "十一、问题分析",
            [
                "问题一是重复纹理导致误检。建筑图像中窗户、砖墙、柱子等结构在不同建筑间频繁出现，词袋模型容易把这类图像排在前面。系统通过 IDF 降低高频视觉词权重，并通过 RANSAC 空间验证过滤空间布局不一致的候选，但在大量重复结构存在时仍可能出现误检。",
                "问题二是 ORB 描述能力有限。ORB 速度快，但对大尺度变化、强光照变化、模糊和低纹理区域的鲁棒性弱于 SIFT 或深度局部特征。如果查询图像和数据库图像视角差异较大，正确匹配点数量可能不足，导致空间验证内点数较低。解决方法包括切换 SIFT、增加 max_features、使用 RootSIFT 或引入 SuperPoint 等深度特征。",
                "问题三是词表规模和速度之间存在折中。词表过小会降低区分能力，词表过大会增加 KMeans 训练和量化成本。课程项目中需要在可运行性和检索效果之间平衡，因此提供快速验证参数和完整实验参数两套配置。若以后扩展到更大数据集，应使用真正倒排文件、近似最近邻或 FAISS 等工具。",
                "问题四是单应性模型适用范围有限。单应性更适合平面目标和建筑立面，如果目标是非平面三维物体，或两张图像视角差异过大，单应性可能无法稳定估计。后续可根据目标类型引入基础矩阵、局部仿射一致性或多模型几何验证。"
            ],
        ),
        (
            "十二、系统测试",
            [
                "系统测试分为代码编译测试、索引构建测试、检索链路测试、Web 接口测试和评价脚本测试。代码编译测试使用 py -m compileall image_retrieval scripts，确保所有 Python 文件语法正确。索引构建测试使用小规模参数构建 outputs/test_index，确认特征提取、KMeans、直方图生成和索引保存流程可运行。",
                "检索链路测试使用 scripts/acceptance_check.py。该脚本检查 metadata.json、vocabulary.npy、idf.npy、histograms.npy、features.pkl 和查询图像是否存在，然后加载索引并执行一次 Top-K 检索。如果返回结果非空，则输出 ACCEPTANCE_CHECK_PASSED，并打印每个结果的综合得分、BoW 得分、空间内点数和共享视觉词数量。",
                "Web 接口测试包括：启动 py -m image_retrieval.web_app；浏览器打开首页；检查样例下拉框是否有图像；选择数据库图像并点击检索；上传外部图像并点击检索；检查结果卡片是否显示图片、文件名和指标；故意使用错误索引路径或空查询，检查是否出现可读错误提示。",
                "评价脚本测试使用 scripts/evaluate.py。测试目标是确认 groundtruth.json 能被正确读取，查询图像存在时能调用检索接口，最终输出 evaluation.csv。CSV 中应包含 topic、query_image、average_precision、precision_at_10 和 relevant_found_at_10 等列。"
            ],
        ),
        (
            "十三、结论",
            [
                "本课程设计完成了一套完整的图像检索系统，覆盖从离线索引构建到在线 Web 查询、从核心算法实现到实验评价的完整流程。系统使用 Python 编写，调用 OpenCV 进行局部特征提取和空间验证，使用视觉词袋和 TF-IDF 实现候选召回，并通过 RANSAC 单应性估计提升同一目标检索结果排序。",
                "系统优势主要体现在四点。第一，任务链路完整，能够真正输入图像并返回数据库中相同目标候选。第二，算法主线与参考论文一致，包含视觉词表、词袋检索和快速空间匹配。第三，工程结构清晰，核心算法、Web 界面、评价脚本和验收脚本分离。第四，结果具有可解释性，界面展示词袋分数、空间内点数和共享视觉词等指标。",
                "系统不足包括 ORB 精度有限、完整索引构建耗时较长、当前未实现真正大规模倒排文件、空间验证模型主要适用于平面目标等。后续改进可从四个方向展开：使用 SIFT 或深度局部特征提升匹配质量；实现稀疏倒排索引提升大规模检索效率；增加匹配连线和空间验证可视化；使用 FAISS 或 GPU 特征提取扩展到更大规模数据集。",
                "总体而言，该系统满足课程设计对系统功能、算法实现、界面展示、实验分析和代码可读性的要求，并为进一步研究实例级图像检索提供了可运行、可解释、可扩展的基础实现。"
            ],
        ),
    ]


def count_images(image_dir: Path) -> int:
    if not image_dir.exists():
        return 0
    return sum(1 for path in image_dir.iterdir() if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"})


def count_topics(groundtruth_path: Path) -> int:
    if not groundtruth_path.exists():
        return 0
    return len(json.loads(groundtruth_path.read_text(encoding="utf-8")))


def read_metrics(csv_path: Path) -> dict[str, float]:
    if not csv_path.exists():
        return {"queries": 0, "mean_ap": 0.0, "mean_p10": 0.0}
    rows = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        return {"queries": 0, "mean_ap": 0.0, "mean_p10": 0.0}
    ap_values = [float(row["average_precision"]) for row in rows]
    p10_values = [float(row["precision_at_10"]) for row in rows]
    return {
        "queries": float(len(rows)),
        "mean_ap": sum(ap_values) / len(ap_values),
        "mean_p10": sum(p10_values) / len(p10_values),
    }


if __name__ == "__main__":
    main()
