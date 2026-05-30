# 图像伪造分割系统：建议目录结构

以下结构以“保留现有研究代码 + 新增工程化后端/前端”为原则，避免改动你已验证的推理脚本。

## 顶层结构

zong/
  integrated_inference.py            # 现有核心推理脚本（保持不动）
  ProFact-main/                      # 原始 ProFact 代码
  SAFIRE-main/                       # 原始 SAFIRE 代码
  weights/                           # 现有权重（可保留）
  backend/                           # FastAPI 后端
    main.py                          # FastAPI 入口
    api/                             # 接口定义层
      __init__.py
      routes/
        __init__.py
        inference.py                 # 推理接口
    core/                            # 业务与推理逻辑层
      __init__.py
      inference_service.py           # 与 integrated_inference 对接
    models/                          # 工程化权重目录
      README.md
      profact/
      safire/
      sam/
    uploads/                         # 上传图片临时目录
    outputs/                         # 接口输出目录
  frontend/                          # Vue 前端（建议使用 Vite 初始化）
    README.md
    src/
      api/                           # 前端请求封装
      views/                         # 页面
      components/                    # 组件
  requirements.txt                   # Python 依赖

## 模块职责规划

1. models/
- 只存放权重文件与权重说明，不放 Python 业务代码。
- 建议命名：
  - models/profact/profact_ex.pth
  - models/safire/safire.pth
  - models/sam/sam_vit_b_01ec64.pth
- 生产环境可将其映射到对象存储或挂载卷。

2. core/
- 放置推理编排逻辑、模型加载、输入输出转换。
- 主要职责：
  - 单例/缓存模型，避免每次请求重复加载。
  - 将接口层输入（UploadFile）转为本地路径或 ndarray。
  - 调用 integrated_inference.process_image。
  - 统一返回结构（如标签图路径、概率图路径、统计信息）。

3. api/
- 仅负责 HTTP 协议层。
- 主要职责：
  - 参数校验、文件上传校验。
  - 调用 core 服务。
  - 统一响应格式与错误码。
- 避免在 api 层写模型加载与图像处理细节。

4. frontend/
- 负责上传图片、展示二值掩码与融合彩色结果。
- 建议页面：
  - 单页：上传区 + 参数配置 + 结果展示。
- 建议前端分层：
  - src/api: 与 FastAPI 交互
  - src/views: 页面级
  - src/components: 上传、结果卡片、参数面板

## 后续实现建议

1. 先完成 backend/core/inference_service.py 中的模型加载缓存与真正推理调用。
2. 在 backend/api/routes/inference.py 实现文件上传到 backend/uploads，并调用服务层。
3. 使用 Vite 初始化 frontend 后，将 src/api 对接 /api/v1/inference。
