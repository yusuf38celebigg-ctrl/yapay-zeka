import asyncio
import os
import textwrap
import time
import urllib.parse
import edge_tts
from google import genai
import gradio as gr
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import requests
from moviepy import AudioFileClip, CompositeAudioClip, VideoClip, concatenate_audioclips, concatenate_videoclips

gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def gemini_sor(icerik):
    modeller = ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash-lite"]
    son_hata = None
    for m in modeller:
        try:
            yanit = gemini_client.models.generate_content(model=m, contents=icerik)
            if yanit and yanit.text:
                return yanit.text
        except Exception as e:
            son_hata = e
            time.sleep(1)
    raise son_hata

STILLER = {
    "📸 Ultra Gerçekçi Fotoğraf (8K)": ", photorealistic, 35mm lens, golden hour lighting, 8k resolution, sharp focus",
    "🎨 3D Pixar / Disney Karakteri": ", 3D render, Pixar Disney animation style, vibrant colors, soft studio lighting",
    "🎬 Sinematik Film Sahnesi": ", cinematic movie still, dramatic lighting, anamorphic lens, epic composition",
    "🦸 Süper Kahraman / Fütüristik": ", epic superhero concept art, glowing futuristic suit, dramatic lighting, digital art",
    "🖌️ Lüks Marka / Reklam Afişi": ", minimalist luxury commercial photography, studio lighting, clean aesthetic, no text"
}

def gorsel_ciz(ing_tarif, w=1024, h=1024, dosya="gorsel.jpg", seed=42, ref_url=None):
    kod = urllib.parse.quote(ing_tarif)
    api_key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
        taban = "https://" + "gen." + "pollinations.ai" + "/image/"

    if ref_url:
        ref_kod = urllib.parse.quote(ref_url, safe="")
        url = f"{taban}{kod}?width={w}&height={h}&model=kontext&image={ref_kod}&nologo=true&seed={seed}"
    else:
        url = f"{taban}{kod}?width={w}&height={h}&model=flux&nologo=true&seed={seed}"

    headers = {"User-Agent": "Mozilla/5.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    for deneme in range(2):
        try:
            yanit = requests.get(url, headers=headers, timeout=90)
            if yanit.status_code == 200 and "image" in yanit.headers.get("Content-Type", ""):
                with open(dosya, "wb") as f:
                    f.write(yanit.content)
                return dosya
            else:
                print(f"Pollinations Yanıtı ({yanit.status_code}): {yanit.text[:200]}")
        except Exception as e:
            print(f"Bağlantı Hatası: {e}")
        time.sleep(3)
    return None


async def ses_yap(metin, kod, dosya):
    await edge_tts.Communicate(metin, kod).save(dosya)

def muzik_birlestir(konusma_yol, muzik_yol, muzik_seviye, cikti_yol):
    ses_klip = AudioFileClip(konusma_yol)
    sure = ses_klip.duration
    if muzik_yol and os.path.exists(muzik_yol):
        m_klip = AudioFileClip(muzik_yol)
        if m_klip.duration < sure:
            tekrar = int(sure // m_klip.duration) + 1
            m_klip = concatenate_audioclips([m_klip] * tekrar)
        m_klip = m_klip.subclipped(0, sure).with_volume_scaled(muzik_seviye / 100.0)
        son = CompositeAudioClip([ses_klip, m_klip])
        son.write_audiofile(cikti_yol, fps=44100, logger=None)
        m_klip.close()
        son.close()
    else:
        ses_klip.write_audiofile(cikti_yol, fps=44100, logger=None)
    ses_klip.close()
    return sure

def font_al(boyut=72):
    yol = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(yol, boyut) if os.path.exists(yol) else ImageFont.load_default()

def foto_donustur(resim_yolu, stil, ekstra):
    try:
        if not resim_yolu:
            return None, "⚠️ Lütfen bir fotoğraf yükleyin."
        ek = ""
        if ekstra and ekstra.strip():
            c = gemini_sor(f"Translate this object or action into clear, vivid English (max 15 words): {ekstra}. Output ONLY English.")
            ek = c.strip()

        ref_url = None
        try:
            cat_url = "https://catbox.moe"
            with open(resim_yolu, "rb") as f:
                r = requests.post(cat_url, data={"reqtype": "fileupload"}, files={"fileToUpload": f}, timeout=25)
            if r.status_code == 200 and r.text.startswith("http"):
                ref_url = r.text.strip()
        except Exception:
            pass

        if not ref_url:
            try:
                yedek_url = "https://0x0.st"
                with open(resim_yolu, "rb") as f:
                    r = requests.post(yedek_url, files={"file": f}, headers={"User-Agent": "curl/7.81.0"}, timeout=25)
                if r.status_code == 200 and r.text.startswith("http"):
                    ref_url = r.text.strip()
            except Exception:
                pass

        if not ref_url:
            return None, "⚠️ Görsel yükleme sunucusu şu an yanıt vermiyor, 15 saniye sonra tekrar deneyin."

        if ek:
            tarif = f"Using the exact input image, preserve the exact same buildings, road, snow, angle, and background without changing the scene, and realistically add {ek} in the foreground" + STILLER.get(stil, "")
        else:
            tarif = "Using the exact input image, preserve the exact same buildings, road, snow, angle, and background, only enhance colors, lighting, and sharpness" + STILLER.get(stil, "")

        sonuc = gorsel_ciz(tarif, 1024, 1024, "avatar.jpg", 77, ref_url=ref_url)
        return (sonuc, "✅ Fotoğrafınız birebir korunarak güncellendi!") if sonuc else (None, "⚠️ Görsel sunucusu yoğun veya API anahtarı eksik, kontrol edip tekrar deneyin.")
    except Exception as e:
        return None, f"❌ Hata: {str(e)}"

def kapak_yap(konu, baslik, boyut, stil):
    try:
        if not konu:
            return None, "⚠️ Lütfen görsel konusunu yazın."
        p = gemini_sor(f"Dramatic background image prompt in English (no text) for: {konu}. Output ONLY English.")
        w, h = (1280, 720) if "YouTube" in boyut else (1080, 1080)
        ham = gorsel_ciz(p.strip() + STILLER.get(stil, ""), w, h, "ham.jpg", 99)
        if not ham:
            return None, "⚠️ Görsel sunucusu yoğun veya API anahtarı eksik, kontrol edip tekrar deneyin."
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

def ses_uret(metin, ses, muzik_dosya, muzik_sesi):
    try:
        if not metin or not metin.strip():
            return None, "⚠️ Seslendirilecek metni yazın."
        kod = "tr-TR-AhmetNeural" if "Erkek" in ses else "tr-TR-EmelNeural"
        asyncio.run(ses_yap(metin.strip(), kod, "ham_ses.mp3"))
        muzik_birlestir("ham_ses.mp3", muzik_dosya, muzik_sesi, "seslendirme.mp3")
        return "seslendirme.mp3", "✅ Türkçe seslendirme (MP3) hazır!"
    except Exception as e:
        return None, f"❌ Hata: {str(e)}"

def metin_uret(konu, tarz):
    try:
        if not konu:
            return "⚠️ Konu yazın."
        return gemini_sor(f"Konu: {konu}, Ton: {tarz}. Instagram (açıklama + 15 hashtag), TikTok/Shorts senaryosu, X (3 tweet) ve YouTube (3 başlık + açıklama) içeriklerini Türkçe hazırla.")
    except Exception as e:
        return f"❌ Hata: {str(e)}"

def canli_zoom_klip(img_yol, sure, w=720, h=1280):
    ham = Image.open(img_yol).convert("RGB").resize((int(w * 1.15), int(h * 1.15)), Image.LANCZOS)
    arr = np.array(ham)
    hh, ww, _ = arr.shape
    def kare_yap(t):
        oran = t / max(sure, 0.1)
        olcek = 1.0 + 0.12 * oran
        yeni_w, yeni_h = int(w / olcek * 1.15), int(h / olcek * 1.15)
        x1 = max(0, (ww - yeni_w) // 2)
        y1 = max(0, (hh - yeni_h) // 2)
        kesit = Image.fromarray(arr[y1:y1 + yeni_h, x1:x1 + yeni_w]).resize((w, h), Image.LANCZOS)
        return np.array(kesit)
    return VideoClip(kare_yap, duration=sure)

def video_yap(konu, ses_tipi, stil, muzik_dosya, muzik_sesi):
    try:
        if not konu or not konu.strip():
            return None, "⚠️ Lütfen video konusunu yazın."
        senaryo_istek = (
            f"Konu: {konu}. Yaklaşık 45-60 saniyelik akıcı, merak uyandıran bir Türkçe Reels/Shorts konuşma metni yaz. "
            "Sadece seslendirilecek düz metni ver, başlık veya parantez içi açıklama yazma. Maksimum 110 kelime olsun."
        )
        konusma = gemini_sor(senaryo_istek).strip()
        kod = "tr-TR-AhmetNeural" if "Erkek" in ses_tipi else "tr-TR-EmelNeural"
        asyncio.run(ses_yap(konusma, kod, "video_ham_ses.mp3"))
        toplam_sure = muzik_birlestir("video_ham_ses.mp3", muzik_dosya, muzik_sesi, "video_son_ses.mp3")
        son_ses = AudioFileClip("video_son_ses.mp3")

        sahne_istek = (
            f"Write 3 distinct, vivid English image prompts for a vertical video about: {konu}. "
            "Output ONLY 3 lines, one prompt per line, no numbering, no text in images."
        )
        sahne_yanit = gemini_sor(sahne_istek)
        satirlar = [s.strip() for s in sahne_yanit.strip().split("\n") if s.strip()][:3]
        while len(satirlar) < 3:
            satirlar.append(satirlar[-1])

        klipler = []
        sahne_sure = toplam_sure / 3.0
