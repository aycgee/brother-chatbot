#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) sistemi
Brother dökümanları için soru-cevap chatbot'u
"""

import os
import chromadb
import ollama
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Tuple
from dataclasses import asdict
import json

from document_processor import DocumentProcessor, DocumentChunk
from config import Config

class BrotherRAGSystem:
    """Brother dökümanları için RAG sistemi"""
    
    # Fallback cevapları - AI çalışmazsa kullanılır
    FALLBACK_ANSWERS = {
        "kağıt sıkışması": """
🔧 **Brother Kağıt Sıkışması Çözümü:**

1. **Yazıcıyı kapatın** ve prizden çekin (güvenlik için)
2. **Ön kapağı tamamen açın** 
3. **Yeşil tutacaktan toner kartuşunu çıkarın**
4. **Sıkışan kağıdı her iki elinizle yavaşça çekin** 
5. **Kağıt yolunu iyice kontrol edin** - parça kalmasın
6. **Toner kartuşunu klik sesi gelene kadar yerleştirin**
7. **Kapağı kapatın** ve yazıcıyı tekrar açın
8. **Test yazdırın** - sorun çözüldü mü kontrol edin

⚠️ **Dikkat:** Kağıdı asla zorla çekmeyin, yırtırsa temizlenmesi zor!
        """,
        
        "toner": """
🖨️ **Toner Değişimi:**

1. **Ön kapağı açın**
2. **Yeşil tutucu** çekerek toner kartuşunu çıkarın
3. **Yeni toner kartuşu** ambalajını açın
4. **Koruyucu bantları** çıkarın
5. **5-6 kez hafifçe sallayın** (toner dağılması için)
6. **Kartuşu yerine** yerleştirin - 'klik' sesi duyulmalı
7. **Kapağı kapatın**

💡 **İpucu:** Eski toneri geri dönüşüm kutusuna atın.
        """,
        
        "kablosuz": """
📶 **Kablosuz Bağlantı Kurulumu:**

1. **Menu** tuşuna basın
2. **Network** → **WLAN** seçin  
3. **Setup Wizard** seçin
4. **WiFi ağınızı** listeden seçin
5. **Şifresini** girin
6. **OK** tuşuna basın
7. **Bağlantı testi** yapın

🔧 **Alternatif:** WPS varsa WPS butonuna basın.
        """,
        
        "sürücü": """
💿 **Sürücü Kurulumu:**

1. **Brother destek sitesi**ne gidin
2. **Yazıcı modelinizi** arayın  
3. **İşletim sisteminizi** seçin
4. **Tam sürücü paketini** indirin
5. **İndirilen dosyayı** çalıştırın
6. **Kurulum sihirbazını** takip edin
7. **USB bağlantısı** yapın (istendiğinde)

🌐 **Site:** support.brother.com
        """
    }
    
    def __init__(self, 
                 embedding_model: str = None,
                 llm_model: str = None,
                 collection_name: str = None):
        
        # Config'den değerleri al
        self.embedding_model_name = embedding_model or Config.EMBEDDING_MODEL
        self.llm_model = llm_model or Config.LLM_MODEL
        self.collection_name = collection_name or Config.COLLECTION_NAME
        
        # ChromaDB client oluştur
        self.chroma_client = chromadb.PersistentClient(path=Config.CHROMA_DB_PATH)
        
        # Embedding modeli yükle
        print("Embedding modeli yükleniyor...")
        self.embedding_model = SentenceTransformer(self.embedding_model_name)
        
        # Mevcut modelleri tespit et
        self.available_models = self.get_available_models()
        print(f"Mevcut modeller: {self.available_models}")
        
        # Collection oluştur veya mevcut olanı al - embedding fonksiyonu belirt
        try:
            self.collection = self.chroma_client.get_collection(
                self.collection_name,
                embedding_function=chromadb.utils.embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name=self.embedding_model_name
                )
            )
            print(f"Mevcut koleksiyon bulundu: {len(self.collection.get()['ids'])} döküman")
        except:
            self.collection = self.chroma_client.create_collection(
                self.collection_name,
                embedding_function=chromadb.utils.embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name=self.embedding_model_name
                )
            )
            print("Yeni koleksiyon oluşturuldu")
    
    def get_available_models(self):
        """Ollama'da mevcut modelleri listele"""
        try:
            models = ollama.list()
            # Ollama yeni versiyonu ListResponse objesi döndürür
            if hasattr(models, 'models') and isinstance(models.models, list):
                model_names = []
                for model in models.models:
                    if hasattr(model, 'model'):
                        model_names.append(model.model)
                    elif isinstance(model, dict) and 'name' in model:
                        model_names.append(model['name'])
                    elif isinstance(model, dict) and 'model' in model:
                        model_names.append(model['model'])
                    elif isinstance(model, str):
                        model_names.append(model)
                return model_names
            # Eski format desteği
            elif isinstance(models, dict) and 'models' in models and isinstance(models['models'], list):
                return [model.get('name', model.get('model', str(model))) for model in models['models']]
            else:
                print(f"⚠️ Ollama yanıt formatı beklenmedik: {type(models)}")
                return []
        except Exception as e:
            print(f"⚠️ Ollama bağlantı hatası: {e}")
            return []
    
    def check_ollama_health(self):
        """Ollama servisi sağlık kontrolü"""
        try:
            ollama.list()
            return True
        except Exception:
            return False
    
    def get_fallback_answer(self, question):
        """Soru için fallback cevap bul"""
        question_lower = question.lower()
        
        # Anahtar kelime eşleştirme
        for key, answer in self.FALLBACK_ANSWERS.items():
            if key in question_lower or any(word in question_lower for word in key.split()):
                return {
                    "answer": f"⚠️ **Offline Mod - Hazır Cevap:**\n\n{answer}",
                    "sources": [],
                    "context_used": False,
                    "fallback": True
                }
        
        # Genel fallback
        return {
            "answer": """
⚠️ **Sistem Geçici Olarak Çevrimdışı**

Üzgünüm, şu anda AI sisteminde teknik bir sorun yaşıyorum. 

📋 **Yaygın Sorunlar İçin:**
• Kağıt sıkışması
• Toner değişimi  
• Kablosuz bağlantı
• Sürücü kurulumu

Bu konularda soru sorarsanız hazır cevaplarımı verebilirim.

🔧 **Sistem Yöneticisi:** Lütfen Ollama servisini kontrol edin.
            """,
            "sources": [],
            "context_used": False,
            "fallback": True
        }
    
    def add_documents(self, chunks: List[DocumentChunk]):
        """Döküman chunks'larını vektör veritabanına ekler"""
        if not chunks:
            print("❌ Eklenecek döküman yok")
            return
        
        print(f"📚 {len(chunks)} chunk ekleniyor...")
        
        # Metinleri al
        texts = [chunk.text for chunk in chunks]
        
        # Embeddings oluştur
        print("🔄 Embeddings oluşturuluyor...")
        embeddings = self.embedding_model.encode(texts, show_progress_bar=True)
        
        # IDs, metadatas ve documents hazırla
        ids = [f"chunk_{i}_{chunk.source.split('/')[-1]}_{chunk.chunk_id}" 
               for i, chunk in enumerate(chunks)]
        
        metadatas = []
        for chunk in chunks:
            metadata = asdict(chunk)
            metadata.pop('text', None)
            metadata = {k: str(v) for k, v in metadata.items()}
            metadatas.append(metadata)
        
        # ChromaDB'ye ekle
        try:
            self.collection.add(
                embeddings=embeddings.tolist(),
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ {len(chunks)} chunk başarıyla eklendi")
        except Exception as e:
            print(f"❌ Embedding ekleme hatası: {e}")
    
    def search_relevant_documents(self, query: str, n_results: int = 5) -> List[Dict]:
        """Sorguya benzer dökümanları bulur"""
        # Türkçe-İngilizce eşleştirmeler - genişletilmiş
        search_terms = {
            "kağıt sıkışması": "paper jam stuck feeding problem jammed load",
            "toner": "toner cartridge ink replacement change install",
            "kablosuz": "wireless wifi network connection setup configure wlan",
            "kurulum": "installation setup configure install driver software",
            "tarayıcı": "scanner scan document image copy scanning setup install configure",
            "yazıcı": "printer printing device setup configure install",
            "hata": "error problem trouble issue fault malfunction",
            "kayıt": "registration register warranty support",
            "nasıl": "how to guide step instruction method procedure",
            "kurmak": "install installation setup configure setting connection",
            "bağlantı": "connection connect network cable usb wireless",
            "driver": "driver software program install download",
            "sürücü": "driver software program install download"
        }
        
        # Query'yi genişlet - daha akıllı eşleştirme
        expanded_query = query
        query_lower = query.lower()
        
        for tr_term, en_terms in search_terms.items():
            if tr_term in query_lower:
                expanded_query += f" {en_terms}"
        
        # "Tarayıcı kurulum" gibi kombinasyonlar için ekstra terimler
        if "tarayıcı" in query_lower and ("kurulum" in query_lower or "kur" in query_lower):
            expanded_query += " scanner installation setup driver software configure"
        
        print(f"🔍 Orijinal sorgu: '{query}'")
        print(f"🔍 Genişletilmiş sorgu: '{expanded_query}'")
        
        # ChromaDB'nin kendi embedding fonksiyonunu kullan
        results = self.collection.query(
            query_texts=[expanded_query],  # Text olarak gönder
            n_results=min(n_results * 2, 10),  # Daha fazla sonuç al
            include=['metadatas', 'documents', 'distances']
        )
        
        relevant_docs = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                distance = results['distances'][0][i] if 'distances' in results else 1.0
                
                # Daha geniş arama için threshold'u düşür
                if distance < 1.2:  # Daha geniş arama
                    relevant_docs.append({
                        'text': doc,
                        'metadata': results['metadatas'][0][i],
                        'distance': distance
                    })
        
        # En iyi sonuçları döndür
        relevant_docs = sorted(relevant_docs, key=lambda x: x['distance'])[:n_results]
        
        print(f"📊 {len(relevant_docs)} alakalı döküman bulundu (threshold < 1.2)")
        for i, doc in enumerate(relevant_docs):
            source = doc['metadata'].get('source', 'Bilinmeyen').split('/')[-1]
            print(f"  {i+1}. {source} - Distance: {doc['distance']:.3f}")
        
        return relevant_docs
    
    def generate_context(self, relevant_docs: List[Dict]) -> str:
        """Bulunan dökümanlardan context oluşturur"""
        if not relevant_docs:
            return "İlgili döküman bulunamadı."
        
        context_parts = []
        for i, doc in enumerate(relevant_docs, 1):
            source = doc['metadata'].get('source', 'Bilinmeyen kaynak')
            page = doc['metadata'].get('page', 'Bilinmeyen sayfa')
            
            context_parts.append(f"""
Kaynak {i}: {source.split('/')[-1]} (Sayfa {page})
{doc['text'][:500]}...
""")
        
        return "\n".join(context_parts)
    
    def create_prompt(self, user_question: str, context: str) -> str:
        """LLM için prompt oluşturur"""
        prompt = f"""Sen Brother yazıcı ve tarayıcı konularında uzman bir Türk teknik destek personelsin. Sadece Türkçe konuş ve cevap ver.

KAYNAK BİLGİLERİ:
{context}

KULLANICI SORUSU: {user_question}

KATÎ KURALLAR:
1. SADECE TÜRKÇE CEVAP VER - İngilizce kelime kullanma
2. Brother yazıcı sorunları için ADIM ADIM çözüm ver
3. Kaynak bilgilerden yararlanarak PRATIK talimatlar ver
4. Genel bilgi verme, SPESIFIK çözüm ver
5. "PDF'ye bakın" gibi yönlendirme yapma
6. Emojilerle (🔧⚠️✅) görsel destek ekle
7. Kısa, net, anlaşılır Türkçe kullan

CEVAP FORMATI:
🔧 **[Problem] Çözümü:**

1. **Adım 1** - açıklama
2. **Adım 2** - açıklama
...

⚠️ **Dikkat:** [uyarı]

TÜRKÇE CEVAP VER:"""
        return prompt
    
    def ask_question_with_fallback(self, question: str, models_to_try: list = None) -> Dict:
        """AI model fallback ile soru yanıtlama"""
        if models_to_try is None:
            # Önce gemma2:2b'yi dene, sonra diğerleri
            primary_model = "gemma2:2b" if "gemma2:2b" in self.available_models else self.llm_model
            models_to_try = [primary_model] + [m for m in self.available_models if m != primary_model]
        
        # Genel sohbet kontrolü
        general_greetings = ['merhaba', 'selam', 'hello', 'hi', 'nasılsın', 'naber', 'günaydın', 'iyi günler']
        general_questions = ['nasılsın', 'kimsin', 'kim', 'hangi model', 'ne yaparsın', 'neler yapabilirsin',
                           'adın ne', 'nesin', 'tanıt', 'hakkında', 'geliştiren', 'yapan', 'sen ne',
                           'özelliklerin', 'yeteneklerin', 'kapasiten', 'yapabileceğin']
        
        question_lower = question.lower()
        is_general = any(word in question_lower for word in general_greetings + general_questions)
        
        if is_general:
            # Genel sorular için döküman arama yapma
            if any(word in question_lower for word in ['merhaba', 'selam', 'hello', 'hi', 'günaydın']):
                answer = f"Merhaba, ben Brother Asistanıyım. Size nasıl yardımcı olabilirim?"
            else:
                answer = f"Ben Brother Assistant'ım. Brother yazıcı ve tarayıcıları için teknik destek sağlayan bir AI asistanıyım."
            
            return {
                "answer": answer,
                "sources": [],
                "context_used": False
            }
        
        # Teknik sorular için döküman ara
        relevant_docs = self.search_relevant_documents(question, n_results=5)
        
        if not relevant_docs:
            print("❌ Döküman bulunamadı, fallback cevap deneniyor...")
            return self.get_fallback_answer(question)
        
        # Context oluştur
        context = self.generate_context(relevant_docs)
        prompt = self.create_prompt(question, context)
        
        # Model'leri sırayla dene
        for model_name in models_to_try:
            try:
                print(f"🔄 {model_name} modeli deneniyor...")
                response = ollama.chat(
                    model=model_name,
                    messages=[
                        {'role': 'system', 'content': 'Sen Brother yazıcı uzmanısın. Sadece Türkçe konuş.'},
                        {'role': 'user', 'content': prompt}
                    ],
                    options={
                        'temperature': 0.1,  # Daha tutarlı Türkçe için düşük
                        'top_p': 0.7,
                        'top_k': 20,
                        'repeat_penalty': 1.3,
                        'num_predict': 300,  # Kısa net cevaplar
                        'num_ctx': 2048,     # Context window
                        'stop': ['English:', 'In English', '[EN]']  # İngilizce durdur
                    }
                )
                
                answer = response['message']['content']
                
                # Kaynak bilgileri
                sources = []
                for doc in relevant_docs:
                    source_info = {
                        'file': doc['metadata'].get('source', '').split('/')[-1],
                        'page': doc['metadata'].get('page', ''),
                        'relevance': f"{(1 - doc['distance']):.2f}" if doc['distance'] else "N/A"
                    }
                    sources.append(source_info)
                
                success_msg = f"✅ {model_name} modeli başarılı"
                if model_name != self.llm_model:
                    success_msg += " (fallback model)"
                print(success_msg)
                
                return {
                    "answer": answer,
                    "sources": sources,
                    "context_used": True,
                    "model_used": model_name
                }
                
            except Exception as e:
                print(f"❌ {model_name} model hatası: {e}")
                continue
        
        # Hiçbir model çalışmazsa fallback cevap
        print("❌ Tüm AI modelleri başarısız, offline moda geçiliyor...")
        return self.get_fallback_answer(question)
    
    def ask_question(self, question: str) -> Dict:
        """Kullanıcı sorusunu yanıtlar - error recovery ile"""
        
        # Ollama sağlık kontrolü
        if not self.check_ollama_health():
            print("❌ Ollama servisi çalışmıyor, offline moda geçiliyor...")
            return self.get_fallback_answer(question)
        
        # Fallback ile soru sor
        return self.ask_question_with_fallback(question)
    
    def get_collection_stats(self) -> Dict:
        """Koleksiyon istatistikleri"""
        try:
            data = self.collection.get()
            return {
                "total_chunks": len(data['ids']),
                "unique_sources": len(set([meta.get('source', '') for meta in data['metadatas']])),
                "collection_name": self.collection_name
            }
        except Exception as e:
            return {"error": str(e)}

# Test fonksiyonu
if __name__ == "__main__":
    # RAG sistemini başlat
    rag = BrotherRAGSystem()
    
    # Döküman işleyicisi
    processor = DocumentProcessor()
    
    # data/ klasöründeki PDF'leri işle
    data_dir = "./data"
    if os.path.exists(data_dir):
        chunks = processor.process_directory(data_dir)
        if chunks:
            rag.add_documents(chunks)
            
            # Test soruları
            test_questions = [
                "Brother yazıcımda kağıt sıkışması nasıl giderilir?",
                "Toner nasıl değiştirilir?",
                "Kablosuz bağlantı nasıl kurulur?"
            ]
            
            for question in test_questions:
                print(f"\n❓ SORU: {question}")
                print("-" * 50)
                result = rag.ask_question(question)
                print(f"💬 CEVAP: {result['answer']}")
                print(f"📚 KAYNAKLAR: {result['sources']}")
        else:
            print("❌ PDF işlenemedi")
    else:
        print(f"📁 {data_dir} klasörü bulunamadı")
