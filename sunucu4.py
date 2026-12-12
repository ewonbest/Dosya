#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Profesyonel Sunucu Kurulum + Çok Amaçlı Bot v5 (Tek Dosya, İki Mod)

  kur : Kurumsal ve minimalist kategori/kanal/rol yapısını kurar veya günceller.
        Tekrar çalıştırılabilir, mevcut kanalları/rolleri çiftlemez.
        v5: Kayıt kapısı, bilet paneli, çekiliş kanalı, sayaç kanalları, AutoMod kuralları.
  bot : Tek bot içinde birden fazla sistem çalıştırır:
        - Seviye botu   : saniye hassasiyetli ses + mesaj sayımı, otomatik rütbe, /level
        - Kayıt botu    : giriş butonu + form, otomatik Kayıtsız/Kayıtlı rolü, /kayit
        - Moderasyon    : /uyar /uyarilar /uyarisil /sustur /susturkaldir /at /yasakla /temizle
        - Bilet botu    : özel destek kanalı açma/kapatma
        - Çekiliş botu  : /cekilis + katıl butonu
        - Koruma        : yeni hesap uyarısı, toplu katılım (raid) uyarısı
        - Sayaç         : üye sayısı / seste kişi sayısı kanalları

Gereksinim (bir kerelik): pip install websockets
Developer Portal > Bot > Privileged Gateway Intents > "Server Members Intent" açık olmalı.
Botun sunucuda "Yönetici" yetkisine sahip ve rolünün en üstte olması önerilir.
"""
import asyncio
import json
import os
import random
import sys
import time
import getpass
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone

API = "https://discord.com/api/v10"
GATEWAY = "wss://gateway.discord.gg/?v=10&encoding=json"
TOKEN = ""
GID = ""
GNAME = "Sunucu"

HOME = os.path.expanduser("~")
STATS_FILE = os.path.join(HOME, "sunucu_istatistik.json")
AYAR_FILE = os.path.join(HOME, ".sunucu_ayar.json")

# ---- İZİN BİTLERİ ----
KICK = 1 << 1
BAN = 1 << 2
ADMIN = 1 << 3
MANAGE_CHANNELS = 1 << 4
REACT = 1 << 6
AUDIT = 1 << 7
VIEW = 1 << 10
SEND = 1 << 11
MANAGE_MSG = 1 << 13
HIST = 1 << 16
CONNECT = 1 << 20
SPEAK = 1 << 21
MUTE = 1 << 22
MOVE = 1 << 24
MANAGE_NICK = 1 << 27
MANAGE_EVENTS = 1 << 33
MANAGE_THREADS = 1 << 34
PUBLIC_THREADS = 1 << 35
SEND_IN_THREADS = 1 << 38
MODERATE = 1 << 40

MUTED_DENY = SEND | REACT | SPEAK | SEND_IN_THREADS | PUBLIC_THREADS
READONLY_DENY = SEND | SEND_IN_THREADS | PUBLIC_THREADS
MOD_PERMS = KICK | BAN | MANAGE_MSG | AUDIT | MANAGE_THREADS | MODERATE | MUTE | MOVE | MANAGE_NICK
ADMIN_PERMS = MOD_PERMS | MANAGE_CHANNELS | MANAGE_EVENTS
TRAINEE_PERMS = MANAGE_MSG | MODERATE | MUTE
SUPPORT_PERMS = MANAGE_MSG | MANAGE_THREADS | MODERATE

ACCENT = 0x2B2D31
TEXT = (0, 5)
VOICE = (2, 13)

# ---- YÖNETİM ROLLERİ (Minimalist ve Kurumsal) ----
STAFF_SPECS = [
    ("owner", "Kurucu", 0xD93848, ADMIN, True, ("👑 Kurucu", "Yönetici"), ("karanlıklord",), "Sunucu sahibi ve üst yönetim."),
    ("admin", "Yönetici", 0xE67E22, ADMIN_PERMS, True, ("💎 Yönetici",), (), "Sistem ve topluluk yönetimi."),
    ("mod", "Moderatör", 0x3498DB, MOD_PERMS, True, ("🔰 Moderatör", "Moderatör"), ("bekçi",), "Düzen ve kural denetimi."),
    ("trainee", "Deneme Moderatör", 0x5DADE2, TRAINEE_PERMS, True, ("🔹 Stajyer",), (), "Yetkili adayı."),
    ("support", "Destek Ekibi", 0x2ECC71, SUPPORT_PERMS, True, ("🎧 Destek", "Destek Ekibi"), ("rehber",), "Üye destek ve yönlendirme."),
    ("muted", "Kısıtlı", 0x546E7A, 0, False, ("🔇 Susturulmuş", "Susturulmuş"), ("lanetli",), "Kural ihlali nedeniyle yazma/konuşma kısıtlı."),
]

# ---- KAYIT ROLLERİ ----
MEMBER_ROLE = "Kayıtlı"
UNREG_ROLE = "Kayıtsız"

# ---- SEVİYE MERDİVENLERİ (Rütbe Bazlı, Emojisiz) ----
TEXT_LADDER = [            # eşik = mesaj sayısı (4. alan: eski adlar, çiftlemeden devralınır)
    (25, "Rookie", 0x95A5A6, ("Çaylak", "✎ Çaylak", "çaylakyazar", "Üye I")),
    (100, "Scout", 0x7FB3D5, ("Katılımcı", "✎ Gezgin", "Üye II")),
    (300, "Ranger", 0x5DADE2, ("Sohbetçi", "✎ Sohbetçi", "aktifyazar")),
    (600, "Veteran", 0x3498DB, ("Düzenli Üye", "✎ Kalem")),
    (1000, "Elite", 0x2E86C1, ("Aktif Üye", "Elit")),
    (2000, "Master", 0x5B6FD6, ("Kıdemli Üye",)),
    (4000, "Grandmaster", 0x7D5BC6, ("Uzman",)),
    (7500, "Champion", 0x8E44AD, ("Usta", "✎ Usta", "ustayazar")),
    (12000, "Legend", 0xC0872B, ("✎ Seçkin",)),
    (20000, "Immortal", 0xD4AC0D, ("Efsane", "✎ Efsane", "efsaneyazar", "Onursal Üye")),
]

VOICE_LADDER = [           # eşik = dakika
    (60, "Whisper", 0x76D7C4, ("Dinleyici", "♪ Dinleyici", "sessizdinleyici", "Ses I")),
    (180, "Echo", 0x5CCDB5, ("Konuşmacı", "♪ Sohbet Sever", "Ses II")),
    (450, "Signal", 0x48C9B0, ("Aktif Konuşmacı", "♪ Konuşkan")),
    (900, "Resonance", 0x1ABC9C, ("Düzenli Konuşmacı",)),
    (1800, "Harmony", 0x17A589, ("Kıdemli Konuşmacı",)),
    (3600, "Maestro", 0x16A085, ("Ses Uzmanı", "♪ Seçkin Ses")),
    (7200, "Virtuoso", 0x28B463, ("Ses Ustası", "♪ Ses Ustası")),
    (12000, "Titan", 0x1E8449, ("Elit Konuşmacı",)),
    (20000, "Mythic", 0xC0872B, ("Ses Efsanesi", "♪ Ses Efsanesi")),
    (36000, "Eternal", 0xD4AC0D, ("Onursal Konuşmacı", "♪ Ses Hâkimi")),
]

# ---- KENDİN SEÇ ROLLERİ (Sade ve Profesyonel) ----
SELF_GROUPS = [
    ("Oyun Tercihleri", "İlgilendiğin oyunların rollerini aşağıdan seçebilirsin. Tekrar tıklamak rolü kaldırır.", [
        ("Valorant", 0xFD4556), ("CS2", 0xDE9B35), ("Minecraft", 0x5DA13B),
        ("Fortnite", 0x9D4DFF), ("GTA V", 0x4C9F70), ("League of Legends", 0xC89B3C),
        ("PUBG", 0xF2A900), ("Apex Legends", 0xDA292A), ("Rocket League", 0x0078F2),
        ("EA FC", 0x00B15D), ("Roblox", 0xE2231A), ("Call of Duty", 0x6B7B3A),
        ("Brawl Stars", 0xF5B800), ("Among Us", 0xC51111), ("Clash Royale", 0x2F6FDE),
        ("Genshin Impact", 0x6EC1E4)]),
    ("İlgi Alanları", "Sohbet etmek istediğin konuları seçebilirsin.", [
        ("Müzik", 0x1DB954), ("Film ve Dizi", 0xB1060F), ("Yazılım", 0x3572A5),
        ("Tasarım", 0xE91E63), ("Spor", 0xFF7043), ("Kitap", 0x8D6E63)]),
    ("Platform", "Kullandığın ana platformu seçebilirsin.", [
        ("PC", 0x5865F2), ("Mobil", 0x3BA55C), ("Konsol", 0xED4245)]),
    ("Bildirim Tercihleri", "Haberdar olmak istediğin duyuru türlerini seç.", [
        ("Duyuru Bildirimi", 0x99AAB5), ("Etkinlik Bildirimi", 0xF1C40F),
        ("Çekiliş Bildirimi", 0xE67E22)]),
]

MSG_COOLDOWN = 8
INTENT_GUILDS = 1 << 0
INTENT_MEMBERS = 1 << 1        # ayrıcalıklı: Developer Portal'dan açılmalı
INTENT_VOICE = 1 << 7
INTENT_MESSAGES = 1 << 9
BASE_INTENTS = INTENT_GUILDS | INTENT_VOICE | INTENT_MESSAGES

WARN_LIMIT = 3                 # her 3 uyarıda otomatik susturma
WARN_TIMEOUT_MIN = 60
NEW_ACCOUNT_DAYS = 7           # bundan genç hesaplar log'da işaretlenir
RAID_JOINS = 8                 # RAID_WINDOW saniyede bu kadar katılım = uyarı
RAID_WINDOW = 60

# Kayıtsız üyelerin yalnızca bu kategorileri görmesi
OPEN_CATS = ("reg", "info")

# ---- KATEGORİLER ----
CATS = [
    ("reg", "KAYIT", ("kayit", "kayıt", "kayıtol")),
    ("info", "BİLGİLENDİRME", ("karanlığınkapısı", "bilgi")),
    ("roles", "ROLLER VE SEVİYE", ("roller",)),
    ("chat", "TOPLULUK", ("gölgelerarasında",)),
    ("media", "MEDYA VE PAYLAŞIM", ("eğlence",)),
    ("game", "OYUN ALANI", ("oyun",)),
    ("voice", "SES KANALLARI", ("fısıltılar", "ses")),
    ("support", "DESTEK MERKEZİ", ("yardımçığlığı", "destek")),
    ("staff", "YÖNETİM", ("bekçiler", "yetkili")),
]

# ---- KANALLAR ----
CHS = [
    ("regpick", "reg", 0, "│・kayıt-ol", ("kayıtol", "kayıt", "kayitol"), "Sunucuya erişmek için kayıt olun.", "ro", {}),

    ("welcome", "info", 0, "│・hoş-geldin", ("hoşgeldin",), "Sunucuya katılan yeni üyeler için karşılama ekranı.", "ro", {}),
    ("rules", "info", 0, "│・kurallar", ("kurallar", "karayasalar"), "Topluluk kuralları ve kullanım şartları.", "ro", {}),
    ("news", "info", 0, "│・duyurular", ("duyurular",), "Resmi sunucu duyuruları ve güncellemeler.", "ro", {}),
    ("events", "info", 0, "│・etkinlikler", ("etkinlikler",), "Planlanan topluluk etkinlikleri ve turnuvalar.", "ro", {}),

    ("rolesinfo", "roles", 0, "│・roller-ve-rütbeler", ("roller",), "Yönetim hiyerarşisi ve otomatik seviye sistemi detayları.", "ro", {}),
    ("rolepick", "roles", 0, "│・rol-seçimi", ("rolseç",), "Oyun, platform ve bildirim rollerini butonlar aracılığıyla yönetin.", "ro", {}),
    ("board", "roles", 0, "│・sıralama", ("sıralama",), "Mesaj ve ses süresi bazında en aktif üyeler.", "ro", {}),
    ("log", "roles", 0, "│・seviye-log", ("seviyelog",), "Rütbe atlayan üyelerin otomatik kayıtları.", "ro", {}),

    ("chat", "chat", 0, "│・genel-sohbet", ("genelsohbet", "karanlıksohbet"), "Genel topluluk sohbeti.", "", {}),
    ("intro", "chat", 0, "│・tanışma", ("tanışma",), "Yeni üyeler için kendini tanıtma alanı.", "", {}),
    ("discuss", "chat", 0, "│・fikir-ve-tartışma", ("tartışma",), "Belirli konular üzerine seviyeli tartışma ve fikir alışverişi.", "", {}),
    ("tech", "chat", 0, "│・yazılım-ve-teknoloji", ("yazılım", "teknoloji"), "Yazılım, donanım ve teknoloji sohbetleri.", "", {}),
    ("sports", "chat", 0, "│・spor-ve-gündem", ("spor", "gündem"), "Spor ve güncel konular üzerine sohbetler.", "", {}),
    ("bot", "chat", 0, "│・bot-komutları", ("botkomut", "botkomutları"), "Sistem ve seviye komutları (/level vb.) kullanım alanı.", "", {}),

    ("media", "media", 0, "│・medya-galerisi", ("medya", "medyapaylaşım", "korkunçmedya"), "Görsel, tasarım ve video paylaşımları.", "", {}),
    ("music", "media", 0, "│・müzik-önerileri", ("müzik",), "Müzik paylaşımları ve çalma listeleri.", "", {}),
    ("movies", "media", 0, "│・kültür-sanat", ("filmdizi", "meme"), "Film, dizi, kitap ve gündem sohbetleri.", "", {}),
    ("polls", "media", 0, "│・anketler", ("anketler",), "Topluluk oylamaları ve anketler.", "", {}),
    ("ideas", "media", 0, "│・öneri-ve-geri-bildirim", ("öneriler",), "Sunucu gelişimi için yapıcı önerileriniz.", "", {}),
    ("giveaway", "media", 0, "│・çekilişler", ("çekilişler", "cekilisler"), "Sunucu çekilişleri. Katılmak için butona tıklayın.", "ro", {}),

    ("gchat", "game", 0, "│・oyun-sohbet", ("oyunsohbet",), "Oyun gündemi ve genel oyun sohbeti.", "", {}),
    ("lfg", "game", 0, "│・takım-arama", ("takımarama",), "Oyunlar için takım arkadaşı bulma kanalı.", "", {}),
    ("clips", "game", 0, "│・oyun-klipleri", ("klipler",), "Oyun içi kayıtlar ve ekran görüntüleri.", "", {}),
    ("lobby1", "game", 2, "Oyun Odası 01", ("oyun1", "lobi1"), None, "", {}),
    ("lobby2", "game", 2, "Oyun Odası 02", ("oyun2", "lobi2"), None, "", {}),
    ("duo", "game", 2, "Duo (2 Kişilik)", ("duo",), None, "", {"user_limit": 2}),
    ("trio", "game", 2, "Trio (3 Kişilik)", ("trio",), None, "", {"user_limit": 3}),
    ("squad", "game", 2, "Squad (5 Kişilik)", ("squad",), None, "", {"user_limit": 5}),
    ("tourney", "game", 2, "Turnuva Odası", ("turnuva",), None, "", {}),

    ("v1", "voice", 2, "Genel Sohbet 01", ("genel1", "genelses1", "mezarlık1", "sohbet1"), None, "", {}),
    ("v2", "voice", 2, "Genel Sohbet 02", ("genel2", "genelses2", "mezarlık2", "sohbet2"), None, "", {}),
    ("v3", "voice", 2, "Genel Sohbet 03", ("genel3", "sohbet3"), None, "", {}),
    ("vmusic", "voice", 2, "Dinlenme ve Müzik", ("müzikodası",), None, "", {}),
    ("vstudy", "voice", 2, "Çalışma Odası", ("sessizçalışma",), None, "", {}),
    ("vcinema", "voice", 2, "Sinema Odası", ("sinema",), None, "", {}),
    ("vconf", "voice", 2, "Konferans Salonu", ("konferans",), None, "", {}),
    ("afk", "voice", 2, "AFK", ("afk", "ölüuyku"), None, "", {}),

    ("guide", "support", 0, "│・destek-rehberi", ("rehber", "destekrehberi", "yardımrehberi"), "Destek talebi oluşturma adımları.", "ro", {}),
    ("ticket", "support", 0, "│・bilet-aç", ("biletaç", "biletac", "ticket"), "Yönetimle özel görüşmek için destek bileti açın.", "ro", {}),
    ("faq", "support", 0, "│・sık-sorulan-sorular", ("sss",), "Topluluk ve sistem hakkında sık sorulan sorular.", "ro", {}),
    ("bugs", "support", 0, "│・hata-bildirimi", ("hatabildirimi",), "Teknik aksaklık ve bot hatalarını bildirme alanı.", "", {}),

    ("staffchat", "staff", 0, "│・yönetim-sohbet", ("yetkilisohbet", "bekçisohbet"), "Yönetim ekibi iç iletişim kanalı.", "staff", {}),
    ("modlog", "staff", 0, "│・denetim-kaydı", ("modlog",), "Otomatik moderasyon ve sistem kayıtları.", "staff", {}),
    ("reglog", "staff", 0, "│・kayıt-kaydı", ("kayıtlog", "kayitlog"), "Katılım, ayrılış ve kayıt işlemlerinin otomatik kayıtları.", "staff", {}),
    ("notes", "staff", 0, "│・yönetim-notları", ("yetkilinotlar",), "Toplantı ve süreç notları.", "staff", {}),
    ("staffvoice", "staff", 2, "Yönetim Toplantı", ("yetkilises", "bekçiodası"), None, "staff", {}),
]

# Bot modunda ID'si aranacak kanallar (anahtar -> CHS adı üzerinden slug ile eşleşir)
BOT_CHANNEL_KEYS = ("board", "log", "modlog", "reglog", "chat", "giveaway", "ticket")


# =====================================================================
#  YARDIMCILAR
# =====================================================================
def slug(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())


def call(method, path, body=None, reason=None):
    for _ in range(10):
        if body is not None:
            data = json.dumps(body).encode()
        else:
            data = b"" if method in ("PUT", "POST", "PATCH") else None
        headers = {"Authorization": "Bot " + TOKEN,
                   "Content-Type": "application/json",
                   "User-Agent": "DiscordBot (sunucu-bot, 5.0)"}
        if reason:
            headers["X-Audit-Log-Reason"] = urllib.parse.quote(reason[:400])
        req = urllib.request.Request(API + path, method=method, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req) as r:
                t = r.read()
                return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="ignore")
            if e.code == 429:
                try:
                    wait = float(json.loads(txt).get("retry_after", 1))
                except Exception:
                    wait = 2
                if wait > 5:
                    print(f"  ... Discord hız sınırı: {int(wait)} sn bekleniyor", flush=True)
                time.sleep(wait + 0.5)
                continue
            raise RuntimeError(f"{method} {path} -> {e.code}: {txt[:300]}")
    raise RuntimeError("Çok fazla yeniden deneme")


def emb(title, desc, color=ACCENT):
    return {"title": title, "description": desc, "color": color}


def ow(target, allow=0, deny=0, typ=0):
    return {"id": str(target), "type": typ, "allow": str(allow), "deny": str(deny)}


def step(msg):
    print("•", msg, flush=True)


def load_ayar():
    try:
        with open(AYAR_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_ayar(d):
    try:
        cur = load_ayar()
        cur.update(d)
        with open(AYAR_FILE, "w", encoding="utf-8") as f:
            json.dump(cur, f)
    except Exception:
        pass


def level_for(value, ladder):
    return sum(1 for e in ladder if value >= e[0])


def fmt_hours(minutes):
    return f"{minutes // 60} saat" if minutes % 60 == 0 else f"{minutes / 60:.1f} saat"


def fmt_min(m):
    return f"{m // 60} sa {m % 60} dk"


def snow_ts(sid):
    """Discord snowflake -> unix zamanı (saniye)."""
    return ((int(sid) >> 22) + 1420070400000) / 1000.0


def iso_in(minutes):
    t = time.time() + minutes * 60
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def roles_embed(by_name):
    def m(name):
        rid = by_name.get(name)
        return f"<@&{rid}>" if rid else name

    staff = "\n".join(f"{m(s[1])} — {s[7]}" for s in STAFF_SPECS)
    text_lines = "\n".join(f"{m(e[1])} — **{e[0]} mesaj**" for e in TEXT_LADDER)
    voice_lines = "\n".join(f"{m(e[1])} — **{fmt_hours(e[0])}**" for e in VOICE_LADDER)
    desc = ("**Yönetim Hiyerarşisi**\n" + staff + "\n\n"
            "**Kayıt Sistemi**\n"
            f"Yeni üyeler yalnızca Kayıt ve Bilgilendirme kategorilerini görür. **kayıt-ol** kanalındaki butonla kayıt olunduğunda {m(MEMBER_ROLE)} rolü verilir ve tüm kanallar açılır. Kayıt olmamış üyeler {m(UNREG_ROLE)} rolünde kalır.\n\n"
            "**Metin Rütbeleri** (Mesaj sayısına göre otomatik tanımlanır)\n" + text_lines + "\n\n"
            "**Ses Rütbeleri** (Ses kanallarında geçirilen aktif süreye göre tanımlanır)\n" + voice_lines + "\n\n"
            "**Kişisel Roller**\nOyun, platform ve bildirim tercihlerinizi **rol-seçimi** kanalından yönetebilirsiniz.\n\n"
            "**Sistem Kuralları**\n"
            f"• Spam koruması gereği mesajlar arasında en az **{MSG_COOLDOWN} saniye** bulunmalıdır.\n"
            "• Ses süresi sayımı için odada en az 2 aktif üye bulunmalıdır; AFK ve sağırlaştırılmış durumlar sayılmaz.\n"
            "• Üst rütbeye geçildiğinde bir önceki seviye rolü otomatik olarak kaldırılır.\n"
            "• Mevcut ilerlemenizi görmek için `/level` komutunu kullanabilirsiniz.")
    return emb("Roller ve Rütbe Sistemi", desc)


def commands_embed():
    desc = ("**Üye Komutları**\n"
            "`/level [uye]` — Mesaj ve ses aktivite profilini gösterir.\n\n"
            "**Yetkili Komutları**\n"
            "`/kayit uye isim` — Üyeyi manuel olarak kaydeder.\n"
            f"`/uyar uye sebep` — Uyarı verir. Her {WARN_LIMIT} uyarıda otomatik {WARN_TIMEOUT_MIN} dk susturma uygulanır.\n"
            "`/uyarilar uye` — Uyarı geçmişini listeler.\n"
            "`/uyarisil uye` — Uyarı geçmişini temizler.\n"
            "`/sustur uye dakika [sebep]` — Zaman aşımı uygular.\n"
            "`/susturkaldir uye` — Zaman aşımını kaldırır.\n"
            "`/at uye [sebep]` — Üyeyi sunucudan atar.\n"
            "`/yasakla uye [sebep]` — Üyeyi kalıcı olarak yasaklar.\n"
            "`/temizle adet` — Kanaldaki son mesajları siler (en fazla 100).\n"
            "`/cekilis sure odul [kazanan]` — Çekiliş başlatır (süre dakika cinsindendir).\n\n"
            "**Otomatik Sistemler**\n"
            "• Kayıt: kayıt-ol kanalındaki buton ile.\n"
            "• Destek bileti: bilet-aç kanalındaki buton ile.\n"
            "• Yeni hesap ve toplu katılım uyarıları yönetim kayıtlarına düşer.")
    return emb("Bot Komutları ve Sistemler", desc)


# =====================================================================
#  MOD 1: KUR
# =====================================================================
def kur():
    global TOKEN, GID
    print("=== Kurumsal Sunucu Kurulumu v5 ===\n")
    TOKEN = os.getenv("DISCORD_TOKEN") or getpass.getpass("Bot token (yazarken görünmez): ").strip()
    saved = load_ayar().get("gid", "")
    GID = os.getenv("DISCORD_GID") or (input(f"Sunucu ID [{saved}]: ").strip() or saved)
    save_ayar({"gid": GID})
    gid = GID

    mig = os.getenv("KAYIT_MEVCUT")
    if mig is None:
        mig = input("Mevcut üyelere 'Kayıtlı' rolü verilsin mi? (Kayıt kapısı açılınca kilitli kalmamaları için önerilir) [E/h]: ")
    give_existing = mig.strip().lower() not in ("h", "hayır", "hayir", "n", "no", "0")

    me_id = call("GET", "/users/@me")["id"]
    g = call("GET", f"/guilds/{gid}")
    sname = g["name"]
    step(f"Sunucu doğrulandı: {sname}")

    # ------------------------- ROLLER -------------------------
    roles = call("GET", f"/guilds/{gid}/roles")
    claimed = set()

    def ensure_role(name, color, perms, hoist, mentionable, legacy_exact=(), slugs=()):
        target = None
        for r in roles:
            if r["id"] in claimed or r["id"] == gid or r.get("managed"):
                continue
            if r["name"] in legacy_exact:
                target = r
                break
        if not target:
            sl = {slug(name)} | {slug(x) for x in slugs}
            for r in roles:
                if r["id"] in claimed or r["id"] == gid or r.get("managed"):
                    continue
                if slug(r["name"]) in sl:
                    target = r
                    break
        if target:
            patch = {}
            if target["name"] != name:
                patch["name"] = name
            if target.get("color") != color:
                patch["color"] = color
            if bool(target.get("hoist")) != hoist:
                patch["hoist"] = hoist
            if str(target.get("permissions", "0")) != str(perms):
                patch["permissions"] = str(perms)
            if patch:
                call("PATCH", f"/guilds/{gid}/roles/{target['id']}", patch)
                target.update(patch)
        else:
            target = call("POST", f"/guilds/{gid}/roles",
                          {"name": name, "color": color, "permissions": str(perms),
                           "hoist": hoist, "mentionable": mentionable})
            roles.append(target)
        claimed.add(target["id"])
        return target["id"]

    R = {}
    for key, name, color, perms, hoist, legacy, sl, _ in STAFF_SPECS:
        R[key] = ensure_role(name, color, perms, hoist, False, legacy, sl)
    R["member"] = ensure_role(MEMBER_ROLE, 0, 0, False, False)
    R["unreg"] = ensure_role(UNREG_ROLE, 0x7F8C8D, 0, False, False)
    text_ids = [ensure_role(e[1], e[2], 0, False, False, (), e[3]) for e in TEXT_LADDER]
    voice_ids = [ensure_role(e[1], e[2], 0, False, False, (), e[3]) for e in VOICE_LADDER]
    self_ids = {}
    for _, _, items in SELF_GROUPS:
        for name, color in items:
            self_ids[name] = ensure_role(name, color, 0, False, name.endswith("Bildirimi"))
    step("Roller yapılandırıldı (Yönetim, Kayıt, Metin/Ses Rütbeleri, Tercih Rolleri)")

    # Rol Hiyerarşisi Sıralaması
    order = [R[k] for k in ("owner", "admin", "mod", "trainee", "support", "member")]
    order += list(reversed(text_ids)) + list(reversed(voice_ids))
    for _, _, items in SELF_GROUPS:
        order += [self_ids[n] for n, _ in items]
    order.append(R["unreg"])
    order.append(R["muted"])
    try:
        cur = call("GET", f"/guilds/{gid}/roles")
        bot_role = next((r for r in cur if (r.get("tags") or {}).get("bot_id") == me_id), None)
        if bot_role and bot_role["position"] - 1 >= len(order):
            top = bot_role["position"] - 1
            call("PATCH", f"/guilds/{gid}/roles",
                 [{"id": rid, "position": top - i} for i, rid in enumerate(order)])
            step("Rol hiyerarşisi sıralandı")
        else:
            print("  ! Rol sırası ayarlanamadı. Sunucu Ayarları > Roller bölümünden bot rolünü en üste taşıyıp komutu tekrar çalıştırın.")
    except Exception as e:
        print("  ! Rol sırası güncellenemedi:", e)

    # Mevcut üyelere Kayıtlı rolü (kayıt kapısı kilitlemesin diye)
    if give_existing:
        try:
            after = "0"
            given = 0
            while True:
                page = call("GET", f"/guilds/{gid}/members?limit=1000&after={after}")
                if not page:
                    break
                for m in page:
                    after = m["user"]["id"]
                    if R["member"] in (m.get("roles") or []):
                        continue
                    try:
                        call("PUT", f"/guilds/{gid}/members/{after}/roles/{R['member']}")
                        given += 1
                        if given % 25 == 0:
                            print(f"  ... {given} üyeye rol verildi", flush=True)
                    except Exception as ex:
                        print("  ! Rol verilemedi:", ex)
                if len(page) < 1000:
                    break
            step(f"Mevcut üyelere '{MEMBER_ROLE}' rolü verildi ({given} üye)")
        except Exception as e:
            print("  ! Mevcut üyeler listelenemedi (Developer Portal'da Server Members Intent açık mı?):", e)
            print("    Kapı kapanınca kayıtsız kalanlar kayıt-ol kanalından kayıt olabilir.")

    # ------------------------- KATEGORİLER -------------------------
    chans = call("GET", f"/guilds/{gid}/channels")

    def by_slug(sl_set, types):
        for c in chans:
            if c["type"] in types and slug(c["name"]) in sl_set:
                return c
        return None

    def put_ow(cid, target, allow=0, deny=0):
        try:
            call("PUT", f"/channels/{cid}/permissions/{target}",
                 {"type": 0, "allow": str(allow), "deny": str(deny)})
        except Exception:
            pass

    staff_keys = ("owner", "admin", "mod", "trainee", "support")
    staff_allow = VIEW | SEND | HIST | CONNECT | SPEAK
    staff_ow = [ow(gid, deny=VIEW)] + [ow(R[k], allow=staff_allow) for k in staff_keys]
    muted_ow = [ow(R["muted"], deny=MUTED_DENY)]

    CAT = {}
    for key, name, extra in CATS:
        c = by_slug({slug(name)} | set(extra), (4,))
        if c:
            if c["name"] != name:
                call("PATCH", f"/channels/{c['id']}", {"name": name})
                c["name"] = name
        else:
            base = staff_ow if key == "staff" else muted_ow
            c = call("POST", f"/guilds/{gid}/channels",
                     {"name": name, "type": 4, "permission_overwrites": base})
            chans.append(c)
        CAT[key] = c["id"]
    step("Kategoriler oluşturuldu")

    def cat_ow(pid):
        c = next((x for x in chans if x["id"] == pid), None)
        return list(c.get("permission_overwrites", [])) if c else []

    # ------------------------- KANALLAR -------------------------
    CH = {}
    for key, cat, typ, name, sls, topic, flag, extra in CHS:
        types = TEXT if typ in (0, 5) else (VOICE if typ in (2, 13) else (typ,))
        c = by_slug({slug(name)} | set(sls), types)
        if c:
            patch = {}
            if c["name"].lower() != name.lower():
                patch["name"] = name
            if topic and typ == 0 and c.get("topic") != topic:
                patch["topic"] = topic
            if c.get("parent_id") != CAT[cat]:
                patch["parent_id"] = CAT[cat]
            if patch:
                call("PATCH", f"/channels/{c['id']}", patch)
                c.update(patch)
        else:
            body = {"name": name, "type": typ, "parent_id": CAT[cat],
                    "permission_overwrites": cat_ow(CAT[cat])}
            if topic and typ == 0:
                body["topic"] = topic
            body.update(extra)
            c = call("POST", f"/guilds/{gid}/channels", body)
            chans.append(c)
        CH[key] = c

    # Destek Forumu
    forum = by_slug({"destek", "destektalepleri"}, (15,))
    if forum:
        if forum["name"].lower() != "│・destek-talepleri":
            call("PATCH", f"/channels/{forum['id']}", {"name": "│・destek-talepleri"})
            forum["name"] = "│・destek-talepleri"
    else:
        txt = by_slug({"destektalepleri"}, TEXT)
        if txt:
            if txt["name"].lower() != "│・destek-talepleri":
                call("PATCH", f"/channels/{txt['id']}", {"name": "│・destek-talepleri"})
                txt["name"] = "│・destek-talepleri"
            forum = txt
        else:
            try:
                forum = call("POST", f"/guilds/{gid}/channels", {
                    "name": "│・destek-talepleri", "type": 15, "parent_id": CAT["support"],
                    "topic": "Sorununuzu açıklayıcı bir başlıkla paylaşın ve uygun etiketi seçin.",
                    "available_tags": [{"name": "Soru"}, {"name": "Teknik Sorun"}, {"name": "Öneri"},
                                       {"name": "Çözüldü"}]})
            except Exception:
                forum = call("POST", f"/guilds/{gid}/channels", {
                    "name": "│・destek-talepleri", "type": 0, "parent_id": CAT["support"],
                    "topic": "Destek talepleri ve üye yardımlaşma alanı."})
            chans.append(forum)
    CH["forum"] = forum

    # Sayaç kanalları (kilitli ses kanalları; isimleri bot günceller)
    def ensure_counter(prefix, initial):
        try:
            c = next((x for x in chans if x["type"] == 2 and x["name"].startswith(prefix)), None)
            if not c:
                c = call("POST", f"/guilds/{gid}/channels", {
                    "name": initial, "type": 2, "parent_id": CAT["info"],
                    "permission_overwrites": [ow(gid, allow=VIEW, deny=CONNECT)]})
                chans.append(c)
            else:
                if c.get("parent_id") != CAT["info"]:
                    call("PATCH", f"/channels/{c['id']}", {"parent_id": CAT["info"]})
                put_ow(c["id"], gid, allow=VIEW, deny=CONNECT)
        except Exception as e:
            print("  ! Sayaç kanalı kurulamadı:", e)

    ensure_counter("Üye Sayısı", "Üye Sayısı: 0")
    ensure_counter("Seste:", "Seste: 0")
    step("Kanallar minimalist düzene geçirildi")

    # ------------------------- İZİNLER -------------------------
    post_roles = [R["owner"], R["admin"], R["mod"]]
    for key, cat, typ, name, sls, topic, flag, extra in CHS:
        cid = CH[key]["id"]
        gated = cat not in OPEN_CATS and flag != "staff"
        if flag == "staff":
            put_ow(cid, gid, deny=VIEW)
            for k in staff_keys:
                put_ow(cid, R[k], allow=staff_allow)
        elif flag == "ro":
            put_ow(cid, gid, deny=READONLY_DENY | (VIEW if gated else 0))
            if gated:
                put_ow(cid, R["member"], allow=VIEW | HIST)
            for k in staff_keys:
                allow = (VIEW | HIST) if gated else 0
                if R[k] in post_roles:
                    allow |= SEND
                if allow:
                    put_ow(cid, R[k], allow=allow)
        else:
            if gated:
                put_ow(cid, gid, deny=VIEW)
                put_ow(cid, R["member"], allow=VIEW | HIST)
                for k in staff_keys:
                    put_ow(cid, R[k], allow=VIEW | HIST)
            put_ow(cid, R["muted"], deny=MUTED_DENY)

    # Kategori ve forum izinleri (kayıt kapısı)
    for k in staff_keys:
        put_ow(CAT["staff"], R[k], allow=staff_allow)
    for ckey, cid in CAT.items():
        if ckey in OPEN_CATS or ckey == "staff":
            continue
        put_ow(cid, gid, deny=VIEW)
        put_ow(cid, R["member"], allow=VIEW | HIST)
        for k in staff_keys:
            put_ow(cid, R[k], allow=VIEW | HIST)
    fid = CH["forum"]["id"]
    put_ow(fid, gid, deny=VIEW)
    put_ow(fid, R["member"], allow=VIEW | HIST)
    for k in staff_keys:
        put_ow(fid, R[k], allow=VIEW | HIST)
    put_ow(fid, R["muted"], deny=MUTED_DENY)
    step("Kanal ve kategori izinleri tanımlandı (kayıt kapısı aktif)")

    try:
        call("PATCH", f"/guilds/{gid}/channels",
             [{"id": CAT[k], "position": i} for i, (k, _, _) in enumerate(CATS)])
    except Exception:
        pass

    # ------------------------- BİLGİLENDİRME MESAJLARI -------------------------
    def bot_msgs(cid):
        msgs = call("GET", f"/channels/{cid}/messages?limit=50")
        return [m for m in msgs if (m.get("author") or {}).get("id") == me_id]

    def refresh(key, embeds, pin=False, components=None):
        cid = CH[key]["id"]
        body = {"embeds": embeds}
        if components is not None:
            body["components"] = components
        try:
            mine = next((m for m in bot_msgs(cid) if m.get("embeds")), None)
            if mine:
                call("PATCH", f"/channels/{cid}/messages/{mine['id']}", body)
                mid = mine["id"]
            else:
                mid = call("POST", f"/channels/{cid}/messages", body)["id"]
            if pin:
                try:
                    call("PUT", f"/channels/{cid}/pins/{mid}")
                except Exception:
                    pass
        except Exception as e:
            print("  ! Mesaj güncellenemedi:", e)

    def mention(key):
        return "<#%s>" % CH[key]["id"]

    def button(label, custom_id, style=2):
        return {"type": 1, "components": [{"type": 2, "style": style, "label": label, "custom_id": custom_id}]}

    refresh("regpick", [emb(
        "Sunucu Kaydı",
        "Sunucunun tüm kanallarına erişmek için kayıt olmanız gerekir.\n\n"
        f"1. Önce {mention('rules')} kanalındaki kuralları okuyun.\n"
        "2. Aşağıdaki **Kayıt Ol** butonuna tıklayın.\n"
        "3. Açılan formda sunucuda görünecek adınızı yazın ve kuralları kabul ettiğinizi onaylayın.\n\n"
        "Kaydınız tamamlandığında adınız güncellenir ve tüm kanallar açılır.")],
        pin=True, components=[button("Kayıt Ol", "reg:open", 3)])

    refresh("welcome", [emb(
        f"{sname} — Hoş Geldiniz",
        "Topluluğumuza katıldığınız için teşekkür ederiz.\n\n"
        f"• **Kayıt:** {mention('regpick')}\n"
        f"• **Topluluk Kuralları:** {mention('rules')}\n"
        f"• **Rol ve Bildirim Seçimi:** {mention('rolepick')}\n"
        f"• **Rütbe ve Seviye Sistemi:** {mention('rolesinfo')}\n"
        f"• **Destek ve Yardım:** {mention('guide')}")])

    refresh("rules", [emb("Topluluk Kuralları", "\n\n".join([
        "**1. Saygı ve Nezaket:** Tüm üyelere karşı saygılı bir dil kullanın. Hakaret, aşağılama ve taciz kesinlikle yasaktır.",
        "**2. Ayrımcılık Yasağı:** Dil, din, ırk, cinsiyet veya herhangi bir kişisel özellik üzerinden ayrımcılık yapılamaz.",
        "**3. Spam ve Reklam:** Gereksiz mesaj tekrarı, izinsiz davet bağlantıları ve ticari reklamlar yasaktır.",
        "**4. İçerik Standartları:** Müstehcen (+18), şiddet içerikli veya yasa dışı materyal paylaşımı yasaktır.",
        "**5. Kişisel Verilerin Gizliliği:** Kendinize veya başkalarına ait özel bilgileri (telefon, adres, kimlik vb.) paylaşmayın.",
        "**6. Kanal Düzeni:** Paylaşımlarınızı ilgili kategorideki doğru kanallarda gerçekleştirin.",
        "**7. Kayıt ve Kimlik:** Kayıt sırasında uygunsuz, yanıltıcı veya başkasını taklit eden isim kullanılamaz.",
        "**8. Yönetim Kararları:** Moderasyon kararlarına yönelik itirazlarınızı destek kanalı üzerinden iletin.",
        "",
        "Kurallara uyulmaması durumunda uyarı, süreli kısıtlama veya kalıcı uzaklaştırma uygulanır. Discord Hizmet Şartları bu sunucuda da geçerlidir."]))], pin=True)

    refresh("news", [emb("Resmi Duyurular", "Sunucu güncellemeleri ve önemli duyurular bu kanal üzerinden paylaşılır.")])
    refresh("events", [emb(
        "Topluluk Etkinlikleri",
        "Planlanan turnuva, söyleşi ve etkinlik takvimi burada yayınlanır.\n"
        f"Bildirim almak için {mention('rolepick')} kanalından ilgili rolü seçebilirsiniz.")])
    refresh("guide", [emb(
        "Destek Merkezi Rehberi",
        f"1. Öncelikle {mention('faq')} kanalındaki yanıtları inceleyin.\n"
        f"2. Aradığınız cevabı bulamazsanız {mention('forum')} kanalında yeni bir başlık açın.\n"
        f"3. Yönetimle **özel** görüşmeniz gerekiyorsa {mention('ticket')} kanalından bilet açın.\n"
        "4. Sorununuz çözüme kavuştuğunda gönderiye **Çözüldü** etiketini ekleyin.\n\n"
        "Acil durumlar dışında yönetim ekibini doğrudan etiketlememeye özen gösterin.")], pin=True)
    refresh("ticket", [emb(
        "Destek Bileti",
        "Yönetim ekibiyle özel olarak görüşmek için aşağıdaki butona tıklayın.\n\n"
        "• Yalnızca siz ve yetkili ekip görebileceği bir kanal açılır.\n"
        "• Her üye aynı anda yalnızca bir açık bilet bulundurabilir.\n"
        "• Konu çözüldüğünde bileti **Bileti Kapat** butonuyla kapatabilirsiniz.")],
        pin=True, components=[button("Bilet Aç", "tk:open", 1)])
    refresh("faq", [emb(
        "Sık Sorulan Sorular",
        f"**Yetkili ekibe nasıl ulaşabilirim?**\n{mention('ticket')} kanalından bilet açabilir veya {mention('forum')} kanalından destek talebi oluşturabilirsiniz.\n\n"
        "**Kısıtlama cezasını nasıl sorgulayabilirim?**\nDestek merkezi üzerinden durumunuzu açıklayan bir talep açabilirsiniz.\n\n"
        f"**Kanalları göremiyorum, neden?**\n{mention('regpick')} kanalından kayıt olmanız gerekir.\n\n"
        f"**Rütbe ve roller nasıl kazanılır?**\nSeviye rütbeleri aktifliğinize göre otomatik tanımlanır. İsteğe bağlı roller {mention('rolepick')} kanalından alınabilir.")])
    refresh("staffchat", [emb(
        "Yönetim Bilgi Paneli",
        f"Sistem ve moderasyon kayıtları otomatik olarak {mention('modlog')} kanalına, katılım ve kayıt kayıtları {mention('reglog')} kanalına aktarılır.\n\n"
        "Süreli müdahaleler için `/sustur` veya Discord'un yerleşik *Zaman Aşımı* özelliğini, kalıcı yazma kısıtlamaları için **Kısıtlı** rolünü kullanın. Komut listesi için bot-komutları kanalına bakın.")])
    refresh("bot", [commands_embed()], pin=True)

    # Roller Bilgi Mesajı
    by_name = {r["name"]: r["id"] for r in roles}
    try:
        info = roles_embed(by_name)
        cid = CH["rolesinfo"]["id"]
        mine = next((m for m in bot_msgs(cid) if m.get("embeds")), None)
        if mine:
            call("PATCH", f"/channels/{cid}/messages/{mine['id']}", {"embeds": [info]})
            mid = mine["id"]
        else:
            mid = call("POST", f"/channels/{cid}/messages", {"embeds": [info]})["id"]
        try:
            call("PUT", f"/channels/{cid}/pins/{mid}")
        except Exception:
            pass
    except Exception as e:
        print("  ! Roller mesajı güncellenemedi:", e)

    # Emojisiz, Sade Rol Seçim Butonları
    try:
        cid = CH["rolepick"]["id"]
        for m in bot_msgs(cid):
            try:
                call("DELETE", f"/channels/{cid}/messages/{m['id']}")
            except Exception:
                pass
        for title, desc, items in SELF_GROUPS:
            buttons = [{"type": 2, "style": 2, "label": n, "custom_id": f"rol:{self_ids[n]}"} for n, _ in items]
            rows = [{"type": 1, "components": buttons[i:i + 5]} for i in range(0, len(buttons), 5)]
            call("POST", f"/channels/{cid}/messages",
                 {"embeds": [emb(title, desc)], "components": rows})
    except Exception as e:
        print("  ! Rol seçim paneli oluşturulamadı:", e)
    step("Bilgilendirme mesajları, kayıt ve bilet panelleri hazır")

    # ------------------------- AUTOMOD -------------------------
    ex = [R["owner"], R["admin"], R["mod"]]
    try:
        existing = call("GET", f"/guilds/{gid}/auto-moderation/rules")
    except Exception as e:
        existing = None
        print("  ! AutoMod kuralları okunamadı:", e)
    if existing is not None:
        names = {r["name"] for r in existing}
        alert = CH["modlog"]["id"]
        rules = [
            {"name": "Sistem: Spam Koruması", "event_type": 1, "trigger_type": 3,
             "trigger_metadata": {}, "actions": [{"type": 1}]},
            {"name": "Sistem: Davet Bağlantısı Engeli", "event_type": 1, "trigger_type": 1,
             "trigger_metadata": {"keyword_filter": ["*discord.gg/*", "*discord.com/invite/*", "*discordapp.com/invite/*"]},
             "actions": [{"type": 1, "metadata": {"custom_message": "Davet bağlantısı paylaşımı yasaktır."}},
                         {"type": 2, "metadata": {"channel_id": alert}}]},
            {"name": "Sistem: Toplu Etiket Koruması", "event_type": 1, "trigger_type": 5,
             "trigger_metadata": {"mention_total_limit": 6},
             "actions": [{"type": 1}, {"type": 3, "metadata": {"duration_seconds": 600}}]},
            {"name": "Sistem: Uygunsuz İçerik Filtresi", "event_type": 1, "trigger_type": 4,
             "trigger_metadata": {"presets": [1, 2, 3]},
             "actions": [{"type": 1}, {"type": 2, "metadata": {"channel_id": alert}}]},
        ]
        made = 0
        for rule in rules:
            if rule["name"] in names:
                continue
            rule["enabled"] = True
            rule["exempt_roles"] = ex
            try:
                call("POST", f"/guilds/{gid}/auto-moderation/rules", rule)
                made += 1
            except Exception as e:
                print(f"  ! AutoMod kuralı oluşturulamadı ({rule['name']}):", e)
        for r in existing:
            try:
                call("PATCH", f"/guilds/{gid}/auto-moderation/rules/{r['id']}", {"exempt_roles": ex})
            except Exception:
                pass
        step(f"AutoMod kuralları hazır ({made} yeni kural)")

    print("\n✅ KURULUM TAMAMLANDI")
    print("Önemli: Developer Portal > Bot > 'Server Members Intent' açık olmalı.")
    print("Kayıt, bilet, moderasyon ve çekiliş sistemlerini aktif etmek için bot modunu başlatın:")
    print("  python ~/storage/downloads/sunucu4.py bot")


# =====================================================================
#  MOD 2: BOT (Seviye + Kayıt + Moderasyon + Bilet + Çekiliş)
# =====================================================================
stats = {"users": {}, "lb_msg": None, "warns": {}, "tickets": {}, "giveaways": {}, "reg": {}}
state = {"vs": {}, "afk": None, "bot_users": set(), "app": None, "cmds": False,
         "joins": [], "raid_alert": 0.0, "intents": BASE_INTENTS | INTENT_MEMBERS,
         "stat_names": {}}
ROLE_IDS = {}
SELF_ROLE_IDS = {}
STAFF_ROLE = {}
REG_IDS = {}
CH = {}
BG = set()
ENDING = set()


def load_stats():
    global stats
    try:
        with open(STATS_FILE, encoding="utf-8") as f:
            stats = json.load(f)
    except Exception:
        stats = {}
    stats.setdefault("users", {})
    stats.setdefault("lb_msg", None)
    stats.setdefault("warns", {})
    stats.setdefault("tickets", {})
    stats.setdefault("giveaways", {})
    stats.setdefault("reg", {})


def save_stats():
    try:
        tmp = STATS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(stats, f)
        os.replace(tmp, STATS_FILE)
    except Exception as e:
        print("  ! İstatistik kaydedilemedi:", e)


def U(uid):
    return stats["users"].setdefault(uid, {"msg": 0, "voice": 0, "lt": 0, "lv": 0, "last": 0})


def spawn(fn, *args):
    loop = asyncio.get_running_loop()
    fut = loop.run_in_executor(None, fn, *args)
    BG.add(fut)
    fut.add_done_callback(BG.discard)


def post_log(key, title, desc, fields=None):
    cid = CH.get(key)
    if not cid:
        return
    e = emb(title, desc)
    if fields:
        e["fields"] = fields
    try:
        call("POST", f"/channels/{cid}/messages", {"embeds": [e], "allowed_mentions": {"parse": []}})
    except Exception as ex:
        print("  ! Log gönderilemedi:", ex)


def dm(uid, text):
    try:
        ch = call("POST", "/users/@me/channels", {"recipient_id": uid})
        call("POST", f"/channels/{ch['id']}/messages", {"embeds": [emb(GNAME, text)]})
    except Exception:
        pass


# ---------------------------- SEVİYE MOTORU ----------------------------
def grant_sync(kind, uid, lvl):
    ladder = TEXT_LADDER if kind == "text" else VOICE_LADDER
    ids = ROLE_IDS.get(kind)
    if not ids:
        return
    try:
        call("PUT", f"/guilds/{GID}/members/{uid}/roles/{ids[lvl - 1]}")
    except Exception as e:
        print("  ! Rol tanımlanamadı:", e)
        return
    for i, rid in enumerate(ids):
        if i != lvl - 1:
            try:
                call("DELETE", f"/guilds/{GID}/members/{uid}/roles/{rid}")
            except Exception:
                pass
    if CH.get("log"):
        try:
            call("POST", f"/channels/{CH['log']}/messages", {
                "embeds": [emb("Rütbe Yükseltmesi", f"<@{uid}> yeni rütbeye ulaştı: **{ladder[lvl - 1][1]}**")],
                "allowed_mentions": {"parse": []}})
        except Exception:
            pass


def check_levels(uid):
    u = U(uid)
    lt = level_for(u["msg"], TEXT_LADDER)
    if lt > u["lt"]:
        u["lt"] = lt
        spawn(grant_sync, "text", uid, lt)
    lv = level_for(int(u["voice"] // 60), VOICE_LADDER)
    if lv > u["lv"]:
        u["lv"] = lv
        spawn(grant_sync, "voice", uid, lv)


def on_message(d):
    if d.get("guild_id") != GID:
        return
    a = d.get("author") or {}
    if not a.get("id") or a.get("bot") or d.get("webhook_id"):
        if a.get("bot") and a.get("id"):
            state["bot_users"].add(a["id"])
        return
    u = U(a["id"])
    now = time.time()
    if now - u["last"] < MSG_COOLDOWN:
        return
    u["last"] = now
    u["msg"] += 1
    check_levels(a["id"])


def flush_voice_until(now):
    groups = {}
    for uid, s in list(state["vs"].items()):
        if not s["ch"] or s["ch"] == state["afk"] or s["bot"]:
            continue
        groups.setdefault(s["ch"], []).append(uid)

    for uids in groups.values():
        active_count = len(uids)
        for uid in uids:
            s = state["vs"][uid]
            elapsed = max(0.0, now - s["ts"])
            s["ts"] = now
            if active_count >= 2 and not s["deaf"] and elapsed > 0:
                U(uid)["voice"] += elapsed
                check_levels(uid)


def set_vs(d):
    now = time.time()
    flush_voice_until(now)
    uid = d.get("user_id")
    if not uid:
        return
    ch = d.get("channel_id")
    if not ch:
        state["vs"].pop(uid, None)
        return
    member_user = ((d.get("member") or {}).get("user")) or {}
    if member_user.get("bot"):
        state["bot_users"].add(uid)
    is_bot = uid in state["bot_users"] or bool(member_user.get("bot"))
    state["vs"][uid] = {
        "ch": ch,
        "deaf": bool(d.get("self_deaf") or d.get("deaf")),
        "bot": is_bot,
        "ts": now
    }


def update_board():
    if not CH.get("board"):
        return
    users = stats["users"]

    def fmt(items, key, voice=False):
        rows = []
        for i, (uid, r) in enumerate(items, 1):
            if r[key] <= 0:
                continue
            if voice:
                val = fmt_min(int(r[key] // 60))
            else:
                val = f"{r[key]:,} mesaj".replace(",", ".")
            rows.append(f"`{i:02d}.` <@{uid}> — {val}")
        return "\n".join(rows) or "Henüz kayıt bulunmuyor."

    top_m = sorted(users.items(), key=lambda x: -x[1]["msg"])[:10]
    top_v = sorted(users.items(), key=lambda x: -x[1]["voice"])[:10]
    e = {"title": "Aktiflik Sıralaması", "color": ACCENT,
         "fields": [{"name": "Metin Sıralaması", "value": fmt(top_m, "msg")[:1000]},
                    {"name": "Ses Sıralaması", "value": fmt(top_v, "voice", True)[:1000]}],
         "footer": {"text": "Veriler her 5 dakikada bir otomatik güncellenir."}}
    body = {"embeds": [e], "allowed_mentions": {"parse": []}}
    try:
        if stats.get("lb_msg"):
            call("PATCH", f"/channels/{CH['board']}/messages/{stats['lb_msg']}", body)
            return
    except Exception:
        stats["lb_msg"] = None
    try:
        m = call("POST", f"/channels/{CH['board']}/messages", body)
        stats["lb_msg"] = m.get("id")
    except Exception as ex:
        print("  ! Sıralama tablosu güncellenemedi:", ex)


def update_counters():
    total = None
    try:
        total = call("GET", f"/guilds/{GID}?with_counts=true").get("approximate_member_count")
    except Exception:
        pass
    voice = sum(1 for s in list(state["vs"].values()) if s["ch"] and not s["bot"])
    items = (("stat_members", f"Üye Sayısı: {total}" if total is not None else None),
             ("stat_voice", f"Seste: {voice}"))
    for key, text in items:
        cid = CH.get(key)
        if not cid or text is None or state["stat_names"].get(key) == text:
            continue
        try:
            call("PATCH", f"/channels/{cid}", {"name": text})
            state["stat_names"][key] = text
        except Exception:
            pass


def prune_stats():
    now = time.time()
    for mid, g in list(stats["giveaways"].items()):
        if g.get("done") and g.get("end", 0) < now - 2 * 86400:
            stats["giveaways"].pop(mid, None)


async def ticker():
    n = 0
    loop = asyncio.get_running_loop()
    while True:
        await asyncio.sleep(60)
        flush_voice_until(time.time())
        save_stats()
        n += 1
        if n % 5 == 0:
            await loop.run_in_executor(None, update_board)
        if n % 10 == 0:
            await loop.run_in_executor(None, update_counters)
        if n % 60 == 0:
            prune_stats()


async def giveaway_watch():
    while True:
        await asyncio.sleep(10)
        now = time.time()
        for mid, g in list(stats["giveaways"].items()):
            if not g.get("done") and g.get("end", 0) <= now and mid not in ENDING:
                ENDING.add(mid)
                spawn(giveaway_end, mid)


# ---------------------------- ETKİLEŞİM YARDIMCILARI ----------------------------
def ctx(d):
    data = d.get("data") or {}
    member = d.get("member") or {}
    uid = (member.get("user") or {}).get("id")
    opts = {o.get("name"): o.get("value") for o in data.get("options") or []}
    return d["id"], d["token"], member, uid, opts


def has_perm(member, bit):
    try:
        p = int(member.get("permissions") or 0)
    except Exception:
        p = 0
    return bool(p & ADMIN or p & bit)


def respond(iid, token, data, typ=4):
    try:
        call("POST", f"/interactions/{iid}/{token}/callback", {"type": typ, "data": data})
    except Exception as ex:
        print("  ! Etkileşim yanıtlanamadı:", ex)


def say(d, text, embeds=None):
    payload = {"content": text, "flags": 64, "allowed_mentions": {"parse": []}}
    if embeds:
        payload["embeds"] = embeds
    respond(d["id"], d["token"], payload)


def defer(d):
    """Uzun sürecek işlemlerde 3 sn sınırını aşmamak için ephemeral 'düşünüyor' yanıtı."""
    respond(d["id"], d["token"], {"flags": 64}, typ=5)


def edit_original(token, data):
    data = dict(data)
    data.setdefault("allowed_mentions", {"parse": []})
    try:
        call("PATCH", f"/webhooks/{state['app']}/{token}/messages/@original", data)
    except Exception as ex:
        print("  ! Yanıt düzenlenemedi:", ex)


def resolved_user(d, tid):
    return (((d.get("data") or {}).get("resolved") or {}).get("users") or {}).get(tid) or {}


# ---------------------------- /level ----------------------------
def level_embed(uid):
    flush_voice_until(time.time())
    r = stats["users"].get(uid) or {"msg": 0, "voice": 0}
    msgs = r["msg"]
    mins = int(r["voice"] // 60)

    def rank(key):
        if r[key] <= 0:
            return "—"
        return "#%d" % (1 + sum(1 for x in stats["users"].values() if x[key] > r[key]))

    def block(kind, ladder, value, unit_fmt):
        lvl = level_for(value, ladder)
        ids = ROLE_IDS.get(kind)
        if lvl == 0:
            role = "Rütbe Yok"
        elif ids:
            role = f"<@&{ids[lvl - 1]}>"
        else:
            role = ladder[lvl - 1][1]
        if lvl >= len(ladder):
            nxt = "Maksimum rütbeye ulaşıldı."
        else:
            e = ladder[lvl]
            nxt = f"Sonraki rütbe: **{e[1]}** ({unit_fmt(e[0] - value)} kaldı)"
        return lvl, role, nxt

    tl, trole, tnext = block("text", TEXT_LADDER, msgs, lambda n: f"{n} mesaj")
    vl, vrole, vnext = block("voice", VOICE_LADDER, mins, fmt_min)
    fields = [
        {"name": "Metin İstatistikleri",
         "value": f"Toplam Mesaj: **{msgs}**\nRütbe: **{tl}/{len(TEXT_LADDER)}** ({trole})\nSıralama: **{rank('msg')}**\n{tnext}"},
        {"name": "Ses İstatistikleri",
         "value": f"Toplam Süre: **{fmt_min(mins)}**\nRütbe: **{vl}/{len(VOICE_LADDER)}** ({vrole})\nSıralama: **{rank('voice')}**\n{vnext}"},
    ]
    return {"title": "Üye Aktivite Profili", "description": f"<@{uid}>", "color": ACCENT, "fields": fields}


def h_level(d):
    iid, token, member, uid, opts = ctx(d)
    target = opts.get("uye") or uid
    respond(iid, token, {"embeds": [level_embed(target)], "flags": 64, "allowed_mentions": {"parse": []}})


# ---------------------------- ROL SEÇİMİ ----------------------------
def toggle_role(d):
    iid, token, member, uid, _ = ctx(d)
    rid = (d.get("data") or {}).get("custom_id", "")[4:]
    has = rid in (member.get("roles") or [])
    name = SELF_ROLE_IDS.get(rid, "rol")
    try:
        call("DELETE" if has else "PUT", f"/guilds/{GID}/members/{uid}/roles/{rid}")
        txt = f"**{name}** rolü profilinizden kaldırıldı." if has else f"**{name}** rolü profilinize eklendi."
    except Exception as ex:
        print("  ! Rol işlemi başarısız:", ex)
        txt = "Rol güncellenemedi. Lütfen yönetim ekibine bildirin."
    say(d, txt)


# ---------------------------- KAYIT SİSTEMİ ----------------------------
def clean_name(s):
    s = "".join(" " if ch in "\n\r\t" else ch for ch in (s or ""))
    s = "".join(ch for ch in s if ch not in "<>@#:`*_~|\\")
    s = " ".join(s.split())
    return s[:24]


def invalid_name(s):
    low = s.lower()
    return len(s) < 2 or any(x in low for x in ("http", "discord.gg", "www."))


def do_register(uid, name, by=None):
    """Üyeyi kaydeder. Takma ad değiştirilebildiyse True döner."""
    mid = REG_IDS.get("member")
    if not mid:
        raise RuntimeError("'Kayıtlı' rolü bulunamadı. Önce 'kur' modunu çalıştırın.")
    call("PUT", f"/guilds/{GID}/members/{uid}/roles/{mid}")
    if REG_IDS.get("unreg"):
        try:
            call("DELETE", f"/guilds/{GID}/members/{uid}/roles/{REG_IDS['unreg']}")
        except Exception:
            pass
    nick_ok = True
    try:
        call("PATCH", f"/guilds/{GID}/members/{uid}", {"nick": name}, reason="Kayıt")
    except Exception:
        nick_ok = False
    stats["reg"][uid] = {"name": name, "ts": time.time(), "by": by}
    how = f"Yetkili: <@{by}>" if by else "Kendi kendine (buton)"
    post_log("reglog", "Yeni Kayıt", f"<@{uid}> kaydı tamamlandı.",
             [{"name": "Görünen İsim", "value": name, "inline": True},
              {"name": "Kayıt Yöntemi", "value": how, "inline": True}])
    if CH.get("chat"):
        try:
            call("POST", f"/channels/{CH['chat']}/messages",
                 {"content": f"<@{uid}> aramıza katıldı. Hoş geldin!",
                  "allowed_mentions": {"users": [uid]}})
        except Exception:
            pass
    return nick_ok


def reg_open(d):
    iid, token, member, uid, _ = ctx(d)
    mid = REG_IDS.get("member")
    if mid and mid in (member.get("roles") or []):
        say(d, "Zaten kayıtlısınız.")
        return
    respond(iid, token, {
        "custom_id": "reg:modal", "title": "Sunucu Kaydı",
        "components": [
            {"type": 1, "components": [{
                "type": 4, "custom_id": "isim", "label": "Görünen İsim", "style": 1,
                "min_length": 2, "max_length": 24, "required": True,
                "placeholder": "Sunucuda görünecek adınız"}]},
            {"type": 1, "components": [{
                "type": 4, "custom_id": "kabul", "label": "Kuralları kabul için 'kabul' yazın", "style": 1,
                "min_length": 5, "max_length": 5, "required": True, "placeholder": "kabul"}]},
        ]}, typ=9)


def reg_submit(d):
    iid, token, member, uid, _ = ctx(d)
    defer(d)
    vals = {}
    for row in (d.get("data") or {}).get("components") or []:
        for c in row.get("components") or []:
            vals[c.get("custom_id")] = c.get("value") or ""
    if vals.get("kabul", "").strip().lower() != "kabul":
        edit_original(token, {"content": "Kural onayı için kutuya **kabul** yazmanız gerekir. Lütfen tekrar deneyin."})
        return
    name = clean_name(vals.get("isim"))
    if invalid_name(name):
        edit_original(token, {"content": "Geçerli bir isim girin (en az 2 karakter; bağlantı ve özel semboller kullanılamaz)."})
        return
    mid = REG_IDS.get("member")
    if mid and mid in (member.get("roles") or []):
        edit_original(token, {"content": "Zaten kayıtlısınız."})
        return
    try:
        nick_ok = do_register(uid, name)
    except Exception as ex:
        print("  ! Kayıt başarısız:", ex)
        edit_original(token, {"content": "Kayıt tamamlanamadı. Lütfen yönetim ekibine bildirin."})
        return
    txt = f"Kaydınız tamamlandı. Hoş geldiniz, **{name}**."
    if not nick_ok:
        txt += "\nNot: Yetki sınırı nedeniyle sunucu içi adınız değiştirilemedi."
    edit_original(token, {"content": txt})


def h_kayit(d):
    iid, token, member, uid, opts = ctx(d)
    if not has_perm(member, MANAGE_MSG):
        say(d, "Bu komutu kullanma yetkiniz yok.")
        return
    tid = opts.get("uye")
    if resolved_user(d, tid).get("bot"):
        say(d, "Botlar kaydedilemez.")
        return
    name = clean_name(opts.get("isim"))
    if invalid_name(name):
        say(d, "Geçerli bir isim girin.")
        return
    defer(d)
    try:
        nick_ok = do_register(tid, name, by=uid)
        txt = f"<@{tid}> **{name}** adıyla kaydedildi."
        if not nick_ok:
            txt += "\nNot: Yetki sınırı nedeniyle takma ad değiştirilemedi."
    except Exception as ex:
        print("  ! Manuel kayıt başarısız:", ex)
        txt = "Kayıt yapılamadı. Üyenin sunucuda olduğunu ve bot yetkilerini kontrol edin."
    edit_original(token, {"content": txt})


def join_bot(uid):
    mid = REG_IDS.get("member")
    if mid:
        try:
            call("PUT", f"/guilds/{GID}/members/{uid}/roles/{mid}")
        except Exception:
            pass


def join_user(uid, now, raid):
    if REG_IDS.get("unreg"):
        try:
            call("PUT", f"/guilds/{GID}/members/{uid}/roles/{REG_IDS['unreg']}")
        except Exception as ex:
            print("  ! Kayıtsız rolü verilemedi:", ex)
    age_days = (now - snow_ts(uid)) / 86400.0
    note = f"Hesap yaşı: **{int(age_days)} gün**"
    if age_days < NEW_ACCOUNT_DAYS:
        note += "\n**Dikkat:** Yeni oluşturulmuş hesap."
    post_log("reglog", "Yeni Katılım", f"<@{uid}> sunucuya katıldı.\n{note}")
    if raid:
        post_log("modlog", "Toplu Katılım Uyarısı",
                 f"Son {RAID_WINDOW} saniyede **{RAID_JOINS}** veya daha fazla üye katıldı. "
                 "Olası raid olabilir; sunucu ayarlarından davetleri duraklatabilirsiniz.")


def on_member_add(d):
    if d.get("guild_id") != GID:
        return
    user = d.get("user") or {}
    uid = user.get("id")
    if not uid:
        return
    if user.get("bot"):
        state["bot_users"].add(uid)
        spawn(join_bot, uid)
        return
    now = time.time()
    state["joins"] = [t for t in state["joins"] if now - t <= RAID_WINDOW] + [now]
    raid = len(state["joins"]) >= RAID_JOINS and now - state["raid_alert"] > 300
    if raid:
        state["raid_alert"] = now
    spawn(join_user, uid, now, raid)


def leave_log(uid):
    reg = stats["reg"].get(uid)
    extra = f"\nKayıtlı ad: **{reg['name']}**" if reg else ""
    post_log("reglog", "Ayrılış", f"<@{uid}> sunucudan ayrıldı.{extra}")


def on_member_remove(d):
    if d.get("guild_id") != GID:
        return
    user = d.get("user") or {}
    if user.get("id") and not user.get("bot"):
        spawn(leave_log, user["id"])


# ---------------------------- MODERASYON ----------------------------
def guard(d, bit):
    """Yetki ve hedef kontrolü. Başarılıysa yanıtı erteler ve (token, uid, opts) döner."""
    iid, token, member, uid, opts = ctx(d)
    if not has_perm(member, bit):
        say(d, "Bu komutu kullanma yetkiniz yok.")
        return None
    tid = opts.get("uye")
    if tid:
        if tid == uid:
            say(d, "Kendiniz üzerinde işlem uygulayamazsınız.")
            return None
        if resolved_user(d, tid).get("bot"):
            say(d, "Botlar üzerinde işlem uygulanamaz.")
            return None
    defer(d)
    return token, uid, opts


def timeout_member(tid, minutes, reason):
    call("PATCH", f"/guilds/{GID}/members/{tid}",
         {"communication_disabled_until": iso_in(minutes)}, reason=reason)


def mod_action(d, bit, title, perform, verb):
    g = guard(d, bit)
    if not g:
        return
    token, uid, opts = g
    tid = opts["uye"]
    reason = (opts.get("sebep") or "Belirtilmedi")[:300]
    try:
        extra = perform(tid, opts, reason) or ""
    except Exception as ex:
        print("  ! Moderasyon işlemi başarısız:", ex)
        edit_original(token, {"content": "İşlem uygulanamadı. Botun yetkisini ve rol sırasını kontrol edin."})
        return
    post_log("modlog", title, f"<@{tid}> {verb}.",
             [{"name": "Yetkili", "value": f"<@{uid}>", "inline": True},
              {"name": "Sebep", "value": reason}])
    edit_original(token, {"content": f"<@{tid}> {verb}.{extra}"})


def _p_uyar(tid, opts, reason):
    lst = stats["warns"].setdefault(tid, [])
    lst.append({"reason": reason, "ts": time.time()})
    n = len(lst)
    dm(tid, f"Bu sunucuda uyarı aldınız.\n**Sebep:** {reason}\n**Toplam uyarı:** {n}")
    extra = f"\nToplam uyarı: **{n}**."
    if n % WARN_LIMIT == 0:
        try:
            timeout_member(tid, WARN_TIMEOUT_MIN, f"{n} uyarı sınırı")
            extra += f"\nUyarı sınırına ulaşıldığı için {WARN_TIMEOUT_MIN} dakika susturuldu."
        except Exception:
            extra += "\nOtomatik susturma uygulanamadı."
    return extra


def _p_sustur(tid, opts, reason):
    minutes = max(1, min(40320, int(opts.get("dakika") or 10)))
    timeout_member(tid, minutes, reason)
    dm(tid, f"{minutes} dakika susturuldunuz.\n**Sebep:** {reason}")
    return f"\nSüre: **{minutes} dakika**."


def _p_susturkaldir(tid, opts, reason):
    call("PATCH", f"/guilds/{GID}/members/{tid}", {"communication_disabled_until": None}, reason=reason)


def _p_at(tid, opts, reason):
    dm(tid, f"Sunucudan atıldınız.\n**Sebep:** {reason}")
    call("DELETE", f"/guilds/{GID}/members/{tid}", reason=reason)


def _p_yasakla(tid, opts, reason):
    dm(tid, f"Sunucudan yasaklandınız.\n**Sebep:** {reason}")
    call("PUT", f"/guilds/{GID}/bans/{tid}", {"delete_message_seconds": 0}, reason=reason)


def h_uyar(d):
    mod_action(d, MODERATE, "Uyarı", _p_uyar, "uyarıldı")


def h_sustur(d):
    mod_action(d, MODERATE, "Susturma", _p_sustur, "susturuldu")


def h_susturkaldir(d):
    mod_action(d, MODERATE, "Susturma Kaldırıldı", _p_susturkaldir, "için susturma kaldırıldı")


def h_at(d):
    mod_action(d, KICK, "Atma", _p_at, "sunucudan atıldı")


def h_yasakla(d):
    mod_action(d, BAN, "Yasaklama", _p_yasakla, "sunucudan yasaklandı")


def h_uyarilar(d):
    g = guard(d, MODERATE)
    if not g:
        return
    token, uid, opts = g
    tid = opts["uye"]
    lst = stats["warns"].get(tid) or []
    if not lst:
        edit_original(token, {"content": f"<@{tid}> için kayıtlı uyarı bulunmuyor."})
        return
    rows = [f"`{i}.` <t:{int(w['ts'])}:d> — {w['reason']}" for i, w in enumerate(lst[-10:], max(1, len(lst) - 9))]
    edit_original(token, {"embeds": [emb("Uyarı Geçmişi", f"<@{tid}> — toplam **{len(lst)}** uyarı\n\n" + "\n".join(rows))]})


def h_uyarisil(d):
    g = guard(d, MODERATE)
    if not g:
        return
    token, uid, opts = g
    tid = opts["uye"]
    n = len(stats["warns"].pop(tid, []))
    post_log("modlog", "Uyarılar Temizlendi", f"<@{tid}> için {n} uyarı silindi.",
             [{"name": "Yetkili", "value": f"<@{uid}>", "inline": True}])
    edit_original(token, {"content": f"<@{tid}> için {n} uyarı silindi."})


def h_temizle(d):
    iid, token, member, uid, opts = ctx(d)
    if not has_perm(member, MANAGE_MSG):
        say(d, "Bu komutu kullanma yetkiniz yok.")
        return
    defer(d)
    n = max(1, min(100, int(opts.get("adet") or 10)))
    cid = d.get("channel_id")
    try:
        msgs = call("GET", f"/channels/{cid}/messages?limit={n}")
        cut = time.time() - 13.5 * 86400
        ids = [m["id"] for m in msgs if snow_ts(m["id"]) > cut and not m.get("pinned")]
        if len(ids) == 1:
            call("DELETE", f"/channels/{cid}/messages/{ids[0]}")
        elif ids:
            call("POST", f"/channels/{cid}/messages/bulk-delete", {"messages": ids})
        txt = f"{len(ids)} mesaj silindi."
        post_log("modlog", "Mesaj Temizleme", f"<#{cid}> kanalında {len(ids)} mesaj silindi.",
                 [{"name": "Yetkili", "value": f"<@{uid}>", "inline": True}])
    except Exception as ex:
        print("  ! Temizleme başarısız:", ex)
        txt = "Mesajlar silinemedi. Botun kanalda mesaj yönetme yetkisini kontrol edin."
    edit_original(token, {"content": txt})


# ---------------------------- BİLET SİSTEMİ ----------------------------
def tk_open(d):
    iid, token, member, uid, _ = ctx(d)
    defer(d)
    for cid, owner in list(stats["tickets"].items()):
        if owner == uid:
            edit_original(token, {"content": f"Zaten açık bir biletiniz var: <#{cid}>"})
            return
    uname = ((member.get("user") or {}).get("username")) or "uye"
    overwrites = [ow(GID, deny=VIEW), ow(uid, allow=VIEW | SEND | HIST, typ=1)]
    for rid in STAFF_ROLE.values():
        if rid:
            overwrites.append(ow(rid, allow=VIEW | SEND | HIST))
    body = {"name": "bilet-" + (slug(uname)[:20] or "uye"), "type": 0,
            "topic": f"Bilet sahibi: {uid}", "permission_overwrites": overwrites}
    if CH.get("ticket_parent"):
        body["parent_id"] = CH["ticket_parent"]
    try:
        ch = call("POST", f"/guilds/{GID}/channels", body)
    except Exception as ex:
        print("  ! Bilet kanalı oluşturulamadı:", ex)
        edit_original(token, {"content": "Bilet açılamadı. Lütfen yönetim ekibine bildirin."})
        return
    cid = ch["id"]
    stats["tickets"][cid] = uid
    save_stats()
    sup = STAFF_ROLE.get("support")
    mentions = {"users": [uid]}
    ping = f"<@{uid}>"
    if sup:
        mentions["roles"] = [sup]
        ping += f" <@&{sup}>"
    try:
        call("POST", f"/channels/{cid}/messages", {
            "content": ping, "allowed_mentions": mentions,
            "embeds": [emb("Destek Bileti",
                           "Destek talebiniz alındı. Sorununuzu ayrıntılı şekilde yazın; yetkili ekibimiz en kısa sürede dönüş yapacaktır.\n\n"
                           "Konu çözüldüğünde aşağıdaki butonla bileti kapatabilirsiniz.")],
            "components": [{"type": 1, "components": [
                {"type": 2, "style": 4, "label": "Bileti Kapat", "custom_id": "tk:close"}]}]})
    except Exception as ex:
        print("  ! Bilet mesajı gönderilemedi:", ex)
    post_log("modlog", "Bilet Açıldı", f"<@{uid}> yeni bilet açtı: <#{cid}>")
    edit_original(token, {"content": f"Biletiniz oluşturuldu: <#{cid}>"})


def tk_close(d):
    iid, token, member, uid, _ = ctx(d)
    cid = d.get("channel_id")
    owner = stats["tickets"].get(cid)
    if owner is None:
        say(d, "Bu kanal bir destek bileti değil.")
        return
    if uid != owner and not has_perm(member, MANAGE_MSG):
        say(d, "Bu bileti kapatma yetkiniz yok.")
        return
    respond(iid, token, {"content": "Bilet 5 saniye içinde kapatılıyor."})
    stats["tickets"].pop(cid, None)
    save_stats()
    post_log("modlog", "Bilet Kapatıldı", f"<@{owner}> sahibinin bileti <@{uid}> tarafından kapatıldı.")
    time.sleep(5)
    try:
        call("DELETE", f"/channels/{cid}", reason="Bilet kapatıldı")
    except Exception as ex:
        print("  ! Bilet kanalı silinemedi:", ex)


# ---------------------------- ÇEKİLİŞ ----------------------------
def giveaway_embed(prize, end, winners, host):
    return emb(f"Çekiliş: {prize}",
               "Katılmak için aşağıdaki butona tıklayın. Tekrar tıklamak katılımı geri alır.\n\n"
               f"**Bitiş:** <t:{end}:R> (<t:{end}:f>)\n"
               f"**Kazanan sayısı:** {winners}\n"
               f"**Düzenleyen:** <@{host}>")


def h_cekilis(d):
    iid, token, member, uid, opts = ctx(d)
    if not has_perm(member, MANAGE_EVENTS):
        say(d, "Bu komutu kullanma yetkiniz yok.")
        return
    defer(d)
    minutes = max(1, min(10080, int(opts.get("sure") or 60)))
    prize = (opts.get("odul") or "Ödül")[:100]
    winners = max(1, min(20, int(opts.get("kazanan") or 1)))
    end = int(time.time() + minutes * 60)
    cid = CH.get("giveaway") or d.get("channel_id")
    try:
        msg = call("POST", f"/channels/{cid}/messages", {
            "embeds": [giveaway_embed(prize, end, winners, uid)],
            "allowed_mentions": {"parse": []},
            "components": [{"type": 1, "components": [
                {"type": 2, "style": 1, "label": "Katıl", "custom_id": "gw:join"}]}]})
    except Exception as ex:
        print("  ! Çekiliş mesajı gönderilemedi:", ex)
        edit_original(token, {"content": "Çekiliş başlatılamadı. Botun kanala yazma yetkisini kontrol edin."})
        return
    stats["giveaways"][msg["id"]] = {"ch": cid, "end": end, "prize": prize, "winners": winners,
                                     "host": uid, "entries": [], "done": False}
    save_stats()
    edit_original(token, {"content": f"Çekiliş başlatıldı: <#{cid}>"})


def gw_join(d):
    iid, token, member, uid, _ = ctx(d)
    mid = (d.get("message") or {}).get("id")
    g = stats["giveaways"].get(mid)
    if not g or g.get("done"):
        say(d, "Bu çekiliş sona erdi.")
        return
    if uid in g["entries"]:
        g["entries"].remove(uid)
        txt = "Çekiliş katılımınız geri alındı."
    else:
        g["entries"].append(uid)
        txt = "Çekilişe katıldınız. Bol şans!"
    say(d, f"{txt} Toplam katılımcı: **{len(g['entries'])}**")


def giveaway_end(mid):
    g = stats["giveaways"].get(mid)
    if not g or g.get("done"):
        ENDING.discard(mid)
        return
    entries = list(g["entries"])
    winners = random.sample(entries, min(g["winners"], len(entries))) if entries else []
    g["done"] = True
    g["winners_list"] = winners
    save_stats()
    cid = g["ch"]
    wtxt = ", ".join(f"<@{w}>" for w in winners) if winners else "Yeterli katılım olmadı."
    try:
        call("PATCH", f"/channels/{cid}/messages/{mid}", {
            "embeds": [emb(f"Çekiliş Sona Erdi: {g['prize']}",
                           f"**Kazananlar:** {wtxt}\n**Katılımcı sayısı:** {len(entries)}\n**Düzenleyen:** <@{g['host']}>")],
            "components": [], "allowed_mentions": {"parse": []}})
        if winners:
            call("POST", f"/channels/{cid}/messages", {
                "content": f"Tebrikler {wtxt}! **{g['prize']}** ödülünü kazandınız.",
                "allowed_mentions": {"users": winners},
                "message_reference": {"message_id": mid}})
    except Exception as ex:
        print("  ! Çekiliş sonuçlandırılamadı:", ex)
    ENDING.discard(mid)


# ---------------------------- KOMUT KAYDI VE YÖNLENDİRME ----------------------------
COMMAND_HANDLERS = {
    "level": h_level, "kayit": h_kayit, "uyar": h_uyar, "uyarilar": h_uyarilar,
    "uyarisil": h_uyarisil, "sustur": h_sustur, "susturkaldir": h_susturkaldir,
    "at": h_at, "yasakla": h_yasakla, "temizle": h_temizle, "cekilis": h_cekilis,
}


def command_defs():
    def opt(t, name, desc, req=True, **kw):
        o = {"type": t, "name": name, "description": desc, "required": req}
        o.update(kw)
        return o

    def cmd(name, desc, perm=None, options=None):
        c = {"name": name, "description": desc, "type": 1, "options": options or []}
        if perm is not None:
            c["default_member_permissions"] = str(perm)
        return c

    USER_, STR, INT = 6, 3, 4
    return [
        cmd("level", "Mesaj ve ses aktivite profilini görüntüler",
            options=[opt(USER_, "uye", "Profili incelenecek üye", False)]),
        cmd("kayit", "Bir üyeyi manuel olarak kaydeder", MANAGE_MSG,
            [opt(USER_, "uye", "Kaydedilecek üye"),
             opt(STR, "isim", "Üyenin sunucudaki adı", min_length=2, max_length=24)]),
        cmd("uyar", "Üyeye uyarı verir", MODERATE,
            [opt(USER_, "uye", "Uyarılacak üye"), opt(STR, "sebep", "Uyarı sebebi", max_length=300)]),
        cmd("uyarilar", "Üyenin uyarı geçmişini listeler", MODERATE,
            [opt(USER_, "uye", "İncelenecek üye")]),
        cmd("uyarisil", "Üyenin tüm uyarılarını temizler", MODERATE,
            [opt(USER_, "uye", "Uyarıları silinecek üye")]),
        cmd("sustur", "Üyeye süreli zaman aşımı uygular", MODERATE,
            [opt(USER_, "uye", "Susturulacak üye"),
             opt(INT, "dakika", "Süre (dakika)", min_value=1, max_value=40320),
             opt(STR, "sebep", "Sebep", False, max_length=300)]),
        cmd("susturkaldir", "Üyenin zaman aşımını kaldırır", MODERATE,
            [opt(USER_, "uye", "Susturması kaldırılacak üye")]),
        cmd("at", "Üyeyi sunucudan atar", KICK,
            [opt(USER_, "uye", "Atılacak üye"), opt(STR, "sebep", "Sebep", False, max_length=300)]),
        cmd("yasakla", "Üyeyi sunucudan kalıcı olarak yasaklar", BAN,
            [opt(USER_, "uye", "Yasaklanacak üye"), opt(STR, "sebep", "Sebep", False, max_length=300)]),
        cmd("temizle", "Kanaldaki son mesajları siler", MANAGE_MSG,
            [opt(INT, "adet", "Silinecek mesaj sayısı (1-100)", min_value=1, max_value=100)]),
        cmd("cekilis", "Çekiliş başlatır", MANAGE_EVENTS,
            [opt(INT, "sure", "Süre (dakika)", min_value=1, max_value=10080),
             opt(STR, "odul", "Çekiliş ödülü", max_length=100),
             opt(INT, "kazanan", "Kazanan sayısı", False, min_value=1, max_value=20)]),
    ]


def register_commands(app_id):
    try:
        call("PUT", f"/applications/{app_id}/guilds/{GID}/commands", command_defs())
        print("Slash komutları sisteme kaydedildi.", flush=True)
    except Exception as ex:
        print("  ! Slash komutları kaydedilemedi:", ex)


def on_interaction(d):
    if d.get("guild_id") != GID:
        return
    data = d.get("data") or {}
    member = d.get("member") or {}
    if not (member.get("user") or {}).get("id"):
        return
    t = d.get("type")
    if t == 2:
        h = COMMAND_HANDLERS.get(data.get("name"))
        if h:
            spawn(h, d)
    elif t == 3:
        cid = data.get("custom_id", "")
        if cid.startswith("rol:") and cid[4:] in SELF_ROLE_IDS:
            spawn(toggle_role, d)
        elif cid == "reg:open":
            spawn(reg_open, d)
        elif cid == "tk:open":
            spawn(tk_open, d)
        elif cid == "tk:close":
            spawn(tk_close, d)
        elif cid == "gw:join":
            spawn(gw_join, d)
    elif t == 5:
        if data.get("custom_id") == "reg:modal":
            spawn(reg_submit, d)


def dispatch(t, d):
    if t == "READY":
        print("Bot aktif:", (d.get("user") or {}).get("username"), flush=True)
        app = (d.get("application") or {}).get("id")
        if app:
            state["app"] = app
            if not state["cmds"]:
                state["cmds"] = True
                spawn(register_commands, app)
    elif t == "GUILD_CREATE":
        if d.get("id") == GID:
            state["afk"] = d.get("afk_channel_id")
            for m in d.get("members", []):
                u = m.get("user") or {}
                if u.get("bot") and u.get("id"):
                    state["bot_users"].add(u["id"])
            for v in d.get("voice_states", []):
                set_vs(v)
            print("Sunucu verileri senkronize edildi, sayım aktif.", flush=True)
    elif t == "MESSAGE_CREATE":
        on_message(d)
    elif t == "VOICE_STATE_UPDATE":
        if d.get("guild_id") == GID:
            set_vs(d)
    elif t == "GUILD_MEMBER_ADD":
        on_member_add(d)
    elif t == "GUILD_MEMBER_REMOVE":
        on_member_remove(d)
    elif t == "INTERACTION_CREATE":
        on_interaction(d)


# ---------------------------- GATEWAY ----------------------------
async def session(ws_connect):
    state["vs"].clear()
    async with ws_connect(GATEWAY, max_size=None) as ws:
        hello = json.loads(await ws.recv())
        interval = hello["d"]["heartbeat_interval"] / 1000.0
        seq = [None]

        async def hb():
            try:
                await asyncio.sleep(interval * random.random())
                while True:
                    await ws.send(json.dumps({"op": 1, "d": seq[0]}))
                    await asyncio.sleep(interval)
            except Exception:
                return

        hb_task = asyncio.create_task(hb())
        try:
            await ws.send(json.dumps({"op": 2, "d": {
                "token": TOKEN, "intents": state["intents"],
                "properties": {"os": "android", "browser": "sunucu-bot", "device": "sunucu-bot"}}}))
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=interval * 2 + 15)
                msg = json.loads(raw)
                op = msg.get("op")
                if msg.get("s") is not None:
                    seq[0] = msg["s"]
                if op == 0:
                    dispatch(msg.get("t"), msg.get("d") or {})
                elif op == 1:
                    await ws.send(json.dumps({"op": 1, "d": seq[0]}))
                elif op in (7, 9):
                    return
        finally:
            hb_task.cancel()


async def run_bot(ws_connect):
    load_stats()
    tick = asyncio.create_task(ticker())
    gw = asyncio.create_task(giveaway_watch())
    try:
        while True:
            try:
                await session(ws_connect)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                txt = repr(e)
                if "4004" in txt:
                    print("❌ Geçersiz Bot Token. Developer Portal üzerinden kontrol edin.")
                    return
                if "4014" in txt and state["intents"] & INTENT_MEMBERS:
                    state["intents"] &= ~INTENT_MEMBERS
                    print("⚠ 'Server Members Intent' kapalı. Kayıtsız rolü otomatik verilmeyecek ve katılım/ayrılış kayıtları tutulmayacak.")
                    print("  Developer Portal > Bot > Privileged Gateway Intents bölümünden açıp botu yeniden başlatın.")
                    continue
                if "4013" in txt or "4014" in txt:
                    print("❌ Bot izin/intent hatası:", txt)
                    return
                print("Bağlantı kesildi, 5 saniye içinde yeniden bağlanılıyor...", flush=True)
            flush_voice_until(time.time())
            save_stats()
            await asyncio.sleep(5)
    finally:
        tick.cancel()
        gw.cancel()
        flush_voice_until(time.time())
        save_stats()


def find_role(roles, name):
    for r in roles:
        if r["name"] == name:
            return r["id"]
    sl = slug(name)
    for r in roles:
        if slug(r["name"]) == sl and not r.get("managed"):
            return r["id"]
    return None


def bot():
    global TOKEN, GID, GNAME
    try:
        try:
            from websockets.asyncio.client import connect as ws_connect
        except ImportError:
            from websockets import connect as ws_connect
    except ImportError:
        print("Eksik kütüphane. Kurulum için: pip install websockets")
        return
    print("=== Çok Amaçlı Sunucu Botu v5 ===\n")
    TOKEN = os.getenv("DISCORD_TOKEN") or getpass.getpass("Bot token (yazarken görünmez): ").strip()
    saved = load_ayar().get("gid", "")
    GID = os.getenv("DISCORD_GID") or (input(f"Sunucu ID [{saved}]: ").strip() or saved)
    save_ayar({"gid": GID})

    try:
        GNAME = call("GET", f"/guilds/{GID}").get("name") or GNAME
    except Exception:
        pass

    roles = call("GET", f"/guilds/{GID}/roles")
    for kind, ladder in (("text", TEXT_LADDER), ("voice", VOICE_LADDER)):
        ids = [find_role(roles, e[1]) for e in ladder]
        if all(ids):
            ROLE_IDS[kind] = ids
        else:
            print(f"  ! {kind} rütbe rolleri eksik. Önce 'kur' modunu çalıştırın.")
    for _, _, items in SELF_GROUPS:
        for name, _ in items:
            rid = find_role(roles, name)
            if rid:
                SELF_ROLE_IDS[rid] = name
    for spec in STAFF_SPECS:
        STAFF_ROLE[spec[0]] = find_role(roles, spec[1])
    STAFF_ROLE.pop("muted", None)
    REG_IDS["member"] = find_role(roles, MEMBER_ROLE)
    REG_IDS["unreg"] = find_role(roles, UNREG_ROLE)
    if not (REG_IDS["member"] and REG_IDS["unreg"]):
        print("  ! Kayıt rolleri eksik. Önce 'kur' modunu çalıştırın.")

    key_by_slug = {slug(c[3]): c[0] for c in CHS if c[0] in BOT_CHANNEL_KEYS}
    for c in call("GET", f"/guilds/{GID}/channels"):
        if c["type"] in TEXT:
            k = key_by_slug.get(slug(c["name"]))
            if k:
                CH[k] = c["id"]
                if k == "ticket":
                    CH["ticket_parent"] = c.get("parent_id")
        elif c["type"] == 2:
            if c["name"].startswith("Üye Sayısı"):
                CH["stat_members"] = c["id"]
            elif c["name"].startswith("Seste:"):
                CH["stat_voice"] = c["id"]
    print("Aktif sistemler: Seviye, Kayıt, Moderasyon, Bilet, Çekiliş, Koruma, Sayaç")
    print("Sistem başlatıldı. Durdurmak için CTRL+C. Telefonu uykuya almadan önce:  termux-wake-lock")
    try:
        asyncio.run(run_bot(ws_connect))
    except KeyboardInterrupt:
        pass
    finally:
        flush_voice_until(time.time())
        save_stats()
        print("İstatistikler güvenli şekilde kaydedildi.")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("kur", "bot"):
        print("1) Sunucu yapısını kur / kurumsal düzene geçir (kayıt sistemi dahil)")
        print("2) Çok amaçlı botu başlat (seviye, kayıt, moderasyon, bilet, çekiliş)")
        mode = {"1": "kur", "2": "bot"}.get(input("Seçiminiz: ").strip(), "")
    try:
        if mode == "kur":
            kur()
        elif mode == "bot":
            bot()
    except Exception as exc:
        print("\n❌ Hata:", exc)


if __name__ == "__main__":
    main()
