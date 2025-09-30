# 3D Tools - 本地Flask应用

这是一个基于Flask的本地Web应用，用于图像到3D STL模型生成。提供简洁的Web界面，支持图像上传、样式选择和3D模型生成。

## 🎯 项目特点

- **🌐 Web界面**：简洁易用的Flask Web应用
- **🎨 智能图像处理**：使用AI将输入图像转换为3D浮雕徽章样式
- **🚀 3D模型生成**：通过腾讯云API生成STL格式的3D模型
- **📊 实时进度**：Web界面显示生成进度和状态
- **💾 本地存储**：所有文件保存在本地，无需云存储
- **🔧 易于配置**：简单的YAML配置文件

## 📁 项目结构

```text
3dtools/
├── app.py                  # Flask主应用
├── config.py              # 配置管理
├── config.yaml            # 配置文件
├── models.py              # 数据库模型
├── workflow.py            # 3D生成工作流
├── prompt.py              # 提示词模板
├── quick_setup.py         # 快速配置脚本
├── requirements.txt       # 依赖包列表
├── templates/             # HTML模板
│   ├── index.html        # 首页
│   ├── progress.html     # 进度页
│   ├── results.html      # 结果页
│   └── history.html      # 历史页
├── static/               # 静态文件
├── uploads/              # 上传文件目录
└── test_output/          # 生成结果目录
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置API密钥

运行快速配置脚本：

```bash
python quick_setup.py
```

或者手动编辑 `config.yaml` 文件：

```yaml
api:
  openrouter:
    api_key: "your-openrouter-api-key"
  tencentcloud:
    secret_id: "your-tencent-secret-id"
    secret_key: "your-tencent-secret-key"
```

### 3. 启动应用

```bash
python app.py
```

访问 http://localhost:9000 开始使用！🎉

## 📖 使用说明

### Web界面使用

1. **上传图像**：在首页选择图像文件并上传
2. **选择样式**：选择Q版或写实风格
3. **等待生成**：系统会自动处理并显示进度
4. **下载结果**：生成完成后可下载STL文件

### 样式类型

- **q_style**：可爱的Q版风格，圆润边框，适合卡通主题
- **realistic**：写实风格，精致装饰，适合正式主题

### 自定义提示词

如需修改AI生成的提示词，可以编辑 `prompt.py` 文件：

```python
# 修改Q版风格装饰
Q_STYLE_DECORATION = """
你的自定义Q版风格描述...
"""

# 修改写实风格装饰  
REALISTIC_STYLE_DECORATION = """
你的自定义写实风格描述...
"""
```

## 🔧 环境要求

- Python 3.7+
- OpenRouter API密钥（用于图像生成）
- 腾讯云API密钥（用于3D模型生成）
- 网络连接

## 📋 主要依赖

- `Flask` - Web框架
- `openai` - OpenAI API客户端
- `tencentcloud-sdk-python` - 腾讯云SDK
- `SQLAlchemy` - 数据库ORM
- `PyYAML` - 配置文件支持

## 🎯 工作流程

1. **🎨 图像生成**：将输入图像转换为3D浮雕徽章样式
2. **🚀 任务提交**：提交3D生成任务到腾讯云
3. **⏳ 状态监控**：Web界面实时显示生成进度
4. **📥 文件下载**：自动下载生成的STL文件和预览图片

## 📁 输出结构

每次生成都会创建一个带时间戳的会话目录：

```text
test_output/
└── session_20250926_181342_4fa1aefd/    # 带时间戳的会话目录
    ├── original_image.jpg               # 原始图像
    ├── generated_image_xxx.png         # 生成的样式图片
    ├── model_1.stl                      # 3D模型文件
    └── preview_1.png                   # 预览图片
```

## 🛠️ 故障排除

### 常见问题

1. **API密钥未配置**
   - 运行 `python quick_setup.py` 配置API密钥
   - 或手动编辑 `config.yaml` 文件

2. **应用无法启动**
   - 检查Python版本（需要3.7+）
   - 确保所有依赖已安装：`pip install -r requirements.txt`

3. **生成失败**
   - 检查网络连接
   - 确认API密钥有效
   - 尝试不同的图像或样式

## 📝 注意事项

1. **API限制**：请注意OpenRouter和腾讯云的API调用限制
2. **文件大小**：大型图像可能需要更长的处理时间
3. **网络连接**：确保网络连接稳定
4. **存储空间**：生成的STL文件可能较大（通常20-50MB）

---

## 📝 更新日志

- 2024年9月：清理项目，移除S3和新浪相关代码，专注于本地Flask应用
