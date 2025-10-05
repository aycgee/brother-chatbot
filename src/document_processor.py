#!/usr/bin/env python3
"""
Brother dökümanlarını işleyen modül
PDF'leri okur, temizler ve parçalara böler
"""

import os
import re
from typing import List, Dict
import PyPDF2
import pdfplumber
from pathlib import Path
from dataclasses import dataclass

try:
    from config import Config
except ImportError:
    Config = None

@dataclass
class DocumentChunk:
    """Döküman parçası için veri yapısı"""
    text: str
    source: str
    page: int
    chunk_id: int
    metadata: Dict

class DocumentProcessor:
    """PDF dökümanlarını işler ve parçalar"""
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        # Config'den değerleri al, yoksa default kullan
        if Config:
            self.chunk_size = chunk_size or Config.CHUNK_SIZE
            self.chunk_overlap = chunk_overlap or Config.CHUNK_OVERLAP
        else:
            self.chunk_size = chunk_size or 500
            self.chunk_overlap = chunk_overlap or 100
    
    def load_pdf_with_pdfplumber(self, pdf_path: str) -> str:
        """pdfplumber kullanarak PDF'yi okur (daha iyi tablo ve format desteği)"""
        text_content = ""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # Metin çıkar
                    page_text = page.extract_text()
                    if page_text:
                        # Sayfa bilgisi ekle
                        text_content += f"\n--- Sayfa {page_num} ---\n"
                        text_content += page_text
                        
                    # Tabloları da çıkar
                    tables = page.extract_tables()
                    if tables:
                        for table in tables:
                            text_content += "\n[TABLO]\n"
                            for row in table:
                                if row:
                                    text_content += " | ".join([cell or "" for cell in row]) + "\n"
                            text_content += "[/TABLO]\n"
                        
        except Exception as e:
            print(f"pdfplumber ile okuma hatası: {e}")
            # Fallback: PyPDF2 kullan
            return self.load_pdf_with_pypdf2(pdf_path)
            
        return text_content
    
    def load_pdf_with_pypdf2(self, pdf_path: str) -> str:
        """PyPDF2 kullanarak PDF'yi okur (fallback)"""
        text_content = ""
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        # Encoding sorunlarını çözmeye çalış
                        try:
                            # Latin-1'den UTF-8'e dönüştür
                            if isinstance(page_text, str):
                                page_text = page_text.encode('latin-1').decode('utf-8', errors='ignore')
                        except (UnicodeEncodeError, UnicodeDecodeError):
                            # Encoding dönüştürme başarısızsa, mevcut metni kullan
                            pass
                        
                        text_content += f"\n--- Sayfa {page_num} ---\n"
                        text_content += page_text
                        
        except Exception as e:
            print(f"PyPDF2 ile okuma hatası: {e}")
            return ""
            
        return text_content
    
    def clean_text(self, text: str) -> str:
        """Metni temizler ve formatlar"""
        if not text:
            return ""
        
        # Türkçe karakter düzeltmeleri
        char_fixes = {
            'Ã¼': 'ü', 'Ã¤': 'ä', 'Ã¶': 'ö', 'Ã§': 'ç', 'Ä±': 'ı', 'ÄŸ': 'ğ', 'Åž': 'ş',
            'Ã‡': 'Ç', 'Ãœ': 'Ü', 'Ã–': 'Ö', 'Ä°': 'İ', 'Äž': 'Ğ', 'ÅŸ': 'ş', 'Å': 'Ş',
            '\ufffd': '', '?': '', # Bozuk karakterleri temizle
            'â€™': "'", 'â€œ': '"', 'â€': '"',  # İngilizce tırnak işaretleri
        }
        
        # Karakter düzeltmelerini uygula
        for wrong, correct in char_fixes.items():
            text = text.replace(wrong, correct)
            
        # Fazla boşlukları temizle
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        # Özel karakterleri düzelt
        text = text.replace('', "'")
        text = text.replace('', "'")
        text = text.replace('"', '"')
        text = text.replace('"', '"')
        
        # Satır başlarındaki gereksiz boşlukları temizle
        lines = text.split('\n')
        cleaned_lines = [line.strip() for line in lines]
        text = '\n'.join(cleaned_lines)
        
        return text.strip()
    
    def split_text_into_chunks(self, text: str, source: str) -> List[DocumentChunk]:
        """Metni overlapping chunks'lara böler"""
        if not text:
            return []
            
        chunks = []
        words = text.split()
        
        if len(words) <= self.chunk_size:
            # Metin zaten küçükse tek chunk yap
            chunk = DocumentChunk(
                text=text,
                source=source,
                page=1,
                chunk_id=0,
                metadata={"word_count": len(words)}
            )
            chunks.append(chunk)
            return chunks
        
        # Sliding window ile chunks oluştur
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            # Sayfa numarasını metinden çıkarmaya çalış
            page_match = re.search(r'--- Sayfa (\d+) ---', chunk_text)
            page_num = int(page_match.group(1)) if page_match else 1
            
            chunk = DocumentChunk(
                text=chunk_text,
                source=source,
                page=page_num,
                chunk_id=len(chunks),
                metadata={
                    "word_count": len(chunk_words),
                    "start_word": i,
                    "end_word": min(i + self.chunk_size, len(words))
                }
            )
            chunks.append(chunk)
            
            # Son chunk'a ulaştıysak dur
            if i + self.chunk_size >= len(words):
                break
                
        return chunks
    
    def process_pdf(self, pdf_path: str) -> List[DocumentChunk]:
        """PDF'yi işler ve chunks döndürür"""
        print(f"📄 İşleniyor: {pdf_path}")
        
        # PDF'yi oku
        text = self.load_pdf_with_pdfplumber(pdf_path)
        
        if not text:
            print(f"❌ PDF okunamadı: {pdf_path}")
            return []
        
        # Metni temizle
        cleaned_text = self.clean_text(text)
        
        # Chunks'lara böl
        chunks = self.split_text_into_chunks(cleaned_text, pdf_path)
        
        print(f"✅ {len(chunks)} chunk oluşturuldu ({len(cleaned_text)} karakter)")
        
        return chunks
    
    def process_directory(self, directory_path: str) -> List[DocumentChunk]:
        """Klasördeki tüm PDF'leri işler"""
        directory = Path(directory_path)
        all_chunks = []
        
        pdf_files = list(directory.glob("*.pdf"))
        
        if not pdf_files:
            print(f"❌ {directory_path} klasöründe PDF bulunamadı")
            return []
        
        print(f"📂 {len(pdf_files)} PDF dosyası bulundu")
        
        for pdf_file in pdf_files:
            chunks = self.process_pdf(str(pdf_file))
            all_chunks.extend(chunks)
        
        print(f"🎯 Toplam {len(all_chunks)} chunk işlendi")
        return all_chunks

# Test fonksiyonu
if __name__ == "__main__":
    processor = DocumentProcessor()
    
    # Test için örnek PDF'ler varsa
    data_dir = "./data"
    if os.path.exists(data_dir):
        chunks = processor.process_directory(data_dir)
        
        if chunks:
            print(f"\n📊 İşleme Sonuçları:")
            print(f"Toplam chunk: {len(chunks)}")
            print(f"İlk chunk örneği:")
            print("-" * 50)
            print(chunks[0].text[:300] + "...")
        else:
            print("❌ Hiç chunk oluşturulamadı")
    else:
        print(f"📁 {data_dir} klasörü bulunamadı")
        print("Brother PDF'lerini data/ klasörüne koyun")
