import os
import json
import argparse
import pandas as pd
from tqdm import tqdm

from llm_api import get_llm_response
from prompt_format import PROMPT_FORMAT_SINGLE
from code_exec import get_exec_client, extract_code, exec_code


def gen_file_content(json_file):
    """
    从经过三种压缩处理的 JSON 文件生成文本预览。
    每个 sheet/table 显示前 opt.row 项。
    """
    # 读取 JSON 文件
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    final_str = ""

    for table_name, content in data.items():
        final_str += f"=== Table Name: {table_name} ===\n"

        # 1️⃣ skeleton
        final_str += "\n[SKELETON]\n"
        if "skeleton" in content:
            skeleton_df = pd.DataFrame(content["skeleton"])
            n_rows = min(opt.row, skeleton_df.shape[0])
            final_str += skeleton_df.head(n_rows).to_string(index=False) + "\n"
        else:
            final_str += "(No skeleton data)\n"

        # 2️⃣ inverted index
        final_str += "\n[INVERTED INDEX]\n"
        if "inverted_index" in content:
            inverted_items = list(content["inverted_index"].items())[:opt.row]
            for key, val in inverted_items:
                final_str += f"{key} -> {val}\n"
        else:
            final_str += "(No inverted index)\n"

        # # 3️⃣ data format groups
        # final_str += "\n[DATA FORMAT GROUPS]\n"
        # if "data_format_groups" in content:
        #     groups = list(content["data_format_groups"].items())[:opt.row]
        #     for key, entries in groups:
        #         final_str += f"{key} ({len(entries)} items)\n"
        # else:
        #     final_str += "(No data format groups)\n"

        final_str += "-" * 80 + "\n\n"

    return final_str
    

# def gen_solution(opt):
#     dataset_path = os.path.abspath(f'../data/{opt.dataset}')
#     with open(f'{dataset_path}/dataset.json', 'r') as fp:
#         dataset = json.load(fp)
    
#     # check if output file folder exists
#     output_file_path = f'{dataset_path}/outputs'
#     if not os.path.exists(output_file_path):
#         os.makedirs(output_file_path)
#         os.chmod(output_file_path, 0o777)

#     # check if output file folder of the model exists
#     output_file_path = f'{output_file_path}/single_{opt.model}'
#     if not os.path.exists(output_file_path):
#         os.makedirs(output_file_path)
#         os.chmod(output_file_path, 0o777)

#     # create code execution client
#     client = get_exec_client(opt.code_exec_url, opt.conv_id)
        
#     for data in tqdm(dataset):
#         try:
#             file_name = f"1_{data['spreadsheet_path'].lstrip('spreadsheet/')}_processed.json"

#             input_processed_path = f"/mnt/data/{data['spreadsheet_path']}/{file_name}"
#             output_path = f"/mnt/data/outputs/single_{opt.model}/{file_name.rstrip(f'_processed.json')}_output.xlsx"
            
#             find_input_path = f"{dataset_path}/{data['spreadsheet_path']}/{file_name}"
#             file_content = gen_file_content(find_input_path)
#             prompt = ""
#             prompt = PROMPT_FORMAT_SINGLE.format_map({
#                 'instruction': data['instruction'],
#                 'spreadsheet_path': input_processed_path,
#                 'spreadsheet_content' : file_content,
#                 'instruction_type': data['instruction_type'],
#                 'answer_position': data['answer_position'],
#                 'output_path': output_path
#             })
#             messages = [prompt]
#             response = get_llm_response(messages, opt)
#             messages.append(response)
#             try:
#                 exec_result = exec_code(client, extract_code(response))
#             except Exception as e:
#                 exec_result = 'Error occur when running code.'
#             messages.append(exec_result)
#             conv_result = {
#                 'id': data['id'],
#                 'instruction_type': data['instruction_type'],
#                 'conversation': messages,
#                 'solution': extract_code(response)
#             }
#         except Exception as e:
#             print(str(e))
#             conv_result = {
#                 'id': data['id'],
#                 'instruction_type': data['instruction_type'],
#                 'conversation': "",
#                 'solution': ""
#             }
#             with open(f'log/single_{opt.model}.jsonl', 'a+') as f:
#                 f.write(json.dumps(data, ensure_ascii=False) + '\n')
#         with open(f'outputs/conv_single_{opt.model}.jsonl', 'a+') as fp:
#             fp.write(json.dumps(conv_result, ensure_ascii=False) + '\n')




def gen_solution(opt):
    dataset_path = os.path.abspath(f'../data/{opt.dataset}')
    with open(f'{dataset_path}/dataset.json', 'r', encoding='utf-8') as fp:
        dataset = json.load(fp)
    
    # 输出文件夹
    output_file_path = f'{dataset_path}/outputs/single_{opt.model}'
    os.makedirs(output_file_path, exist_ok=True)
    os.chmod(output_file_path, 0o777)

    # LLM 原始输出保存文件
    llm_raw_path = f'{dataset_path}/outputs/llm_raw_{opt.model}.jsonl'
    conv_path = f'{dataset_path}/outputs/conv_single_{opt.model}.jsonl'

    client = get_exec_client(opt.code_exec_url, opt.conv_id)
        
    for data in tqdm(dataset):
        try:
            file_name = f"1_{data['spreadsheet_path'].lstrip('spreadsheet/')}_processed.json"

            input_processed_path = f"/mnt/data/{data['spreadsheet_path']}/{file_name}"
            output_path = f"/mnt/data/outputs/single_{opt.model}/{file_name.rstrip(f'_processed.json')}_output.xlsx"
            
            find_input_path = f"{dataset_path}/{data['spreadsheet_path']}/{file_name}"
            file_content = gen_file_content(find_input_path)

            prompt = PROMPT_FORMAT_SINGLE.format_map({
                'instruction': data['instruction'],
                'spreadsheet_path': input_processed_path,
                'spreadsheet_content': file_content,
                'instruction_type': data['instruction_type'],
                'answer_position': data['answer_position'],
                'output_path': output_path
            })

            messages = [prompt]
            response = get_llm_response(messages, opt)

            # 💾 保存 LLM 原始输出
            with open(llm_raw_path, 'a+', encoding='utf-8') as f:
                json.dump({
                    'id': data['id'],
                    'instruction_type': data['instruction_type'],
                    'llm_raw': response
                }, f, ensure_ascii=False)
                f.write('\n')

            messages.append(response)
            try:
                exec_result = exec_code(client, extract_code(response))
            except Exception:
                exec_result = 'Error occur when running code.'
            messages.append(exec_result)

            conv_result = {
                'id': data['id'],
                'instruction_type': data['instruction_type'],
                'conversation': messages,
                'solution': extract_code(response)
            }

        except Exception as e:
            print(f"⚠️ Error processing case {data.get('id')}: {e}")
            conv_result = {
                'id': data.get('id', 'unknown'),
                'instruction_type': data.get('instruction_type', ''),
                'conversation': "",
                'solution': ""
            }
            os.makedirs('log', exist_ok=True)
            with open(f'log/single_{opt.model}.jsonl', 'a+', encoding='utf-8') as f:
                f.write(json.dumps(conv_result, ensure_ascii=False) + '\n')

        # 💾 保存完整对话与提取的 solution
        with open(conv_path, 'a+', encoding='utf-8') as fp:
            fp.write(json.dumps(conv_result, ensure_ascii=False) + '\n')



def run_solution(opt):
    client = get_exec_client(opt.code_exec_url, opt.conv_id)
    dataset_path = os.path.abspath(f'../data/{opt.dataset}')
    with open(f'{dataset_path}/outputs/conv_single_{opt.model}.jsonl', 'r') as fp:
        conv_records = [json.loads(line) for line in fp.readlines()]
    for conv in tqdm(conv_records):
        try:
            for idx in range(2, 4):
                input_file = f"{idx}_{conv['id']}_processed.xlsx"
                output_file = f"{idx}_{conv['id']}_output.xlsx"
                solution = conv['solution'].replace(f"1_{conv['id']}_processed.xlsx", input_file)
                solution = solution.replace(f"1_{conv['id']}_output.xlsx", output_file)
                exec_result = exec_code(client, solution)
        except Exception as e:
            print(e)


def parse_option():
    parser = argparse.ArgumentParser("command line arguments for generation.")
    
    parser.add_argument('--model', type=str, help='model name')
    parser.add_argument('--api_key', type=str, default="", help='the api key of model')
    parser.add_argument('--base_url', type=str, default="", help='the base url of model')
    parser.add_argument('--dataset', type=str, default="sample_data_200", help='dataset name')
    parser.add_argument('--code_exec_url', type=str, default="http://localhost:8081/execute", help='code execution docker url')
    parser.add_argument('--conv_id', type=str, default="EVAL", help='code execution conversation id')
    parser.add_argument('--row', type=int, default=5, help='the number of rows provided in the prompt')
    opt = parser.parse_args()

    return opt


if __name__ == '__main__':
    opt = parse_option()
    print(opt)

    gen_solution(opt)
    run_solution(opt)
