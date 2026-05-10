### 描述

应用代码引用了 `seed_data.py` 文件来初始化数据库，但该文件不存在，导致数据库无法填充示例数据。

### 复现步骤

1. 启动应用（首次运行，数据库为空）
2. 应用检测到空数据库后尝试调用 `from seed_data import seed_all`
3. 观察结果

### 期望行为

应用自动填充示例用户、仓库、Issue、Pull Request 等数据，使得页面有内容可以展示和交互。

### 实际行为

应用抛出 `ModuleNotFoundError: No module named 'seed_data'` 错误并崩溃，因为 `seed_data.py` 文件不存在。

### 补充信息

- 该文件在 `app.py` 中被三处引用：环境重置路由、命令行 `--seed` 参数、首次运行自动检测
- 没有种子数据，即使应用能启动，所有页面也是空的
