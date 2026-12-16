import pymupdf
import sys
import os
import subprocess

def convert_to_4x6(input_pdf, output_pdf, padding_pt=6, auto_rotate=True):
    """
    Auto-detects the label's content bounding box (text + barcodes/images),
    crops out surrounding whitespace, and scales it onto a 4x6 inch page.
    """
    doc = pymupdf.open(input_pdf)
    out_doc = pymupdf.open()

    # Standard 4x6 inches in PDF points (72 points = 1 inch)
    target_w = 4 * 72   # 288 pt
    target_h = 6 * 72   # 432 pt

    for page in doc:
        # 1. Calculate bounding box of all text and images/drawings on the page
        bbox = pymupdf.Rect()
        for block in page.get_text("blocks"):
            bbox |= pymupdf.Rect(block[:4])
        for img in page.get_image_info():
            bbox |= pymupdf.Rect(img["bbox"])
        for drawing in page.get_drawings():
            bbox |= drawing["rect"]

        if bbox.is_empty:
            print(f"Warning: Page {page.number + 1} appears empty.")
            continue

        # 2. Add a small margin so barcodes/borders aren't clipped, staying within page bounds
        crop_rect = (bbox + (-padding_pt, -padding_pt, padding_pt, padding_pt)) & page.rect

        # 3. Rotate 90 degrees if the label is oriented horizontally (landscape)
        rotate = 0
        if auto_rotate and crop_rect.width > crop_rect.height:
            rotate = 90

        # 4. Create a new 4x6 page and embed the cropped region scaled to fit
        new_page = out_doc.new_page(width=target_w, height=target_h)
        new_page.show_pdf_page(
            new_page.rect,
            doc,
            page.number,
            clip=crop_rect,
            rotate=rotate
        )

    out_doc.save(output_pdf)
    out_doc.close()
    doc.close()
    print(f"Saved 4x6 label to: {output_pdf}")

def print_pdf_sumatra(pdf_path, printer_name, sumatra_path=r"C:\Users\rgw3\AppData\Local\SumatraPDF\SumatraPDF.exe"):
    """Optional: Silently prints the 4x6 PDF to a specific Windows thermal printer."""

    if not os.path.exists(sumatra_path):
        print(f"SumatraPDF not found at {sumatra_path}. Open {pdf_path} manually to print.", file=sys.stderr)
        return False
    try:
        subprocess.run([
            sumatra_path,
            "-print-to", printer_name,
            "-print-settings", "noscale,portrait",
            "-silent",
            pdf_path
        ], check=True)
    except subprocess.CalledProcessError as error:
        print(
            f"SumatraPDF failed to print to {printer_name} (exit code {error.returncode}). "
            f"The PDF is still available at {pdf_path}; verify the printer name and status, "
            "or print it manually.",
            file=sys.stderr
        )
        return False
    return True

if __name__ == "__main__":
    # Example usage: python crop_label.py vinted_label.pdf
    DEFAULT_INPUT_PATH = r"C:\temp\vinted_label.pdf"
    DEFAULT_PRINTER_NAME = "iDPRT SP410"
    OUTPUT_PATH = r"C:\temp\printlabel_output.pdf"

    input_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT_PATH
    base, _ = os.path.splitext(input_file)
    output_file = OUTPUT_PATH if len(sys.argv) > 2 else f"{base}_4x6.pdf"

    convert_to_4x6(input_file, output_file)

    # Uncomment below to send directly to your thermal printer:
    print_pdf_sumatra(output_file, DEFAULT_PRINTER_NAME)