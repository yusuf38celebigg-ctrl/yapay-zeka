import asyncio
import os
import textwrap
import time
import urllib.parse
import edge_tts
from google import genai
import gradio as gr
from moviepy import AudioFileClip, CompositeVideoClip, ImageClip, concatenate_videoclips
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import requests

gemini_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

STIL_EKLERI = {
    "📸 Ultra Gerçekçi Fotoğraf (8K)": (
        ", photorealistic, shot on Sony A7R IV, 35mm f/1.4 lens, golden hour"
        " cinematic lighting, 8k resolution, sharp focus"
    ),
    "🎨 3D Pixar / Disney Karakteri": (
        ", 3D render, Pixar and Disney animation style, cute, vibrant colors,"
        " soft studio lighting, Unreal Engine 5"
    ),
    "🎬 Sinematik Film Sahnesi": (
        ", cinematic movie still, dramatic moody lighting, anamorphic lens,"
        " color graded, epic composition, IMAX quality"
    ),
    "🦸 Süper Kahraman / Fütüristik": (
        ", epic superhero concept art, glowing futuristic suit, dramatic"
        " lighting, high contrast, ultra detailed digital art"
    ),
    "🖌️ Lüks Marka / Reklam Afişi": (
        ", minimalist luxury commercial photography, studio lighting, clean"
        " aesthetic, professional advertising, no text"
    ),
}


def gorsel_ciz(ingilizce_tarif, genislik=768, yukseklik=1344, dosya_adi="gorsel.jpg", seed=42):
    kodlanmis_metin = urllib.parse.quote(ingilizce_tarif)
    tam_url = (
        "https://"
        + "image.pollinations.ai"
        + "/prompt/"
        + kodlanmis_metin
        + f"?width={genislik}&height={yukseklik}&model=flux&enhance=true&nologo=true&seed={seed}"
    )
    basliklar = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    yanit = requests.get(tam_url, headers=basliklar, timeout=90)
    if "image" not in yanit.headers.get("Content-Type", ""):
        return None
    with open(dosya_adi, "wb") as f:
        f.write(yanit.content)
    return dosya_adi


async def ses_olustur_async(metin, ses_kodu, dosya_adi):
    iletisim = edge_tts.Communicate(metin, ses_kodu)
    await iletisim.save(dosya_adi)


def font_yukle(boyut=52):
    olasi_yollar = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "arialbd.ttf",
    ]
    for yol in olasi_yollar:
        if os.path.exists(yol):
            return ImageFont.truetype(yol, boyut)
    return ImageFont.load_default()


def altyazi_karti_olustur(metin, genislik=768, yukseklik=1344):
    tuval = Image.new("RGBA", (genislik, yukseklik), (0, 0, 0, 0))
    cizim = ImageDraw.Draw(tuval)
    font = font_yukle(48)

    satirlar = textwrap.wrap(metin.upper(), width=22)
    satir_yuksekligi = 62
    toplam_y = len(satirlar) * satir_yuksekligi
    baslangic_y = (yukseklik - toplam_y) // 2 + 120

    for i, satir in enumerate(satirlar):
        kutu = cizim.textbbox((0, 0), satir, font=font)
        metin_w = kutu[2] - kutu[0]
        x = (genislik - metin_w) // 2
        y = baslangic_y + i * satir_yuksekligi

        cizim.rounded_rectangle(
            [x - 16, y - 8, x + metin_w + 16, y + 52],
            radius=14,
            fill=(0, 0, 0, 175),
        )
        renk = (255, 225, 40, 255) if i % 2 == 0 else (255, 255, 255, 255)
        cizim.text(
            (x, y),
            satir,
            font=font,
            fill=renk,
            stroke_width=3,
            stroke_fill=(0, 0, 0, 255),
        )

    return np.array(tuval)


def pro_reels_uret(konu, gorsel_stili, ses_secimi, sahne_sayisi):
    try:
        if not konu or not konu.strip():
            return None, "", "⚠️ Lütfen video konusunu yazın."

        istek = f"""
        Konu: {konu}
        Instagram Reels ve YouTube Shorts için tam olarak {sahne_sayisi} kısa cümleden oluşan, çok merak uyandırıcı ve akıcı Türkçe bir seslendirme metni yaz.
        Kurallar:
        - Her cümle yeni bir satırda olsun.
        - Toplamda en fazla 45-50 kelime olsun.
        - Sadece okunacak cümleleri yaz (numara, emoji veya parantez içi tarif koyma).
        """
        senaryo_cevap = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite", contents=istek
        )
        cumleler = [c.strip() for c in senaryo_cevap.text.strip().split("\n") if c.strip()]
        cumleler = cumleler[:int(sahne_sayisi)]
        tam_metin = " ".join(cumleler)

        ses_kodu = "tr-TR-AhmetNeural" if "Erkek" in ses_secimi else "tr-TR-EmelNeural"
        ses_yolu = "pro_reels_ses.mp3"
        asyncio.run(ses_olustur_async(tam_metin, ses_kodu, ses_yolu))

        ses_klip = AudioFileClip(ses_yolu)
        toplam_sure = ses_klip.duration + 0.4
        sahne_suresi = toplam_sure / len(cumleler)

        video_parcalari = []
        stil_eki = STIL_EKLERI.get(gorsel_stili, "")

        for idx, cumle in enumerate(cumleler):
            sahne_prompt = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=(
                    "Write a vivid English visual scene prompt (max 18 words, no"
                    f" text in image) illustrating this sentence: {cumle}. Output"
                    " ONLY the English prompt."
                ),
            )
            ing_tarif = sahne_prompt.text.strip() + stil_eki
            gorsel_dosya = f"sahne_{idx}.jpg"
            cizilen = gorsel_ciz(ing_tarif, 768, 1344, gorsel_dosya, seed=100 + idx)

            if not cizilen:
                if idx > 0 and os.path.exists(f"sahne_{idx-1}.jpg"):
                    gorsel_dosya = f"sahne_{idx-1}.jpg"
                else:
                    ses_klip.close()
                    return (
                        None,
                        tam_metin,
                        "⚠️ Görsel sunucusu şu an yoğun, 45 saniye sonra tekrar deneyin.",
                    )

            arka_plan = (
                ImageClip(gorsel_dosya)
                .with_duration(sahne_suresi)
                .resized(lambda t: 1 + 0.04 * t)
            )
            altyazi_resmi = altyazi_karti_olustur(cumle, 768, 1344)
            altyazi_klip = ImageClip(altyazi_resmi).with_duration(sahne_suresi)

            birlesik_sahne = CompositeVideoClip([arka_plan, altyazi_klip], size=(768, 1344))
            video_parcalari.append(birlesik_sahne)
            if idx < len(cumleler) - 1:
                time.sleep(1.5)

        final_video = concatenate_videoclips(video_parcalari, method="compose")
        final_video = final_video.with_audio(ses_klip)

        cikti_video = "capcut_tarzi_reels.mp4"
        final_video.write_videofile(
            cikti_video, fps=24, codec="libx264", audio_codec="aac", logger=None
        )

        ses_klip.close()
        final_video.close()

        return (
            cikti_video,
            tam_metin,
            f"✅ {len(cumleler)} sahneli ve dinamik altyazılı videonuz (MP4) hazır!",
        )
    except Exception as e:
        return None, "", f"❌ Video Hatası: {str(e)}"


def fotograf_donustur(yuklenen_resim_yolu, hedef_stil, ekstra_istek):
    try:
        if not yuklenen_resim_yolu:
            return None, "", "⚠️ Lütfen önce telefonunuzdan bir fotoğraf yükleyin."

        resim_obj = Image.open(yuklenen_resim_yolu)
        analiz_istek = (
            "Describe the person or main subject in this photo in rich visual"
            " detail (hair style, hair color, facial expression, pose, clothing"
            " style, age group, gender) in English so an AI artist can recreate"
            " this exact character in a new art style. Output ONLY the English"
            " character description (max 35 words)."
        )
        analiz_cevap = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite", contents=[analiz_istek, resim_obj]
        )
        karakter_tarifi = analiz_cevap.text.strip()

        ekstra_ing = ""
        if ekstra_istek and ekstra_istek.strip():
            cev = gemini_client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=(
                    f"Translate to concise English prompt addition: {ekstra_istek}. Output ONLY English."
                ),
            )
            ekstra_ing = ", " + cev.text.strip()

        stil_eki = STIL_EKLERI.get(hedef_stil, "")
        tam_prompt = karakter_tarifi + ekstra_ing + stil_eki

        sonuc_yol = gorsel_ciz(tam_prompt, 1024, 1024, "donusturulmus_avatar.jpg", seed=77)
        if not sonuc_yol:
            return (
                None,
                tam_prompt,
                "⚠️ Görsel sunucusu yoğun, 45 saniye sonra tekrar deneyin.",
            )

        return (
            sonuc_yol,
            tam_prompt,
            f"✅ Fotoğrafınız '{hedef_stil}' stiline dönüştürüldü!",
        )
    except Exception as e:
        return None, "", f"❌ Dönüştürme Hatası: {str(e)}"


def kapak_tasarla(konu, kapak_yazisi, format_secimi, gorsel_stili):
    try:
        if not konu:
            return None, "⚠️ Lütfen görsel konusunu yazın."

        ceviri = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "Create a dramatic, high-contrast background visual prompt in"
                " English (strictly NO text inside the image) for a YouTube"
                f" thumbnail or Instagram post about: {konu}. Output ONLY English."
            ),
        )
        ing_tarif = ceviri.text.strip() + STIL_EKLERI.get(gorsel_stili, "")

        if "YouTube" in format_secimi:
            gen, yuk = 1280, 720
        else:
            gen, yuk = 1080, 1080

        ham_yol = gorsel_ciz(ing_tarif, gen, yuk, "ham_kapak.jpg", seed=99)
        if not ham_yol:
            return None, "⚠️ Görsel sunucusu yoğun, 45 saniye sonra tekrar deneyin."

        img = Image.open(ham_yol).convert("RGBA")
        img = img.resize((gen, yuk))
        cizim = ImageDraw.Draw(img)

