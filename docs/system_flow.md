# 图像检索系统流程图

```mermaid
flowchart LR
    A[图像数据库 images/] --> B[OpenCV SIFT 局部特征提取]
    B --> C[描述子采样]
    C --> D[KMeans 训练视觉词表]
    D --> E[描述子量化为视觉词]
    E --> F[TF-IDF 图像向量]
    F --> IF[倒排文件 inverted_file]
    IF --> G[索引文件 outputs/index]

    Q[查询图像] --> QB[同参数特征提取]
    QB --> QC[视觉词量化与 TF-IDF]
    QC --> R[倒排文件累计 TF-IDF 分数召回]
    G --> R
    R --> S[KNN 匹配 + Ratio Test]
    S --> T[RANSAC 空间验证]
    T --> U[Top-K 结果排序]
    U --> V[Web 界面展示]
```

## 模块任务

- `FeatureExtractor`: 读取图像、灰度化、尺寸归一、默认提取 SIFT 关键点与 128 维描述子。
- `ImageRetrievalIndex.build`: 建立视觉词表、计算稀疏 TF-IDF、生成倒排文件、保存索引。
- `ImageRetrievalIndex.search_path`: 处理查询图像，通过倒排文件召回候选，再空间验证重排。
- `spatial_inliers`: 使用局部匹配和 RANSAC 估计几何一致性。
- `web_app`: 提供上传/选择查询图像和结果展示界面。
- `evaluate`: 使用 groundtruth.json 计算 AP、mAP、P@10。
