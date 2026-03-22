# AI Data Processing Tool

一个基于 Flask + Pandas 的 Web 数据处理工具，用于模拟 AI 训练数据交付前的基础质量检查流程。  
支持 CSV 文件上传、数据预览、缺失值统计、重复值检测、数据清洗与导出。

## Features

- 上传 CSV 文件
- 展示前 10 行数据预览
- 统计总行数、总列数
- 检测每列缺失值数量
- 检测重复行数量
- 支持去重
- 支持删除含缺失值的行
- 导出清洗后的 CSV 文件

## Tech Stack

- Python
- Flask
- Pandas
- HTML
- Bootstrap

## Project Structure

```bash
ai_data_tool/
├── app.py
├── utils.py
├── requirements.txt
├── README.md
├── .gitignore
├── uploads/
├── outputs/
├── static/
│   └── style.css
└── templates/
    ├── index.html
    ├── preview.html
    └── result.html