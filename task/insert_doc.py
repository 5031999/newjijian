import os
from docx import Document

def insert_txt_to_word(word_path, txt_mapping, new_word_path):
    """
    将指定TXT文件内容插入到Word文档对应标题后，并另存为新的Word文件
    :param word_path: 原始Word文件路径
    :param txt_mapping: 标题与TXT文件的映射字典
    :param new_word_path: 新的Word文件保存路径
    """
    # 打开Word文档（修复笔误）
    doc = Document(word_path)
    
    # 遍历映射关系，处理每个标题对应的TXT插入
    for title, txt_files in txt_mapping.items():
        # 查找标题所在段落索引
        paragraphs = doc.paragraphs
        title_index = None
        for i, para in enumerate(paragraphs):
            if para.text.strip() == title:
                title_index = i
                break

        if title_index is None:
            print(f"未在Word中找到标题「{title}」，跳过对应TXT插入")
            continue

        # 确保TXT文件列表是可迭代的
        if not isinstance(txt_files, list):
            txt_files = [txt_files]

        # 逐个插入TXT文件内容
        insert_pos = title_index + 1
        for txt_file in txt_files:
            # 从 result 文件夹读取文件
            txt_path = os.path.join("result", txt_file)

            # 读取TXT文件内容
            try:
                with open(txt_path, 'r', encoding='utf-8') as f:
                    txt_content = f.read()
            except FileNotFoundError:
                print(f"TXT文件「{txt_path}」不存在，跳过插入")
                continue
            except Exception as e:
                print(f"读取TXT文件「{txt_path}」失败：{str(e)}，跳过插入")
                continue

            # 重新获取段落列表，确保索引正确
            paragraphs = doc.paragraphs

            # 在当前插入位置插入空行和内容
            paragraphs[insert_pos].insert_paragraph_before("")
            insert_pos += 1
            new_para = paragraphs[insert_pos].insert_paragraph_before(txt_content)
            new_para.style = doc.styles['Normal']

            # 更新插入位置
            insert_pos += 2

    # 保存修改后的文档
    doc.save(new_word_path)
    print(f"已插入TXT内容，保存临时文件：{new_word_path}")
    return new_word_path

def change_font_size_and_remove_star(input_file, output_file):
    doc = Document(input_file)

    # 遍历所有段落
    for paragraph in doc.paragraphs:
        paragraph.text = paragraph.text.replace('*', '')
        for run in paragraph.runs:
            run.font.size = 144 * 1200
            run.text = run.text.replace('*', '')

    # 处理表格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.text = paragraph.text.replace('*', '')
                    for run in paragraph.runs:
                        run.font.size = 144 * 1200
                        run.text = run.text.replace('*', '')

    # 保存修改后的文档
    doc.save(output_file)
    
    # 删除临时文件
    if os.path.exists(input_file):
        os.remove(input_file)
        print(f"已删除临时文件：{input_file}")

def generate_word_file(root_dir):

    word_temp_path = os.path.dirname(os.path.abspath(__file__))
    result_path = root_dir + r"\result"


    # 配置文件路径
    word_filename = word_temp_path + r"\temp.docx"
    # word_path = os.path.join(os.getcwd(), word_filename)
    
    # 临时文件和最终文件路径
    # temp_word_filename = "案件质量评查的反馈意见_临时.docx"
    # temp_word_path = os.path.join(os.getcwd(), temp_word_filename)
    temp_result_word_path = root_dir + r"\result\案件质量评查的反馈意见_临时.docx"
    
    # final_word_filename = "案件质量评查的反馈意见.docx"
    # final_word_path = os.path.join(os.getcwd(), final_word_filename)
    final_word_path = root_dir + r"\result\案件质量评查的反馈意见.docx"


    # 定义result文件夹内的txt映射
    txt_mapping = {
        "1.事实证据方面": [f"{result_path}\\resultone.txt",f"{result_path}\事实证据.txt"],
        "2.定性处理方面": [f"{result_path}\\resulttwo.txt",f"{result_path}\定性处理.txt"],
        "3.程序手续方面": [f"{result_path}\\resultthree.txt",f"{result_path}\程序手续.txt"],
        "4.管理文书方面":  [
            f"{result_path}\\resultfour.txt",
            f"{result_path}\mulu4.txt",
            f"{result_path}\管理文书.txt"
        ],
        "5.处分执行方面": [f"{result_path}\\resultfive.txt",f"{result_path}\处分执行.txt"]
    }

    # 执行插入操作
    temp_file = insert_txt_to_word(word_filename, txt_mapping, temp_result_word_path)
    
    # 处理文件
    change_font_size_and_remove_star(temp_file, final_word_path)
    print(f"文件生成完成！最终文件：{final_word_path}")
    return final_word_path

# 主程序
if __name__ == "__main__":
    generate_word_file()