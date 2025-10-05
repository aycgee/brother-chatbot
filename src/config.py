#!/usr/bin/env python3
"""
Brother Assistant Configuration Manager
Environment variables ve default ayarları yönetir
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

class Config:
    """Konfigürasyon ayarları"""
    
    # === Model Ayarları ===
    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL", 
        "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    )
    
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemma2:2b")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "brother_docs")
    
    # === Chunk Ayarları ===
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))
    
    # === Streamlit Ayarları ===
    STREAMLIT_PORT: int = int(os.getenv("STREAMLIT_PORT", "8501"))
    STREAMLIT_HOST: str = os.getenv("STREAMLIT_HOST", "localhost")
    
    # === ChromaDB Ayarları ===
    CHROMA_DB_PATH: str = os.getenv("CHROMA_DB_PATH", "./embeddings")
    
    # === Dosya Yolları ===
    DATA_DIR: str = os.getenv("DATA_DIR", "./data")
    MODELS_DIR: str = os.getenv("MODELS_DIR", "./models")
    
    # === Debug Ayarları ===
    DEBUG_MODE: bool = os.getenv("DEBUG_MODE", "False").lower() == "true"
    VERBOSE_LOGGING: bool = os.getenv("VERBOSE_LOGGING", "False").lower() == "true"
    
    # === Ollama Ayarları ===
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "30"))
    
    # === UI Ayarları ===
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", "200"))  # MB
    SUPPORTED_FORMATS: list = os.getenv("SUPPORTED_FORMATS", "pdf").split(",")
    DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "tr")
    
    @classmethod
    def create_directories(cls):
        """Gerekli klasörleri oluşturur"""
        directories = [cls.DATA_DIR, cls.MODELS_DIR, cls.CHROMA_DB_PATH]
        
        for directory in directories:
            Path(directory).mkdir(exist_ok=True, parents=True)
            
        print(f"✅ Klasörler oluşturuldu: {', '.join(directories)}")
    
    @classmethod
    def validate_config(cls) -> dict:
        """Konfigürasyonu doğrular ve rapor döndürür"""
        issues = []
        
        # Model kontrolü
        if not cls.LLM_MODEL:
            issues.append("LLM_MODEL boş olamaz")
            
        if not cls.EMBEDDING_MODEL:
            issues.append("EMBEDDING_MODEL boş olamaz")
        
        # Chunk ayarları
        if cls.CHUNK_SIZE <= 0:
            issues.append("CHUNK_SIZE pozitif olmalı")
            
        if cls.CHUNK_OVERLAP >= cls.CHUNK_SIZE:
            issues.append("CHUNK_OVERLAP, CHUNK_SIZE'dan küçük olmalı")
        
        # Port kontrolü
        if not (1024 <= cls.STREAMLIT_PORT <= 65535):
            issues.append("STREAMLIT_PORT 1024-65535 arası olmalı")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    @classmethod
    def print_config(cls):
        """Mevcut konfigürasyonu yazdırır"""
        print("🔧 Brother Assistant Konfigürasyonu:")
        print("-" * 40)
        print(f"📝 LLM Model: {cls.LLM_MODEL}")
        print(f"🔤 Embedding Model: {cls.EMBEDDING_MODEL.split('/')[-1]}")
        print(f"📊 Chunk Size: {cls.CHUNK_SIZE}")
        print(f"🔄 Chunk Overlap: {cls.CHUNK_OVERLAP}")
        print(f"🌐 Streamlit: {cls.STREAMLIT_HOST}:{cls.STREAMLIT_PORT}")
        print(f"💾 ChromaDB Path: {cls.CHROMA_DB_PATH}")
        print(f"📁 Data Directory: {cls.DATA_DIR}")
        print(f"🐛 Debug Mode: {cls.DEBUG_MODE}")
        print("-" * 40)

# Test fonksiyonu
if __name__ == "__main__":
    config = Config()
    
    # Konfigürasyonu göster
    config.print_config()
    
    # Doğrula
    validation = config.validate_config()
    if validation["valid"]:
        print("✅ Konfigürasyon geçerli")
    else:
        print("❌ Konfigürasyon sorunları:")
        for issue in validation["issues"]:
            print(f"  - {issue}")
    
    # Klasörleri oluştur
    config.create_directories()