import asyncio
import os
import urllib.parse
import edge_tts
from google import genai
import gradio as gr
import requests

gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

STIL_EKLERI = {
    "📸 Gerçekçi Fotoğraf": (
        ", photorealistic, shot on 35mm lens, natural lighting, 8k resolution,"
        " hyperdetailed"
    ),
    "🎨 3D Pixar / Animasyon": (
        ", 3D render, Pixar and Disney animation style, cute, vibrant colors,"
        " soft studio lighting, Unreal Engine 5"
    ),
    "🚀 Fütüristik / Cyberpunk": (
        ", futuristic cyberpunk style, neon lights, dramatic atmosphere, high"
        " contrast, digital art"
    ),
    "🖌️ Minimalist Logo / Afiş Tasarımı": (
        ", minimalist modern vector graphic design, clean background, flat"
        " illustration, professional branding, no text"
    ),
    "🎬 Sinematik Film Sahnesi": (
        ", cinematic movie still, dramatic lighting, color graded, epic"
        " composition, IMAX quality"
    ),
}

def gorsel_ciz(ingilizce_tarif, genislik=1024, yukseklik=1024, dosya_adi="gorsel.jpg"):
  kodlanmis_metin = urllib.parse.quote(ingilizce_tarif)
  # Sunucu engeline takılmamak için standart tarayıcı başlığı ve seed ekler
  tam_url = (
      "https://"
      + "image.pollinations.ai"
      + "/prompt/"
      + kodlanmis_metin
      + f"?width={genislik}&height={yukseklik}&nologo=true&seed=42"
  )
  basliklar = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
  yanit = requests.get(tam_url, headers=basliklar, timeout=60)
  icerik_turu = yanit.headers.get("Content-Type", "")
  if "image" not in icerik_turu:
    return None, f"Sunucu kodu: {yanit.status_code} ({icerik_turu})"
  with open(dosya_adi, "wb") as f:
    f.write(yanit.content)
  return dosya_adi, "OK"

async def ses_olustur_async(metin, ses_kodu, dosya_adi):
  iletisim = edge_tts.Communicate(metin, ses_kodu)
  await iletisim.save(dosya_adi)

def turkce_seslendir(metin, ses_secimi):
  try:
    if not metin or not metin.strip():
      return None, "⚠️ Lütfen seslendirilecek metni yazın."
    ses_kodu = (
        "tr-TR-AhmetNeural" if "Erkek" in ses_secimi else "tr-TR-EmelNeural"
    )
    dosya_adi = "reels_seslendirme.mp3"
    asyncio.run(ses_olustur_async(metin.strip(), ses_kodu, dosya_adi))
    return dosya_adi, "✅ Ses dosyası hazır! Dinleyebilir veya indirebilirsiniz."
  except Exception as e:
    return None, f"❌ Seslendirme Hatası: {str(e)}"

def tum_platformlar_icin_uret(konu, marka_tarzi, gorsel_stili, boyut_secimi):
  try:
    istek = f"""
        Sen profesyonel bir Türk dijital pazarlama ve sosyal medya ajansı yöneticisisin.
        Konu / Ürün / Fikir: {konu}
        Hesap Tarzı / Tonu: {marka_tarzi}

        Lütfen aşağıdaki 5 bölüm için eksiksiz, kopyalayıp yapıştırmaya hazır içerikler üret:

        === 📸 INSTAGRAM GÖNDERİ ===
        - Dikkat çekici ilk cümle (Hook)
        - Emoji'li açıklama metni
        - 15 adet yüksek etkileşimli hashtag

        === 🎬 TIKTOK / REELS / SHORTS VİDEO SENARYOSU ===
        - İlk 3 saniye kancası
        - 15-30 saniyelik konuşma metni
        - Çekim önerisi

        === 🐦 X (TWITTER) PAYLAŞIM SERİSİ (FLOOD) ===
        - 3 Tweet'lik seri ve hashtag'ler

        === ▶️ YOUTUBE VİDEO & SHORTS ===
        - 3 başlık alternatifi, açıklama ve etiketler

        === 📅 DÜZENLİ PAYLAŞIM TAKVİMİ ÖNERİSİ ===
        - Haftalık paylaşım planı
        """
    metin_cevap = gemini_client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=istek
    )
    paket_metin = metin_cevap.text

    ceviri = gemini_client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=(
            "Create a concise, vivid English image prompt (max 20 words, no"
            f" text in image) for: {konu}. Output ONLY the English prompt."
        ),
    )
    stil_eki = STIL_EKLERI.get(gorsel_stili, "")
    ingilizce_tarif = ceviri.text.strip() + stil_eki

    if "Dikey" in boyut_secimi:
      gorsel_yol, hata_bilgisi = gorsel_ciz(
          ingilizce_tarif, 768, 1344, "sosyal_gorsel.jpg"
      )
    else:
      gorsel_yol, hata_bilgisi = gorsel_ciz(
          ingilizce_tarif, 1024, 1024, "sosyal_gorsel.jpg"
      )

    if gorsel_yol:
      durum = f"✅ Metinler ve görsel hazır! ({gorsel_stili})"
    else:
      durum = f"⚠️ Metinler hazır ama görsel sunucusu yanıt vermedi ({hata_bilgisi})."

    return paket_metin, gorsel_yol, durum
  except Exception as e:
    return f"❌ Hata: {str(e)}", None, "Hata oluştu"

def haftalik_plan_uret(sektor, hedef):
  try:
    istek = f"""
        Sektör / Sayfa Konusu: {sektor}
        Hedef: {hedef}

        Bu sayfa için 7 günlük (Pazartesi'den Pazar'a) düzenli sosyal medya içerik takvimi oluştur.
        Her gün için şunları madde madde yaz:
        - Gün ve Saat Önerisi
        - Platform (Instagram, TikTok, YouTube Shorts, X)
        - İçerik Formatı (Reels, Carousel, Hikaye, Tweet)
        - İçerik Konusu ve Kısa Açıklaması
        """
    cevap = gemini_client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=istek
    )
    return cevap.text
  except Exception as e:
    return f"❌ Hata: {str(e)}"

with gr.Blocks(title="Tüm Sosyal Medya Yönetim Merkezi") as arayuz:
  gr.Markdown("# 🌐 Kişisel Sosyal Medya & Yapay Zeka Stüdyosu")

  with gr.Tab("🚀 Tek Tıkla Tüm Platformlara İçerik"):
    with gr.Row():
      konu_input = gr.Textbox(
          label="Bugün Ne Paylaşmak İstiyorsun?",
          placeholder="Örn: Yapay zeka araçlarıyla zamandan tasarruf etmenin yolları",
      )
    with gr.Row():
      tarz_input = gr.Dropdown(
          [
              "Samimi ve Eğlenceli",
              "Profesyonel ve Kurumsal",
              "Bilgilendirici ve Eğitici",
              "Satış ve Kampanya Odaklı",
              "Merak Uyandırıcı / Viral",
          ],
          value="Bilgilendirici ve Eğitici",
          label="Anlatım Tarzı",
      )
      stil_input = gr.Dropdown(
          list(STIL_EKLERI.keys()),
          value="📸 Gerçekçi Fotoğraf",
          label="Görsel Stili Seçin",
      )
      boyut_input = gr.Radio(
          ["Kare (1:1 Instagram)", "Dikey (9:16 Reels/Shorts)"],
          value="Kare (1:1 Instagram)",
          label="Görsel Boyutu",
      )

    uret_btn = gr.Button("✨ Tüm Platformlar İçin Hazırla", variant="primary")
    durum_bar = gr.Textbox(label="Durum", interactive=False)

    with gr.Row():
      with gr.Column(scale=2):
        tum_metinler = gr.Textbox(
            label="Instagram, TikTok, YouTube, X Metinleri & Senaryolar",
            lines=24,
        )
      with gr.Column(scale=1):
        tek_img = gr.Image(label="Paylaşıma Hazır Görsel")

    uret_btn.click(
        tum_platformlar_icin_uret,
        inputs=[konu_input, tarz_input, stil_input, boyut_input],
        outputs=[tum_metinler, tek_img, durum_bar],
    )

  with gr.Tab("🎙️ Otomatik Türkçe Seslendirme (MP3)"):
    gr.Markdown(
        "### Reels, TikTok veya YouTube Shorts metninizi yapıştırın, yapay zeka"
        " profesyonel Türkçe seslendirsin."
    )
    ses_metin_input = gr.Textbox(
        label="Seslendirilecek Metin",
        lines=6,
        placeholder="Buraya video konuşma metninizi yazın...",
    )
    ses_tipi_input = gr.Radio(
        ["👩 Emel (Doğal Kadın Sesi)", "👨 Ahmet (Tok Erkek Sesi)"],
        value="👩 Emel (Doğal Kadın Sesi)",
        label="Seslendirmen Seçin",
    )
    ses_btn = gr.Button("🔊 Seslendirmeyi Oluştur (MP3)", variant="primary")
    ses_durum = gr.Textbox(label="Durum", interactive=False)
    ses_cikti = gr.Audio(label="Hazır Ses Dosyası (Dinle / İndir)", type="filepath")

    ses_btn.click(
        turkce_seslendir,
        inputs=[ses_metin_input, ses_tipi_input],
        outputs=[ses_cikti, ses_durum],
    )

  with gr.Tab("📅 7 Günlük Düzenli İçerik Takvimi"):
    sektor_input = gr.Textbox(
        label="Sayfanızın Konusu / Sektörü",
        placeholder="Örn: Teknoloji haberleri, Ev dekorasyonu, Spor ve beslenme...",
    )
    hedef_input = gr.Textbox(
        label="Hedefiniz Nedir?",
        placeholder="Örn: Takipçi artırmak, ürün satışı yapmak, izlenme yükseltmek",
    )
    takvim_btn = gr.Button("📆 Haftalık Plan Oluştur", variant="primary")
    takvim_cikti = gr.Textbox(label="7 Günlük Düzenli Paylaşım Planı", lines=20)

    takvim_btn.click(
        haftalik_plan_uret,
        inputs=[sektor_input, hedef_input],
        outputs=takvim_cikti,
    )

sifre = os.environ.get("SITE_SIFRESI", "").strip()
kullanici_adi = os.environ.get("SITE_KULLANICI", "yusuf").strip()

port = int(os.environ.get("PORT", 10000))
if sifre:
  arayuz.launch(
      server_name="0.0.0.0", server_port=port, auth=(kullanici_adi, sifre)
  )
else:
  arayuz.launch(server_name="0.0.0.0", server_port=port)

