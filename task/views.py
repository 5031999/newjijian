
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import Feedback, AcknowledgeArea
from django.shortcuts import redirect


def view_dashboard(request):
    """首页 - 显示view.html (三个功能区)"""
    return render(request, 'view.html')


def index(request):
    """案件分析平台 - 显示index.html (任务管理)"""
    return render(request, 'index.html')


def upload(request):
    task_id = request.GET.get('task_id')
    return render(request, 'upload.html', {'task_id': task_id})


def result(request):
    """结果复核页面 - 显示result.html (只显示已完成的结果)"""
    return render(request, 'result.html')






def feedback(request):
    return render(request, 'feedback.html')


def system_intro(request):
    """系统介绍页面 - 显示19_units.html"""
    return render(request, '19_units.html')


def external_link(request):
    """外部链接 - 重定向到百度"""
    return redirect('http://68.168.1.2:8180/chat/a05f52a4da5ca02e')


def clean_content(content):
    """清理内容中的转义字符和特殊字符"""
    if not content:
        return ''

    import re

    # 将字面字符串形式的Unicode转义符转换为实际字符
    content = content.replace('\\u000A', '')  # \n (LF)
    content = content.replace('\\u000D', '\r')  # \r (CR)
    content = content.replace('\\u000d', '\r')  # \r (CR) 小写
    content = content.replace('\\u0009', '\t')  # Tab
    content = content.replace('\\u0020', ' ')  # Space
    # 新增处理：垂直制表符和换页符，通常在OCR中作为段落分隔出现，统一转为换行
    content = content.replace('\\u000B', '')
    content = content.replace('\\u000C', '')

    # 统一换行符格式：将所有类型的换行符转换为 \n
    content = content.replace('\r\n', '')  # Windows: CRLF
    content = content.replace('\r', '')  # Old Mac: CR

    # 处理多个连续的换行符，最多保留两个连续换行（保持段落间距）
    content = re.sub(r'\n{3,}', '', content)

    # 处理多个连续的制表符、垂直制表符等空白字符，替换为单个空格
    content = re.sub(r'[\t\v\f]+', ' ', content)

    # 处理多个连续的空格，替换为单个空格
    content = re.sub(r' {2,}', ' ', content)

    # 去除每行首尾的空白字符，但保留空行
    lines = content.split('\n')
    cleaned_lines = [line.strip() for line in lines]
    content = '\n'.join(cleaned_lines)

    # 再次处理可能因strip产生的多余空行
    content = re.sub(r'\n{3,}', '', content)

    # 去除首尾空白字符
    content = content.strip()

    return content

def external_link1(request):
    """外部链接 - 展示所有法律数据"""
    data_list = AcknowledgeArea.objects.filter(type=1).order_by('catalog', 'id')

    catalog_title_map = {
        '1': '纪检监察工作常用法律法规',
        '2': '国家安全机关规章制度',
        '2-1':'纪检监察工作资料',
        '2-2':'办案安全工作指引（驻部纪检监察组）',
        '3':'信访和案管工作相关制度汇编',
        '4':'政策法规研究及指引（驻部纪检监察组）'
    }

    structured_data = {}

    for item in data_list:
        catalog = item.catalog
        if not catalog:
            continue

        if '-' not in catalog:
            main_catalog = catalog
            sub_catalog = None
        else:
            parts = catalog.split('-')
            main_catalog = parts[0]
            sub_catalog = catalog

        if main_catalog not in structured_data:
            main_title = catalog_title_map.get(main_catalog, f'第{main_catalog}章')
            structured_data[main_catalog] = {
                'title': main_title,
                'subsections': {}
            }

        if sub_catalog:
            if sub_catalog not in structured_data[main_catalog]['subsections']:
                sub_title = catalog_title_map.get(sub_catalog, f'第{sub_catalog}节')
                structured_data[main_catalog]['subsections'][sub_catalog] = {
                    'title': sub_title,
                    'items': []
                }

            structured_data[main_catalog]['subsections'][sub_catalog]['items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': clean_content(item.content)
            })
        else:
            if 'direct_items' not in structured_data[main_catalog]:
                structured_data[main_catalog]['direct_items'] = []

            structured_data[main_catalog]['direct_items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': clean_content(item.content)
            })

    for main_cat in structured_data:
        if 'subsections' in structured_data[main_cat]:
            for sub_cat in structured_data[main_cat]['subsections']:
                if structured_data[main_cat]['subsections'][sub_cat]['items']:
                    def sort_key(x):
                        cat = x['catalog']
                        parts = cat.split('-')
                        if len(parts) == 1:
                            return (int(parts[0]), 0)
                        else:
                            return (int(parts[0]), int(parts[1]))

                    structured_data[main_cat]['subsections'][sub_cat]['items'].sort(key=sort_key)

        if 'direct_items' in structured_data[main_cat] and structured_data[main_cat]['direct_items']:
            def sort_key_direct(x):
                cat = x['catalog']
                return (int(cat), 0)

            structured_data[main_cat]['direct_items'].sort(key=sort_key_direct)

    return render(request, 'acknowledge1.html', {
        'structured_data': structured_data
    })

def external_link2(request):
    data_list = AcknowledgeArea.objects.filter(type=2).order_by('catalog', 'id')

    catalog_title_map = {
        '1': '审查质量评查标准',
    }

    structured_data = {}

    for item in data_list:
        catalog = item.catalog
        if not catalog:
            continue

        if '-' not in catalog:
            main_catalog = catalog
            sub_catalog = None
        else:
            parts = catalog.split('-')
            main_catalog = parts[0]
            sub_catalog = catalog

        if main_catalog not in structured_data:
            main_title = catalog_title_map.get(main_catalog, f'第{main_catalog}章')
            structured_data[main_catalog] = {
                'title': main_title,
                'subsections': {}
            }

        if sub_catalog:
            if sub_catalog not in structured_data[main_catalog]['subsections']:
                sub_title = catalog_title_map.get(sub_catalog, f'第{sub_catalog}节')
                structured_data[main_catalog]['subsections'][sub_catalog] = {
                    'title': sub_title,
                    'items': []
                }

            structured_data[main_catalog]['subsections'][sub_catalog]['items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': item.content or ''
            })
        else:
            if 'direct_items' not in structured_data[main_catalog]:
                structured_data[main_catalog]['direct_items'] = []

            structured_data[main_catalog]['direct_items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': item.content or ''
            })

    for main_cat in structured_data:
        if 'subsections' in structured_data[main_cat]:
            for sub_cat in structured_data[main_cat]['subsections']:
                if structured_data[main_cat]['subsections'][sub_cat]['items']:
                    def sort_key(x):
                        cat = x['catalog']
                        parts = cat.split('-')
                        if len(parts) == 1:
                            return (int(parts[0]), 0)
                        else:
                            return (int(parts[0]), int(parts[1]))

                    structured_data[main_cat]['subsections'][sub_cat]['items'].sort(key=sort_key)

        if 'direct_items' in structured_data[main_cat] and structured_data[main_cat]['direct_items']:
            def sort_key_direct(x):
                cat = x['catalog']
                return (int(cat), 0)

            structured_data[main_cat]['direct_items'].sort(key=sort_key_direct)

    return render(request, 'acknowledge2.html', {
        'structured_data': structured_data
    })


def external_link3(request):
    """外部链接 - 重定向到百度"""
    data_list = AcknowledgeArea.objects.filter(type=3).order_by('catalog', 'id')

    catalog_title_map = {
        '1': '2023年专项评查',
        '2': '2024年纪律处分执行情况专项检查',
        '2-1':'部机关纪委',
        '2-2':'各组检查报告',
        '2-2-1':'第一组',
        '2-2-2':'第二组',
        '2-2-3':'第三组',
        '2-2-4':'第四组',
        '2-2-5':'第五组',
        '3': '2025案件质量评查',
        '3-1':'第一组',
        '3-2':'第二组',
        '3-3':'第三组',
        '3-4':'第四组',
    }

    structured_data = {}

    for item in data_list:
        catalog = item.catalog
        if not catalog:
            continue

        if '-' not in catalog:
            main_catalog = catalog
            sub_catalog = None
        else:
            parts = catalog.split('-')
            main_catalog = parts[0]
            sub_catalog = catalog

        if main_catalog not in structured_data:
            main_title = catalog_title_map.get(main_catalog, f'第{main_catalog}章')
            structured_data[main_catalog] = {
                'title': main_title,
                'subsections': {}
            }

        if sub_catalog:
            if sub_catalog not in structured_data[main_catalog]['subsections']:
                sub_title = catalog_title_map.get(sub_catalog, f'第{sub_catalog}节')
                structured_data[main_catalog]['subsections'][sub_catalog] = {
                    'title': sub_title,
                    'items': []
                }

            structured_data[main_catalog]['subsections'][sub_catalog]['items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': item.content or ''
            })
        else:
            if 'direct_items' not in structured_data[main_catalog]:
                structured_data[main_catalog]['direct_items'] = []

            structured_data[main_catalog]['direct_items'].append({
                'id': item.id,
                'catalog': catalog,
                'title': item.title or f'第{catalog}条',
                'content': item.content or ''
            })

    for main_cat in structured_data:
        if 'subsections' in structured_data[main_cat]:
            for sub_cat in structured_data[main_cat]['subsections']:
                if structured_data[main_cat]['subsections'][sub_cat]['items']:
                    def sort_key(x):
                        cat = x['catalog']
                        parts = cat.split('-')
                        if len(parts) == 1:
                            return (int(parts[0]), 0)
                        else:
                            return (int(parts[0]), int(parts[1]))

                    structured_data[main_cat]['subsections'][sub_cat]['items'].sort(key=sort_key)

        if 'direct_items' in structured_data[main_cat] and structured_data[main_cat]['direct_items']:
            def sort_key_direct(x):
                cat = x['catalog']
                return (int(cat), 0)

            structured_data[main_cat]['direct_items'].sort(key=sort_key_direct)

    return render(request, 'acknowledge3.html', {
        'structured_data': structured_data
    })





@csrf_exempt
def submit_feedback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            content = data.get('content', '')

            if not content:
                return JsonResponse({'success': False, 'message': '内容不能为空'}, status=400)

            Feedback.objects.create(content=content)

            return JsonResponse({'success': True, 'message': '提交成功'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)

    return JsonResponse({'success': False, 'message': '请求方法错误'}, status=405)