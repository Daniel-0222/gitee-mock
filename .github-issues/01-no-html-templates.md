### 描述

应用无法启动或所有页面返回模板错误，因为所有 HTML 模板文件缺失。

### 复现步骤

1. 安装依赖并启动应用 (`python app.py`)
2. 在浏览器中访问 http://localhost:5000/
3. 观察页面响应

### 期望行为

应该能看到 Gitee 首页，包含搜索栏、精选项目展示、GVP 项目推荐、用户统计数据等内容。

### 实际行为

应用抛出 `TemplateNotFound` 错误，因为 `templates/` 目录为空，没有任何 HTML 模板文件（如 index.html、login.html、register.html、explore.html 等共约 15 个模板均缺失）。

### 补充信息

- 原始 Gitee 网站首页包含：顶部导航栏、搜索框、开源项目推荐、GVP 项目展示区、数据统计等丰富内容
- 该问题导致整个应用完全不可用
