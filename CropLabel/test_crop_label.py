import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import pymupdf

from CropLabel import convert_to_4x6, print_pdf_sumatra


class CropLabelTests(unittest.TestCase):
    def test_sumatra_print_failure_reports_saved_pdf(self):
        error = subprocess.CalledProcessError(1, ["SumatraPDF"])
        stderr = io.StringIO()
        with patch("CropLabel.os.path.exists", return_value=True), \
             patch("CropLabel.subprocess.run", side_effect=error), \
             redirect_stderr(stderr):
            result = print_pdf_sumatra("label.pdf", "iDPRT SP410", "SumatraPDF.exe")

        self.assertFalse(result)
        self.assertIn("label.pdf", stderr.getvalue())
        self.assertIn("iDPRT SP410", stderr.getvalue())
        self.assertIn("exit code 1", stderr.getvalue())

    def test_image_positions_are_cropped(self):
        for positions in (
            [(36, 90, 324, 522)],
            [(0, 0, 288, 432)],
            [(36, 90, 156, 522), (204, 90, 324, 522)],
        ):
            with self.subTest(positions=positions), tempfile.TemporaryDirectory() as directory:
                source = os.path.join(directory, "source.pdf")
                output = os.path.join(directory, "output.pdf")
                doc = pymupdf.open()
                page = doc.new_page(width=792, height=612)
                pixmap = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 10, 10), False)
                pixmap.clear_with(0)
                image = pixmap.tobytes("png")
                for position in positions:
                    page.insert_image(pymupdf.Rect(position), stream=image, keep_proportion=False)
                doc.save(source)
                doc.close()

                convert_to_4x6(source, output)
                with pymupdf.open(output) as result:
                    self.assertEqual(result[0].rect, pymupdf.Rect(0, 0, 288, 432))
                    pix = result[0].get_pixmap(colorspace=pymupdf.csGRAY)
                    # Every image must be visible in the output, including reused images.
                    for fraction in (0.25, 0.75) if len(positions) > 1 else (0.5,):
                        self.assertLess(pix.samples[int(pix.height / 2) * pix.width + int(pix.width * fraction)], 100)


if __name__ == "__main__":
    unittest.main()