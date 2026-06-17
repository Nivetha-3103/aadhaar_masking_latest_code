import numpy as np
from PIL import Image
from pathlib import Path
import cv2
from PIL import Image, ImageDraw
from ultralytics import YOLO
from concurrent.futures import ThreadPoolExecutor
from qrdet import QRDetector
import numpy as np
from pdf2image import convert_from_path, convert_from_bytes
import io
import os
import zipfile
import magic
import olefile
import rarfile
import py7zr
import extract_msg
import fitz
import joblib

Image.MAX_IMAGE_PIXELS = None


class FileProcessor:
    def __init__(self):
        self.mime = magic.Magic(mime=True)

    def get_original_dpi(self, file_path):
        try:
            doc = fitz.open(file_path)
            page = doc[0]
            rect = page.rect
            width_inches = rect.width / 72
            height_inches = rect.height / 72

            pix = page.get_pixmap(matrix=fitz.Matrix(1, 1))
            dpi_x = pix.width / width_inches
            dpi_y = pix.height / height_inches
            dpi = int(round((dpi_x + dpi_y) / 2))

            if 50 <= dpi <= 300:
                return dpi
            return 150
        except Exception:
            return 150
        finally:
            if 'doc' in locals() and doc:
                doc.close()

    def is_image_file(self, file_content):
        mime_type = self.mime.from_buffer(file_content[:1024])
        return mime_type.startswith('image/')

    def is_pdf_file(self, file_content):
        return file_content[:4] == b'%PDF'

    def is_archive_file(self, file_content):
        archive_signatures = {
            b'PK\x03\x04': 'zip',
            b'Rar!': 'rar',
            b'7z\xBC\xAF\x27\x1C': '7z'
        }
        for sig, fmt in archive_signatures.items():
            if file_content.startswith(sig):
                return fmt
        return None

    def is_msg_file(self, file_path):
        return olefile.isOleFile(file_path)

    def _open_archive(self, archive_format, file_path):
        if archive_format == 'zip':
            archive = zipfile.ZipFile(file_path, 'r')
            return archive, archive.namelist(), lambda name: archive.read(name)
        elif archive_format == 'rar':
            rarfile.UNRAR_TOOL = "UnRAR.exe"
            archive = rarfile.RarFile(file_path, 'r')
            return archive, archive.namelist(), lambda name: archive.read(name)
        elif archive_format == '7z':
            archive = py7zr.SevenZipFile(file_path, mode='r')
            return archive, list(archive.readall().items()), None
        return None, [], None

    def _convert_to_msg(self, file_path):
        images_ = {}
        msg = extract_msg.Message(file_path)
        for attachment in msg.attachments:
            filename = attachment.longFilename.translate({0: None})
            file_content = attachment.data

            archive_format = self.is_archive_file(file_content)
            if archive_format:
                nested = self.process_compressed_file(archive_format, file_content=file_content, root_name=filename)
                images_.update(nested[filename])
            elif self.is_pdf_file(file_content):
                dpi = self.get_original_dpi(io.BytesIO(file_content))
                pdf_images = convert_from_bytes(file_content, dpi=dpi)
                images_[filename] = pdf_images
            elif self.is_image_file(file_content):
                img = Image.open(io.BytesIO(file_content))
                images_[filename] = [img]
        return images_

    def process_compressed_file(self, archive_format, file_path=None, file_content=None, root_name=""):
        if file_content is not None:
            file_path = io.BytesIO(file_content)
        archive_name = root_name.split('/')[-1]
        archive, file_list, get_content = self._open_archive(archive_format, file_path)
        if archive is None:
            return {}

        images_ = {}
        for file_info in file_list:
            if archive_format == '7z':
                file_name, file_obj = file_info
                archive_content = file_obj.read()
                full_path = file_name
            else:
                archive_content = get_content(file_info)
                full_path = file_info

            full_key = os.path.join(archive_name, full_path)
            inner_format = self.is_archive_file(archive_content)
            if inner_format:
                nested_images = self.process_compressed_file(inner_format, file_content=archive_content, root_name=full_key)
                images_.update(nested_images[next(iter(nested_images))])
                continue

            if self.is_pdf_file(archive_content):
                dpi = self.get_original_dpi(io.BytesIO(archive_content))
                pdf_images = convert_from_bytes(archive_content, dpi=dpi)
                images_[full_key.split('/')[-1]] = pdf_images
            elif self.is_image_file(archive_content):
                img = Image.open(io.BytesIO(archive_content))
                images_[full_key.split('/')[-1]] = [img]
            elif self.is_msg_file(io.BytesIO(archive_content)):
                msg_images = self._convert_to_msg(io.BytesIO(archive_content))
                images_.update(msg_images)

        archive.close()
        return {archive_name: images_}

    def convert_file_to_images(self, file_path):
        images = {}
        with open(file_path, 'rb') as f:
            file_content = f.read(1024)
        archive_format = self.is_archive_file(file_content)
        if archive_format:
            return self.process_compressed_file(archive_format, file_path=file_path, root_name=file_path)

        if self.is_pdf_file(file_content):
            dpi = self.get_original_dpi(file_path)
            pdf_images = convert_from_path(file_path, dpi=dpi)
            images[file_path] = pdf_images
            return images

        if self.is_msg_file(file_path):
            images_ = self._convert_to_msg(file_path)
            images[file_path] = images_
            return images

        if self.is_image_file(file_content):
            img = Image.open(file_path)
            images[file_path] = [img]
            return images

        return {}


class DetectDocuments:

    def __init__(self, model_path, gpu):
        if gpu: device = "cuda"
        else: device = "cpu"
        self.model = YOLO(model_path).to(device)  # Load the model
        self.model.fuse()

    def detect_objects(self, image):

        image_array = np.array(image)
        image_rgb = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)

        results = self.model(image_rgb)[0]
        boxes = results.boxes

        #annotated_image = image_rgb.copy()
        #np.random.seed(42)  # For consistent colors
        #colors = np.random.randint(0, 255, size=(100, 3), dtype=np.uint8)

        return boxes, results.names

    def show_results(self, image, confidence_threshold: int, confidence_threshold2: int, classes: list, classes2: list):

        boxes, class_names = self.detect_objects(image)

        class_labels = {"bbox": [], "confidence": [],  "class":[]}

        for box in boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            confidence = float(box.conf[0])
            class_name = class_names[int(box.cls[0])]
            print(class_name, confidence)

            if confidence > confidence_threshold and class_name in classes+classes2:
                class_labels["bbox"].append([x1, y1, x2, y2])
                class_labels["confidence"].append(confidence)
                class_labels["class"].append(class_name)

        return class_labels


class Only_YoloDetection:


    def __init__(self, yolo_model_path, gpu=False):
        self.doc_detection = DetectDocuments(yolo_model_path, gpu)
        self.detector = QRDetector(model_size='l', weights_folder = '.model')
        self.file_processor = FileProcessor()

        
    def image_to_bytes(self, img, format="PNG"):
        buf = io.BytesIO()
        img.save(buf, format=format)
        return buf.getvalue()

    def bytes_to_image(self, byte_data):
        return Image.open(io.BytesIO(byte_data))
        
    def process_data(self, pages: list):

        all_image_data = []

        # Parallel processing of pages
        with ThreadPoolExecutor() as executor:
            page_data = list(enumerate(pages, start=1))
            futures = [executor.submit(self.process_page, page) for page in page_data]
            results = [future.result() for future in futures]

            for images_data in results:
                if images_data:
                    all_image_data.append(images_data)

        return all_image_data
    

    def process_page(self, page_data):

        index, preproc_image = page_data
        images_data = {}

        if self.aadhar_scan:
            docs = self.doc_detection.show_results(preproc_image, self.threshold, self.threshold2, self.classes, self.classes2)
            qr_maksing_count = False
            boxes = []
            for ind, box in enumerate(docs["bbox"]):
                boxes.append(box)
                class_name = docs["class"][ind]

                if class_name in self.classes + self.classes2:
                    if not qr_maksing_count:

                        # QR Masking ------------------------------
                        image_np = np.array(preproc_image)
                        detections = self.detector.detect(image=image_np, is_bgr=True)

                        for detection in detections:
                            x1, y1, x2, y2 = map(int, detection['bbox_xyxy'])
                            draw = ImageDraw.Draw(preproc_image)
                            draw.rectangle((x1, y1, x2, y2), fill="white")
                        
                        qr_maksing_count = True
                        # -------------------------------------------

                    images_data[index]= (self.image_to_bytes(preproc_image), boxes)
                
        return images_data


    def predict(self, file_path, classes, classes2, threshold, threshold2, aadhar_scan=False):
        
        self.aadhar_scan = aadhar_scan
        self.classes = classes
        self.threshold = threshold
        self.classes2 = classes2
        self.threshold2 = threshold2

        all_extfiles = self.file_processor.convert_file_to_images(file_path)

        detected_data = []

        #pages = convert_from_path(pdf_file_path, **self.convert_params)
        for _, inner_content in all_extfiles.items():

            all_image_data = self.process_data(inner_content)
            detected_data.append(all_image_data)

        return detected_data


class JoblibDataManager:
    def __init__(self, default_extension=".pkl"):
        self.default_extension = default_extension

    def _prepare_path(self, directory, filename):
        """Ensure the directory exists and build full path with extension."""
        Path(directory).mkdir(parents=True, exist_ok=True)
        path = Path(directory) / filename
        
        if not path.suffix:
            path = path.with_suffix(self.default_extension)
        return path

    def save(self, data, filename, directory):
        """Save data to the specified directory and filename."""
        path = self._prepare_path(directory, filename)
        
        joblib.dump(data, path, compress=9)
        return path

    def load(self, filename, directory="."):
        """Load data from the specified directory and filename."""
        path = Path(directory) / filename
        if not path.suffix:
            path = path.with_suffix(self.default_extension)
        if not path.exists():
            return None
        return joblib.load(path)

