import requests
import os
import re

# ======================
# 固定配置
# ======================
OLLAMA_API = "http://68.168.1.2:11434/api/generate"
MODEL = "qwen3:32b"

TASK1_FILES = ["resultone", "resulttwo", "resultthree", "resultfour", "resultfive"]
TASK2_FILES = ["事实证据", "定性处理", "程序手续", "管理文书", "处分执行"]

PAIR = {
    "resultone": "事实证据",
    "resulttwo": "定性处理",
    "resultthree": "程序手续",
    "resultfour": "管理文书",
    "resultfive": "处分执行"
}

DIRECT_FILES = {
    "事实证据" : [],
    "定性处理" : [],
    "程序手续" : [],
    "管理文书" : ["mulu4"],
    "处分执行" : [],
}

# ======================
# LLM 调用
# ======================
def llm(prompt):
    resp = requests.post(OLLAMA_API, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "temperature": 0.05
    })
    return resp.json()["response"].strip()

# ======================
# 任务1
# ======================
def task1(folder):
    res = {}
    for fname in TASK1_FILES:
        path = os.path.join(folder, f"{fname}.txt")
        if not os.path.exists(path):
            res[fname] = ""
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        prompt = f"""
你是专业公文整理人员。
请把下面内容整理成问题清单，规则如下：

【强制规则】
1. 同一个问题，只整理成一个编号，绝对不拆分成多个点
2. 一个问题包含多个原因的，全部合并写在同一句话内
3. 格式必须固定为：
（1）问题标题。原因1，原因2，原因3。
（2）问题标题。原因1，原因2。
4. 只输出清单，不要任何多余文字、不要解释、不要标题
5. 必须使用中文括号（）

示例：
（1）证据存在瑕疵。被审查人未进行现场指认，仅在笔录中描述，且相关照片未签字确认。
（2）书证调取不规范。任免文件未加盖公章，复印件未注明出处，缺少经办人签字。

现处理以下内容：{content}
"""
        res[fname] = llm(prompt)
        print(f"✅ 任务1处理：{fname}")
    return res

# ======================
# 任务2
# ======================
def task2(folder):
    res = {}
    for fname in TASK2_FILES:
        path = os.path.join(folder, f"{fname}.txt")
        if not os.path.exists(path):
            res[fname] = ""
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        prompt = f"""
你是一个材料汇总专家。
请把下面的内容，合并成一行规范清单：
【输出格式】
（1）XXX未盖章，xxx未签字未捺印

只输出清单，不要多余内容。不要解释不要标题。如果内容为“无异常”则输出为空字符串

需要汇总的内容：{content}
"""
        res[fname] = llm(prompt)
        print(f"✅ 任务2处理：{fname}")
    return res

# ======================
# 【核心修正：自动连续编号】
# ======================
def merge_continuous(task1_res, task2_res, output_folder):
    os.makedirs(output_folder, exist_ok=True)

    for r1_key, target_name in PAIR.items():
        t1 = task1_res.get(r1_key, "").strip()
        t2 = task2_res.get(target_name, "").strip()

        if not t1 and not t2:
            continue

        # 提取任务1最后一个编号
        last_num = 0
        if t1:
            lines = t1.strip().splitlines()
            for line in reversed(lines):
                match = re.match(r'（(\d+)）', line.strip())
                if match:
                    last_num = int(match.group(1))
                    break

        # 任务2内容重新编号
        new_t2 = []
        current = last_num + 1
        if t2:
            for line in t2.strip().splitlines():
                line = line.strip()
                match = re.match(r'（\d+）(.*)', line)
                if match:
                    content = match.group(1)
                    new_t2.append(f"（{current}）{content}")
                    current += 1

        # 合并
        final = t1
        if new_t2:
            final += "\n" + "\n".join(new_t2)

        # 保存
        out_path = os.path.join(output_folder, f"{target_name}.txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(final.strip())

        print(f"✅ 合并完成（连续编号）：{target_name}")

def get_last_number(text):
    """提取文本最后一个编号"""
    if not text:
        return 0
    lines = [line.strip() for line in text.splitlines() if line.strip]
    for line in reversed(lines):
        match = re.match(r'（(\d+)）', line)
        if match:
            return int(match.group(1))
    return 0

def append_direct_files(output_folder, direct_folder=None):
    if direct_folder is None:
        direct_folder = output_folder
    print("开始追加文件")

    for category, file_list in DIRECT_FILES.items():
        if not file_list:
            continue

        out_path = os.path.join(output_folder, f"{category}.txt")
        if not os.path.exists(out_path):
            print(f"目标文件不存在，跳过:{category}.txt")
            continue

        with open(out_path, "r", encoding="utf-8") as f:
            existing = f.read().strip()

        last_num = get_last_number(existing)
        current = last_num + 1

        appended = False
        new_parts = [existing] if existing else []

        for fname in file_list:
            path = os.path.join(direct_folder,f"{fname}.txt")
            if os.path.exists(path):
                with open(path,"r",encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    numbered = []
                    for line in content.splitlines():
                        line = line.strip()
                        if line:
                            numbered.append(f"({current}){line}")
                            current += 1
                    if numbered:
                        new_parts.append("\n".join(numbered))
                        appended = True
                    print(f"已追加{fname}.txt -> {category}")
                else:
                    print(f"文件内容为空：{fname}.txt")
            else:
                print(f"文件不存在{fname}.txt")

        if appended:
            final_content = "\n\n".join(new_parts).strip()
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(final_content)
            print(f"追加完成：{category}.txt(新增{current - last_num - 1}条)")
        else:
            print(f"{category}没有新内容追加")

    print("追加阶段全部完成")
# ======================
# 主函数
# ======================
def run_auto_process(task1_folder, task2_folder, output_folder):
    print("🚀 开始任务1...")
    r1 = task1(task1_folder)

    print("\n🚀 开始任务2...")
    r2 = task2(task2_folder)

    print("\n✅ 开始合并（自动连续编号）...")
    merge_continuous(r1, r2, output_folder)

    print("\n🚀 开始追加文件...")
    append_direct_files(output_folder,task1_folder)

    print("\n🎉 全部完成！")