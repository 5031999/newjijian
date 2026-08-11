# -*- coding: utf-8 -*-
"""
文档完整性检测系统（最终优化版）
✅ 新规则：文件夹下有图片 → 该文件夹需要AI判断
✅ 优化：同一文件夹多个问题自动合并
✅ 优化：TXT保存每个文件夹单独换行
"""
import base64
import json
import os
import requests
from typing import List, Dict

# ===================== 全局配置 =====================
class Config:
    # Ollama 服务地址
    OLLAMA_API_URL = "http://68.168.1.2:11434/api/generate"
    OLLAMA_CHAT_URL = "http://68.168.1.2:11434/api/chat"
    # 模型配置
    VISION_MODEL = "qwen3-vl:4b"    # 图片检测模型
    TEXT_MODEL = "qwen3:32b"        # 文本判断模型
    # 扫描根目录
    ROOT_PATH = r"D:\\2222\\orc_file\\夏天违纪案案卷"
    # 支持的图片格式
    IMAGE_FORMATS = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff')
    # 请求超时
    TIMEOUT = 300

# ===================== 文件/目录 工具类 =====================
class FileUtils:
    @staticmethod
    def image_to_base64(image_path: str) -> str:
        """图片转base64编码，用于传给视觉模型"""
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片不存在：{image_path}")
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    @staticmethod
    def get_folder_has_images(folder_path: str) -> bool:
        """
        判断单个文件夹下【是否直接存在图片文件】
        :return: True=有图片，False=无图片
        """
        if not os.path.isdir(folder_path):
            return False
        for file in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file)
            # 只判断文件，跳过子文件夹
            if os.path.isfile(file_path) and file.lower().endswith(Config.IMAGE_FORMATS):
                return True
        return False

    @staticmethod
    def get_all_image_folders(root_dir: str) -> List[str]:
        """
        【核心函数】递归扫描，获取所有【包含图片的文件夹】
        规则：文件夹下有图片 → 加入列表
        :return: 去重后的文件夹完整路径列表
        """
        image_folders = []
        for dirpath, dirnames, filenames in os.walk(root_dir):
            # 判断当前目录是否有图片
            if FileUtils.get_folder_has_images(dirpath):
                image_folders.append(dirpath)
        # 去重并返回
        return list(set(image_folders))

    @staticmethod
    def get_images_in_folder(folder_path: str) -> List[str]:
        """获取文件夹下所有图片的完整路径"""
        images = []
        if not os.path.isdir(folder_path):
            return images
        for file in os.listdir(folder_path):
            if file.lower().endswith(Config.IMAGE_FORMATS):
                images.append(os.path.join(folder_path, file))
        return images

# ===================== AI 模型调用封装 =====================
class AIModel:
    @staticmethod
    def chat(prompt: str, model: str = Config.TEXT_MODEL) -> str:
        """调用Ollama聊天接口，用于文本判断/分类"""
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False
        }
        try:
            resp = requests.post(Config.OLLAMA_CHAT_URL, json=data, timeout=Config.TIMEOUT)
            resp.raise_for_status()
            return resp.json()["message"]["content"].strip()
        except Exception as e:
            return f"模型调用失败：{str(e)}"

    @staticmethod
    def vision(prompt: str, img_b64: str) -> str:
        """调用视觉模型，检测图片中的签字/按印/盖章"""
        data = {
            "model": Config.VISION_MODEL,
            "prompt": prompt,
            "images": [img_b64],
            "stream": False
        }
        try:
            resp = requests.post(Config.OLLAMA_API_URL, json=data, timeout=Config.TIMEOUT)
            resp.raise_for_status()
            return resp.json()["response"].strip()
        except Exception as e:
            return f"视觉模型失败：{str(e)}"

# ===================== 签章检测器 =====================
class Detector:
    """统一检测签字、按印、盖章"""
    @staticmethod
    def check_signature(img_path: str) -> str:
        """检测手写签名"""
        prompt = "只输出【有签字】或【无签字】，判断图片中是否存在手写签名"
        return AIModel.vision(prompt, FileUtils.image_to_base64(img_path))

    @staticmethod
    def check_fingerprint(img_path: str) -> str:
        """检测指纹按印"""
        prompt = "只输出【有按印】或【无按印】，判断图片中是否存在指纹"
        return AIModel.vision(prompt, FileUtils.image_to_base64(img_path))

    @staticmethod
    def check_seal(img_path: str) -> str:
        """检测公章盖章"""
        prompt = "只输出【有盖章】或【无盖章】，判断图片中是否存在公章/红章"
        return AIModel.vision(prompt, FileUtils.image_to_base64(img_path))

# ===================== 核心：AI判断文件夹需求 =====================
def judge_folder_needs(folder_name: str) -> Dict:
    """
    输入：文件夹名称
    输出：标准JSON结果 → 是否需要签字/按印/盖章
    """
    prompt = f"""
你是专业文件审核专家，严格按照规则判断。
当前文件夹名称：{folder_name}
请根据以下审核材料，判断该文件夹是否需要【签字、按印、盖章】。
要求：只输出标准JSON格式，无任何多余文字。

===== 审核材料 =====
1.事实证据 
陪送交接单 需签名
审查卷书面证明 需签名
证明材料复印件 需盖章
证据卷谈话笔录 需捺印+签名
证据卷记录截图 需捺印
违纪事实材料 需签字

2.定性处理
无

3.程序手续
立案决定书 需签名
审查谈话笔录 需签名+捺印
初核报告 需签名

4.处分执行
处分决定书 需签名

5.管理文书
干部简要情况登记表 需盖章
陪送交接单 需签名
初步核实报告 需签名
审查谈话笔录 需签名
检讨书 需签名+捺印
审理报告 需签名
函件 需盖章
审理谈话笔录 需捺印
证明材料 需盖章
笔录复印件 需盖章
阅卷笔录 需签名

===== 输出格式 =====
{{"需要签字":true/false,"需要按印":true/false,"需要盖章":true/false}}
"""
    try:
        result = AIModel.chat(prompt)
        return json.loads(result)
    except:
        return {"需要签字": False, "需要按印": False, "需要盖章": False}

# ===================== 优化：按5大类保存TXT（换行+合并重复） =====================
def save_5_category_files(result_dict: Dict, root_path):
    """
    保存文件：每个文件夹单独一行，合并重复问题
    """
    save_root_dir = root_path + r"\result"
    
    categories = ["事实证据", "定性处理", "程序手续", "处分执行", "管理文书"]
    for cate in categories:
        content = result_dict.get(cate, "无异常")
        with open(f"{save_root_dir}\{cate}.txt", "w", encoding="utf-8") as f:
            if content == "无异常" or not content:
                f.write("无异常")
            else:
                # 按逗号分割，每行写一个
                items = [item.strip() for item in content.split("，") if item.strip()]
                f.write("\n".join(items))
        print(f"✅ 已保存：{cate}.txt")

# ===================== 主流程 =====================
def Judge_sig_main(dir_path, send_progress):
    Config.ROOT_PATH = dir_path
    print("Config.ROOT_PATH:",Config.ROOT_PATH)

    print("=" * 60)
    print("        文档完整性检测系统（最终优化版）")
    print("  ✅ 合并重复文件夹 ✅ 换行保存 ✅ 自动判断含图目录")
    print("=" * 60)

    # ========== 步骤1：获取所有【包含图片的文件夹】 ==========
    print("\n【1/5】扫描所有包含图片的文件夹...")
    send_progress({
            'type': 'progress', 
            'message': f'正在扫描所有包含图片的文件夹...'
    })
    target_folders = FileUtils.get_all_image_folders(Config.ROOT_PATH)
    print(f"📁 共找到需要判断的文件夹：{len(target_folders)} 个")

    # ========== 步骤2：逐个文件夹AI判断 → 存入字典 ==========
    print("\n【2/5】开始AI判断文件夹需求...")
    send_progress({
            'type': 'progress', 
            'message': f'开始判断文件夹需求...'
    })
    folder_check_config = {}

    for folder_path in target_folders:
        folder_name = os.path.basename(folder_path)
        judge_result = judge_folder_needs(folder_name)
        folder_check_config[folder_path] = judge_result
        print(f"正在判断：{folder_name} → {judge_result}")

    # ========== 步骤3：批量检测图片 + 【合并重复文件夹问题】 ==========
    print("\n【3/5】开始批量检测图片...")
    send_progress({
            'type': 'progress', 
            'message': f'开始批量检测图片...'
    })
    # 用字典存储：key=文件夹名 value=问题列表（自动合并）
    error_dict = {}

    for folder_path, check_rules in folder_check_config.items():
        folder_name = os.path.basename(folder_path)
        image_list = FileUtils.get_images_in_folder(folder_path)

        if not image_list:
            continue

        print(f"\n🔍 检测文件夹：{folder_name}")
        send_progress({
            'type': 'progress', 
            'message': f'正在检测文件夹{folder_name}'
    })
        # 初始化文件夹问题列表
        if folder_name not in error_dict:
            error_dict[folder_name] = []

        # 检测签字
        if check_rules.get("需要签字"):
            for img in image_list:
                if Detector.check_signature(img) == "无签字":
                    if "无签字" not in error_dict[folder_name]:
                        error_dict[folder_name].append("无签字")
                    break

        # 检测按印
        if check_rules.get("需要按印"):
            for img in image_list:
                if Detector.check_fingerprint(img) == "无按印":
                    if "无按印" not in error_dict[folder_name]:
                        error_dict[folder_name].append("无按印")
                    break

        # 检测盖章
        if check_rules.get("需要盖章"):
            for img in image_list:
                if Detector.check_seal(img) == "无盖章":
                    if "无盖章" not in error_dict[folder_name]:
                        error_dict[folder_name].append("无盖章")
                    break

    # 转换为合并后的格式：["文件夹1 无盖章 无按印", "文件夹2 无签字"]
    merged_error_list = []
    for folder_name, issues in error_dict.items():
        if issues:
            merged_line = f"{folder_name} {' '.join(issues)}"
            merged_error_list.append(merged_line)

    print("merged_error_list",merged_error_list)
    # ========== 步骤4：AI分类为5大类 ==========
    print("\n【4/5】AI分类汇总问题...")
    send_progress({
            'type': 'progress', 
            'message': f'正在分类汇总问题'
    })
    classify_prompt = f"""
你是文件分类助手，将以下问题按5大类整理，
分类：事实证据、定性处理、程序手续、处分执行、管理文书
每个分类内的内容用中文逗号分隔，无内容填空
只输出Python字典格式，无其他文字
问题列表：{merged_error_list}
输出示例：{{"事实证据":"文件夹1 无盖章 无按印，文件夹2 无签字","定性处理":"","程序手续":"无异常"}}
"""
    final_result = AIModel.chat(classify_prompt)
    print("\n📊 最终分类结果：")
    print(final_result)

    # ========== 步骤5：保存5个TXT文件（换行显示） ==========
    print("\n【5/5】保存分类文件...")
    print("final_dict：",final_result)
    final_dict = eval(final_result)
    save_5_category_files(final_dict,dir_path)
    send_progress({
            'type': 'progress', 
            'message': f'结果已保存至{dir_path}'
    })

    print("\n🎉 全部任务完成！")

if __name__ == "__main__":
    Judge_sig_main()