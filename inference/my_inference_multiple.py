import os
import json
import argparse
import pandas as pd
from tqdm import tqdm

from llm_api import get_llm_response
from code_exec import get_exec_client, extract_code, exec_code
from prompt_format import PROMPT_FORMAT_SINGLE, PROMPT_DF_RCT_FORMAT , PROMPT_NO_DF_RCT_FORMAT

import json



def hex_to_color_name(hex_color: str):
    """
    将常见 HEX 颜色映射为语义颜色名，
    不常见颜色返回原 HEX
    """
    if not hex_color:
        return None

    hex_color = hex_color.upper()

    COLOR_MAP = {
        "#FF0000": "Red",
        "#FFFF00": "Yellow",
        "#00FF00": "Green",
        "#0000FF": "Blue",
        "#FFA500": "Orange",
        "#FFC000": "Orange",
        "#000000": "Black",
        "#FFFFFF": "White",
        "#808080": "Gray",
    }

    return COLOR_MAP.get(hex_color, hex_color)


def format_cell(cell):
    """
    将单元格内容格式化为 LLM 易理解、token 友好的文本表示
    空值返回空字符串（用于占位）
    """
    if cell is None or cell == "":
        return ""

    if isinstance(cell, dict):
        value = cell.get("value", "")

        color_info = cell.get("color", {})
        fill_hex = color_info.get("fill")
        font_hex = color_info.get("font")

        style_desc = []

        fill_color = hex_to_color_name(fill_hex)
        font_color = hex_to_color_name(font_hex)

        if fill_color:
            style_desc.append(f"Fill={fill_color}")
        if font_color:
            style_desc.append(f"Font={font_color}")

        if style_desc:
            return f'{value} [{"; ".join(style_desc)}]'
        else:
            return str(value)

    return str(cell)


def gen_file_content(json_file_path):
    """
    读取新的 JSON 格式并生成结构化文本提示
    保留所有列的占位，空单元格显示为空
    使用 original_row 作为行号
    """
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            content = json.load(f)
    except Exception as e:
        return f"Error loading JSON: {e}"

    lines = []

    # 文件信息
    file_name = content.get("file_name", "Unknown File")
    lines.append(f"Target File: {file_name}")
    lines.append("=" * 40)

    sheets = content.get("sheets", {})

    if not sheets:
        lines.append("No sheets found in the structure.")
        return "\n".join(lines)

    for sheet_name, sheet_data in sheets.items():
        lines.append(f"Sheet Name: '{sheet_name}'")

        tables = sheet_data.get("tables", [])
        if not tables:
            lines.append("  - Status: Empty Sheet (No tables detected)")
            lines.append("-" * 40)
            continue

        for idx, table in enumerate(tables, 1):
            t_name = table.get("name", "Unnamed")
            t_range = table.get("range", "Unknown")

            r_start = table.get("row_start", "?")
            r_end = table.get("row_end", "?")
            c_start = table.get("col_start", "?")
            c_end = table.get("col_end", "?")
            c_start_let = table.get("col_start_letter", "?")
            c_end_let = table.get("col_end_letter", "?")

            lines.append(f"\n  [Table {idx} Information]")
            lines.append(f"  - Name: {t_name}")
            lines.append(f"  - Excel Range: {t_range}")
            lines.append(
                f"  - Coordinates: Rows {r_start}-{r_end}, Columns {c_start}-{c_end} ({c_start_let}-{c_end_let})")

            data = table.get("data", [])
            if data:
                lines.append("  - Content Preview:")
                for row_item in data:
                    original_row_num = row_item.get("original_row")
                    cells = row_item.get("cells", [])

                    # 重要：格式化所有单元格，包括空值（返回 ""）
                    formatted_cells = [format_cell(cell) for cell in cells]

                    # 用 " | " 连接所有列，保留空位
                    row_str = " | ".join(formatted_cells)

                    # 确保首尾有 |，结构清晰
                    if row_str.strip():
                        lines.append(f"    Row {original_row_num}: | {row_str} |")
                    else:
                        # 虽然提取时已跳过全空行，但保险起见
                        lines.append(f"    Row {original_row_num}: |  |")  # 全空行显示为空表格
            else:
                lines.append("  - Content: (Empty Table)")

        lines.append("\n" + "-" * 40)

    return "\n".join(lines)


def gen_solution(opt):
    dataset_path = os.path.abspath(f'../data/{opt.dataset}')#data/all_data_912_v0.1
    with open(f'{dataset_path}/spread_sheet_test_set_50.json', 'r') as fp:
        dataset = json.load(fp)
    
    # check if output file folder exists
    output_file_path = f'{dataset_path}/outputs'
    if not os.path.exists(output_file_path):
        os.makedirs(output_file_path)
        os.chmod(output_file_path, 0o777)

    # check if output file folder of the model exists
    output_file_path = f'{output_file_path}/single_{opt.model}'
    if not os.path.exists(output_file_path):
        os.makedirs(output_file_path)
        os.chmod(output_file_path, 0o777)

    # create code execution client
    client = get_exec_client(opt.code_exec_url, opt.conv_id)
    # ✅ 从 start_idx 开始处理
    total_len = len(dataset)
    print(f"Total {total_len} samples, start from index {opt.start_idx}")
    for i, data in enumerate(tqdm(dataset)):
        if i < opt.start_idx:
            continue  # 跳过前面的数据
        file_name = f"1_{data['spreadsheet_path'].lstrip('spreadsheet/')}_input.xlsx"
        input_path = f"/mnt/data/{data['spreadsheet_path']}/{file_name}"
        output_path = f"/mnt/data/outputs/multi_{opt.setting}_{opt.model}/{file_name.rstrip(f'_input.xlsx')}_output.xlsx"
        gen_name = f"1_{data['spreadsheet_path'].lstrip('spreadsheet/')}_processed.json"
        find_input_path = f"{dataset_path}/{data['spreadsheet_path']}/{gen_name}"

        # three setting: row_exec, react_exec, row_react_exec
        if opt.setting == 'row_exec':
            file_content = gen_file_content(find_input_path)
            prompt = PROMPT_FORMAT_SINGLE.format_map({
                'instruction': data['instruction'],
                'spreadsheet_path': input_path,
                'spreadsheet_content' : file_content,
                'instruction_type': data['instruction_type'],
                'answer_position': data['answer_position'],
                'max_turn_num' : opt.max_turn_num,
                'output_path': output_path
            })
        elif opt.setting == 'react_exec':
            prompt = PROMPT_NO_DF_RCT_FORMAT.format_map({
                'instruction': data['instruction'],
                'spreadsheet_path': input_path,
                'instruction_type': data['instruction_type'],
                'answer_position': data['answer_position'],
                'max_turn_num' : opt.max_turn_num,
                'output_path': output_path
            })
        elif opt.setting == 'row_react_exec':
            file_content = gen_file_content(find_input_path)
            prompt = PROMPT_DF_RCT_FORMAT.format_map({
                'instruction': data['instruction'],
                'spreadsheet_path': input_path,
                'spreadsheet_content' : file_content,
                'instruction_type': data['instruction_type'],
                'answer_position': data['answer_position'],
                'max_turn_num' : opt.max_turn_num,
                'output_path': output_path
            })
        else:
            print('Wrong multi-round setting.')
            exit(0)

        messages = [prompt]
        for _ in tqdm(range(opt.max_turn_num)):
            response = get_llm_response(messages, opt)
            messages.append(response)
            try:
                exec_result = exec_code(client, extract_code(response))
            except Exception as e:
                exec_result = 'Error occur when running code.'
            messages.append(exec_result)
            if os.path.exists(output_path.replace('/mnt/data', dataset_path)):
                break
        conv_result = {
            'id': data['id'],
            'instruction_type': data['instruction_type'],
            'conversation': messages,
            'solution': extract_code(response)
        }
        with open(f'{dataset_path}/outputs/conv_multi_{opt.setting}_{opt.model}.jsonl', 'a+') as fp:
            fp.write(json.dumps(conv_result, ensure_ascii=False) + '\n')


def run_solution(opt):
    client = get_exec_client(opt.code_exec_url, opt.conv_id)
    dataset_path = os.path.abspath(f'../data/{opt.dataset}')
    with open(f'{dataset_path}/outputs/conv_multi_{opt.setting}_{opt.model}.jsonl', 'r') as fp:
        conv_records = [json.loads(line) for line in fp.readlines()]
    for conv in tqdm(conv_records):
        for idx in range(2, 4):
            input_file = f"{idx}_{conv['id']}_input.xlsx"
            output_file = f"{idx}_{conv['id']}_output.xlsx"
            solution = conv['solution'].replace(f"1_{conv['id']}_input.xlsx", input_file)
            solution = solution.replace(f"1_{conv['id']}_output.xlsx", output_file)
            exec_result = exec_code(client, solution)


def parse_option():
    parser = argparse.ArgumentParser("command line arguments for generation.")

    parser.add_argument('--model', type=str, help='model name')
    parser.add_argument('--api_key', type=str, default="", help='the api key of model')
    parser.add_argument('--base_url', type=str, default="", help='the base url of model')
    parser.add_argument('--setting', type=str, help='three setting: row_exec, react_exec, row_react_exec')
    parser.add_argument('--dataset', type=str, default="sample_data_200", help='dataset name')
    parser.add_argument('--code_exec_url', type=str, default="http://localhost:8081/execute", help='code execution docker url')
    parser.add_argument('--conv_id', type=str, default="EVAL", help='code execution conversation id')
    parser.add_argument('--max_turn_num', type=int, default=5, help='max turn number of conversation')
    parser.add_argument('--row', type=int, default=100, help='the number of rows provided in the prompt')
    parser.add_argument('--start_idx', type=int, default=0, help='start index of dataset for resuming')

    opt = parser.parse_args()

    return opt


if __name__ == '__main__':
    opt = parse_option()
    print(opt)

    gen_solution(opt)
    run_solution(opt)


