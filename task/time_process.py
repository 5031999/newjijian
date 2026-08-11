import os
import re
from datetime import datetime, timedelta
import requests
import json
import base64

def get_shenlibaogao_path(folder_path):
    file_full_name_list = get_folder_info(folder_path)
    try:
        shenlibaogao_path = get_match_result(file_full_name_list, "审理报告")
        if shenlibaogao_path is None:
            return ""
        return shenlibaogao_path
    except:
        return ""

# 自动递归遍历所有子目录中的文件名称
def get_folder_info(folder_path):
    file_full_name_list = []
    for root, dirs, files in os.walk(folder_path):
        for file_name in files:
            file_full_name_list.append(os.path.join(root, file_name))
    return file_full_name_list


# 正则匹配
def get_match_result(folder_full_name_list, pattern_str_list):
    if isinstance(pattern_str_list, str):
        pattern_str_list = [pattern_str_list]

    for pattern_str in pattern_str_list:
        pattern = re.compile(pattern_str)
        # 第一轮：只匹配文件名
        for folder_name in folder_full_name_list:
            file_name = os.path.basename(folder_name)
            if file_name.endswith(".txt") and re.search(pattern, file_name):
                return folder_name
        # 第二轮：匹配完整路径
        for folder_name in folder_full_name_list:
            if folder_name.endswith(".txt") and re.search(pattern, folder_name):
                return folder_name
    return None


def read_txt_file(file_path: str) -> str:
    """
    读取指定路径的 txt 文件内容并返回
    :param file_path: txt 文件路径，例如 .\\ndt\\1.txt
    :return: 文件内容字符串
    """
    try:
        # 以只读、utf-8 编码打开文件（兼容中文）
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return content

    except FileNotFoundError:
        return f"错误：未找到文件 -> {file_path}"

    except Exception as e:
        return f"读取文件失败：{str(e)}"


def get_time(str):
    # 处理orc的文本内容，去噪
    processed_str = re.sub(r'==.*?==', '', str)

    # Ollama 本地接口
    url = "http://68.168.1.2:11434/api/chat"

    # 直接传入本地绝对路径，Ollama自动读取文件
    payload = {
        "model": "qwen3:32b",
        "messages": [
            {
                "role": "user",
                "content": f"""你主要的任务是帮我找出以下ocr扫描出的文本中公文受理时间。
                1.先对文本分析，"===="符号代表是不同的页扫描出的内容,找出扫描的文本中包含公文内容，例如“内部公文”等；
                2.识别出公文的受理时间，如果没有找到公文受理时间，就以领导签字时间为准。
                3.对于报告内容，输出最后的落款时间。
                4.对于会议纪要，输出开会时间。
                输出要求：
                1.以'%Y-%m-%d'的格式输出，只输出公文签字和办理、受理时间即可，不需要事件发生时间。
                2.如果有多个时间，只输出最新的单个时间即可。
                文本内容如下：{processed_str}""",
            }
        ],
        "stream": False
    }

    # 发送请求
    response = requests.post(
        url=url,
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
        timeout=300
    )
    # 返回结果
    if response.status_code == 200:
        return response.json()["message"]["content"]
    else:
        return f"错误：{response.status_code}，{response.text}"

def is_valid_date_format(date_str: str) -> bool:
    """
    判断字符串是否符合"年-月-日"格式（如 2025-01-20）
    :param date_str: 待验证的日期字符串
    :return: 符合返回True，不符合返回False
    """
    if date_str is None:
        return False
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def get_workdays_count(date_str1: str, date_str2: str) -> int:
    """
    计算两个日期字符串之间间隔的工作日数量
    :param date_str1: 第一个日期 (如 2025-01-20)
    :param date_str2: 第二个日期 (如 2025-01-27)
    :return: 工作日数量
    """
    if is_valid_date_format(date_str1) and is_valid_date_format(date_str2):
        date_format: str = "%Y-%m-%d"
        # 1. 将字符串转换为日期对象
        date1 = datetime.strptime(date_str1, date_format).date()
        date2 = datetime.strptime(date_str2, date_format).date()

        # 2. 确定起始日期和结束日期（自动排序）
        start_date = min(date1, date2)
        end_date = max(date1, date2)

        # 3. 统计两个日期之间的工作日数量
        workday_count = 0
        current_date = start_date

        while current_date <= end_date:
            # weekday()：0=周一，4=周五，5=周六，6=周日
            if current_date.weekday() < 5:
                workday_count += 1
            current_date += timedelta(days=1)

        return workday_count
    else:
        return False


def get_date_interval(date_str1: str, date_str2: str) -> int:
    """
    计算两个字符串日期之间的间隔天数
    :param start_date_str: 开始日期，格式 "YYYY-MM-DD"
    :param end_date_str: 结束日期，格式 "YYYY-MM-DD"
    :return: 间隔天数（绝对值，永远为正数）
    """
    if is_valid_date_format(date_str1) and is_valid_date_format(date_str2):
        date_format: str = "%Y-%m-%d"
        # 1. 将字符串转换为日期对象
        date1 = datetime.strptime(date_str1, date_format).date()
        date2 = datetime.strptime(date_str2, date_format).date()

        # 2. 确定起始日期和结束日期（自动排序）
        start_date = min(date1, date2)
        end_date = max(date1, date2)

        # 计算间隔并取绝对值（避免顺序颠倒导致负数）
        interval_days = abs((end_date - start_date).days)

        return interval_days
    else:
        return False


def write_to_txt(str, file_name='time_process.txt'):
    with open(file_name, 'w', encoding='utf-8') as f:
        f.write(str)


def time_process(folder_path):
    file_name = folder_path + r"\result\time_process.txt"

    print("现在对时间处理问题进行查找！！")
    # folder_path = "D:\\2222\\orc_file\\夏天违纪案案卷"
    # folder_path = r"/home/ubuntu/ndt/orc_file/夏天违纪案案卷"
    # step1：获取所有目录路径和目录名称

    # folder_path = ".\\test"
    folder_full_name_list = get_folder_info(folder_path)
    print("读取文件目录名称成功")
    # print("文件路径：", folder_full_name_list)
    # folder_path = ".\\test"
    # # step1：获取所有目录路径和目录名称
    # get_folder_info(folder_path)

    # step2:正则匹配，问题线索受理时间
    xiansuo_path = get_match_result(folder_full_name_list, r"问题线索.*受理单")
    if not xiansuo_path:
        print("没有匹配到-问题线索受理单")
        xiansuo_datetime = None
    else:
        print("匹配到-问题线索受理单：", xiansuo_path)
        xiansuo_content = read_txt_file(xiansuo_path)
        xiansuo_datetime = get_time(xiansuo_content)
        print("问题线索受理单时间：", xiansuo_datetime)

    # step3:正则匹配，拟办时间
    niban_path = get_match_result(folder_full_name_list, r"问题线索.*拟办单")
    if not niban_path:
        print("没有匹配到-问题线索拟办单")
        niban_datetime = None
    else:
        print("匹配到-问题线索拟办单：", niban_path)
        niban_content = read_txt_file(niban_path)
        niban_datetime = get_time(niban_content)
        print("问题线索拟办时间：", niban_datetime)

    # step2:正则匹配，处置请示
    chuzhiqingshi_path = get_match_result(folder_full_name_list, "初步核实工作方案的请示")
    if not chuzhiqingshi_path:
        print("没有匹配到-初步核实工作方案的请示")
        chuzhiqingshi_datetime = None
    else:
        print("匹配到-初步核实工作方案的请示：", chuzhiqingshi_path)
        chuzhiqingshi_content = read_txt_file(chuzhiqingshi_path)
        chuzhiqingshi_datetime = get_time(chuzhiqingshi_content)
        print("初步核实工作方案的请示时间：", chuzhiqingshi_datetime)

    # step3:正则匹配，初步核实
    chubuheshi_path = get_match_result(folder_full_name_list, "初步情况的报告")
    if not chubuheshi_path:
        print("没有匹配到-初步情况的报告")
        chubuheshi_datetime = None
    else:
        print("匹配到-初步情况的报告：", chubuheshi_path)
        chubuheshi_content = read_txt_file(chubuheshi_path)
        chubuheshi_datetime = get_time(chubuheshi_content)
        print("初步情况的报告时间：", chubuheshi_datetime)

    # step4:正则匹配，立案审理报告时间
    lianshenlichengpi_path = get_match_result(folder_full_name_list, "立案审查呈批报告")
    if not lianshenlichengpi_path:
        print("没有匹配到-立案审查呈批报告")
        lianshenlichengpi_datetime = None
    else:
        print("匹配到-立案审查呈批报告：", lianshenlichengpi_path)
        lianshenlichengpi_content = read_txt_file(lianshenlichengpi_path)
        lianshenlichengpi_datetime = get_time(lianshenlichengpi_content)
        print("立案审查呈批报告时间：", lianshenlichengpi_datetime)

    # step4:正则匹配，立案审查报告时间
    lianshenchabaogao_path = get_match_result(folder_full_name_list, "立案审查报告")
    if not lianshenchabaogao_path:
        print("没有匹配到-立案审查报告")
        lianshenchabaogao_datetime = None
    else:
        print("匹配到-立案审查报告：", lianshenchabaogao_path)
        lianshenchabaogao_content = read_txt_file(lianshenchabaogao_path)
        lianshenchabaogao_datetime = get_time(lianshenchabaogao_content)
        print("立案审查报告时间：", lianshenchabaogao_datetime)

    # step5:正则匹配，案件审理移交处理建议
    anjianshenliyijiao_path = get_match_result(folder_full_name_list, "处理建议")
    if not anjianshenliyijiao_path:
        print("没有匹配到-案件审理移交处理建议")
        anjianshenliyijiao_datetime = None
    else:
        print("匹配到-案件审理移交处理建议：", anjianshenliyijiao_path)
        anjianshenliyijiao_content = read_txt_file(anjianshenliyijiao_path)
        anjianshenliyijiao_datetime = get_time(anjianshenliyijiao_content)
        print("案件审理移交处理建议时间：", anjianshenliyijiao_datetime)

    # step5:正则匹配，案件审理
    anjianshenli_path = get_match_result(folder_full_name_list, "审理报告")
    if not anjianshenli_path:
        print("没有匹配到-审理报告")
        anjianshenli_datetime = None
    else:
        print("匹配到-审理报告：", anjianshenli_path)
        anjianshenli_content = read_txt_file(anjianshenli_path)
        anjianshenli_datetime = get_time(anjianshenli_content)
        print("审理报告时间：", anjianshenli_datetime)

    # step6:正则匹配，厅党委决定处分时间
    tingdangwei_path = get_match_result(folder_full_name_list, "厅党委会纪要")
    if not tingdangwei_path:
        print("没有匹配到厅党委会纪要")
        tingdangwei_datetime = None
    else:
        print("匹配到厅党委会纪要：", tingdangwei_path)
        tingdangwei_content = read_txt_file(tingdangwei_path)
        tingdangwei_datetime = get_time(tingdangwei_content)
        print("厅党委会纪要时间:", tingdangwei_datetime)

    # step7:正则匹配，决定执行
    juedingzhixing_path = get_match_result(folder_full_name_list, "处分决定")
    if not juedingzhixing_path:
        print("没有匹配到-处分决定")
        juedingzhixing_datetime = None
    else:
        print("匹配到-处分决定：", juedingzhixing_path)
        juedingzhixing_content = read_txt_file(juedingzhixing_path)
        juedingzhixing_datetime = get_time(juedingzhixing_content)
        print("处分决定时间：", juedingzhixing_datetime)

    # step8:正则匹配，回访
    # huifang_path = get_match_result(folder_full_name_list, "问题线索")
    # if not huifang_path:
    #     print("没有匹配到问题线索")
    # else:
    #     print("匹配到问题线索：", huifang_path)
    #     huifang_content = read_txt_file(huifang_path + ".txt")
    #     huifang_datetime = get_time(huifang_content)
    #

    # 处理时间，输出结果
    # 1.受理分办 至 拟办时间
    time1 = get_workdays_count(xiansuo_datetime, niban_datetime)
    if time1 and time1 > 5:
        print(f"受理时间{xiansuo_datetime}至拟办时间{niban_datetime}超过5个工作日")
        write_to_txt(f"问题线索受理时间{xiansuo_datetime}至拟办时间{niban_datetime}超过5个工作日",file_name)

    # 2.拟办时间 至 研提处置意见
    time2 = get_date_interval(chuzhiqingshi_datetime, niban_datetime)
    if time2 and time2 > 30:
        print(f"线索拟办时间{niban_datetime}至研提处置意见时间{chuzhiqingshi_datetime}超过1个月")
        write_to_txt(f"线索拟办时间{niban_datetime}至研提处置意见时间{chuzhiqingshi_datetime}超过1个月",file_name)

    # 3.立案审查呈批时间 至 立案审查报告时间
    time3 = get_date_interval(lianshenlichengpi_datetime, lianshenchabaogao_datetime)
    if time3 and time3 > 365:
        print(f"立案审查呈批时间{lianshenlichengpi_datetime}至立案审查报告时间{lianshenchabaogao_datetime}超过一年")
        write_to_txt(f"立案审查呈批时间{lianshenlichengpi_datetime}至立案审查报告时间{lianshenchabaogao_datetime}超过一年",file_name)
    # 4.移交处理 至 案件审理
    time4 = get_date_interval(anjianshenliyijiao_datetime, anjianshenli_datetime)
    if time4 and time4 > 365:
        print(f"立案审查移交处理时间{anjianshenliyijiao_datetime}至案件审理报告时间{anjianshenli_datetime}超过1年")
        write_to_txt(f"立案审查移交处理时间{anjianshenliyijiao_datetime}至案件审理报告时间{anjianshenli_datetime}超过1年",file_name)
    # 5.厅党委处分决定 至 处分决定执行
    time5 = get_date_interval(tingdangwei_datetime, juedingzhixing_datetime)
    if time5 and time5 > 30:
        print(f"厅党委处分决定时间{tingdangwei_datetime}至处分决定执行时间{juedingzhixing_datetime}超过1个月")
        write_to_txt(f"厅党委处分决定时间{tingdangwei_datetime}至处分决定执行时间{juedingzhixing_datetime}超过1个月",file_name)

if __name__ == '__main__':
    pass
    # time_process(r"/home/ubuntu/ndt/ocr_files/厅三总队一支队赵亚南问题线索（案件扫描版）20260417")