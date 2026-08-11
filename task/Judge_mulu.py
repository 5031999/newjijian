# app-kTNCKxb5Zv3bCbzeNXUwbUGF  主卷api

# app-RHahjimej48vaI3zi0G5rRMK  审理卷api



import requests
import json
import os


##ollama 的baseurl
API_URL="http://68.168.1.2:89/v1/chat-messages"

## =================== 读取指定文件路径下的文件 ================
def read_local_file(file_path):
    with open(file_path,'r',encoding='utf-8') as f:
        return f.read()

## =================== 清除模型的think内容  ==================
def clean_think_content(text):
    idx = text.find('</think>')
    return text[idx+8:] if idx != -1 else text

# ====================== 根据输入根目录，读整个文件夹目录 ======================
def scan_all_folders(root_dir):
    """扫描所有文件夹，修复重名bug，存储完整信息"""
    if not os.path.exists(root_dir):
        raise FileNotFoundError(f"路径不存在：{root_dir}")

    folder_details = []
    # 修复：重名文件夹不会覆盖，存储所有路径
    folder_name_to_paths = {}
    root_name = os.path.basename(root_dir)

    for current_parent, sub_folders, _ in os.walk(root_dir):
        for folder_name in sub_folders:
            full_path = os.path.join(current_parent, folder_name)
            folder_details.append({
                "name": folder_name,
                "path": full_path,
                "parent": current_parent
            })
            # 支持重名文件夹
            if folder_name not in folder_name_to_paths:
                folder_name_to_paths[folder_name] = []
            folder_name_to_paths[folder_name].append(full_path)

    return folder_details, folder_name_to_paths, root_name


# ===================== 递归生成标准目录树 =====================
def generate_folder_tree(folder_details, root_path):
    """递归生成完美层级目录树，父子关系绝对正确"""
    root_name = os.path.basename(root_path)
    # 构建 父路径 -> 子文件夹 映射
    parent_map = {}
    for f in folder_details:
        p = f["parent"]
        if p not in parent_map:
            parent_map[p] = []
        parent_map[p].append(f)

    # 递归生成树
    def build_tree(parent_path, depth):
        lines = []
        if parent_path not in parent_map:
            return lines
        for f in parent_map[parent_path]:
            indent = "    " * depth
            lines.append(f"{indent}└── \U0001f4c2{f['name']}")
            # 递归子文件夹
            lines.extend(build_tree(f["path"], depth + 1))
        return lines

    tree = [f"根目录：{root_name}"]
    tree.extend(build_tree(root_path, 1))
    return "\n".join(tree)


# ================= 多智能体配置 ===================================
AGENTS = [
    {
        "name": "判断主卷目录",
        "api_key": "app-kTNCKxb5Zv3bCbzeNXUwbUGF"
    },
    {
        "name": "判断审理卷目录",
        "api_key":"app-RHahjimej48vaI3zi0G5rRMK"
    }
]

def call_dify_agent(agent,content):
    headers = {
        "Authorization": f"Bearer {agent['api_key']}",
        "Content-Type": "application/json"
    }
    payload = {
        "inputs": {},
        "query": content,
        "response_mode": "blocking",
        "conversation_id": "",
        "user": "user-001"
    }
    try:
        response = requests.post(API_URL, headers=headers, json=payload,timeout=300)
        if response.status_code == 200:
            answer = response.json()['answer']
            return clean_think_content(answer)
        return response.json()["answer"] if response.status_code == 200 else f"失败：{response.status_code}"
    except Exception as e:
        return f"请求异常：{str(e)}"

def Judge_mulu_main(dir_name, send_progress):
    # 1. 先读取本地主卷的目录
    ROOT_PATH = dir_name

    # 2. 扫描文件夹
    all_folder_info, folder_path_map, root_folder_name = scan_all_folders(ROOT_PATH)

    TARGET_FOLDER_NAME = ["主卷", "审理卷"]
    all_trees = {}
    questions = ""

    ## 获取目标文件夹完整路径
    for folder_name in TARGET_FOLDER_NAME:
        if folder_name not in folder_path_map:
            print(f"错误：未找到文件夹{folder_name}")
            continue
        target_path = folder_path_map[folder_name][0]
        print(f"正在生成{folder_name}目录树")
        folder_tree = generate_folder_tree(all_folder_info, target_path)
        all_trees[folder_name] = folder_tree  ## 保存到字典
        ## 将这个folder_tree输入到智能体中执行
        if folder_name == "主卷":
            ## 执行主卷的智能体
            agent_answer = call_dify_agent(AGENTS[0], folder_tree)
            questions += agent_answer + "\n"
        elif folder_name == "审理卷":
            ## 执行审理卷的智能体
            agent_answer = call_dify_agent(AGENTS[1], folder_tree)
            questions += agent_answer + "\n"

        print("=" * 50)
        print(folder_tree)
        print("=" * 50)

    ## 将结果写入txt
    dir_root = ROOT_PATH + r"\result" + r"\mulu4.txt"
    print("目录问题路径：",dir_root)
    send_progress({
            'type': 'progress', 
            'message': f'目录问题处理完成，保存至{dir_root}'
    })
    with open(dir_root, "w", encoding="utf-8") as f:
        f.write(questions)

if __name__=="__main__":
    dir_name = ""
    Judge_mulu_main(dir_name)
