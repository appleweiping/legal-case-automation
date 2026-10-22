"""Draw the fictional screenshots used by the sample case.

The sample case needs a few image files so the OCR path has something real to
read. Everything in them is made up (company, amounts, order numbers). Run once
and commit the output; CI does not need to regenerate them.

    python scripts/make_sample_images.py --font C:/Windows/Fonts/msyh.ttc

Needs Pillow and any font with CJK glyphs (Microsoft YaHei on Windows,
Noto Sans CJK on Linux).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "src" / "legal_case" / "sample_data"


def phone_canvas(bg: str = "#f2f2f2") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (720, 1280), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 720, 56], fill="#ededed")
    return img, draw


def payment_screenshot(font_path: str) -> Image.Image:
    big = ImageFont.truetype(font_path, 64)
    mid = ImageFont.truetype(font_path, 34)
    small = ImageFont.truetype(font_path, 28)
    img, draw = phone_canvas("#ffffff")
    draw.text((32, 12), "14:30", font=small, fill="#222222")
    draw.ellipse([310, 150, 410, 250], fill="#2aae67")
    draw.line([(335, 200), (355, 222), (388, 178)], fill="white", width=10)
    draw.text((360, 300), "支付成功", font=mid, fill="#111111", anchor="mm")
    draw.text((360, 400), "¥6,800.00", font=big, fill="#111111", anchor="mm")
    rows = [
        ("收款方", "某某教育咨询有限公司"),
        ("商品", "考研辅导一对一课程"),
        ("支付时间", "2026年5月1日 14:29:51"),
        ("支付方式", "零钱"),
        ("交易单号", "4200001234202605010000123456"),
        ("商户单号", "TX123456"),
    ]
    y = 520
    for label, value in rows:
        draw.text((48, y), label, font=small, fill="#888888")
        draw.text((672, y), value, font=small, fill="#222222", anchor="ra")
        y += 70
    draw.rounded_rectangle([200, 1100, 520, 1180], radius=12, fill="#f2f2f2")
    draw.text((360, 1140), "完成", font=mid, fill="#2aae67", anchor="mm")
    return img


def ad_screenshot(font_path: str) -> Image.Image:
    title = ImageFont.truetype(font_path, 56)
    mid = ImageFont.truetype(font_path, 36)
    small = ImageFont.truetype(font_path, 28)
    img, draw = phone_canvas("#fff8ec")
    draw.text((32, 12), "09:31", font=small, fill="#222222")
    draw.rectangle([0, 56, 720, 420], fill="#c0392b")
    draw.text((360, 170), "2026考研冲刺班", font=title, fill="white", anchor="mm")
    draw.text((360, 260), "名师一对一指导", font=mid, fill="white", anchor="mm")
    draw.text((360, 330), "不过包退  全额退费", font=mid, fill="#ffe08a", anchor="mm")
    lines = [
        "报名即享：",
        "1. 专属班主任全程督学",
        "2. 每周两次一对一答疑",
        "3. 未通过初试，凭成绩单全额退费",
        "",
        "咨询电话：400-000-0000（示例）",
        "某某教育咨询有限公司",
    ]
    y = 480
    for line in lines:
        draw.text((48, y), line, font=mid if line.startswith("报名") else small, fill="#333333")
        y += 64
    return img


def contract_scan(font_path: str) -> Image.Image:
    head = ImageFont.truetype(font_path, 44)
    body = ImageFont.truetype(font_path, 30)
    img = Image.new("RGB", (1240, 1754), "#fbfbf7")  # A4 at 150 dpi
    draw = ImageDraw.Draw(img)
    draw.text((620, 140), "课程服务协议", font=head, fill="#111111", anchor="mm")
    lines = [
        "甲方（学员）：张三",
        "乙方（机构）：某某教育咨询有限公司",
        "",
        "第一条  乙方为甲方提供考研辅导一对一课程，课程费用为人民币6800元。",
        "第二条  甲方于2026年5月1日一次性支付全部课程费用。",
        "第三条  课程自2026年5月10日起开始，共计四十课时。",
        "第四条  课程开始后，因甲方个人原因中途退出的，乙方不予退费。",
        "第五条  本协议未尽事宜，双方协商解决。",
        "",
        "甲方签字：张三            乙方盖章：某某教育咨询有限公司",
        "签订日期：2026年5月1日",
    ]
    y = 260
    for line in lines:
        draw.text((120, y), line, font=body, fill="#1a1a1a")
        y += 70
    return img.rotate(0.6, fillcolor="#fbfbf7")  # slight skew, like a phone scan


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", required=True, help="Path to a TTF/TTC font with CJK glyphs.")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    payment_screenshot(args.font).save(OUT / "Screenshot_20260501_143012.png", optimize=True)
    ad_screenshot(args.font).convert("RGB").save(OUT / "IMG_20260428_093114.jpg", quality=85)
    contract_scan(args.font).save(OUT / "课程服务协议_扫描件.pdf", resolution=150)
    print(f"wrote sample images to {OUT}")


if __name__ == "__main__":
    main()
