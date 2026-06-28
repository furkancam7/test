# Adil Bubble-Shooter Karşılaştırması (glm / gtp / opus)

Üç klasörü (`glm 5.2-max`, `gtp 5.5 - high`, `opus 4.8 max`) **adil** karşılaştırmak için
ortak, dışarıdan bir **arena** kurar. Bubble spawn + fizik + skorlama + render + atış çözümü
sadece burada (`arena_core.py`) yaşar; üç klasör bu koda **erişemez/değiştiremez**. Her bot
sadece render edilmiş **frame**'i görür ve `(nişan_x, nişan_y, ateş)` aksiyonu döndürür.

Adalet garantileri:
- Tek sabit config + tek seed → **önceden üretilmiş, oynayıştan bağımsız** bubble akışı
  (her bot birebir aynı bubble'larla karşılaşır).
- Fizik, isabet toleransı ve bubble skoru arena'ya aittir.
- Her bottan yarışan: kendi **CV detektörü + hedef seçimi + nişan kanunu + ateş disiplini**.

## Tek komut (görsel yarış, hard mode)

```
race.bat                  # hard, 60 sn, 3 başlıklı pencere yan yana, sonunda leaderboard
race.bat --seconds 30
race.bat --difficulty normal
```

veya doğrudan:

```
python race.py
```

Üç pencere yan yana açılır (başlıkta kim olduğu yazar: glm / gtp / opus), 60 sn yarışır,
yarış bitince hem terminale hem bir pencereye **ortak leaderboard** gelir.

## Başsız (görselsiz) tek tablo

```
python compare.py --seconds 60          # üçünü koşturur, terminalde sıralı tablo
python run_match.py --bot glm --seconds 60   # tek bot
```

## Dosyalar
- `arena_core.py` — ortak dünya (spawn/fizik/skor/render/atış) + zorluk presetleri
- `agent_glm.py` / `agent_gtp.py` / `agent_opus.py` — her botun pipeline'ını arenaya bağlayan adapter
- `visual_match.py` — tek botu pygame penceresinde çalıştırır (race.py çağırır)
- `race.py` / `race.bat` — tek komut: 3 pencere + leaderboard
- `run_match.py` / `compare.py` — başsız ölçüm

## Gereksinimler
`pip install numpy opencv-python pygame pydantic`
(opus pydantic kullanır; üçü de numpy+opencv+pygame.)

> Not: Üç paket de `bubble_shooter` adını taşıdığından aynı process'te çakışır; bu yüzden
> her bot ayrı subprocess'te çalışır. Arena deterministik olduğu için bu adaleti bozmaz.
