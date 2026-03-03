# KODLAAR CLI

> Terminal üzerinden çalışan, yapay zeka destekli geliştirici asistanı.
> Dosya okur, yazar, komut çalıştırır — her şey doğal dil ile.

```
 _   _____________ _       ___    ___  ______
| | / /  _  |  _  \ |     / _ \  / _ \ | ___ \
| |/ /| | | | | | | |    / /_\ \/ /_\ \| |_/ /
|    \| | | | | | | |    |  _  ||  _  ||    /
| |\  \ \_/ / |/ /| |____| | | || | | || |\ \
\_| \_/\___/|___/ \_____/\_| |_/\_| |_/\_| \_|
```

---

## Nedir?

Kodlaar CLI, terminalden çalışan bir yapay zeka asistanıdır. Claude Code'dan ilham alınarak geliştirilmiştir. Groq altyapısı üzerinde **Meta Llama 4 Maverick** modeli ile çalışır.

Sadece sohbet etmez — bilgisayarında gerçekten işlem yapar:

- Proje klasörünü tarar, dosyaları okur
- Kod yazar ve kaydeder
- Terminal komutları çalıştırır
- Hata çıkarsa düzeltir, tekrar dener

---

## Özellikler

| Özellik | Açıklama |
|---|---|
| **Gerçek zamanlı yanıt** | Yanıtlar kelime kelime canlı yazılır (streaming) |
| **Dosya okuma** | Herhangi bir dosyayı okuyup analiz eder |
| **Dosya yazma** | Kod, config, metin dosyası oluşturur/düzenler |
| **Komut çalıştırma** | `git`, `npm`, `python` vb. komutları çalıştırır |
| **Dizin listeleme** | Proje yapısını görür ve anlar |
| **Konuşma hafızası** | Oturum boyunca tüm konuşmayı hatırlar |
| **Komut geçmişi** | Ok tuşlarıyla önceki komutlara erişim |
| **Her yerden çalışır** | `kodlaar` komutuyla herhangi bir dizinden başlatılır |

---

## Kurulum

### Gereksinimler

- Python 3.10 veya üzeri
- [Groq API Key](https://console.groq.com) (ücretsiz)

### 1. Depoyu klonla

```bash
git clone https://github.com/kullanici-adin/kodlaar-cli.git
cd kodlaar-cli
```

### 2. Bağımlılıkları kur

```bash
pip install .
```

### 3. PATH'e ekle (Windows)

PowerShell'de bir kez çalıştır:

```powershell
$scriptsDir = python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
$current = [Environment]::GetEnvironmentVariable("PATH", "User")
[Environment]::SetEnvironmentVariable("PATH", $current + ";" + $scriptsDir, "User")
```

### 4. Başlat

```bash
kodlaar
```

İlk çalıştırmada Groq API key'in sorulur, `~/.kodlaar/.env` dosyasına kaydedilir. Bir daha sorulmaz.

---

## API Key

[console.groq.com](https://console.groq.com) adresinden ücretsiz hesap açıp key alabilirsin.

Key elle de girilebilir:

```bash
# Windows
echo GROQ_API_KEY=gsk_... > %USERPROFILE%\.kodlaar\.env

# Linux / macOS
echo "GROQ_API_KEY=gsk_..." > ~/.kodlaar/.env
```

---

## Kullanım

### Başlatma

```bash
kodlaar
```

### Örnek komutlar

```
kodlaar proje > mevcut klasördeki dosyaları listele
kodlaar proje > app.py dosyasını oku ve ne yaptığını anlat
kodlaar proje > bir Express.js sunucusu yaz ve server.js'e kaydet
kodlaar proje > npm test çalıştır, hata varsa düzelt
kodlaar proje > README dosyası oluştur
kodlaar proje > git log son 5 commit'i göster
```

### Uygulama içi komutlar

| Komut | Açıklama |
|---|---|
| `/clear` | Konuşma geçmişini sıfırlar, yeni oturum başlatır |
| `/model` | Aktif modeli gösterir |
| `/history` | Geçmişteki mesaj sayısını gösterir |
| `/help` | Yardım ekranını açar |
| `exit` | Programdan çıkar |

---

## Model

| Özellik | Değer |
|---|---|
| Model | `meta-llama/llama-4-maverick-17b-128e-instruct` |
| Sağlayıcı | [Groq](https://groq.com) |
| Bağlam | 128K token |
| Hız | ~800 token/s |
| Ücret | Ücretsiz (free tier) |

---

## Proje Yapısı

```
kodlaar-cli/
├── kodlaar.py          # Ana uygulama
├── pyproject.toml      # Paket tanımı ve bağımlılıklar
├── requirements.txt    # Bağımlılık listesi
└── README.md
```

### Konfigürasyon dosyaları (otomatik oluşur)

```
~/.kodlaar/
└── .env                # GROQ_API_KEY burada saklanır

~/.kodlaar_history      # Komut geçmişi
```

---

## Bağımlılıklar

```
groq            >= 1.0.0   — Groq API istemcisi
rich            >= 13.0.0  — Terminal UI (renkler, paneller, animasyon)
prompt_toolkit  >= 3.0.0   — Gelişmiş komut satırı girişi
python-dotenv   >= 1.0.0   — .env dosyası desteği
pyfiglet        >= 1.0.0   — ASCII logo
```

---

## Platform Desteği

| Platform | Durum |
|---|---|
| Windows 10/11 (cmd, PowerShell) | Tam destekleniyor |
| macOS | Destekleniyor |
| Linux | Destekleniyor |

---

## Lisans

MIT License — dilediğin gibi kullanabilirsin.

---

## Geliştirici

**Kodlaar** — [kodlaar.com](https://kodlaar.com)
