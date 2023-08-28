

from PyQt6.QtGui import QImage
from PyQt6.QtCore import Qt
from pathlib import Path
import os

# Really quick run of a down-sizer

os.environ['QT_IMAGEIO_MAXALLOC'] = "300"
# update to 6.4.1 for actual setting

curr_dir = Path('.')
end_dir:Path = curr_dir.joinpath("rescaled")
end_dir.mkdir()
smooth_transf = Qt.TransformationMode.SmoothTransformation
scaleToWidth = 2080

for img_path in curr_dir.iterdir():
    print(f"Rescaling {img_path.name}")
    qimage = QImage(img_path.absolute().name)
    print(f"Changing dimensions {qimage.width()}px -> {scaleToWidth}px")
    qimage = qimage.scaledToWidth(scaleToWidth, smooth_transf)
    qimage.save(str(end_dir.joinpath(f"{img_path.stem}_x{scaleToWidth}.jpg").absolute()), 'jpg', 100)
    print(f"Rescaled & saved")