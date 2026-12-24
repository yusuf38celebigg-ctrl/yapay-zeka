import asyncio
import os
import textwrap
import urllib.parse
import edge_tts
from google import genai
import gradio as gr
from PIL import Image, ImageDraw, ImageFont
import requests

gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

STILLER = {
    "📸 Ultra Gerçekçi Fotoğraf (8K)": ", photorealistic, 35mm lens, golden hour lighting, 8k resolution, sharp focus",
    "🎨 3D Pixar / Disney Karakteri": ", 3D render, Pixar Disney animation style, vibrant colors, soft studio lighting",
    "🎬 Sinematik Film Sahnesi": ", cinematic movie still, dramatic lighting, anamorphic lens, epic composition",
    "🦸 Süper Kahraman / Fütüristik": ", epic superhero concept art, glowing futuristic suit, dramatic lighting, digital art",
    "🖌️ Lüks Marka / Reklam Afişi": ", minimalist luxury commercial photography, studio lighting, clean aesthetic, no text"
}

def gorsel_ciz(ing_tarif, w=1024, h=1024, dosya="gorsel.jpg", seed=42):
    kod = urllib.parse.quote(ing_tarif)
    url = f"https://image.pollinations.ai/prompt/{kod}?width={w}&height={h}&model=flux&enhance=true&nologo=true&seed={seed}"
    yanit = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    if "image" not in yanit.headers.get("Content-Type", ""):
        return None
    with open(dosya, "wb") as f:
        f.write(yanit.content)
    return dosya

async def ses_yap(metin, kod, dosya):
    await edge_tts.Communicate(metin, kod).save(dosya)

def font_al(boyut=72):
    yol = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(yol, boyut) if os.path.exists(yol) else ImageFont.load_default()

def foto_donustur(resim_yolu, stil, ekstra):
    try:
        if not resim_yolu:
            return None, "⚠️ Lütfen telefonunuzdan bir fotoğraf yükleyin."
        img = Image.open(resim_yolu)
        analiz = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=["Describe the person in this photo in detail (hair, face, pose, clothes, age, gender) in English (max 30 words). Output ONLY English.", img]
        )
        ek = ""
        if ekstra and ekstra.strip():
            c = gemini_client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Translate to English (max 10 words): {ekstra}. Output ONLY English.")
            ek = ", " + c.text.strip()
        tarif = analiz.text.strip() + ek + STILLER.get(stil, "")
        sonuc = gorsel_ciz(tarif, 1024, 1024, "avatar.jpg", 77)
        return (sonuc, "✅ Fotoğrafınız dönüştürüldü!") if sonuc else (None, "⚠️ Görsel sunucusu yoğun, 45 sn sonra tekrar deneyin.")
    except Exception as e:
        return None, f"❌ Hata: {str(e)}"

def kapak_yap(konu, baslik, boyut, stil):
    try:
        if not konu:
            return None, "⚠️ Lütfen görsel konusunu yazın."
        p = gemini_client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Dramatic background image prompt in English (no text) for: {konu}. Output ONLY English.")
        w, h = (1280, 720) if "YouTube" in boyut else (1080, 1080)
        ham = gorsel_ciz(p.text.strip() + STILLER.get(stil, ""), w, h, "ham.jpg", 99)
        if not ham:
            return None, "⚠️ Görsel sunucusu yoğun, 45 sn sonra tekrar deneyin."
        img = Image.open(ham).convert("RGBA").resize((w, h))
        ciz = ImageDraw.Draw(img)
        if baslik and baslik.strip():
            font = font_al(72)
            satirlar = textwrap.wrap(baslik.strip().upper(), width=18)
            y = h - (len(satirlar) * 90) - 50
            for idx, s in enumerate(satirlar):
                kutu = ciz.textbbox((0, 0), s, font=font)
                x = (w - (kutu[2] - kutu[0])) // 2
                ciz.rounded_rectangle([x - 20, y - 8, x + (kutu[2] - kutu[0]) + 20, y + 76], radius=14, fill=(220, 20, 20, 220) if idx == 0 else (0, 0, 0, 210))
                ciz.text((x, y), s, font=font, fill=(255, 255, 255, 255) if idx == 0 else (255, 230, 0, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))
                y += 90
        img.convert("RGB").save("kapak.jpg", quality=95)
        return "kapak.jpg", "✅ Kapak / Gönderi tasarımınız hazır!"
    except Exception as e:
        return None, f"❌ Hata: {str(e)}"

def ses_uret(metin, ses):
    try:
        if not metin or not metin.strip():
            return None, "⚠️ Seslendirilecek metni yazın."
        kod = "tr-TR-AhmetNeural" if "Erkek" in ses else "tr-TR-EmelNeural"
        asyncio.run(ses_yap(metin.strip(), kod, "seslendirme.mp3"))
        return "seslendirme.mp3", "✅ Türkçe seslendirme (MP3) hazır!"
    except Exception as e:
        return None, f"❌ Hata: {str(e)}"

def metin_uret(konu, tarz):
    try:
        if not konu:
            return "⚠️ Konu yazın."
        c = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"Konu: {konu}, Ton: {tarz}. Instagram (açıklama + 15 hashtag), TikTok/Shorts senaryosu, X (3 tweet) ve YouTube (3 başlık + açıklama) içeriklerini Türkçe hazırla."
        )
        return c.text
    except Exception as e:
        return f"❌ Hata: {str(e)}"

with gr.Blocks(title="Pro Sosyal Medya Stüdyosu") as arayuz:
    gr.Markdown("# 🚀 Pro Sosyal Medya Yapay Zeka Stüdyosu")
    with gr.Tab("🤳 1. Fotoğraf Dönüştür (Avatar)"):
        with gr.Row():
            f_in = gr.Image(label="Fotoğraf Yükle", type="filepath", height=300)
            with gr.Column():
                f_stil = gr.Dropdown(list(STILLER.keys()), value="🎨 3D Pixar / Disney Karakteri", label="Yeni Stil")
                f_ek = gr.Textbox(label="Ekstra İstek", placeholder="Örn: Astronot kıyafetiyle veya takım elbiseli")
                f_btn = gr.Button("✨ Dönüştür", variant="primary")
                f_durum = gr.Textbox(label="Durum", interactive=False)
            f_out = gr.Image(label="Sonuç", height=300)
        f_btn.click(foto_donustur, [f_in, f_stil, f_ek], [f_out, f_durum])

    with gr.Tab("🖼️ 2. Kapak & Post Tasarımcısı"):
        with gr.Row():
            k_konu = gr.Textbox(label="Görsel Konusu", placeholder="Örn: Şaşırmış halde bilgisayara bakan genç")
            k_baslik = gr.Textbox(label="Büyük Kapak Yazısı", placeholder="Örn: BUNU SAKIN YAPMA!")
        with gr.Row():
            k_boyut = gr.Radio(["YouTube Kapak (16:9)", "Instagram Post (1:1)"], value="YouTube Kapak (16:9)", label="Boyut")
            k_stil = gr.Dropdown(list(STILLER.keys()), value="📸 Ultra Gerçekçi Fotoğraf (8K)", label="Stil")
        k_btn = gr.Button("🎨 Kapağı Oluştur", variant="primary")
        k_durum = gr.Textbox(label="Durum", interactive=False)
        k_out = gr.Image(label="Hazır Kapak")
        k_btn.click(kapak_yap, [k_konu, k_baslik, k_boyut, k_stil], [k_out, k_durum])

    with gr.Tab("🎙️ 3. Türkçe Seslendirme (MP3)"):
        s_txt = gr.Textbox(label="Seslendirilecek Reels / Shorts Metni", lines=6)
        s_tip = gr.Radio(["👨 Ahmet (Erkek)", "👩 Emel (Kadın)"], value="👨 Ahmet (Erkek)", label="Seslendirmen")
        s_btn = gr.Button("🔊 MP3 Oluştur", variant="primary")
        s_durum = gr.Textbox(label="Durum", interactive=False)
        s_out = gr.Audio(label="Hazır Ses Dosyası", type="filepath")
        s_btn.click(ses_uret, [s_txt, s_tip], [s_out, s_durum])

    with gr.Tab("📝 4. Tüm Platformlara Metin"):
        with gr.Row():
            m_konu = gr.Textbox(label="Konu", placeholder="Örn: Sabah kahvesinin faydaları")
            m_tarz = gr.Dropdown(["Samimi", "Profesyonel", "Bilgilendirici", "Viral"], value="Bilgilendirici", label="Ton")
        m_btn = gr.Button("✨ Metinleri Hazırla", variant="primary")
        m_out = gr.Textbox(label="Hazır Metinler", lines=18)
        m_btn.click(metin_uret, [m_konu, m_tarz], m_out)

sifre = os.environ.get("SITE_SIFRESI", "").strip()
kullanici = os.environ.get("SITE_KULLANICI", "yusuf").strip()
port = int(os.environ.get("PORT", 10000))
if sifre:
    arayuz.launch(server_name="0.0.0.0", server_port=port, auth=(kullanici, sifre))
else:
    arayuz.launch(server_name="0.0.0.0", server_port=port)
