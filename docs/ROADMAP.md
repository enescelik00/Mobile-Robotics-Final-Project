# Yol Haritası: SeraBot Final Projesi

Ödev metni: [Final_Project.pdf](Final_Project.pdf). Çelişki olursa ödev metni geçerlidir.

| | |
|---|---|
| **Rapor teslimi** | 27 Aralık 2026 Pazar 23:59, Canvas, `1306220017_1306220032.pdf` |
| **Sunum + canlı demo** | 28 Aralık 2026 Pazartesi 14:00, K-Z06 |
| **Ekip** | Enes Çelik (1306220032), Ahmet Anıl Çay (1306220017) |

Rapor zamanında yüklenmezse grup sunuma alınmıyor. Kendi iç hedefimiz raporu **27 Aralık 20:00**'de yüklemek.

## 1. Hedef

SeraBot seranın haritasını çıkarır, kayıtlı haritada konumunu bulur ve verilen hedeflere engellerden kaçarak gider.

## 2. Kararlar

### Paketler

| Adım | Seçim | Neden | Bakılan alternatifler |
|---|---|---|---|
| Haritalama | `slam_toolbox` | 2D LiDAR + odometri için uygun, `.pgm` + `.yaml` kaydı kolay, Lyrical apt deposunda var | Cartographer (Lyrical apt'ta sadece mesaj paketi var), `rtabmap_slam` (3D/kamera ağırlıklı) |
| Konumlama | `nav2_amcl` | Parçacık bulutu RViz'de görünür, yanlış poz testi için uygun, Nav2 ile hazır çalışır | `slam_toolbox` localization modu (parçacık bulutu yok), `mrpt_pf_localization` |
| Global plan | Nav2 NavFn | Basit ve hızlı; dönebilen robot için yeterli | Smac planner |
| Lokal plan | Nav2 MPPI | Engelin etrafından dolaşır | DWB (**yedek**: CPU yetmezse), Regulated Pure Pursuit (engelde durur, etrafından dolaşmaz) |

### Dünya

Ödev "tek oda yetmez" diyor. Mevcut sera 10 × 6 m, içinde koridorlar var ama dış duvarı tek oda. Ayrıca 180° döndürülünce kendine çok benziyor, bu AMCL'i yanıltabilir.

**Öneri (Anıl ayrıntıyı belirler):** seranın doğusuna kapıyla bağlanan ikinci bir oda (depo), içinde bir bölme duvarı ve asimetrik birkaç eşya.

Uyulacak sınırlar:
- Geçitler ve kapılar en az **1.0 m** (robot 0.45 × 0.52 m; genişlik tekerlek çarpışma küreleriyle).
- Bütün engeller lazer düzleminden yüksek (zeminden 0.18 m), en az 0.35 m.
- Seranın mevcut koordinatları ve spawn noktası (`-4.0, 0.875`) değişmez.
- Dünya `tools/generate_greenhouse.py` ile üretilir, `.sdf` elle düzenlenmez.

**Dünya dondurma:** nihai harita kaydedildikten sonra duvar ve eşya değişmez. Değişirse harita ve hedefler yeniden yapılır.

## 3. İş bölümü

| | Anıl (`anil`) | Enes (`enes`) |
|---|---|---|
| Ana sorumluluk | **Dünya, modeller, haritalama** | **Konumlama, navigasyon** |
| Paketler | `serabot_gazebo`, `serabot_description` | `serabot_bringup`, `serabot_navigation` (haritalama dosyaları hariç) |
| `serabot_navigation` içinde | `launch/mapping.launch.py`, `config/slam.yaml`, `rviz/mapping.rviz`, `maps/` | `launch/navigation.launch.py`, `config/nav2.yaml`, `rviz/navigation.rviz`, `scripts/` |
| Ortam | `docker/`, `.github/` | `README.md`, `docs/INTERFACES.md`, `docs/ROADMAP.md` |

Herkes kendi dosyalarını değiştirir. Karşı tarafın dosyasında değişiklik gerekirse önce ona sorulur.

## 4. Aşamalar

### Aşama 0: Hazırlık (24 Aralık)

- [x] **Enes:** `enes` ve `anil` branch'leri oluşturulur
- [x] **Ortak:** GitHub reposu açılır, Anıl davet edilir
- [x] **Enes:** Nav2 (1.5.4), `slam_toolbox` (2.10.0), `rqt_tf_tree` kurulumu (WSL)
- [x] **Anıl:** aynı paketlerin kendi ortamına (`docker/Dockerfile`) eklenmesi
- [x] **Enes:** `serabot_navigation` paket iskeleti (ilk commit'te, iki taraf aynı paketi ayrı ayrı oluşturmasın diye)
- [x] **Enes:** `simulation.launch.py` yeni repodan çalışıyor mu kontrolü (E1 içinde, `headless:=true`; Gazebo penceresi ve teleop henüz denenmedi)

**Bitti sayılır:** iki tarafta da `colcon build` geçiyor ve robot `teleop` ile sürülüyor.

### Aşama 1: Paralel çalışma (25 Aralık)

**Anıl, dünya ve haritalama**
- [x] A1. İkinci oda, bölme duvarı ve eşyalar (iki dünya dosyasında da)
- [x] A2. `slam.yaml`: `/scan`, `map`/`odom`/`base_footprint`, 8 m menzil, 0.05 m çözünürlük
- [x] A3. `mapping.launch.py` + `mapping.rviz`: dünya + robot + SLAM + RViz
- [x] A4. Nihai harita: `maps/greenhouse.pgm` + `greenhouse.yaml`. Haritalama sırası ve sonrası ekran görüntüleri alınır
  - Turu `scripts/mapping_tour.py` sürdü (45 nokta, 58 m). Demo makinesinde pencereler açık denendi (27 Aralık): 45/45 nokta, 214 s simülasyon, yaklaşık 6 dk gerçek süre; deneme haritasının hatası ortalama 0.029 m, en çok 0.090 m
  - Dünya ölçüleriyle karşılaştırma: dolu hücrelerin duvar ve eşya yüzeyine uzaklığı ortalama 0.031 m, en çok 0.115 m
  - **Dünya donduruldu (25 Aralık):** duvar ve eşya artık değişmez
- [x] A5. Haritada olmayan engel modeli (örn. kasa veya el arabası) ve onu dünyaya ekleyen komut: `ros2 launch serabot_gazebo spawn_obstacle.launch.py`
  - Varsayılan yer harita koordinatında (8.0, −0.175); eski H1 (7.5, 0) hedefiyle çakışıyor, hedefler değişecek
  - Anıl'ın kasalı ilk denemesindeki 6 kurtarma davranışının sebebi: Nav2'nin 20 ms'lik `default_server_timeout` süresi yavaş makinede yetmiyor. 500 ms ile 0 kurtarma

**Enes, konumlama ve navigasyon** (A4'ü beklemez; mevcut seranın geçici haritasıyla başlar)
- [x] E1. AMCL ayarları ve `navigation.launch.py`: dünya + robot + harita + AMCL + Nav2 + RViz
  - Ölçüm (24 Aralık, geçici harita, headless, ~5.3 m sürüş + 270° dönüş, iki koşu): duraklarda AMCL hatası 0.04–0.15 m ve en çok 4.7°, sonda 0.04–0.05 m ve 0.5°; odometri hatası sonda 0.014 m ve 0.6°. Gerçek zaman oranı 0.77–0.87
  - Nav2 node'ları ayrı süreçlerde (`use_composition: False`); tek container'da `/odom` ve `/scan` mesajları düşüyordu
  - Bu kısa sürüşte AMCL odometriden daha hatalıydı (E5'te çözüldü)
- [x] E2. Nav2 ayarları: footprint, hız sınırları, costmap'ler, planlayıcılar
  - Ölçüm (24 Aralık, geçici harita, headless, 3 hedef × 2 tur): 6/6 başarılı, kurtarma davranışı yok, engele en yakın gerçek mesafe 0.117 m, varış hatası 0.07–0.23 m ve en çok 9.6°, gerçek zaman oranı 0.85
  - MPPI yeterli hızda, DWB'ye gerek olmadı; RViz ve Gazebo penceresi açıkken henüz ölçülmedi
  - Açık konu: H1 varışında AMCL hatası 0.21 ve 0.24 m (E5'te çözüldü)
- [x] E3. `navigation.rviz`: parçacık bulutu, global/lokal plan, global/lokal costmap
  - Hareket halinde gerçek zaman oranı: Gazebo penceresi + RViz ile 0.40, sadece RViz ile 0.47–0.56; kontrolcü gecikme uyarısı yok
  - AMCL sıfır kovaryansla başladığı için parçacıklar ilk anda tek noktada; yayılmaları için RViz'den 2D Pose Estimate verilir
- [x] E4. Üç hedefi sırayla gönderen betik (`nav2_simple_commander`): `send_goals.py`, hedefler `config/goals.yaml` içinde
  - 5 koşuda 3/3 hedef; başarısız hedefte durma ve Ctrl+C ile iptal denendi
- [x] E5. AMCL ayarı ve T1/T2 provası (geçici harita, headless)
  - `alpha2` ve `alpha3` 0.2 → 0.05: H1 varışında AMCL hatası aynı kayıtta 0.206 → 0.060 m, canlıda 0.04–0.06 m. E1 ve E2'deki AMCL açık konuları kapandı
  - T1: 3 turda 9/9 hedef, AMCL hatası en çok 0.08 m. T2a (0.5 m, 20°): 3/3, yaklaşık 4 s'de toplandı
  - T2b (yanlış koridor): 0/3; parçacıklar toplanıyor ama 1.74 m yanlış yerde. Global kurtarma + dönüş 0/3, ek sürüşle 1/3 (180° simetri). Doğru pozu yeniden vermek 3/3
  - Odometri kayması çelişkili görünüyordu: E5'te 71 m'de 0.03 m ve 0.5°, Anıl'ın bol dönüşlü tek turunda ~35 m'de 0.4 m ve 8–10°. E6'da açıklandı
  - Açık konu: robot hedef merkezinden 0.17–0.29 m uzakta duruyor (`xy_goal_tolerance` 0.25; E6'da düzeltildi)
  - Nihai haritada tekrar: `~/serabot_tmp/e5/tests.sh` (ayarlar `config.yaml`)

**Bitti sayılır:** nihai harita `main`'de; Enes'in tarafında robot geçici haritada en az bir hedefe gidiyor.

### Aşama 2: Birleştirme ve testler (26 Aralık)

- [x] **Enes (E6):** nihai haritaya geçiş, hedef noktalarının seçimi
  - Hedefler: H1 depo girişi, H2 deponun güneyi, H3 seranın batısı. `xy_goal_tolerance` 0.15, `GoalAngleCritic` eşiği 0.15
  - Odometri: Nav2'nin yumuşak sürüşünde kayma çok az; bol dönüşlü 37 m'lik sürüşte 0.4–1.1 m ve 3–8°. Hata sert kalkış ve duruşlarda, sadece saat yönündeki ivmelenmede oluşuyordu
  - Sebebi: `gazebo_drive.xacro`'da minimum ivme sınırı yoktu, Gazebo bunu "sınırsız" sayıyor. Anıl ekledi; aynı turlarda kayma 0.42 / 0.72 / 1.11 m'den 0.01 m'nin altına indi (E7)
- [x] **Enes:** T1 konumlama ve T2 yanlış başlangıç pozu testleri
  - T1: 9/9 hedef, AMCL hatası en çok 0.15 m. T2a: 3/3, 4–8 s'de toplandı. T2b: 0/3, tahmin 1.7 m yanlış yerde kalıyor
  - Kurtarma: doğru pozu yeniden vermek 3/3; global konumlama koridorda dönüşle 0/6, depoya kadar sürülünce 4/4 (yarıda kalan 2 deneme sayılmadı)
- [x] **Enes:** T3 üç hedef
  - 3 tekrar, 9/9 hedef, kurtarma 0, çarpışma yok. En küçük mesafe 0.133 m, varış hatası 0.07–0.12 m ve en çok 12.6°
  - Kasalı 2 koşu: 6/6 hedef, kurtarma 0, kasaya en küçük mesafe 0.147 m
- [x] **Anıl:** T4 yeni engel: `docs/report/obstacle_*.png`
  - Anıl'ın ölçümü (RViz açık, 2 koşu): 6/6 hedef, kurtarma 0, kasaya en az 0.145 m
- [x] **Anıl:** T5 TF ağacı ve `use_sim_time` kontrolü: `docs/report/tf_tree.png`
- [x] **Enes (E7):** T1–T3 ve engel testi son kodla tekrarlandı (ivme sınırı ve 500 ms süre sonrası)
  - T1/T3: aynı 3 turda 9/9 hedef, kurtarma 0, çarpışma yok; AMCL hatası en çok 0.14 m, varış hatası 0.06–0.12 m, en küçük mesafe 0.132 m
  - Kasalı 3 koşu (biri Gazebo + RViz pencereleri açık): 9/9 hedef, kurtarma 0, kasaya en küçük mesafe 0.120 m, varış açısı hatası en çok 12.7°
  - T2a 3/3 (4.3 s), T2b 0/3. Doğru pozu yeniden vermek 3/3. Global konumlamadan sonra depoya sürmek bu kez 1/3 (E6'da 4/4): güvenilir değil. Koridorda yalnız dönüş 1/6
  - Pencereler açıkken gerçek zaman oranı 0.41
  - Açık konu: 7 açılışın 1'inde Nav2 active olmadı (`map_server` cevabı kayboldu); kapatıp yeniden açınca düzeldi. Demoda aynısı yapılır
- [x] **Ortak:** kod dondurma, **26 Aralık gece**

### Aşama 3: Rapor ve video (27 Aralık)

- [x] **Anıl:** raporda dünya, haritalama, TF ağacı, engel testi
- [x] **Enes:** raporda konumlama, navigasyon, sistem diyagramı, README
- [x] **Ortak:** parametre tablosu, sorunlar ve çözümler, sınırlamalar, katkı tablosu
- [ ] **Enes:** yedek demo videosu (demo makinesi Enes'in dizüstüsü)
- [x] **Ortak:** repo hocanın erişimine açılır (§7)
- [ ] **Ortak:** PDF Canvas'a yüklenir, hedef 20:00

### Aşama 4: Sunum (27 Aralık gece, 28 Aralık sabah)

- [ ] Slaytlar; herkes kendi bölümünü hazırlar ve anlatır
- [ ] Demo makinesinde en az iki tam prova

## 5. Testler

Her testin ekran görüntüsü `docs/report/` altına konur.

| Test | Nasıl | Geçer sayılması için |
|---|---|---|
| **T1** Konumlama | Doğru başlangıç pozu, robot gezdirilir | Parçacıklar toplanır, lazer duvarlarla örtüşür |
| **T2** Yanlış poz | (a) küçük hata: ~0.5 m, 20°; (b) büyük hata: yanlış koridor | Sonuç dürüstçe raporlanır. (b) toplanmazsa kurtarma gösterilir: `/reinitialize_global_localization` + yerinde dönüş veya RViz'den doğru poz |
| **T3** Üç hedef | Betikle sırayla, en az biri ikinci odada | Üçü de başarılı, çarpışma yok; 3 tekrar |
| **T4** Yeni engel | Harita kaydından sonra yol üstüne engel | Engel costmap'te görünür, robot etrafından dolaşır |
| **T5** TF | `rqt_tf_tree` | `map → odom → base_footprint → base_link → sensörler`, kopukluk yok |

T2 ve T3'te tahmin, Gazebo'daki gerçek pozla karşılaştırılıp hata sayısal verilir.

## 6. Riskler

| Risk | Önlem |
|---|---|
| **`/cmd_vel` tipi:** köprü `Twist` bekliyor, kurulu Nav2 1.5.4 varsayılan olarak `TwistStamped` yayınlıyor (`twist_publisher.hpp`) | `nav2.yaml` içinde hız yayınlayan/dinleyen bütün node'larda `enable_stamped_cmd_vel: false`; köprü değişmez (teleop da `Twist`). E1'de çalışırken doğrulanır |
| **Dönme merkezi ortada değil:** gövde `base_link`'ten 0.35 m öne, 0.11 m arkaya, yanlara 0.26 m uzanıyor | Daire yarıçapı yerine dikdörtgen footprint (x −0.11…0.35, y ±0.26), yeterli `inflation_radius` |
| **Odometri kayması:** vizede uzun koşularda 1–3.3 m | Haritalarken yavaş dönüş ve aynı yerden tekrar geçiş; AMCL odometri hatası parametreleri |
| **Simülasyon yavaş:** vizede GUI + RViz ile gerçek zamanın 0.4–0.7'si | `headless:=true`, gerekirse MPPI yerine DWB |
| **Simetri:** AMCL yanlış koridora yerleşebilir | Asimetrik ikinci oda; sınırlama raporda anlatılır |
| **Süre** | Önce uçtan uca çalışan sade sistem, sonra ince ayar. Ek özellik yok |

## 7. Git düzeni

- `main` her zaman derlenir ve çalışır. Doğrudan `main`'de geliştirme yapılmaz.
- Enes `enes`, Anıl `anil` branch'inde çalışır. Bitmiş ve test edilmiş iş parçası `main`'e merge edilir.
- Merge'den önce `main` kendi branch'ine alınır, derlenir ve denenir. Merge'den sonra diğer kişi `main`'i kendi branch'ine çeker.
- Squash merge kullanılmaz; ödev her üyenin kendi commit'ini görmek istiyor.
- Commit'ler büyük iş parçaları hâlinde alınır (kişi başı yaklaşık 4–6).
- Repo şimdilik private. **Raporda link verilecek, hoca açabilmeli:** 27 Aralık'ta teslimden önce public yapılır ya da hoca davet edilir.
