from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches as PptInches
from pptx.util import Pt as PptPt


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate project submission materials.")
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--groundtruth", type=Path, default=Path("groundtruth.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/materials"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    docx_path = args.output / "图像检索系统设计文档.docx"
    pptx_path = args.output / "图像检索系统讲解PPT.pptx"
    video_path = args.output / "图像检索系统演示视频.mp4"

    create_design_doc(docx_path, args.images, args.groundtruth)
    create_ppt(pptx_path)
    create_demo_video(video_path, args.images)
    print(docx_path)
    print(pptx_path)
    print(video_path)


def create_design_doc(path: Path, image_dir: Path, groundtruth_path: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    styles = doc.styles
    styles["Normal"].font.name = "宋体"
    styles["Normal"].font.size = Pt(10.5)
    for name in ["Heading 1", "Heading 2", "Heading 3"]:
        styles[name].font.name = "黑体"
        styles[name].font.color.rgb = RGBColor(24, 36, 45)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("基于 OpenCV 局部特征的图像检索系统设计文档")
    run.bold = True
    run.font.size = Pt(22)
    run.font.name = "黑体"
    subtitle = doc.add_paragraph("参考论文：Object Retrieval with Large Vocabularies and Fast Spatial Matching")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    image_count = len([p for p in image_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}])
    topics = json.loads(groundtruth_path.read_text(encoding="utf-8")) if groundtruth_path.exists() else {}

    sections = [
        ("一、项目背景与任务目标", [
            "本项目面向实例级目标检索任务：用户在界面输入一张图像，系统需要从图像数据库中返回其他包含相同目标的图像。与普通分类不同，实例检索关注的是同一个建筑、同一件物体或同一处场景在不同视角、尺度、光照和遮挡条件下的匹配。数据库中的图像可能来自不同拍摄距离和角度，目标也可能只占据图像的一部分，因此系统不能只依赖全局颜色或简单纹理统计，而需要使用局部不变特征来描述目标局部结构。",
            "参考论文提出了大规模视觉词表、倒排文件和快速空间匹配的思想。其核心是把图像局部特征量化为视觉词，利用类似文本检索的词袋模型完成第一阶段召回，再通过几何一致性验证去除只在局部纹理上相似但空间布局不一致的误匹配。本系统在课程项目规模上复现这一技术路线：使用 OpenCV 提取 ORB 或 SIFT 局部特征，使用 KMeans 构建视觉词表，使用 TF-IDF 直方图完成候选检索，并使用 RANSAC 单应性估计进行空间重排。",
            f"当前数据目录包含约 {image_count} 张图像，标注文件包含 {len(topics)} 个查询主题。系统设计目标包括：能够离线建立索引，能够通过 Web 界面上传或选择查询图像，能够展示 Top-K 检索结果，能够给出相似度、共享视觉词和空间验证内点数，能够通过标注文件计算 mAP 和 P@10 等检索评价指标。"
        ]),
        ("二、需求分析", [
            "功能需求包括四个部分。第一，图像库管理：系统需要读取指定目录下的 jpg、png 等常见格式图像，并在构建索引时记录文件名、局部特征、视觉词直方图和全局元信息。第二，图像输入：界面既支持从数据库样例中选择查询图像，也支持上传外部图片。第三，检索输出：系统返回与查询图像包含相同目标的候选结果，并以卡片形式展示缩略图、文件名、综合得分、词袋得分、空间验证内点数和共享视觉词数量。第四，实验评价：系统可读取 groundtruth.json，计算每个查询的平均精度、P@10 和整体平均指标。",
            "非功能需求包括可运行性、可解释性和可扩展性。可运行性要求代码只依赖 Python 和常见第三方库，核心图像处理调用 OpenCV。可解释性要求每个结果不仅有排序，还能展示排序依据，便于说明为什么某张图像被认为相似。可扩展性要求特征提取器、词表大小、最大特征点数、返回数量等参数可以通过命令行配置，以便在速度和精度之间进行调整。",
            "边界条件方面，系统需要处理无法读取的图片、没有局部特征的图片、查询图像与数据库图像同名时的排除、索引不存在时的错误提示，以及上传图片临时文件的清理。由于完整 Oxford 数据集规模较大，系统提供 limit 参数用于快速构建小规模测试索引，也提供完整索引构建方式用于最终展示。"
        ]),
        ("三、总体架构设计", [
            "系统采用离线索引加在线查询的架构。离线阶段由 build_index.py 启动，遍历图像目录，调用 FeatureExtractor 提取局部关键点和描述子，采样描述子后使用 OpenCV KMeans 得到视觉词表，再把每张图像的局部描述子量化成视觉词直方图。系统根据所有图像的词频统计计算 IDF，并得到 L2 归一化后的 TF-IDF 图像向量。最后保存 metadata.json、vocabulary.npy、idf.npy、histograms.npy 和 features.pkl。",
            "在线阶段由 FastAPI Web 应用提供。启动时加载索引文件到内存，页面通过 /api/samples 获取可选样例图像，通过 /api/search 提交查询。后端对查询图像提取局部特征并生成 TF-IDF 向量，与数据库向量进行点积获得第一阶段相似度；随后对候选图像执行局部描述子匹配和 RANSAC 单应性估计，使用空间内点数修正排序。最终返回 JSON，由前端渲染成结果网格。",
            "这种架构的优点是把耗时的特征提取、聚类和直方图计算前置到离线阶段，在线查询只需要处理一张查询图像和少量候选图像，因此响应速度可控。索引文件是普通 JSON、NumPy 数组和 pickle 文件，便于复制、重建和调试。Web 界面与核心检索逻辑解耦，命令行评估脚本也可以直接加载同一套索引。"
        ]),
        ("四、核心算法设计", [
            "局部特征提取部分默认使用 ORB。ORB 具有旋转不变性，描述子为二进制向量，匹配速度快，适合普通机器上的课程项目。系统也保留 SIFT 选项，如果 OpenCV 环境支持 SIFT_create，可以通过 --method sift 使用更强的尺度不变描述子。提取阶段会把长边较大的图像缩放到固定上限，避免极大图像拖慢索引构建，同时保留足够的局部结构。",
            "视觉词表构建部分把大量局部描述子看作特征空间中的样本，使用 KMeans 聚类得到 vocab_size 个聚类中心。每个中心代表一个视觉词。对于一张图像，其所有局部描述子通过最近邻分配到视觉词，统计得到词频直方图。为了降低高频词的支配作用，系统先对词频做归一化和平方根变换，再乘以 IDF 权重，最后进行 L2 归一化。",
            "候选召回部分采用向量点积计算查询图像和数据库图像的余弦相似度。因为向量已经 L2 归一化，点积越大说明视觉词分布越接近。该阶段速度快，但可能受重复纹理影响，例如不同建筑上的窗户、砖墙和拱门可能共享大量视觉词。因此系统还引入空间验证。",
            "空间验证部分首先使用 BFMatcher 对查询图像和候选图像的局部描述子做 KNN 匹配，并使用 Lowe ratio test 过滤不可靠匹配。若保留的匹配点足够多，则使用 cv2.findHomography 通过 RANSAC 估计单应矩阵。真正包含同一平面目标或建筑外立面的图像，其匹配点应当满足较强的几何一致性，RANSAC 内点数会较高；仅纹理相似的错误候选则通常无法形成稳定几何模型。最终综合得分等于词袋得分加上受限空间内点奖励。"
        ]),
        ("五、模块与代码结构", [
            "image_retrieval/features.py 定义 LocalFeatures 数据结构和 FeatureExtractor。LocalFeatures 保存图像名、关键点坐标、描述子和图像尺寸。FeatureExtractor 封装 ORB/SIFT 创建、图片读取、尺寸缩放、detectAndCompute 调用和空描述子处理。",
            "image_retrieval/index.py 是系统核心，包含 ImageRetrievalIndex、SearchResult、list_images、聚类、直方图生成、归一化和空间验证函数。ImageRetrievalIndex.build 用于从图像目录建立索引，save 和 load 用于持久化，search_path 和 search_features 用于检索。",
            "image_retrieval/web_app.py 是界面服务，使用 FastAPI 实现首页、样例列表、图片访问和检索接口。前端直接写在 HTML 字符串中，减少部署复杂度。页面风格采用深色背景和暖色卡片，结果图像使用响应式网格布局，便于课堂展示。",
            "scripts/build_index.py 是索引构建入口，支持 --images、--output、--vocab-size、--method、--max-features、--limit 和 --descriptor-sample 参数。scripts/evaluate.py 是评估入口，读取 groundtruth.json 后输出 CSV 和整体指标。scripts/generate_materials.py 用于生成设计文档、讲解 PPT 和演示视频。"
        ]),
        ("六、数据流与运行流程", [
            "完整运行流程如下。首先安装 requirements.txt 中的依赖。然后执行 build_index.py 构建索引，程序遍历图像目录并输出索引文件。接着执行 web_app.py 启动服务，浏览器打开本地地址。用户选择数据库图像或上传图片后，前端把表单提交到 /api/search。后端读取查询图像、提取特征、计算词袋相似度、选出候选、执行空间验证、返回 JSON。前端根据 JSON 动态生成结果卡片。",
            "如果需要实验报告中的量化指标，则执行 evaluate.py。该脚本会遍历标注文件中的每个主题和查询图像，调用同一套检索接口获得排序结果，再根据 good 和 ok 标注计算平均精度。评价结果保存为 CSV，便于在文档或 PPT 中引用。",
            "如果需要重建材料，则执行 generate_materials.py。该脚本会生成 Word 设计文档、PPT 讲解稿，并尝试用 OpenCV 把若干数据库图像和说明文字合成为 mp4 演示视频。视频生成依赖本地 OpenCV VideoWriter 支持，如果环境缺少编码器，可以先提交 PPT 或使用录屏软件录制 Web 界面操作。"
        ]),
        ("七、实验评价方案", [
            "本项目采用实例检索常用评价指标。Average Precision 关注一个查询的完整排序质量：每当排序列表中出现相关图像，就计算截至该位置的 precision，并对所有相关命中取平均。mAP 是所有查询 AP 的平均值。P@10 关注前十个结果中相关图像比例，更符合用户界面展示场景，因为用户通常只查看第一页结果。",
            "groundtruth.json 中的 good 和 ok 都被视为相关图像，junk 不计入相关集合。系统评估时会跳过不存在的查询图片，并避免把查询图像自身作为结果。对于完整数据集，可以使用较大的 vocab_size 和 max_features 提高精度；对于演示，可以使用 limit 和较小词表快速构建索引。",
            "影响结果的主要因素包括特征类型、词表大小、描述子采样量、每张图像最大特征点数、空间验证候选数量和综合得分权重。ORB 速度快但描述能力弱于 SIFT；SIFT 通常精度更好但耗时更高。词表过小会造成不同局部结构被映射到同一视觉词，词表过大则可能导致量化稀疏和聚类耗时增加。"
        ]),
        ("八、与参考论文的对应关系", [
            "参考论文强调 large vocabularies，即使用较大视觉词表提高局部描述子的区分度。本系统通过 vocab_size 参数控制词表大小，支持从 256 到 1024 甚至更大规模的视觉词表。虽然课程环境没有实现论文中的百万级词表和复杂近似最近邻结构，但保留了视觉词量化和词袋检索的核心思想。",
            "论文使用倒排文件快速定位包含查询视觉词的图像。本系统在实现上保存了所有图像的稠密 TF-IDF 矩阵，通过矩阵点积完成召回；在项目规模下这种方式更简单可靠。若图像规模进一步增大，可把非零视觉词映射到图像列表，改造成真正的倒排索引，只计算共享词图像的分数。",
            "论文提出 fast spatial matching，用空间一致性提升实例检索精度。本系统采用 OpenCV RANSAC 单应性估计作为空间验证。它能有效识别建筑外立面、平面海报、书籍封面等近似平面目标的一致匹配，对于三维结构目标也能提供较强的几何过滤能力。"
        ]),
        ("九、界面设计说明", [
            "界面由一个查询控制区和一个结果展示区组成。查询控制区提供数据库样例选择、图片上传和返回数量设置。结果展示区使用响应式网格显示结果，每个卡片包含图片、文件名和关键指标。上传外部图片时，由于临时文件不保留，页面只显示查询文件名；选择数据库图片时会同时显示查询图像。",
            "界面没有引入复杂前端框架，原因是课程项目重点在检索算法，原生 HTML、CSS 和 JavaScript 足够完成交互。FastAPI 返回结构化 JSON，前端按字段渲染，便于后续扩展。例如可以增加目标框、匹配连线、结果过滤、主题标签或分页功能。",
            "视觉风格采用深色背景、暖色面板和高对比结果卡片，适合投影展示。布局在桌面端为左右两栏，在窄屏设备自动切换为单栏。图片使用 object-fit cover 保持结果网格整齐，加载时使用 lazy 策略减少浏览器压力。"
        ]),
        ("十、局限性与改进方向", [
            "当前系统使用 KMeans 和稠密矩阵实现，适合几千张图像规模。若扩展到几十万或百万级图像，需要引入真正的倒排文件、近似最近邻检索、磁盘映射索引和增量更新机制。对于大词表，还需要使用层次 KMeans、Product Quantization 或 FAISS 等工具降低聚类和查询成本。",
            "ORB 对光照变化和大尺度变化的鲁棒性有限，在复杂场景中可能低于 SIFT、RootSIFT 或深度局部特征。后续可以增加 SuperPoint、DELF、DINOv2 或 CLIP 图像嵌入作为补充，实现局部几何和全局语义的混合检索。",
            "空间验证目前只使用单应性模型，更适合平面目标或视角变化有限的建筑外观。对于非平面三维物体，可以考虑基础矩阵、PnP 或局部一致性投票。界面上也可以增加匹配点连线可视化，帮助用户理解空间验证是否真正成立。"
        ]),
        ("十一、结论", [
            "本系统完成了从图像输入、OpenCV 特征提取、视觉词表构建、TF-IDF 检索、空间验证重排、Web 展示到评价脚本的完整流程。它体现了参考论文中的核心技术路线，并在课程项目约束下做了工程化简化。系统代码结构清晰，参数可配置，既可以用于小规模快速演示，也可以构建完整数据集索引用于最终展示。",
            "从工程角度看，离线索引与在线查询分离使系统具有较好的响应速度；统一索引文件使 Web 服务和评估脚本复用同一套检索逻辑；结果卡片展示多个指标使检索过程更可解释。后续若继续优化，可以围绕更强特征、更大词表、更高效倒排索引和更丰富可视化展开。"
        ]),
    ]

    for heading, paragraphs in sections:
        doc.add_heading(heading, level=1)
        for paragraph in paragraphs:
            p = doc.add_paragraph(paragraph)
            p.paragraph_format.first_line_indent = Pt(21)
            p.paragraph_format.line_spacing = 1.35

    doc.add_page_break()
    doc.add_heading("附录：主要命令", level=1)
    commands = [
        "py -m pip install -r requirements.txt",
        "py scripts/build_index.py --images images --output outputs/index --vocab-size 1024",
        "py -m image_retrieval.web_app --index outputs/index --images images --host 127.0.0.1 --port 8000",
        "py scripts/evaluate.py --index outputs/index --images images --groundtruth groundtruth.json",
    ]
    for command in commands:
        doc.add_paragraph(command, style=None)
    doc.save(path)


def create_ppt(path: Path) -> None:
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)
    slides = [
        ("图像检索系统", "基于 OpenCV 局部特征、视觉词袋和空间验证"),
        ("任务目标", "输入一张图像，返回数据库中包含相同目标的其他图像。"),
        ("论文思想", "大视觉词表负责召回，TF-IDF 负责排序，空间匹配负责去除误检。"),
        ("系统架构", "离线构建索引：特征提取、KMeans 词表、TF-IDF 矩阵。在线查询：上传图片、候选召回、RANSAC 重排、界面展示。"),
        ("OpenCV 特征", "默认 ORB，支持 SIFT。每张图像保存关键点坐标和局部描述子。"),
        ("视觉词袋", "局部描述子被量化为视觉词，图像表示为 TF-IDF 直方图。"),
        ("空间验证", "KNN 匹配 + ratio test + RANSAC 单应性估计，使用内点数提升可信结果。"),
        ("界面展示", "FastAPI 提供服务，前端显示查询图和 Top-K 结果卡片。"),
        ("评价指标", "使用 groundtruth.json 计算 AP、mAP 和 P@10。"),
        ("改进方向", "倒排索引、SIFT/深度特征、匹配连线可视化、更大规模词表。"),
    ]
    for title, body in slides:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = PptRGBColor(16, 24, 32)
        tx = slide.shapes.add_textbox(PptInches(0.75), PptInches(0.65), PptInches(11.8), PptInches(1.1))
        p = tx.text_frame.paragraphs[0]
        p.text = title
        p.font.size = PptPt(38)
        p.font.bold = True
        p.font.color.rgb = PptRGBColor(244, 239, 231)
        line = slide.shapes.add_shape(1, PptInches(0.78), PptInches(1.85), PptInches(2.4), PptInches(0.05))
        line.fill.solid()
        line.fill.fore_color.rgb = PptRGBColor(215, 103, 53)
        line.line.color.rgb = PptRGBColor(215, 103, 53)
        body_box = slide.shapes.add_textbox(PptInches(1.0), PptInches(2.35), PptInches(10.8), PptInches(3.2))
        bp = body_box.text_frame.paragraphs[0]
        bp.text = body
        bp.alignment = PP_ALIGN.LEFT
        bp.font.size = PptPt(27)
        bp.font.color.rgb = PptRGBColor(230, 220, 207)
    prs.save(path)


def create_demo_video(path: Path, image_dir: Path) -> None:
    try:
        import cv2
        import numpy as np
    except Exception:
        path.with_suffix(".txt").write_text("当前环境缺少 OpenCV，无法生成 mp4。可运行 Web 界面后录屏作为展示视频。", encoding="utf-8")
        return

    image_paths = sorted(image_dir.glob("*.jpg"))[:12]
    if not image_paths:
        path.with_suffix(".txt").write_text("没有可用于生成演示视频的图片。", encoding="utf-8")
        return
    width, height = 1280, 720
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 1.0, (width, height))
    for i, image_path in enumerate(image_paths):
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (24, 36, 45)
        img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            scale = min(760 / img.shape[1], 480 / img.shape[0])
            resized = cv2.resize(img, (int(img.shape[1] * scale), int(img.shape[0] * scale)))
            y = 150
            x = 460
            frame[y : y + resized.shape[0], x : x + resized.shape[1]] = resized
        cv2.putText(frame, "OpenCV Image Retrieval Demo", (60, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.25, (244, 239, 231), 2)
        cv2.putText(frame, f"Query / Result sample {i + 1}: {image_path.name}", (60, 645), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (215, 103, 53), 2)
        cv2.putText(frame, "Feature extraction -> Visual words -> TF-IDF ranking -> Spatial verification", (60, 690), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (230, 220, 207), 1)
        writer.write(frame)
    writer.release()


if __name__ == "__main__":
    main()
