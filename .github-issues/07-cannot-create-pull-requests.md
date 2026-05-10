### 描述

应用只能查看 Pull Request 列表和详情，但无法创建新的 Pull Request。

### 复现步骤

1. 登录账号
2. 进入任意仓库的 Pull Requests 页面
3. 尝试点击 "新建 Pull Request" 按钮

### 期望行为

能够选择源分支和目标分支、填写标题和描述后提交 PR，PR 出现在列表中并可查看详情。

### 实际行为

没有创建 Pull Request 的表单页面路由和提交处理逻辑。后端只有列表 (`pulls_list`) 和详情 (`pull_detail`) 两个只读路由。

### 补充信息

- 原始 Gitee 网站的 PR 功能支持：选择分支对比、查看代码差异、代码审查、合并 PR、关闭 PR
- 也缺少 PR 合并和关闭操作的接口
