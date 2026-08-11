import requests
import json
import os

## ollama的api_url
API_URL="http://68.168.1.2:89/v1/chat-messages"

## =================== 读取指定文件路径下的文件 ================
def read_local_file(file_path):
    with open(file_path,'r',encoding='utf-8') as f:
        return f.read()

## =================== 清除模型的think内容  ==================
def clean_think_content(text):
    idx = text.find('</think>')
    return text[idx+8:] if idx != -1 else text



# ================= 多智能体配置 ===================================
AGENTS = [
    {
        "name": "案件处理存在的问题",
        "api_key": "app-KAJFc0qYR2YbQUf4q1O4320S"
    },
    {
        "name": "涉案财物处理存在的问题",
        "api_key":"app-9zMLSziOOQTm2lZMEe1hlgBa"
    },
    {
        "name": "条规适用存在的问题",
        "api_key": "app-BDwZ1NP5BZkojsWdlg67PyN5"
    },
    # {
    #     "name": "审查调查程序存在的问题",
    #     "api_key": "app-AMZ4N29dr3emsoT8D3iDCdWx"
    # },
    # {
    #     "name": "违纪违法事实见面程序存在的问题",
    #     "api_key": "app-81l8VG0a45O499UjT1udw3fQ"
    # },
    # {
    #     "name": "移送审理程序存在的问题",
    #     "api_key": "app-n9Te4x3pzXRNisUtae5tzJmP"
    # },
    {
        "name": "行为定性存在的问题",
        "api_key": "app-cCbVCUEOI1NbrbFHGFFkizsP"
    }
]

# =============== 汇总AGENT配置 ===================
AGENTS_SUMMARY = [
    {
        "name" : "第二点汇总",
        "api_key" : "app-Pm7m5CTzLmysooh77UpweALE"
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

def point_2_main(root_path, dir_path, send_progress):
    if dir_path == "":
        pass
    else:
        pwd_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # 1. 先读取本地文件内容
        file_content = read_local_file(dir_path)
        print("文件读取完成，开始处理...")
        ## 反馈到前端
        send_progress({
            'type': 'progress', 
            'message': f'审理报告读取完成，开始处理...'
        })

        # 2. 调用多智能体逐点分析
        all_content_2 = ""  ##这个保存第二点的
        all_content_2_summary = ""
        ## 循环调用智能体
        for agent in AGENTS:
            print(f"--------{agent['name']}---------")
            send_progress({
            'type': 'progress', 
            'message': f'正在处理{agent['name']}'
            })

            agent_answer = call_dify_agent(agent, file_content);
            print(agent_answer)
            all_content_2 += agent['name'] + "\n" + agent_answer + "\n"

        ## 追加写到指定的文件
        # with open("result/result2.txt", "w", encoding="utf-8") as f:
        #     # f.write(agent['name'] + "\n")
        #     f.write(all_content_2)

        ## 循环调用汇总智能体
        for agent in AGENTS_SUMMARY:
            print(f"--------{agent['name']}---------")
            agent_answer = call_dify_agent(agent, all_content_2);
            print(agent_answer)
            all_content_2_summary += agent['name'] + "\n" + agent_answer + "\n"

        ## 追加写到指定的文件
        folder_path = root_path + r"\result"
        if not os.path.exists(folder_path):
            os.mkdir(folder_path)
        save_file_path = os.path.join(folder_path, "resulttwo.txt")
        print("point_2_save_path:",save_file_path)

        with open(save_file_path, "w", encoding="utf-8") as f:
            # f.write(agent['name'] + "\n")
            f.write(all_content_2_summary)
        
        ## 反馈到前端
        send_progress({
            'type': 'progress', 
            'message': f'审理报告处理完成，保存至{save_file_path}'
        })

if __name__=="__main__":
    str_path = ""
    point_2_main(str_path)
