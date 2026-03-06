"""PDF 结构化解析服务。

本模块聚焦 Paper-Reader-Pro 的核心需求：
1. 提取段落级文本。
2. 保留段落在页面中的 Bounding Box 坐标。
3. 过滤复杂数学公式/伪代码区域，避免翻译破坏排版对齐。
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import re
from typing import Any

import fitz  # PyMuPDF


# ------------------------------
# 数据结构定义
# ------------------------------

@dataclass(slots=True)
class BoundingBox:
    """统一的矩形坐标结构。

    坐标系说明（PyMuPDF 默认坐标）：
    - 原点在页面左上角。
    - x 向右增大，y 向下增大。
    - (x0, y0) 为左上角，(x1, y1) 为右下角。

    前端可直接拿 y0 作为右侧译文段落 `top` 的起始值，实现垂直对齐。
    """

    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(slots=True)
class ParagraphBlock:
    """段落级块结构。

    字段设计目的：
    - `page_number` / `block_index`: 标记段落来源，便于回溯定位。
    - `text`: 待翻译原文。
    - `bbox`: 前端排版与对齐的关键坐标。
    - `block_type`: 区分 normal/formula/code 等块类型。
    - `skip_translation`: 为 True 时，翻译流程应跳过该块。
    """

    page_number: int
    block_index: int
    text: str
    bbox: BoundingBox
    block_type: str
    skip_translation: bool


# ------------------------------
# 复杂内容识别规则
# ------------------------------

# 简化版数学/符号模式：用于识别大量公式符号的文本块。
_MATH_SYMBOL_PATTERN = re.compile(r"[∑∏∫√≈≠≤≥±÷×→←↔∞∂∆λμσπθΩαβγ]")

# 常见伪代码/算法关键词（可按具体论文领域扩展）。
_CODE_HINT_PATTERN = re.compile(
    r"\b(for|while|if|else|return|algorithm|input|output|procedure|function|repeat)\b",
    flags=re.IGNORECASE,
)


def _is_complex_non_prose(text: str) -> bool:
    """判断文本块是否更像“公式/伪代码”，而非自然语言段落。

    设计思路：
    1. 统计字母占比。自然语言段落通常字母/空格占比较高。
    2. 识别数学符号密度。
    3. 识别伪代码关键词。
    4. 结合行结构（过多短行且符号密集）进行判定。

    该函数是启发式规则，不追求 100% 准确，目标是“宁可少翻译复杂块，也不破坏对齐”。
    """

    clean = text.strip()
    if not clean:
        return True

    # 字母和空格比例（过低说明可能是符号堆叠/表格/公式）
    alpha_space_ratio = sum(ch.isalpha() or ch.isspace() for ch in clean) / max(len(clean), 1)

    # 数学符号命中数量
    math_hits = len(_MATH_SYMBOL_PATTERN.findall(clean))

    # 伪代码关键词命中
    code_like = bool(_CODE_HINT_PATTERN.search(clean))

    # 行结构：太多短行 + 含符号，通常是代码或公式排版
    lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
    short_line_count = sum(1 for ln in lines if len(ln) <= 24)
    short_line_ratio = short_line_count / max(len(lines), 1)

    if alpha_space_ratio < 0.55 and (math_hits >= 2 or short_line_ratio > 0.65):
        return True

    if code_like and short_line_ratio > 0.5:
        return True

    return False


# ------------------------------
# 核心解析函数
# ------------------------------

def extract_paragraph_blocks_with_bboxes(pdf_path: str | Path) -> dict[str, Any]:
    """解析 PDF，输出“页面 -> 段落块”的结构化结果。

    参数:
        pdf_path: PDF 文件路径。

    返回:
        一个 dict，推荐直接作为 FastAPI JSON 响应体返回。示例结构：

        {
          "file_name": "sample.pdf",
          "page_count": 12,
          "pages": [
            {
              "page_number": 1,
              "width": 595.0,
              "height": 842.0,
              "blocks": [
                {
                  "page_number": 1,
                  "block_index": 0,
                  "text": "Original paragraph ...",
                  "bbox": {"x0": 72.0, "y0": 118.4, "x1": 520.1, "y1": 166.2},
                  "block_type": "normal",
                  "skip_translation": false
                }
              ]
            }
          ]
        }

    关键点:
    - `bbox` 被完整保留，前端可用 `top = y0` 做绝对定位。
    - `skip_translation = true` 的块用于保护公式/伪代码区域，避免强翻译导致错位。
    """

    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")

    pages_output: list[dict[str, Any]] = []

    with fitz.open(pdf_path) as doc:
        for page_idx, page in enumerate(doc):
            # 使用 "blocks" 模式：可拿到块级文本和矩形坐标
            # block tuple 格式（常见）：
            # (x0, y0, x1, y1, text, block_no, block_type, ...)
            raw_blocks = page.get_text("blocks")

            paragraph_blocks: list[ParagraphBlock] = []
            block_index = 0

            for item in raw_blocks:
                x0, y0, x1, y1, text, *_ = item
                text = (text or "").strip()
                if not text:
                    continue

                # 先判定是否属于复杂非自然语言区域
                is_complex = _is_complex_non_prose(text)
                block_type = "formula_or_code" if is_complex else "normal"

                paragraph_blocks.append(
                    ParagraphBlock(
                        page_number=page_idx + 1,
                        block_index=block_index,
                        text=text,
                        bbox=BoundingBox(
                            x0=round(float(x0), 2),
                            y0=round(float(y0), 2),
                            x1=round(float(x1), 2),
                            y1=round(float(y1), 2),
                        ),
                        block_type=block_type,
                        skip_translation=is_complex,
                    )
                )
                block_index += 1

            pages_output.append(
                {
                    "page_number": page_idx + 1,
                    "width": round(float(page.rect.width), 2),
                    "height": round(float(page.rect.height), 2),
                    "blocks": [
                        {
                            **asdict(block),
                            # dataclass 嵌套对象转成普通 dict，便于 JSON 序列化
                            "bbox": asdict(block.bbox),
                        }
                        for block in paragraph_blocks
                    ],
                }
            )

    return {
        "file_name": pdf_path.name,
        "page_count": len(pages_output),
        "pages": pages_output,
    }


if __name__ == "__main__":
    # 简单的本地调试入口：
    # python backend/app/services/pdf_parser.py /path/to/paper.pdf
    import json
    import sys

    if len(sys.argv) < 2:
        raise SystemExit("用法: python pdf_parser.py <pdf_path>")

    result = extract_paragraph_blocks_with_bboxes(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
