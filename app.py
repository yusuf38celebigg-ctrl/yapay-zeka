import os
import urllib.parse
from google import genai
import gradio as gr
import requests

# API anahtarını Render'ın güvenli ortam değişkenlerinden okur
gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def gorsel_ciz(ingilizce_tarif, genislik=1024, yukseklik=1024, dosya_adi="gorsel.jpg"):
  kodlanmis_metin = urllib.parse.quote(ingilizce_tarif)
  tam_url = (
      "https://"
      + "image.pollinations.ai"
      + "/prompt/"
      + kodlanmis_metin
      + f"?width={genislik}&height={yukseklik}&model=flux&nologo=true"
  )
  yanit = requests.get(tam_url, timeout=60)
  if "image" not in yanit.headers.get("Content-Type", ""):
    return None
  with open(dosya_adi, "wb") as f:
    f.write(yanit.content)
  return dosya_adi

def tum_platformlar_icin_uret(konu, marka_tarzi):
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
            "Create a high-quality, modern, eye-catching social media visual"
            " prompt in English (no text inside the image) for this topic."
            f" Output ONLY the English prompt: {konu}"
        ),
    )
    ingilizce_tarif = ceviri.text.strip()

    kare_gorsel = gorsel_ciz(ingilizce_tarif, 1024, 1024, "kare_gonderi.jpg")
    dikey_gorsel = gorsel_ciz(ingilizce_tarif, 768, 1344, "dikey_hikaye.jpg")

    durum = "✅ Tüm platformlar için metinler ve görseller hazırlandı!"
    if not kare_gorsel or not dikey_gorsel:
      durum = "⚠️ Metinler hazır! Görsel sunucusu yoğun olduğu için 45 saniye sonra tekrar deneyebilirsiniz."

    return paket_metin, kare_gorsel, dikey_gorsel, durum
  except Exception as e:
    return f"❌ Hata: {str(e)}", None, None, "Hata oluştu"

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
  gr.Markdown("# 🌐 Tüm Sosyal Medya Platformları İçin Yapay Zeka Merkezi")

  with gr.Tab("🚀 Tek Tıkla Tüm Platformlara İçerik"):
    with gr.Row():
      konu_input = gr.Textbox(
          label="Bugün Ne Paylaşmak İstiyorsun?",
          placeholder="Örn: Yapay zeka araçlarıyla zamandan tasarruf etmenin yolları",
      )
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

    uret_btn = gr.Button("✨ Tüm Platformlar İçin Hazırla", variant="primary")
    durum_bar = gr.Textbox(label="Durum", interactive=False)

    with gr.Row():
      with gr.Column(scale=2):
        tum_metinler = gr.Textbox(
            label="Instagram, TikTok, YouTube, X Metinleri & Senaryolar",
            lines=24,
        )
      with gr.Column(scale=1):
        kare_img = gr.Image(label="Kare Görsel (Instagram / X / Facebook)")
        dikey_img = gr.Image(label="Dikey Görsel (Reels / TikTok / Shorts / Hikaye)")

    uret_btn.click(
        tum_platformlar_icin_uret,
        inputs=[konu_input, tarz_input],
        outputs=[tum_metinler, kare_img, dikey_img, durum_bar],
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

port = int(os.environ.get("PORT", 10000))
arayuz.launch(server_name="0.0.0.0", server_port=port)
