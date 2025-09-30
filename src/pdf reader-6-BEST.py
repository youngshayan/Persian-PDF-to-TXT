# src/pdf_extractor.py
# -*- coding: utf-8 -*-
"""
استخراج متن فارسی از PDF ها با تنظیمات پیشرفته (ماژول)
"""

import os
import pdfplumber
import arabic_reshaper
from bidi.algorithm import get_display

def extract_farsi_pdf(pdf_path, output_path):
    all_text = []

    print(f"🔍 پردازش فایل: {os.path.basename(pdf_path)}")
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                print(f"📄 در حال پردازش صفحه {page_num}...")

                # روش 1: استخراج معمولی
                text = page.extract_text()

                # روش 2: تنظیمات متفاوت
                if not text or len(text.strip()) < 10:
                    text = page.extract_text(
                        x_tolerance=2,
                        y_tolerance=2,
                        keep_blank_chars=False,
                        use_text_flow=False,
                        layout=False
                    )

                # روش 3: از characters
                if not text or len(text.strip()) < 10:
                    try:
                        chars = page.chars
                        if chars:
                            chars_sorted = sorted(chars, key=lambda c: (c['top'], c['x0']))
                            text = ''.join(char['text'] for char in chars_sorted)
                            print(f"✅ متن از طریق characters استخراج شد: {len(text)} کاراکتر")
                    except Exception as e:
                        print(f"⚠️ خطا در استخراج characters: {e}")

                # روش 4: از words
                if not text or len(text.strip()) < 10:
                    try:
                        words = page.extract_words(
                            x_tolerance=3,
                            y_tolerance=3,
                            keep_blank_chars=False,
                            use_text_flow=False,
                            extra_attrs=["fontname", "size"]
                        )
                        if words:
                            text = ' '.join(word['text'] for word in words)
                            print(f"✅ متن از طریق words استخراج شد: {len(text)} کاراکتر")
                    except Exception as e:
                        print(f"⚠️ خطا در استخراج words: {e}")

                if text and len(text.strip()) > 0:
                    text = text.strip()
                    # تمیزکاری‌های ساده
                    text = (text
                            .replace('ـ', '')
                            .replace('‌', ' ')
                            .replace('​', ' '))
                    # حذف خطوط خالی اضافی
                    lines = [line.strip() for line in text.split('\n') if line.strip()]
                    text = '\n'.join(lines)

                    # reshape + bidi
                    try:
                        reshaped_text = arabic_reshaper.reshape(text)
                        bidi_text = get_display(reshaped_text)
                        all_text.append(f"--- صفحه {page_num} ---\n{bidi_text}\n")
                        print(f"✅ صفحه {page_num}: {len(text)} کاراکتر استخراج شد")
                    except Exception as e:
                        print(f"⚠️ خطا در reshaping متن: {e}")
                        all_text.append(f"--- صفحه {page_num} ---\n{text}\n")
                else:
                    print(f"❌ صفحه {page_num}: متن قابل استخراج نبود")
                    all_text.append(f"--- صفحه {page_num} ---\n[متن قابل استخراج نبود]\n")
    except Exception as e:
        print(f"❌ خطا در پردازش فایل: {e}")
        all_text.append(f"خطا در پردازش فایل: {str(e)}")

    # ذخیره فایل
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(all_text))
        print(f"✅ فایل '{os.path.basename(output_path)}' ذخیره شد.")
    except Exception as e:
        print(f"❌ خطا در ذخیره فایل: {e}")

def debug_pdf_structure(pdf_path):
    """برای دیباگ و بررسی ساختار PDF"""
    import os
    print(f"\n🔍 بررسی ساختار PDF: {os.path.basename(pdf_path)}")
    try:
        with pdfplumber.open(pdf_path) as pdf:
            print(f"تعداد صفحات: {len(pdf.pages)}")
            for page_num, page in enumerate(pdf.pages[:2], start=1):  # فقط 2 صفحه اول
                print(f"\n--- صفحه {page_num} ---")
                text = page.extract_text()
                print(f"متن استخراج شده: {len(text or '')} کاراکتر")
                chars = page.chars
                print(f"تعداد characters: {len(chars)}")
                if chars:
                    sample_chars = chars[:10]
                    print("نمونه characters:", [char['text'] for char in sample_chars])
                words = page.extract_words()
                print(f"تعداد words: {len(words)}")
                if words:
                    sample_words = words[:5]
                    print("نمونه words:", [word['text'] for word in sample_words])
    except Exception as e:
        print(f"خطا در بررسی ساختار: {e}")

def process_pdf_folder(input_folder, output_folder, debug=True):
    """پردازش recursive تمام پوشه‌ها و زیرپوشه‌ها"""
    os.makedirs(output_folder, exist_ok=True)
    for root, dirs, files in os.walk(input_folder):
        relative_path = os.path.relpath(root, input_folder)
        current_output_dir = os.path.join(output_folder, relative_path)
        if relative_path != ".":
            os.makedirs(current_output_dir, exist_ok=True)
        for file in files:
            if file.lower().endswith(".pdf"):
                pdf_path = os.path.join(root, file)
                output_filename = f"{os.path.splitext(file)[0]}.txt"
                output_path = os.path.join(current_output_dir, output_filename)
                if debug:
                    debug_pdf_structure(pdf_path)
                extract_farsi_pdf(pdf_path, output_path)
                print("-" * 50)
