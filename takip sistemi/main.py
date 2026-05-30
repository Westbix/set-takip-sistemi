# Gerekli Kütüphaneler (Terminalden kurulacak: pip install fastapi uvicorn sqlalchemy)
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from datetime import datetime, timedelta

# --- 1. VERİ TABANI KURULUMU (SQLAlchemy) ---
# Verileri RAM'de değil, kalıcı bir dosyada (set_kayitlari.db) tutuyoruz.
DATABASE_URL = "sqlite:///./set_kayitlari.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# İşçi ve Log Tablosunun Siber Şeması
class SetLog(Base):
    __tablename__ = "set_loglari"
    
    id = Column(Integer, primary_key=True, index=True)
    isci_tc = Column(String, index=True)
    isci_ad_soyad = Column(String)
    son_cikis_zamani = Column(DateTime, nullable=True) # Paydos saati
    guvenli_giris_zamani = Column(DateTime, nullable=True) # 11 saat eklenmiş saat
    ihlal_sayisi = Column(Integer, default=0) # Yapımcının yediği ceza sayısı

# Veri tabanını oluştur
Base.metadata.create_all(bind=engine)

# --- 2. FASTAPI SUNUCU KURULUMU ---
app = FastAPI(title="Siber Set Takip Sistemi (SSTS) API", version="1.0.pro")

# Veri tabanı bağlantısını açıp kapatan siber ajan
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- 3. SİBER UÇ NOKTALAR (API ENDPOINTS) ---

@app.post("/paydos_qr_okut/")
def paydos_et(isci_tc: str, isci_ad_soyad: str, db: Session = Depends(get_db)):
    """İşçi setten çıkarken QR okuttuğunda bu blok çalışır."""
    su_an = datetime.now()
    # Kural: Çıkış saatine tam 11 saat (veya teste özel dakika) ekle
    # Gerçek sistemde hours=11 yapılır.
    guvenli_saat = su_an + timedelta(hours=11) 
    
    # İşçiyi veri tabanında ara, yoksa yeni kayıt aç
    isci = db.query(SetLog).filter(SetLog.isci_tc == isci_tc).first()
    if not isci:
        isci = SetLog(isci_tc=isci_tc, isci_ad_soyad=isci_ad_soyad)
        db.add(isci)
    
    # Verileri jilet gibi güncelle
    isci.son_cikis_zamani = su_an
    isci.guvenli_giris_zamani = guvenli_saat
    db.commit()
    
    return {
        "mesaj": f"🎬 Paydos Başarılı, {isci.isci_ad_soyad}!",
        "cikis_saati": su_an.strftime("%Y-%m-%d %H:%M:%S"),
        "en_erken_giris_saati": guvenli_saat.strftime("%Y-%m-%d %H:%M:%S")
    }

@app.post("/giris_qr_okut/")
def sete_giris_yap(isci_tc: str, db: Session = Depends(get_db)):
    """İşçi sabah sete gelirken QR okuttuğunda bu blok çalışır."""
    su_an = datetime.now()
    isci = db.query(SetLog).filter(SetLog.isci_tc == isci_tc).first()
    
    # İşçi sistemde hiç yoksa (ilk defa geliyorsa)
    if not isci or not isci.guvenli_giris_zamani:
        return {"mesaj": "✅ İlk giriş başarılı. Set başlıyor."}
    
    # --- 11 SAAT KONTROL ALGORİTMASI ---
    if su_an < isci.guvenli_giris_zamani:
        # İHLAL VAR! İşçi uyumadan sete çağrılmış.
        kalan_sure = isci.guvenli_giris_zamani - su_an
        isci.ihlal_sayisi += 1 # Yapımcının siciline çizik at
        db.commit()
        
        # Sistemi kitle ve kırmızı alarm fırlat (HTTP 403 Forbidden)
        raise HTTPException(
            status_code=403, 
            detail=f"🚨 SİBER ALARM! {isci.isci_ad_soyad} için 11 saatlik dinlenme dolmadı! Kalan zorunlu uyku süresi: {kalan_sure}. YAPIMCIYA CEZA YAZILDI!"
        )
    
    # Eğer her şey nizami ise
    return {
        "mesaj": f"✅ {isci.isci_ad_soyad} için 11 saat kuralı sağlandı. Turnike açıldı.",
        "giris_saati": su_an.strftime("%Y-%m-%d %H:%M:%S")
    }

@app.get("/ihlal_raporu/")
def rapor_al(db: Session = Depends(get_db)):
    """Sendika avukatlarının veya devletin yapımcıyı denetlemek için çekeceği rapor."""
    ihlaller = db.query(SetLog).filter(SetLog.ihlal_sayisi > 0).all()
    if not ihlaller:
        return {"mesaj": "Şu an sette ihlal yok, sistem jilet gibi çalışıyor."}
    
    rapor = [{"isci": i.isci_ad_soyad, "yenilen_ceza_sayisi": i.ihlal_sayisi} for i in ihlaller]
    return {"🚨 KIRMIZI LİSTE (CEZA YİYENLER)": rapor}