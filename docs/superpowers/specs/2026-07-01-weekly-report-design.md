# 周报记录功能设计文档

## 概述

在现有任务管理系统中新增「周报记录」功能模块，支持手动录入每日任务记录、从系统任务列表导入、以及导出为与原 Excel 格式完全一致的 `.xlsx` 文件。

## 需求背景

用户目前使用独立的 Excel 文件（`日常任务周报-姓名-MMDD.xlsx`）记录每周工作内容。需要将此功能集成到任务管理系统中，实现在线录入和精确格式导出。

## 功能需求

1. **周报记录 CRUD**：新增、查看、编辑、删除每日任务记录
2. **从任务列表导入**：选择系统中已有的任务，导入为周报记录
3. **导出 Excel**：按周导出，格式与原 Excel 完全一致（字体、边框、列宽、行高、对齐方式）
4. **周选择器**：选择任意一周查看/导出，显示整周（周一到周日）

## 数据模型

### weekly_report_items 表

```sql
CREATE TABLE weekly_report_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT '南朝阳',
    report_date DATE NOT NULL,
    task_content TEXT NOT NULL,
    start_time TEXT DEFAULT '',
    end_time TEXT DEFAULT '',
    collaborator TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_wri_report_date ON weekly_report_items(report_date);
```

字段说明：
- `name`：姓名，默认「南朝阳」，可修改
- `report_date`：日期，如 2026-06-22
- `task_content`：任务内容，支持多行文本
- `start_time`：起始时间，字符串格式如 "09:30"
- `end_time`：截至时间，字符串格式如 "18:30"
- `collaborator`：协同人，可选

同一天可以有多条记录（对应 Excel 中同一天的多行）。

## 页面设计

### 导航

在页面顶部导航栏新增「周报」按钮（与现有「设置」「日志」「导出」「新增任务」并列），点击后跳转到 `/weekly-report` 页面。

### 周报管理页面

页面结构：
1. **顶部导航栏**：保持与主页一致，「任务管理」和「周报」可互相切换
2. **周选择器**：选择年份和周数，左右箭头切换上/下周
3. **记录列表**：按日期分组展示，每天一个分组
   - 每条记录显示：姓名、日期（+星期）、任务内容、起止时间、协同人
   - 操作按钮：编辑、删除
4. **操作区**：
   - 「新增记录」按钮：弹出表单填写
   - 「从任务导入」按钮：弹出任务选择器
   - 「导出 Excel」按钮：下载 .xlsx 文件

### 新增/编辑记录弹窗

表单字段：
- 姓名（默认南朝阳）
- 日期（日期选择器）
- 任务内容（多行文本框）
- 起始时间（时间输入）
- 截至时间（时间输入）
- 协同人（可选）

### 从任务列表导入弹窗

- 日期选择（导入到哪天）
- 任务列表（多选，显示任务号、标题、项目）
- 确认导入按钮

## API 设计

### GET /api/weekly-report/items

获取指定周的记录。

参数：
- `week_start`：周一日期（YYYY-MM-DD 格式）

返回：
```json
{
  "items": [
    {
      "id": 1,
      "name": "南朝阳",
      "report_date": "2026-06-22",
      "task_content": "1. 周会\n2. LMS导出功能开发",
      "start_time": "09:30",
      "end_time": "18:30",
      "collaborator": "",
      "created_at": "2026-06-22 10:00:00",
      "updated_at": "2026-06-22 10:00:00"
    }
  ],
  "week_start": "2026-06-22",
  "week_end": "2026-06-28"
}
```

### POST /api/weekly-report/items

新增记录。

请求体：
```json
{
  "name": "南朝阳",
  "report_date": "2026-06-22",
  "task_content": "1. 周会\n2. LMS导出功能开发",
  "start_time": "09:30",
  "end_time": "18:30",
  "collaborator": ""
}
```

### PUT /api/weekly-report/items/<id>

编辑记录。请求体同 POST。

### DELETE /api/weekly-report/items/<id>

删除记录。

### GET /api/weekly-report/export

导出 Excel 文件。

参数：
- `week_start`：周一日期（YYYY-MM-DD 格式）

返回：`.xlsx` 文件下载

### POST /api/weekly-report/import-tasks

从任务列表导入。

请求体：
```json
{
  "report_date": "2026-06-22",
  "task_ids": [1, 2, 3]
}
```

行为：将选中的任务转为周报记录，任务标题作为 task_content。

## 导出格式规范

使用 openpyxl 库生成 Excel，精确复现原格式：

### 列设置
| 列 | 表头 | 列宽 | 数据对齐 |
|----|------|------|----------|
| A | 姓名 | 8.18 | 居中 |
| B | 日期 | 8.18 | 居中 |
| C | 任务 | 56.94 | 左对齐，自动换行 |
| D | 起始时间 | 9.17 | 居中 |
| E | 截至时间 | 11.09 | 居中 |
| F | 协同人 | 22.5 | 居中 |

### 格式设置
- 字体：等线，11号
- 表头：加粗
- 边框：四边细线（thin）
- 行高：表头 36，数据行根据内容自动调整（最小 40）
- 日期格式：YYYY/MM/DD
- 时间格式：HH:MM

## 技术实现

### 依赖

新增 `openpyxl` 库用于 Excel 生成：
```
openpyxl>=3.1.0
```

### 文件改动

1. **app.py**：
   - `init_db()` 中新增 `weekly_report_items` 表创建
   - 新增周报相关 API 路由（6个接口）
   - 新增 `export_weekly_report()` 函数，使用 openpyxl 生成 Excel

2. **templates/index.html**：
   - 导航栏新增「周报」按钮
   - 新增周报管理页面 HTML/CSS/JS
   - 新增相关弹窗（新增/编辑、任务导入）

3. **requirements.txt**：
   - 新增 `openpyxl>=3.1.0`

### 导出实现要点

```python
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side

wb = Workbook()
ws = wb.active

# 设置列宽
ws.column_dimensions['A'].width = 8.18
# ... 其他列

# 表头样式
header_font = Font(name='等线', size=11, bold=True)
header_alignment = Alignment(horizontal='center', vertical='center')
thin_border = Border(
    top=Side(style='thin'),
    bottom=Side(style='thin'),
    left=Side(style='thin'),
    right=Side(style='thin')
)

# 写入数据...
```
