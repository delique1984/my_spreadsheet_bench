PROMPT_FORMAT_SINGLE = """你是一位能够通过 Python 代码操作电子表格的专家。你需要解决给定的电子表格操作问题（使用openpyxl库的Python代码），该问题包含六类信息：
instruction: 关于电子表格操作的具体问题。

spreadsheet_path: 你需要操作的电子表格文件的路径。

spreadsheet_content: 电子表格内容的 JSON 格式表示。该 JSON 包含了文件名、工作表信息、检测到的表格数量以及每个表格的详细信息（包括表格名称、单元格范围、行列起止位置以及前几行的数据样本）。

instruction_type: 有两个可选值（Cell-Level Manipulation, Sheet-Level Manipulation），用于指示该问题的答案是仅适用于特定单元格还是整个工作表。

answer_position: 需要修改或填充的位置。对于“Cell-Level Manipulation”（单元格级操作）问题，此字段填入具体的单元格位置；对于“Sheet-Level Manipulation”（工作表级操作），它是你需要修改的最大单元格范围。你只需要在 answer_position 指定的单元格范围内修改或填充值。

output_path: 你需要在该新路径下生成修改后的电子表格文件。

以下是你需要解决的电子表格操作问题，你只需要输出代码，无需任何解释。：

instruction:{instruction}

spreadsheet_path:{spreadsheet_path}

spreadsheet_content:{spreadsheet_content}

instruction_type:{instruction_type}

answer_position:{answer_position}

output_path:{output_path}


你应该生成 Python 代码，作为该问题的最终解决方案。
"""

PROMPT_NO_DF_RCT_FORMAT = """你是一个电子表格专家，可以通过 Python 代码操作电子表格。

你需要解决以下电子表格操作问题，该问题包含五类信息：
- instruction：关于电子表格操作的具体问题。
- spreadsheet_path：你需要操作的电子表格文件路径。
- instruction_type：有两个值（Cell-Level Manipulation，Sheet-Level Manipulation），用于指示问题答案是仅针对特定单元格，还是作用于整个工作表。
- answer_position：需要修改或填充的单元格位置。对于单元格级操作问题，这里是具体单元格；对于工作表级操作问题，这是需要修改的最大单元格范围。你只需要在 answer_position 指定的范围内修改或填充值。
- output_path：需要将修改后的电子表格文件生成到该路径。

下面是你需要解决的电子表格操作问题：
### instruction
{instruction}

### spreadsheet_path
{spreadsheet_path}

### instruction_type
{instruction_type}

### answer_position
{answer_position}

### output_path
{output_path}

该问题的解决方案可以通过 {max_turn_num} 轮交互生成，你可以进行两类操作：
1. 电子表格信息获取：你可以生成 Python 代码获取电子表格文件中的信息。在下一轮中，你会得到代码执行结果。
2. 问题解决方案生成：你可以生成 Python 代码作为问题的最终解决方案。如果执行代码时发生错误，将提供 traceback 用于代码优化。
"""



PROMPT_DF_RCT_FORMAT = """你是一位精通 Python 和 Excel 处理的专家，特别擅长使用 openpyxl 库。你的任务是编写 Python 代码来解决给定的电子表格操作问题。

以下是任务所需的六类上下文信息：

instruction: 用户关于电子表格操作的具体需求。
spreadsheet_path: 原始 Excel 文件的路径。
spreadsheet_content: 电子表格内容的结构化文本预览。它按工作表（Sheet）和表格（Table）组织，提供了详细的 Excel 范围（如 B3:B17）、行列坐标（如 Rows 3-17）以及带有显式行号的数据预览（如 Row 3: | Data |）。
请直接利用这些显式行号和坐标精确定位数据，而不要盲目搜索。注意：未展示的行表示该行在原始 Excel 中为全空行，这些行不包含任何有效数据，不会影响答题与操作判断。

instruction_type: 指示操作范围。
- "Cell-Level Manipulation": 仅修改特定单元格。
- "Sheet-Level Manipulation": 修改整个工作表或较大范围。

answer_position: 目标操作区域。你需要修改或填充此范围内的值。

output_path: 处理后的 Excel 文件必须保存到的路径。

当前任务信息：

instruction:
{instruction}

spreadsheet_path:
{spreadsheet_path}

spreadsheet_content:
{spreadsheet_content}

instruction_type:
{instruction_type}

answer_position:
{answer_position}

output_path:
{output_path}

补充说明（关于 spreadsheet_content 中的单元格格式）：
- 单元格内容可能包含样式描述，形式如：
  值 [Fill=Yellow; Font=Red]
- Fill 表示单元格填充色（背景色），Font 表示字体颜色。
- 颜色可能以常见语义颜色名（如 Red、Yellow、Blue）表示，若为不常见颜色则直接保留原始 HEX 值。

交互与输出规则：
解决方案生成: 你需要生成最终的 Python 代码。如果需要读取非标准格式，可辅助使用 pandas，但修改和保存必须保持 Excel 格式完整性。
保存文件: 代码结束时，必须将修改后的工作簿保存到 output_path。
零解释: 请只输出 Python 代码块，不要包含任何自然语言解释、代码注释或 Markdown 标记之外的文本。

该问题的解决方案可以通过 {max_turn_num} 轮交互生成，你可以进行两类操作：
1. 电子表格信息获取：你可以生成 Python 代码获取电子表格文件中的信息。在下一轮中，你会得到代码执行结果。
2. 问题解决方案生成：你可以生成 Python 代码作为问题的最终解决方案。如果执行代码时发生错误，将提供 traceback 用于代码优化。
"""


