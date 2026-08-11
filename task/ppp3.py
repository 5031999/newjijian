import requests
import os
import json

# 原有单个分类API配置（保留不动）
API_KEY_MAP = {
    "1-1事实证据": "app-3G8VDRjTjSnhvfk4galGlSPe",
    "1-2责任认定": "app-jAPziGRNFn6HgB7JmwZ7bFMe",
    "1-3主体身份": "app-thrS3wHaQVnLil4T4yiWX1uI",
    "3-1审查调查程序": "app-MvSQeeuvAjF62qBEDPDkS3CS",
    "3-2违纪违法事实见面程序": "app-VN8e7Vr8NEy6RpwCzMEk5GoL",
    "3-3移送审理程序": "app-dXFMtiq93j4pa1scIxk4UO3i",
    "3-4 案件审理程序": "app-k3EXTDjSyOnOVYnfB8YgYYK9",
    "3-5报批备案程序": "app-MnYqvByocEPrrWFM4ncG51Tw",
    "3-6法法衔接程序": "app-T8Q0Dfegm78xcujqw6lvNHk3",
    "4-1管理机制": "app-fRli0LggC7ySjGNswcskisB5",
    "4-2审查调查文书": "app-cNHzjRgKYiSYP0cIeszYnzQJ",
    "4-3审理文书": "app-XA6gAsWd7C99vhrkRwZZgLO9",
    "4-4档案归档": "app-vfE7EugOSMizmI17oihI2Cyn",
    "5-1处分决定宣布、通知、函告": "app-riYu9BtOl0acVFiCY9NpnpMV",
    "5-2处分决定执行": "app-vkO3Va0Fxb3QEXzxE1b9PFb9"
}

# ====================== 新增：汇总分组配置（你的需求） ======================
# 第一组汇总：1-1 + 1-2
GROUP_ONE = ["1-1事实证据", "1-2责任认定","1-3主体身份"]
API_ONE = "app-pN93EWq6F4Wx8pvSseEhvSQE"
FILE_ONE = "resultone.txt"

# 第三组汇总：3-1~3-6
GROUP_THREE = [
    "3-1审查调查程序", "3-2违纪违法事实见面程序",
    "3-3移送审理程序", "3-4 案件审理程序",
    "3-5报批备案程序", "3-6法法衔接程序"
]
API_THREE = "app-IUNUoQUHxFtZU8JYfEqOe3zh"
FILE_THREE = "resultthree.txt"

# 第四组汇总：4-1~4-4
GROUP_FOUR = [
    "4-1管理机制", "4-2审查调查文书",
    "4-3审理文书", "4-4档案归档"
]
API_FOUR = "app-bhDkaEVQQbY3mrcy5Ndddx1V"
FILE_FOUR = "resultfour.txt"

# 第五组汇总：5-1 + 5-2
GROUP_FIVE = ["5-1处分决定宣布、通知、函告", "5-2处分决定执行"]
API_FIVE = "app-ESpwejRZquWXmuUfcgGCqIF8"
FILE_FIVE = "resultfive.txt"

# Dify API 接口地址（统一固定）
API_URL = "http://68.168.1.2:89/v1/chat-messages"

# ====================== 工具函数 ======================
def clean_think_content(text):
    """清除模型输出中</think>标签前的思考内容"""
    end_tag = "</think>"
    idx = text.find(end_tag)
    return text[idx + len(end_tag):].strip() if idx != -1 else text.strip()

# ====================== 单文件API调用函数 ======================
def process_file(file_path, api_key):
    """读取文件并调用对应分类的Dify API"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": {},
            "query": content,
            "response_mode": "blocking",
            "conversation_id": "",
            "user": "user-001"
        }

        response = requests.post(API_URL, headers=headers, json=payload, timeout=300)
        if response.status_code == 200:
            return clean_think_content(response.json()["answer"])
        else:
            print(f"❌ API请求失败 | 状态码：{response.status_code} | 文件：{file_path}")
            return None

    except Exception as e:
        print(f"❌ 处理失败 | 文件：{file_path} | 错误：{str(e)}")
        return None

# ====================== 新增：批量文本调用汇总API ======================
def call_group_api(content, api_key, group_name):
    """调用汇总API，传入合并后的全部内容"""
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": {},
            "query": content,
            "response_mode": "blocking",
            "conversation_id": "",
            "user": "user-001"
        }
        response = requests.post(API_URL, headers=headers, json=payload, timeout=600)
        if response.status_code == 200:
            return clean_think_content(response.json()["answer"])
        else:
            print(f"❌ {group_name} 汇总API请求失败 | 状态码：{response.status_code}")
            return None
    except Exception as e:
        print(f"❌ {group_name} 汇总处理失败：{str(e)}")
        return None

# ====================== 主函数 ======================
def ppp_main(root_path, send_progress):
    json_file_path = root_path + r"\result\案卷归档匹配结果.json"

    # 读取JSON配置文件
    with open(json_file_path, "r", encoding="utf-8") as f:
        json_data = json.load(f)


    # 用于存储各组所有处理结果（汇总用）
    group_all_results = {
        "one": "",
        "three": "",
        "four": "",
        "five": ""
    }

    # 遍历所有分类，执行原有逻辑：单个处理+保存单个txt
    for category, folder_str in json_data.items():
        if category not in API_KEY_MAP:
            print(f"\n⚠️ 分类【{category}】未配置API密钥，跳过处理")
            send_progress({
            'type': 'progress', 
            'message': f'分类【{category}】未配置API密钥，跳过处理'
            })
            continue
        
        api_key = API_KEY_MAP[category]
        print(f"\n========================================")
        print(f"处理分类：{category} | 专属API密钥：{api_key}")
        send_progress({
            'type': 'progress', 
            'message': f'正在处理分类{category}'
        })
        print(f"========================================")

        folder_str = folder_str.strip()
        if not folder_str:
            print(f"⚠️  分类【{category}】无文件路径，跳过")
            send_progress({
            'type': 'progress', 
            'message': f'分类【{category}】无文件路径，跳过'
            })
            continue
        folder_paths = [path.strip() for path in folder_str.split(",")]

        # 存储当前分类的所有结果
        current_category_result = ""

        # 原有输出：单个分类txt
        output_txt = f"{category}.txt"
        output_txt_dir = root_path + r"\result\division_point"
        if not os.path.exists(output_txt_dir):
            os.mkdir(output_txt_dir)
        output_txt_path = output_txt_dir + f"\{output_txt}"
        print("output_txt_path",output_txt_path)


        with open(output_txt_path, 'w', encoding='utf-8') as f:
            f.write(f"========== {category} 处理结果 ==========\n\n")

            for folder in folder_paths:
                if not os.path.exists(folder):
                    print(f"🗂️  文件夹不存在：{folder}")
                    continue

                for root, _, files in os.walk(folder):
                    for file in files:
                        if file.lower().endswith(".txt"):
                            file_path = os.path.join(root, file)
                            print(f"正在处理：{file_path}")

                            result = process_file(file_path, api_key)
                            if result:
                                # 写入单个分类文件
                                f.write(f"【来源文件】{file_path}\n")
                                f.write(f"【处理结果】\n{result}\n")
                                f.write("-" * 80 + "\n\n")
                                # 追加到当前分类结果
                                current_category_result += f"【{category}】{file_path}\n{result}\n\n"
                                print(f"✅ 结果已保存至：{output_txt}")

        # 将当前分类结果追加到对应汇总组
        if category in GROUP_ONE:
            group_all_results["one"] += current_category_result
        elif category in GROUP_THREE:
            group_all_results["three"] += current_category_result
        elif category in GROUP_FOUR:
            group_all_results["four"] += current_category_result
        elif category in GROUP_FIVE:
            group_all_results["five"] += current_category_result

    # ====================== 执行汇总处理 ======================
    print("\n\n========================================")
    print("开始处理各组汇总API请求...")
    send_progress({
            'type': 'progress', 
            'message': f'开始处理各组汇总API请求...'
    })
    print("========================================")

    # 1组汇总
    if group_all_results["one"].strip():
        print("\n正在处理【第一组汇总】...")
        final_res = call_group_api(group_all_results["one"], API_ONE, "第一组")
        if final_res:
            FILE_ONE_PATH = root_path + r"\result"
            SAVE_FILE_ONE_PATH = os.path.join(FILE_ONE_PATH, FILE_ONE)
            print("第一组汇总txt路径：",SAVE_FILE_ONE_PATH)
            with open(SAVE_FILE_ONE_PATH, 'w', encoding='utf-8') as f:
                f.write(final_res)
            print(f"✅ 第一组汇总结果已保存到：{FILE_ONE}")
            send_progress({
            'type': 'progress', 
            'message': f'第一组汇总结果已保存到：{FILE_ONE}'
            })

    # 3组汇总
    if group_all_results["three"].strip():
        print("\n正在处理【第三组汇总】...")
        final_res = call_group_api(group_all_results["three"], API_THREE, "第三组")
        if final_res:
            FILE_THREE_PATH = root_path + r"\result"
            SAVE_FILE_THREE_PATH = os.path.join(FILE_THREE_PATH, FILE_THREE)
            with open(SAVE_FILE_THREE_PATH, 'w', encoding='utf-8') as f:
                f.write(final_res)
            print(f"✅ 第三组汇总结果已保存到：{FILE_THREE}")
            send_progress({
            'type': 'progress', 
            'message': f'第三组汇总结果已保存到：{FILE_THREE}'
            })

    # 4组汇总
    if group_all_results["four"].strip():
        print("\n正在处理【第四组汇总】...")
        final_res = call_group_api(group_all_results["four"], API_FOUR, "第四组")
        if final_res:
            FILE_FOUR_PATH = root_path + r"\result"
            SAVE_FILE_FOUR_PATH = os.path.join(FILE_FOUR_PATH, FILE_FOUR)
            with open(SAVE_FILE_FOUR_PATH, 'w', encoding='utf-8') as f:
                f.write(final_res)
            print(f"✅ 第四组汇总结果已保存到：{FILE_FOUR}")
            send_progress({
            'type': 'progress', 
            'message': f'第四组汇总结果已保存到：{FILE_FOUR}'
            })

    # 5组汇总
    if group_all_results["five"].strip():
        print("\n正在处理【第五组汇总】...")
        final_res = call_group_api(group_all_results["five"], API_FIVE, "第五组")
        if final_res:
            FILE_FIVE_PATH = root_path + r"\result"
            SAVE_FILE_FIVE_PATH = os.path.join(FILE_FIVE_PATH, FILE_FIVE)
            with open(SAVE_FILE_FIVE_PATH, 'w', encoding='utf-8') as f:
                f.write(final_res)
            print(f"✅ 第五组汇总结果已保存到：{FILE_FIVE}")
            send_progress({
            'type': 'progress', 
            'message': f'第五组汇总结果已保存到：{FILE_FIVE}'
            })

    print("\n🎉 全部处理完成！")

if __name__ == "__main__":
    ppp_main()