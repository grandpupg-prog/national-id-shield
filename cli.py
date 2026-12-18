"""Command line interface for National ID Shield."""
from __future__ import annotations

import argparse
from pathlib import Path

from core import Organiser, ScanConfig, undo_last


def main():
    parser = argparse.ArgumentParser(
        description="عزل ملفات PDF والصور اللي فيها أرقام قومية مصرية")
    parser.add_argument("input", nargs="?", help="فولدر الملفات")
    parser.add_argument("-o", "--output", help="فولدر النتيجة")
    parser.add_argument("--mode", choices=["move", "copy", "report_only"],
                        default="move")
    parser.add_argument("--deep", action="store_true",
                        help="فحص عميق: OCR لكل صفحة وكل الاتجاهات")
    parser.add_argument("--move-clean", action="store_true",
                        help="انقل الملفات النظيفة كمان لفولدر لوحدها")
    parser.add_argument("--undo", action="store_true",
                        help="التراجع عن آخر عملية نقل في فولدر النتيجة")
    args = parser.parse_args()

    if args.undo:
        if not args.output:
            parser.error("--undo محتاج --output")
        undo_last(Path(args.output), log=print)
        return
    if not args.input:
        parser.error("حدد فولدر الملفات")
    input_dir = Path(args.input)
    output_dir = Path(args.output) if args.output else \
        input_dir / "_تصنيف_الأرقام_القومية"
    config = ScanConfig(input_dir=input_dir, output_dir=output_dir,
                        mode=args.mode, deep=args.deep,
                        move_clean=args.move_clean)
    Organiser(config, log=print).run()


if __name__ == "__main__":
    main()
