import os
import json
from tqdm import tqdm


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


# ==========================================
# 主执行逻辑（保持不变）
# ==========================================
def main():
    dataset_name = "all_data_912_v0.1"  # 请根据实际情况修改
    data_root = os.path.abspath(f'../{dataset_name}')
    json_index_path = os.path.join(data_root, 'spread_sheet_test_set_50.json')

    output_dir = os.path.join(data_root, 'prompt_previews')
    os.makedirs(output_dir, exist_ok=True)

    print(f"Loading dataset from: {json_index_path}")

    if not os.path.exists(json_index_path):
        print("❌ 找不到数据集索引文件，请检查路径。")
        return

    with open(json_index_path, 'r', encoding='utf-8') as fp:
        dataset = json.load(fp)

    print(f"Found {len(dataset)} entries. Processing...")

    success_count = 0

    for i, data in enumerate(tqdm(dataset)):
        path_part = data['spreadsheet_path'].lstrip('spreadsheet/')
        gen_name = f"1_{path_part}_processed.json"
        processed_json_path = os.path.join(data_root, data['spreadsheet_path'], gen_name)

        if os.path.exists(processed_json_path):
            formatted_text = gen_file_content(processed_json_path)

            output_filename = f"preview_{path_part}.txt"
            output_path = os.path.join(output_dir, output_filename)

            with open(output_path, 'w', encoding='utf-8') as out_f:
                out_f.write(formatted_text)

            if i < 2:
                print(f"\n--- [Example {i + 1}] Preview of {gen_name} ---")
                print(formatted_text)
                print("----------------------------------------------\n")

            success_count += 1

    print(f"\n✅ 完成！")
    print(f"成功生成: {success_count} / {len(dataset)}")
    print(f"结果已保存至: {output_dir}")


if __name__ == '__main__':
    main()