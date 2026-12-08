# backend/pdf_processor.py
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter


class PDFProcessor:
    def __init__(self, chunk_size=1000, chunk_overlap=100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def load_pages(self, file):
        reader = PdfReader(file)
        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append((page_number, text))
        return pages

    def split_text(self, text):
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        return splitter.split_text(text)

    def process_pdf(self, file):
        chunks = []
        for page_number, text in self.load_pages(file):
            for piece in self.split_text(text):
                chunks.append({"text": piece, "page": page_number})
        return chunks