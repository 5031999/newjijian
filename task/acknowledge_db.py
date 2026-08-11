"""
批量导入法律文档到数据库（独立脚本，不依赖Django）
支持格式：docx, pdf, txt, doc
使用方法：python import_documents.py <文件夹路径> [type]
示例：python import_documents.py D:\legal_docs 1
"""

import os
import sys
import pymysql
from pathlib import Path
import os
from pathlib import Path
from PIL import Image
import pytesseract
from docx import Document
from pdfminer.high_level import extract_text
import textract
import win32com.client
import pythoncom
import time

# ==================== 数据库配置 ====================
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '123456',  # 修改为你的数据库密码
    'database': 'world',  # 修改为你的数据库名
    'charset': 'utf8mb4'
}
# ===================================================


def get_db_connection():
    """获取数据库连接"""
    try:
        connection = pymysql.connect(**DB_CONFIG)
        return connection
    except Exception as e:
        print(f"数据库连接失败：{e}")
        return None


def read_txt_file(file_path):
    """读取 TXT 文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='gbk') as f:
            return f.read()
    except Exception as e:
        print(f"读取 TXT 文件失败 {file_path}: {e}")
        return None


def read_docx_file(file_path):
    """读取 DOCX 文件"""
    try:
        time.sleep(1)
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        print(f"docx提取失败：{str(e)}")
        return None


def read_pdf_file(file_path):
    """读取 PDF 文件"""
    try:
        time.sleep(1)
        text = extract_text(file_path)
        return text.strip()
    except Exception as e:
        print(f"PDF提取失败：{str(e)}")
        return None


def read_doc_file(file_path):
    """读取 DOC 文件（使用 WPS COM 组件）"""
    """使用 WPS COM 读取 DOC（稳定方案）"""
    if not os.path.exists(file_path):
        return "文件不存在"

    wps = None
    try:
        time.sleep(1)
        pythoncom.CoInitialize()  # ✅ 必须加这个！！！
        # 启动 WPS
        wps = win32com.client.Dispatch("Kwps.Application")
        wps.Visible = False
        wps.DisplayAlerts = 0

        # 打开文档
        doc = wps.Documents.Open(os.path.abspath(file_path))

        full_text = []
        for paragraph in doc.Paragraphs:
            text = paragraph.Range.Text.strip()
            if text:
                full_text.append(text)

            doc.Close()

            return "\n".join(full_text)

    except Exception as e:
        print(f"doc读取失败（WPS COM）：{str(e)}")
        return None

    finally:
        if wps:
            try:
                wps.Quit()
            except:
                pass


def read_file_content(file_path):
    """根据文件扩展名选择合适的读取方法"""
    file_ext = os.path.splitext(file_path)[1].lower()

    if file_ext == '.txt':
        return read_txt_file(file_path)
    elif file_ext == '.docx':
        return read_docx_file(file_path)
    elif file_ext == '.pdf':
        return read_pdf_file(file_path)
    elif file_ext == '.doc':
        return read_doc_file(file_path)
    else:
        print(f"不支持的文件格式：{file_ext}")
        return None

def clean_filename(filename):
    """去除文件扩展名，获取纯文件名"""
    return os.path.splitext(filename)[0]


def check_duplicate(connection, title, doc_type):
    """检查是否已存在相同标题的记录"""
    try:
        cursor = connection.cursor()
        sql = "SELECT id FROM acknowledge_area WHERE title = %s AND type = %s"
        cursor.execute(sql, (title, doc_type))
        result = cursor.fetchone()
        cursor.close()
        return result[0] if result else None
    except Exception as e:
        print(f"    检查重复记录失败：{e}")
        return None


def insert_record(connection, doc_type, catalog, title, content):
    """插入记录到数据库"""
    try:
        cursor = connection.cursor()
        sql = """INSERT INTO acknowledge_area (type, catalog, title, content) 
                 VALUES (%s, %s, %s, %s)"""
        cursor.execute(sql, (doc_type, catalog, title, content))
        connection.commit()
        record_id = cursor.lastrowid
        cursor.close()
        return record_id
    except Exception as e:
        connection.rollback()
        raise e


def import_documents(folder_path, doc_type=1, catalog = None):
    """
    批量导入文档到数据库

    参数：
        folder_path: 文件夹路径
        doc_type: 文档类型（1, 2, 3）
    """
    folder_path = os.path.abspath(folder_path)

    if not os.path.exists(folder_path):
        print(f"错误：文件夹不存在 - {folder_path}")
        return

    # 连接数据库
    connection = get_db_connection()
    if not connection:
        print("无法连接数据库，程序退出")
        return

    try:
        # 支持的文件扩展名
        supported_extensions = {'.txt', '.docx', '.pdf', '.doc'}

        # 统计信息
        total_count = 0
        success_count = 0
        skip_count = 0
        error_count = 0

        print("=" * 60)
        print(f"开始导入文档")
        print(f"文件夹：{folder_path}")
        print(f"类型：{doc_type}")
        print("=" * 60)

        # 遍历文件夹（包括子文件夹）
        for root, dirs, files in os.walk(folder_path):
            for filename in files:
                file_ext = os.path.splitext(filename)[1].lower()

                # 跳过不支持的格式
                if file_ext not in supported_extensions:
                    continue

                total_count += 1
                file_path = os.path.join(root, filename)

                print(f"\n[{total_count}] 处理文件：{filename}")

                # 检查是否已存在（避免重复导入）
                title = clean_filename(filename)
                existing_id = check_duplicate(connection, title, doc_type)
                if existing_id:
                    print(f"    ⚠ 跳过：已存在相同标题的记录 (ID={existing_id})")
                    skip_count += 1
                    continue

                # 读取文件内容
                content = read_file_content(file_path)
                if content is None or content.strip() == '':
                    print(f"    ✗ 错误：无法读取文件或内容为空")
                    error_count += 1
                    continue

                # 创建数据库记录
                try:
                    record_id = insert_record(connection, doc_type, catalog, title, content)
                    print(f"    ✓ 成功：ID={record_id}, Title={title}, Catalog={catalog or '无'}")
                    success_count += 1
                except Exception as e:
                    print(f"    ✗ 数据库错误：{e}")
                    error_count += 1

        # 打印统计信息
        print("\n" + "=" * 60)
        print("导入完成！")
        print("=" * 60)
        print(f"总文件数：{total_count}")
        print(f"成功导入：{success_count}")
        print(f"跳过（重复）：{skip_count}")
        print(f"失败：{error_count}")
        print("=" * 60)

    finally:
        connection.close()


if __name__ == "__main__":
    folder_path = r"C:\\Users\\111\\Desktop\\明镜模型知识库\\大模型语料\\政策法规研究及指引（驻部纪检监察组）"
    doc_type = 1
    catalog = "4"
    import_documents(folder_path    , doc_type, catalog)
