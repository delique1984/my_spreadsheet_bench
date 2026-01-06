import os
import json
import argparse
import pandas as pd
from tqdm import tqdm

from code_exec import get_exec_client, extract_code, exec_code
from prompt_format_origin import PROMPT_FORMAT_SINGLE, PROMPT_DF_RCT_FORMAT , PROMPT_NO_DF_RCT_FORMAT



def run_solution(opt):
    client = get_exec_client(opt.code_exec_url, opt.conv_id)
    dataset_path = os.path.abspath(f'../data/{opt.dataset}')
    with open(f'{dataset_path}/outputs/conv_multi_{opt.setting}_{opt.model}.jsonl', 'r') as fp:
        conv_records = [json.loads(line) for line in fp.readlines()]
    for conv in tqdm(conv_records):
        for idx in range(1, 4):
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
    parser.add_argument('--row', type=int, default=5, help='the number of rows provided in the prompt')
    parser.add_argument('--start_idx', type=int, default=0, help='start index of dataset for resuming')

    opt = parser.parse_args()

    return opt


if __name__ == '__main__':
    opt = parse_option()
    print(opt)
    run_solution(opt)