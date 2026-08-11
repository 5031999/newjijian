from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
import os

# ======================
# 固定配置
# ======================
MATCH_MAP = [
    {"title": "1.事实证据",         "file": "事实证据.txt"},
    {"title": "2.定性处理方面",     "file": "定性处理.txt"},
    {"title": "3.程序手续方面",     "file": "程序手续.txt"},
    {"title": "4.管理文书方面",     "file": "管理文书.txt"},
    {"title": "5.处分执行方面",     "file": "处分执行.txt"},
]

# ======================
# 读取 TXT（保持顺序）
# ======================
def read_txt_lines(file_path):
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = [line.rstrip("\n") for line in f if line.strip()]
        return lines  # ✅ 保持原来顺序，不反转
    except:
        return []

# ======================
# 【核心修复】设置标准公文格式
# ======================
def set_standard_format(paragraph):
    # 首行缩进 2 字符
    paragraph.paragraph_format.first_line_indent = Cm(0.74)
    # 行距固定值 28 磅
    paragraph.paragraph_format.line_spacing = Pt(28)
    # 对齐方式
    paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT

    # 字体设置：仿宋_GB2312 + 三号
    for run in paragraph.runs:
        run.font.name = "仿宋_GB2312"
        run.font.size = Pt(16)  # 三号 = 16pt
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "仿宋_GB2312")

# ======================
# 【最终修复版】插入 Word（顺序正确 + 强制公文格式）
# ======================
def insert_to_word(word_template_path, txt_folder_path, output_word_path):
    # 自动创建输出目录
    output_dir = os.path.dirname(output_word_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 检查文件占用
    try:
        doc = Document(word_template_path)
    except PermissionError:
        print("❌ 请关闭 Word 模板文件！")
        return

    # 开始匹配插入
    for item in MATCH_MAP:
        target_title = item["title"]
        filename = item["file"]
        txt_path = os.path.join(txt_folder_path, filename)
        lines = read_txt_lines(txt_path)

        if not lines:
            print(f"ℹ️ {filename} 无内容，跳过")
            continue

        # 查找标题位置
        for idx, para in enumerate(doc.paragraphs):
            if target_title in para.text.strip():
                insert_pos = idx + 1

                # ✅ 正序插入（不再倒序）
                for line in lines:
                    new_p = doc.paragraphs[insert_pos].insert_paragraph_before(line)
                    set_standard_format(new_p)  # 强制设置格式
                    insert_pos += 1  # 往下移动，保证顺序正确

                print(f"✅ 已插入：{target_title}")
                break

    # 保存
    try:
        doc.save(output_word_path)
        print(f"\n🎉 全部完成！文档已保存：\n{output_word_path}")
    except Exception as e:
        print(f"❌ 保存失败：{str(e)}")