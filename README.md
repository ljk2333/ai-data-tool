# AI训练数据质量检查与交付平台

一个基于 **Flask + Pandas + SQLite** 开发的轻量级 Web 平台，用于模拟 **AI 训练数据交付前的数据质量检查流程**。  
系统支持 **用户注册登录、CSV 文件上传、数据质量分析、领域规则校验、清洗导出和个人历史记录追踪**，适用于训练数据交付前的基础质检与清洗场景。

---

## 项目概述

在 AI 训练数据进入建模、标注复核或交付流程之前，通常需要先完成基础质量检查，例如：

- 缺失值检测
- 重复数据识别
- 异常值分析
- 关键字段缺失判断
- 跨字段一致性校验
- 清洗前后结果对比
- 用户级处理历史追踪

本项目围绕这一场景，实现了一个轻量级的 **训练数据质量检查与交付平台原型**。

---

## 核心功能

### 1. 用户账户系统
- 支持用户注册、登录、退出
- 使用 `session` 管理登录状态
- 每个账户仅能查看自己的处理历史
- 支持删除个人历史记录

### 2. CSV 文件上传与预览
- 支持上传 CSV 数据文件
- 展示前 10 行样本数据
- 展示总行数、总列数等基本信息

### 3. 数据质量分析
- 缺失值统计
- 重复行检测
- 数值异常值分析
- 关键字段缺失检测
- 领域规则校验
- 数据质量评分（0–100）
- 质量等级评估（A / B / C / D）

### 4. 领域规则校验
系统支持两类规则：

#### 单字段约束规则
例如：
- 年龄范围校验
- 枚举值校验
- 非负性校验

#### 跨字段一致性规则
例如 Titanic 数据中的：
- `pclass` 与 `class` 一致性校验
- `survived` 与 `alive` 一致性校验
- `embarked` 与 `embark_town` 一致性校验

### 5. 数据清洗与导出
- 支持删除重复记录
- 支持删除关键字段缺失记录
- 支持删除领域规则违规记录
- 支持导出清洗后的 CSV 文件

### 6. 历史记录追踪
- 使用 SQLite 保存用户级处理任务历史
- 记录文件名、原始数量、处理后数量、评分变化、输出文件等信息
- 支持查看和删除个人历史记录

---

## 页面展示

> 建议你把截图保存到 `docs/images/` 目录下，再使用下面这些引用。

### 首页
![首页](docs/images/home.png)

### 数据质量分析页（上半部分）
![分析页上半部分](docs/images/analysis-top.png)

### 数据质量分析页（下半部分）
![分析页下半部分](docs/images/analysis-bottom.png)

### 清洗结果页
![清洗结果页](docs/images/result.png)

### 用户历史记录页
![历史记录页](docs/images/history.png)

### 登录页
![登录页](docs/images/login.png)

### 注册页
![注册页](docs/images/register.png)

---

## 技术栈

- **Backend:** Python, Flask
- **Data Processing:** Pandas
- **Database:** SQLite
- **Frontend:** HTML, Bootstrap, Jinja2, CSS
- **Visualization:** Chart.js
- **Authentication:** Flask Session + Password Hash
- **Engineering:** Git, GitHub, venv, requirements.txt

---

## 项目结构

```bash
ai_data_tool/
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── .gitignore
├── instance/
│   └── data_quality.db
├── outputs/
│   └── csv/
├── static/
│   └── style.css
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── csv_preview.html
│   ├── result.html
│   └── history.html
├── uploads/
│   ├── csv/
│   └── images/
├── utils/
│   ├── __init__.py
│   ├── data_quality.py
│   ├── file_ops.py
│   ├── image_quality.py
│   └── helpers.py
└── docs/
    └── images/