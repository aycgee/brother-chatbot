#!/usr/bin/env python3
"""
Brother Chatbot - Ana uygulama
Streamlit web arayüzü ile RAG sistemi
"""

import streamlit as st
import os
from pathlib import Path
import sys
import random

# src klasörünü Python path'e ekle
sys.path.append('src')

from document_processor import DocumentProcessor
from rag_system import BrotherRAGSystem

# Streamlit sayfa konfigürasyonu
st.set_page_config(
    page_title="Brother Assistant",
    page_icon="🖨️",
    layout="wide"
)

@st.cache_resource
def initialize_rag_system():
    """RAG sistemini başlatır (cache'lenir)"""
    try:
        rag = BrotherRAGSystem()
        
        # Data klasöründeki mevcut PDF'leri otomatik yükle
        auto_load_documents(rag)
        
        return rag
    except Exception as e:
        st.error(f"RAG sistemi başlatılamadı: {e}")
        return None

@st.cache_resource
def initialize_document_processor():
    """Döküman işleyiciyi başlatır"""
    return DocumentProcessor()

def reset_system():
    """Sistemi sıfırla - embeddings'leri sil"""
    st.header("🔄 Sistemi Sıfırla")
    st.warning("⚠️ Bu işlem mevcut tüm döküman indekslerini silecek ve sistemi yeniden başlatacak.")
    
    if st.button("🗑️ Embeddings'leri Sil ve Yeniden Başlat", type="primary"):
        import shutil
        import os
        
        try:
            # Embeddings klasörünü sil
            embeddings_path = Path("embeddings")
            if embeddings_path.exists():
                shutil.rmtree(embeddings_path)
                st.success("✅ Embeddings silindi!")
            
            # Cache'i temizle
            st.cache_resource.clear()
            st.success("✅ Cache temizlendi!")
            
            # Uygulama yeniden başlatılacak
            st.info("🔄 Sayfayı yenileyin veya uygulamayı yeniden başlatın.")
            
        except Exception as e:
            st.error(f"❌ Hata: {e}")

def auto_load_documents(rag_system):
    """Data klasöründeki PDF dosyalarını otomatik yükler"""
    data_dir = Path("data")
    if not data_dir.exists():
        print("❌ Data klasörü bulunamadı")
        return
    
    # Mevcut chunk sayısını kontrol et
    stats = rag_system.get_collection_stats()
    current_chunks = stats.get('total_chunks', 0)
    print(f"📊 Mevcut chunk sayısı: {current_chunks}")
    
    if current_chunks > 0:
        print("✅ Dökümanlar zaten yüklenmiş")
        return
    
    # PDF dosyalarını bul
    pdf_files = list(data_dir.glob("*.pdf"))
    print(f"📁 Bulunan PDF dosyaları: {[f.name for f in pdf_files]}")
    
    if not pdf_files:
        print("❌ Hiç PDF dosyası bulunamadı")
        return
    
    print(f"🔄 {len(pdf_files)} PDF dosyası otomatik yükleniyor...")
    
    processor = DocumentProcessor()
    all_chunks = []
    
    for pdf_file in pdf_files:
        try:
            print(f"🔄 {pdf_file.name} işleniyor...")
            chunks = processor.process_pdf(str(pdf_file))
            all_chunks.extend(chunks)
            print(f"✅ {pdf_file.name} işlendi: {len(chunks)} chunk")
        except Exception as e:
            print(f"❌ {pdf_file.name} işlenemedi: {e}")
    
    if all_chunks:
        print(f"💾 {len(all_chunks)} chunk RAG sistemine ekleniyor...")
        rag_system.add_documents(all_chunks)
        print(f"🎯 Toplam {len(all_chunks)} döküman parçası yüklendi!")
        
        # Doğrula
        final_stats = rag_system.get_collection_stats()
        print(f"📊 Final chunk sayısı: {final_stats.get('total_chunks', 0)}")
    else:
        print("❌ Hiç döküman işlenemedi")

def upload_and_process_files():
    """Dosya yükleme ve işleme arayüzü"""
    st.header("📄 Döküman Yükleme")
    
    # Dosya yükleme
    uploaded_files = st.file_uploader(
        "Brother PDF dökümanlarını yükleyin:",
        type=['pdf'],
        accept_multiple_files=True,
        help="Kullanım kılavuzları, teknik dökümanlar vb."
    )
    
    if uploaded_files:
        # data klasörünü oluştur
        data_dir = Path("data")
        data_dir.mkdir(exist_ok=True)
        
        # Dosyaları kaydet
        saved_files = []
        for uploaded_file in uploaded_files:
            file_path = data_dir / uploaded_file.name
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            saved_files.append(str(file_path))
            
        st.success(f"✅ {len(saved_files)} dosya kaydedildi")
        
        # İşleme butonu
        if st.button("🔄 Dökümanları İşle", type="primary"):
            with st.spinner("Dökümanlar işleniyor..."):
                processor = initialize_document_processor()
                rag = initialize_rag_system()
                
                if processor and rag:
                    # Tüm chunks'ları işle
                    all_chunks = []
                    for file_path in saved_files:
                        chunks = processor.process_pdf(file_path)
                        all_chunks.extend(chunks)
                    
                    if all_chunks:
                        # RAG sistemine ekle
                        rag.add_documents(all_chunks)
                        st.success(f"🎯 {len(all_chunks)} döküman parçası işlendi!")
                        
                        # İstatistikler
                        stats = rag.get_collection_stats()
                        st.info(f"📊 Toplam chunk: {stats.get('total_chunks', 0)}")
                    else:
                        st.error("❌ Hiç döküman işlenemedi")

def chat_interface():
    """Chat arayüzü"""
    st.header("💬 Brother Assistant")
    
    rag = initialize_rag_system()
    if not rag:
        st.error("RAG sistemi başlatılamadı")
        return
    
    # Koleksiyon durumu
    stats = rag.get_collection_stats()
    if stats.get('total_chunks', 0) == 0:
        st.warning("⚠️ Henüz döküman yüklenmemiş. Önce dökümanları yükleyip işleyin.")
        return
    
    st.success(f"📚 {stats.get('total_chunks', 0)} döküman parçası hazır")
    
    # Akıllı Soru Önerileri
    st.markdown("### 💡 Akıllı Soru Önerileri")
    
    # Dinamik soru önerileri
    suggested_questions = [
        "Brother yazıcımda kağıt sıkışması var, nasıl giderebilirim?",
        "Toner nasıl değiştirilir, adım adım anlat",
        "Kablosuz bağlantı nasıl kurulur?",
        "Tarayıcı çalışmıyor, sorun ne olabilir?",
        "Sürücü kurulumu nasıl yapılır?",
        "Baskı kalitesi kötü, nasıl düzeltirim?",
        "Brother yazıcım kağıdı almıyor, çözüm?",
        "Çift taraflı baskı nasıl yapılır?"
    ]
    
    # Rastgele 4 soru seç
    if "current_suggestions" not in st.session_state:
        st.session_state.current_suggestions = random.sample(suggested_questions, 4)
    
    # Yenile butonu
    if st.button("🔄 Yeni Öneriler", type="secondary"):
        st.session_state.current_suggestions = random.sample(suggested_questions, 4)
        st.rerun()
    
    # Hızlı Soru Butonları
    st.markdown("### 🔥 Önerilen Sorular")
    col1, col2, col3, col4 = st.columns(4)
    
    # Dinamik soru butonları
    quick_question = None
    
    # Her kolona bir önerilen soru
    columns = [col1, col2, col3, col4]
    for i, col in enumerate(columns):
        with col:
            # Soru metnini kısalt (buton için)
            short_text = st.session_state.current_suggestions[i][:30] + "..."
            button_emoji = ["📄", "🖨️", "📶", "🔧"][i]
            
            if st.button(f"{button_emoji} {short_text}", 
                        use_container_width=True,
                        help=st.session_state.current_suggestions[i]):  # Tam metin tooltip'te
                quick_question = st.session_state.current_suggestions[i]
    
    # Chat geçmişi
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Merhaba! Brother yazıcı ve tarayıcılarınızla ilgili sorularınızı yanıtlamaya hazırım. Size nasıl yardımcı olabilirim?"}
        ]
    
    # Geçmiş mesajları göster
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Hızlı soru işleme
    if quick_question:
        prompt = quick_question
        # Kullanıcı mesajını ekle
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Assistant yanıtı
        with st.chat_message("assistant"):
            with st.spinner("Yanıt hazırlanıyor..."):
                result = rag.ask_question(prompt)
                
                # Yanıtı göster
                st.markdown(result["answer"])
                
                # Fallback durumu göster
                if result.get("fallback", False):
                    st.info("ℹ️ Bu yanıt offline modda hazır cevaplardan verildi")
                elif result.get("model_used") and result["model_used"] != rag.llm_model:
                    st.warning(f"⚠️ Bu yanıt {result['model_used']} modeli ile verildi (yedek model)")
                
                # Kaynakları sadece geçerli bilgi varsa göster
                if result["sources"] and result.get("context_used", True):
                    st.markdown("**📚 Kaynaklar:**")
                    for source in result["sources"]:
                        st.markdown(f"- {source['file']} (Sayfa {source['page']})")
                    
                # Session'a ekle
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": result["answer"]
                })
        st.rerun()  # Sayfayı yenile
    
    # Yeni mesaj girişi
    elif prompt := st.chat_input("Sorunuzu yazın..."):
        # Kullanıcı mesajını ekle
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Assistant yanıtı
        with st.chat_message("assistant"):
            with st.spinner("Yanıt hazırlanıyor..."):
                result = rag.ask_question(prompt)
                
                # Yanıtı göster
                st.markdown(result["answer"])
                
                # Fallback durumu göster
                if result.get("fallback", False):
                    st.info("ℹ️ Bu yanıt offline modda hazır cevaplardan verildi")
                elif result.get("model_used") and result["model_used"] != rag.llm_model:
                    st.warning(f"⚠️ Bu yanıt {result['model_used']} modeli ile verildi (yedek model)")
                
                # Kaynakları sadece geçerli bilgi varsa göster
                if result["sources"] and result.get("context_used", True):
                    st.markdown("**📚 Kaynaklar:**")
                    for source in result["sources"]:
                        st.markdown(f"- {source['file']} (Sayfa {source['page']})")
                    
                # Session'a ekle
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": result["answer"]
                })

def main():
    """Ana uygulama"""
    st.title("🖨️ Brother Assistant")
    st.markdown("Brother yazıcı ve tarayıcıları için AI destekli yardım sistemi")
    
    # Tema bilgisini al (sidebar'dan önce)
    theme_for_footer = "🌟 Varsayılan"  # Default değer
    
    # Footer için dinamik CSS
    footer_bg_color = "#f0f2f6"
    footer_text_color = "#262730" 
    footer_border_color = "#e0e0e0"
    
    st.markdown(f"""
    <style>
    .footer {{
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: {footer_bg_color};
        color: {footer_text_color};
        text-align: center;
        padding: 10px 0;
        font-size: 12px;
        border-top: 1px solid {footer_border_color};
        z-index: 999;
    }}
    </style>
    <div class="footer">
        👨‍💻 Fatma ÜZEL ve Aycan GENÇ tarafından geliştirilmiştir
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar menü
    with st.sidebar:
        st.header("🛠️ Kontrol Paneli")
        
        # İstatistik Paneli
        st.subheader("📊 Sistem İstatistikleri")
        rag = initialize_rag_system()
        
        if rag:
            stats = rag.get_collection_stats()
            
            # Temel metrikler
            col1, col2 = st.columns(2)
            with col1:
                st.metric("📚 Döküman Parçası", stats.get('total_chunks', 0))
            with col2:
                st.metric("📄 Kaynak Dosya", stats.get('unique_sources', 0))
            
            # Session istatistikleri
            if "messages" in st.session_state:
                total_questions = (len(st.session_state.messages) - 1) // 2  # İlk mesaj greeting
                st.metric("❓ Toplam Soru", max(0, total_questions))
            
            # Sistem durumu
            st.metric("🟢 Sistem Durumu", "Aktif")
            
            # Kullanılan model bilgileri
            st.markdown("---")
            st.markdown("**🤖 Aktif Modeller:**")
            st.write("• LLM: gemma2:2b")
            st.write("• Embedding: multilingual-mpnet")
            
        else:
            st.error("❌ Sistem bağlantı sorunu")
        
        # Tema Seçici
        st.markdown("---")
        st.subheader("🎨 Tema Seçimi")
        theme = st.selectbox(
            "Renk Teması:",
            ["🌟 Varsayılan", "🌙 Koyu Mod", "🌿 Doğa", "🔥 Ateş"]
        )
        
        # Tema CSS'i uygula
        if theme == "🌙 Koyu Mod":
            st.markdown("""
            <style>
            /* ROOT - Tüm sayfayı koyu yap */
            html, body, [data-testid="stAppViewContainer"] {
                background-color: #0e1117 !important;
                color: #fafafa !important;
            }
            
            /* Ana arka plan ve yazı rengi - tüm container'lar */
            .stApp, [data-testid="stApp"], .main, [data-testid="stMain"] {
                background-color: #0e1117 !important;
                color: #fafafa !important;
            }
            
            /* Header/Toolbar */
            .stAppHeader, [data-testid="stHeader"] {
                background-color: #1c1c1c !important;
                border-bottom: 1px solid #3a3a3a !important;
            }
            
            /* Sidebar - tüm varyantlar */
            .stSidebar, [data-testid="stSidebar"], .css-1d391kg, .stSidebar > div {
                background-color: #1c1c1c !important;
                border-right: 1px solid #3a3a3a !important;
            }
            
            /* Sidebar yazıları */
            .stSidebar *, .stSidebar .stMarkdown, .stSidebar .stSelectbox label, .stSidebar h1, .stSidebar h2, .stSidebar h3 {
                color: #fafafa !important;
            }
            
            /* Ana içerik alanı - tüm container'lar */
            .main .block-container, [data-testid="block-container"], .main, [data-testid="stMainBlockContainer"] {
                background-color: #0e1117 !important;
                color: #fafafa !important;
            }
            
            /* Tüm başlıklar ve yazılar */
            .stApp *, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, 
            .stApp p, .stApp div, .stApp span, .stApp label {
                color: #fafafa !important;
            }
            
            /* Selectbox - tüm durumlar */
            .stSelectbox > div > div, .stSelectbox, [data-testid="stSelectbox"] {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            /* Selectbox dropdown */
            .stSelectbox ul, .stSelectbox li {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
            }
            
            /* Butonlar - Genel */
            .stButton > button {
                background-color: #3a3a3a !important;
                color: #fafafa !important;
                border: 1px solid #555555 !important;
            }
            
            .stButton > button:hover {
                background-color: #4a4a4a !important;
                border: 1px solid #666666 !important;
                color: #ffffff !important;
            }
            
            /* Önerilen soru butonları - varsayılan koyu arka plan */
            .stButton > button[kind="secondary"] {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            .stButton > button[kind="secondary"]:hover {
                background-color: #3a3a3a !important;
                color: #ffffff !important;
                border: 1px solid #555555 !important;
            }
            
            /* Tüm buton metinleri beyaz olsun - daha güçlü seçiciler */
            .stButton button, .stButton button * {
                color: #fafafa !important;
                background-color: inherit !important;
            }
            
            /* Buton içindeki tüm elementler */
            .stButton button div, .stButton button span, .stButton button p, .stButton button [data-testid] {
                color: #fafafa !important;
            }
            
            /* Columns içindeki butonlar */
            .css-1r6slb0 .stButton > button, .css-12oz5g7 .stButton > button {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            .css-1r6slb0 .stButton > button:hover, .css-12oz5g7 .stButton > button:hover {
                background-color: #3a3a3a !important;
                color: #ffffff !important;
            }
            
            /* Chat mesajları */
            .stChatMessage {
                background-color: #262730 !important;
                border: 1px solid #3a3a3a !important;
            }
            
            /* Chat input - Kapsamlı koyu tema */
            
            /* Ana chat input container */
            .stChatInput {
                background-color: #2d2d2d !important;
                border: 1px solid #4a4a4a !important;
                border-radius: 8px !important;
            }
            
            /* Chat input tüm div yapıları */
            .stChatInput > div, .stChatInput > div > div, 
            .stChatInput > div > div > div, .stChatInput > div > div > div > div {
                background-color: #2d2d2d !important;
                border: none !important;
            }
            
            /* Textarea - asıl input alanı */
            .stChatInput textarea, .stChatInput input,
            textarea[data-testid="stChatInputSubmitButton"], 
            textarea[aria-label*="Chat"] {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
                border-radius: 6px !important;
            }
            
            /* Placeholder text */
            .stChatInput textarea::placeholder, .stChatInput input::placeholder {
                color: #a0a0a0 !important;
                opacity: 1 !important;
            }
            
            /* Focus durumu */
            .stChatInput textarea:focus, .stChatInput input:focus {
                background-color: #2d2d2d !important;
                color: #ffffff !important;
                border: 2px solid #5a5a5a !important;
                outline: none !important;
                box-shadow: 0 0 5px rgba(90, 90, 90, 0.3) !important;
            }
            
            /* Chat input submit button */
            .stChatInput button, .stChatInput [data-testid="stChatInputSubmitButton"] {
                background-color: #3a3a3a !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            .stChatInput button:hover {
                background-color: #4a4a4a !important;
                color: #ffffff !important;
            }
            
            /* Chat input alanının tamamı */
            [data-testid="stChatInput"], [data-testid="stChatInput"] > div {
                background-color: #2d2d2d !important;
            }
            
            /* Chat input bottom fixed container */
            [data-testid="stBottom"] {
                background-color: #0e1117 !important;
                border-top: 1px solid #3a3a3a !important;
            }
            
            /* Metrik kutucuklar */
            .css-1r6slb0, .css-12oz5g7 {
                background-color: #2d2d2d !important;
                border: 1px solid #4a4a4a !important;
            }
            
            .css-1r6slb0 .css-50ug3q, .css-12oz5g7 .css-50ug3q {
                color: #fafafa !important;
            }
            
            /* Success/Warning/Error boxes */
            .stSuccess {
                background-color: #1e4d3e !important;
                color: #4ade80 !important;
                border: 1px solid #16a34a !important;
            }
            
            .stWarning {
                background-color: #4a3e1e !important;
                color: #facc15 !important;
                border: 1px solid #eab308 !important;
            }
            
            .stError {
                background-color: #4a1e1e !important;
                color: #f87171 !important;
                border: 1px solid #dc2626 !important;
            }
            
            /* Spinner */
            .stSpinner > div {
                border-top-color: #fafafa !important;
            }
            
            /* Markdown content */
            .stMarkdown {
                color: #fafafa !important;
            }
            
            /* Expander */
            .streamlit-expanderHeader {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
            }
            
            /* Column içindeki yazılar */
            .css-1kyxreq, .css-12oz5g7, .css-1r6slb0 {
                background-color: transparent !important;
            }
            
            /* Sütun layoutları için ek buton stilleri */
            div[data-testid="column"] .stButton > button {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            div[data-testid="column"] .stButton > button:hover {
                background-color: #3a3a3a !important;
                color: #ffffff !important;
                border: 1px solid #555555 !important;
            }
            
            /* Önerilen sorular başlığı */
            .stMarkdown h3 {
                color: #fafafa !important;
            }
            
            /* Tüm paragraf ve div yazıları */
            .stApp p, .stApp div[data-testid="stMarkdownContainer"] {
                color: #fafafa !important;
            }
            
            /* Chat input textarea özel stil - tüm varyantlar */
            textarea[data-testid="stChatInput"], 
            textarea[placeholder="Chat with Assistant"], 
            textarea[placeholder*="Soru"], 
            textarea[placeholder*="yazın"] {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
                border-radius: 6px !important;
            }
            
            textarea[data-testid="stChatInput"]::placeholder,
            textarea[placeholder="Chat with Assistant"]::placeholder,
            textarea[placeholder*="Soru"]::placeholder,
            textarea[placeholder*="yazın"]::placeholder {
                color: #a0a0a0 !important;
                opacity: 1 !important;
            }
            
            /* Chat input typing durumu */
            textarea[data-testid="stChatInput"]:focus,
            textarea[placeholder*="Soru"]:focus {
                background-color: #2d2d2d !important;
                color: #ffffff !important;
                border: 2px solid #5a5a5a !important;
                outline: none !important;
                box-shadow: 0 0 8px rgba(90, 90, 90, 0.4) !important;
            }
            
            /* Footer - Geliştirici bilgileri koyu tema */
            .footer {
                background-color: #1a1a1a !important;
                color: #e0e0e0 !important;
                border-top: 1px solid #3a3a3a !important;
            }
            
            /* Footer içindeki emoji ve yazılar */
            .footer * {
                color: #e0e0e0 !important;
            }
            
            /* Footer text hover efekti */
            .footer:hover {
                color: #ffffff !important;
            }
            
            /* HTML'de tanımlı footer class'ı için güçlü override */
            body .footer {
                background-color: #1a1a1a !important;
                color: #e0e0e0 !important;
                border-top-color: #3a3a3a !important;
            }
            
            /* Tüm footer varyantları */
            div.footer, .footer, [class*="footer"] {
                background-color: #1a1a1a !important;
                color: #e0e0e0 !important;
                border-top-color: #3a3a3a !important;
            }
            
            /* GLOBAL - Her şeyi kapsayan koyu tema */
            
            /* Tüm text input'lar */
            .stTextInput > div > div > input, .stTextArea > div > div > textarea, 
            .stNumberInput > div > div > input, .stDateInput > div > div > input,
            .stTimeInput > div > div > input {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            /* Text input placeholder */
            .stTextInput input::placeholder, .stTextArea textarea::placeholder {
                color: #a0a0a0 !important;
                opacity: 1 !important;
            }
            
            /* Text input focus */
            .stTextInput input:focus, .stTextArea textarea:focus,
            .stNumberInput input:focus {
                background-color: #2d2d2d !important;
                color: #ffffff !important;
                border: 2px solid #5a5a5a !important;
                outline: none !important;
                box-shadow: 0 0 5px rgba(90, 90, 90, 0.3) !important;
            }
            
            /* Checkbox ve Radio button */
            .stCheckbox, .stRadio {
                background-color: transparent !important;
                color: #fafafa !important;
            }
            
            .stCheckbox > label, .stRadio > label {
                color: #fafafa !important;
            }
            
            /* Slider */
            .stSlider {
                background-color: transparent !important;
            }
            
            /* File uploader */
            .stFileUploader {
                background-color: #2d2d2d !important;
                border: 1px solid #4a4a4a !important;
            }
            
            .stFileUploader label {
                color: #fafafa !important;
            }
            
            /* Progress bar */
            .stProgress > div {
                background-color: #2d2d2d !important;
            }
            
            /* Alert boxes - ekstra güçlendirme */
            .stAlert {
                border: 1px solid #4a4a4a !important;
            }
            
            /* Code blocks */
            .stCodeBlock, pre, code {
                background-color: #1a1a1a !important;
                color: #f8f8f2 !important;
                border: 1px solid #4a4a4a !important;
            }
            
            /* Dataframe / Table */
            .stDataFrame, .stTable {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
            }
            
            .stDataFrame table, .stTable table {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
            }
            
            .stDataFrame th, .stTable th, .stDataFrame td, .stTable td {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border-color: #4a4a4a !important;
            }
            
            /* Plotly charts arka planı */
            .js-plotly-plot, .plotly {
                background-color: #0e1117 !important;
            }
            
            /* Tabs */
            .stTabs [data-baseweb="tab-list"] {
                background-color: #2d2d2d !important;
            }
            
            .stTabs [data-baseweb="tab"] {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
            }
            
            .stTabs [data-baseweb="tab-panel"] {
                background-color: #0e1117 !important;
                color: #fafafa !important;
            }
            
            /* Tooltip */
            .stTooltipIcon, .stTooltipContent {
                background-color: #2d2d2d !important;
                color: #fafafa !important;
                border: 1px solid #4a4a4a !important;
            }
            
            /* Video player */
            .stVideo {
                background-color: #1a1a1a !important;
            }
            
            /* Map */
            .stDeckGlJsonChart, .stPydeckChart {
                background-color: #0e1117 !important;
            }
            
            /* Streamlit native components ekstra */
            [data-testid*="stVerticalBlock"], [data-testid*="stHorizontalBlock"],
            [data-testid*="stColumn"], [data-testid*="stContainer"] {
                background-color: transparent !important;
            }
            
            /* Herhangi bir beyaz arka plan kalan varsa */
            div[style*="background-color: white"], div[style*="background-color: #ffffff"],
            div[style*="background-color: rgb(255, 255, 255)"] {
                background-color: #0e1117 !important;
            }
            
            /* Scrollbar */
            ::-webkit-scrollbar {
                background-color: #2d2d2d !important;
            }
            
            ::-webkit-scrollbar-thumb {
                background-color: #4a4a4a !important;
            }
            
            ::-webkit-scrollbar-track {
                background-color: #1c1c1c !important;
            }
            </style>
            """, unsafe_allow_html=True)
        elif theme == "🌿 Doğa":
            st.markdown("""
            <style>
            .stApp {
                background: linear-gradient(45deg, #e8f5e8, #f0f8f0);
            }
            .stButton > button {
                background-color: #27ae60;
                color: white;
                border: none;
            }
            .stSelectbox > div > div {
                background-color: #d5f4e6;
            }
            </style>
            """, unsafe_allow_html=True)
        elif theme == "🔥 Ateş":
            st.markdown("""
            <style>
            .stApp {
                background: linear-gradient(45deg, #fff5f5, #ffeded);
            }
            .stButton > button {
                background-color: #e74c3c;
                color: white;
                border: none;
            }
            .stSelectbox > div > div {
                background-color: #ffeaea;
            }
            </style>
            """, unsafe_allow_html=True)
        
        # Menü seçimi
        page = st.selectbox(
            "Sayfa Seçin:",
            ["💬 Sohbet", "📄 Döküman Yükleme", "🔄 Sistemi Sıfırla", "ℹ️ Bilgi"]
        )
    
    # Sayfa yönlendirme
    if page == "💬 Sohbet":
        chat_interface()
    elif page == "📄 Döküman Yükleme":
        upload_and_process_files()
    elif page == "🔄 Sistemi Sıfırla":
        reset_system()
    elif page == "ℹ️ Bilgi":
        st.header("ℹ️ Sistem Bilgileri")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🤖 Model Bilgileri")
            st.write("**LLM:** gemma2:2b")
            st.write("**Embedding:** paraphrase-multilingual-MiniLM-L12-v2")
            st.write("**Vektör DB:** ChromaDB")
        
        with col2:
            st.subheader("📋 Özellikler")
            st.write("✅ PDF döküman işleme")
            st.write("✅ Türkçe dil desteği")
            st.write("✅ Kaynak gösterme")
            st.write("✅ Yerel çalışma")
        
        st.subheader("🚀 Kullanım")
        st.markdown("""
        1. **Döküman Yükleme** sayfasından Brother PDF'lerinizi yükleyin
        2. **İşle** butonuna tıklayarak dökümanları sisteme ekleyin
        3. **Sohbet** sayfasında sorularınızı sorun
        4. Sistem otomatik olarak ilgili dökümanları bulup yanıt verir
        """)

if __name__ == "__main__":
    main()
