from flask import Flask, render_template, request, send_file, redirect, url_for
import os
import pandas as pd
from utils import analyze_dataframe, clean_dataframe

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return '没有检测到文件上传'

    file = request.files['file']

    if file.filename == '':
        return '请选择一个 CSV 文件'

    if not file.filename.endswith('.csv'):
        return '目前只支持 CSV 文件'

    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(file_path)

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f'读取文件失败: {str(e)}'

    analysis = analyze_dataframe(df)

    preview_data = df.head(10).to_dict(orient='records')
    columns = df.columns.tolist()

    return render_template(
        'preview.html',
        filename=file.filename,
        tables=preview_data,
        columns=columns,
        analysis=analysis
    )


@app.route('/clean/<filename>', methods=['POST'])
def clean_file(filename):
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    if not os.path.exists(file_path):
        return '文件不存在'

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return f'读取文件失败: {str(e)}'

    drop_na = request.form.get('drop_na') == 'on'

    cleaned_df = clean_dataframe(df, drop_na=drop_na)

    output_filename = f'cleaned_{filename}'
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
    cleaned_df.to_csv(output_path, index=False, encoding='utf-8-sig')

    result_info = {
        'original_rows': len(df),
        'cleaned_rows': len(cleaned_df),
        'removed_rows': len(df) - len(cleaned_df)
    }

    return render_template(
        'result.html',
        filename=output_filename,
        result_info=result_info
    )


@app.route('/download/<filename>')
def download_file(filename):
    file_path = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if not os.path.exists(file_path):
        return '文件不存在'
    return send_file(file_path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)