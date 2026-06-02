# 图像检索系统

本项目实现一个基于 OpenCV 局部特征的目标图像检索系统。界面上传或选择查询图像后，系统返回数据库中包含相同目标的图像，并给出相似度、视觉词命中数和空间验证内点数。

## 目录

- `image_retrieval/`: 检索系统源代码
- `scripts/build_index.py`: 构建视觉词表、倒排索引和 TF-IDF 图像向量
- `scripts/generate_materials.py`: 生成 Word 设计文档、讲解 PPT 和演示视频
- `images/`: 图像数据库
- `groundtruth.json`: Oxford 风格查询和相关图像标注
- `outputs/`: 生成的索引和提交材料

## 安装依赖

```powershell
py -m pip install -r requirements.txt
```

如果安装后仍提示 `No module named cv2`，通常是当前 IDE/终端使用的 Python 解释器与安装依赖的解释器不是同一个。用下面命令确认：

```powershell
py -c "import sys; print(sys.executable)"
py -c "import cv2, fastapi; print(cv2.__version__)"
```

## 构建索引

快速测试可先限制图片数量。论文默认路线使用 SIFT + 视觉词表 + 倒排文件 + 空间验证：

```powershell
py scripts/build_index.py --images images --output outputs/test_index --limit 300 --vocab-size 256 --max-features 800
```

完整索引：

```powershell
py scripts/build_index.py --images images --output outputs/index --vocab-size 4096 --max-features 1600
```

推荐参数：

- 快速演示：`--limit 300 --vocab-size 256 --max-features 800`
- 完整论文式 SIFT：`--vocab-size 4096 --max-features 1600`
- 速度优先 ORB 退化版：`--method orb --vocab-size 1024 --max-features 1200`

索引文件采用论文式倒排结构：

- `vocabulary.npy`: 视觉词表。
- `idf.npy`: 视觉词 IDF 权重。
- `image_vectors.pkl`: 每张图像的稀疏 TF-IDF 视觉词向量。
- `inverted_file.pkl`: 视觉词到图像 posting list 的倒排文件。
- `features.pkl`: 每张图像的局部特征和视觉词 assignment，用于空间验证。

## 启动界面

```powershell
py -m image_retrieval.web_app --index outputs/index --images images --host 127.0.0.1 --port 8000
```

浏览器打开 `http://127.0.0.1:8000`。

如果端口被占用，换一个端口：

```powershell
py -m image_retrieval.web_app --index outputs/index --images images --port 8010
```

如果页面能打开但点击“开始检索”失败，优先检查：

- `outputs/index/metadata.json` 是否存在。
- 启动命令的 `--index` 是否指向真实索引目录。
- 浏览器控制台是否有 JavaScript 报错。
- 后端终端是否有 `查询图像不存在` 或 `Cannot read image`。

## 评估效果

```powershell
py scripts/evaluate.py --index outputs/index --images images --groundtruth groundtruth.json --output outputs/evaluation.csv
```

## 生成提交材料

```powershell
py scripts/generate_materials.py --images images --groundtruth groundtruth.json --output outputs/materials
```

生成内容包括：

- `图像检索系统设计文档.docx`
- `图像检索系统讲解PPT.pptx`
- `图像检索系统演示视频.mp4`

## 完整使用流程

1. 确认目录中存在 `images/` 和 `groundtruth.json`。
2. 安装依赖：`py -m pip install -r requirements.txt`。
3. 先构建小索引验证环境：`py scripts/build_index.py --images images --output outputs/test_index --limit 300 --vocab-size 256 --max-features 800`。
4. 启动测试界面：`py -m image_retrieval.web_app --index outputs/test_index --images images --port 8000`。
5. 浏览器打开 `http://127.0.0.1:8000`，选择样例图像并点击检索。
6. 环境确认无误后构建完整索引：`py scripts/build_index.py --images images --output outputs/index --vocab-size 4096 --max-features 1600`。
7. 启动正式界面：`py -m image_retrieval.web_app --index outputs/index --images images --port 8000`。
8. 运行评价：`py scripts/evaluate.py --index outputs/index --images images --groundtruth groundtruth.json`。
9. 生成提交材料：`py scripts/generate_materials.py --images images --groundtruth groundtruth.json --output outputs/materials`。
10. 展示时先打开 Web 界面，演示“选择数据库图片检索”和“上传外部图片检索”两种路径。

## 验收检查

构建小索引后运行：

```powershell
py scripts/acceptance_check.py --index outputs/test_index --images images --query all_souls_000013.jpg
```

看到 `ACCEPTANCE_CHECK_PASSED` 表示代码、索引加载、查询和空间验证链路可以工作。

## 评分标准对照

- 系统功能描述：见设计文档“一、项目背景与研究意义”“二、需求分析”。
- 系统设计：见设计文档“三、总体架构设计”“四、数据模型与文件组织”和 [docs/system_flow.md](docs/system_flow.md)。
- 核心算法设计：见设计文档“五、局部特征提取设计”“六、视觉词表与 TF-IDF 表示”“七、候选召回与空间验证”。
- 系统实现：见 `image_retrieval/` 和 `scripts/`，报告中说明算法实现和界面实现。
- 实验：见 `scripts/evaluate.py`、`outputs/evaluation.csv` 和设计文档“九、实验评价设计”“十、性能分析与硬件估计”。
- 系统测试：见 `scripts/acceptance_check.py` 和 README 验收检查。
- 结论：见设计文档“十三、结论”。
- 汇报 PPT：`outputs/submission/图像检索系统汇报PPT_RHINE风格.pptx` 按 10 分钟汇报组织。

## RTX 4060 耗时估计

当前代码的主要计算是 OpenCV CPU 流程，默认不会使用 RTX 4060 训练或加速。这里的“训练”主要指构建视觉词表和索引，不是深度学习训练。

在 5063 张图像的数据规模下，常见耗时估计如下，实际取决于 CPU、内存、硬盘和 OpenCV 构建：

- 小规模验证索引，100 张图、64 词、400 特征：约 5-20 秒。
- 快速演示索引，500 张图、256 词、600 特征：约 1-5 分钟。
- 完整 ORB 索引，5063 张图、1024 词、1200 特征：约 10-35 分钟。
- 完整 SIFT 索引，5063 张图、2048 词、1600 特征：约 30-90 分钟。

如果你的 OpenCV 是普通 pip 安装版，RTX 4060 基本不会参与。要让 GPU 真正参与，需要改成深度特征方案，或自行编译带 CUDA 的 OpenCV 并重写部分流程；对当前课程项目，CPU 版 ORB 更稳。
