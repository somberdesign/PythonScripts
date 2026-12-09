import os
import tempfile
import unittest

import pymupdf

from CropLabel import convert_to_4x6


class CropLabelTests(unittest.TestCase):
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