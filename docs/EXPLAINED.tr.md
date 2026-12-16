# Agent Processing Ledger, basitçe anlatılmış

## Sorun

Giderek daha fazla kişi, bir yapay zekâ asistanının e-postalarında, dosyalarında ve sohbet uygulamalarında çalışmasına izin veriyor. Asistan bunun için "bağlayıcılar" (connector) kullanır. Bunlar, gelen kutunuzda arama yapmasını, belgeleri açmasını veya mesaj göndermesini sağlayan küçük programlardır.

Asistan çalışırken başka insanlarla ilgili bilgileri de okur: isimler, e-posta adresleri, telefon numaraları, banka hesap numaraları. Avrupa'nın kişisel verileri koruma yasası (GDPR), bir kuruluşun hangi kişisel verileri, hangi amaçla kullandığını ve kimlerle paylaştığını kayıt altına almasını ister. Kuruluş bu kaydın doğru olduğunu da gösterebilmelidir.

Bir yapay zekâ asistanında bu zordur. Asistanın ne okuyacağını kimse önceden tam olarak bilemez. Bu, ondan ne istediğinize ve karşılaştığı içeriğe bağlıdır.

## Bu araç ne yapar?

Agent Processing Ledger, **kendi kendini tutan bir kayıt defteri** gibidir.

Asistan her bağlayıcı kullandığında, defter kısa bir satır yazar. Örneğin:

> *15 Aralık, 20:04: e-posta bağlayıcısında "müşteri denetimi" amacıyla arama yapıldı. Sonuçta 3 e-posta adresi ve 1 banka hesap numarası vardı. Sonuç, yapay zekâ modelini sağlayan şirkete iletildi.*

Defter, işin içinde **ne tür** bilgiler olduğunu ve **kaç tane** olduğunu yazar. Bilgilerin kendisini asla yazmaz: isim yok, adres yok, numara yok. Böylece defterin kendisi yeni bir gizlilik riski hâline gelmez.

Her satır, bir önceki satıra bağlı bir tür dijital parmak iziyle mühürlenir. Biri daha sonra bir satırı silerse veya değiştirirse, parmak izleri artık uyuşmaz. Basit bir kontrol bunu hemen gösterir.

Araç, bu defterden yasanın istediği belgelerin ilk taslağını hazırlar. Bunlar arasında "işleme faaliyetleri kaydı" vardır. Araç ayrıca daha ayrıntılı bir gizlilik risk değerlendirmesine (DPIA) gerek olup olmadığına dair ilk bir kontrol de hazırlar.

## Günlük hayattan bir örnek

Küçük bir danışmanlık şirketinin, müşteri raporlarını e-posta kutusundan bir asistana hazırlattığını düşünün. Bir ay sonra veri koruma sorumlusu taslak raporu açar ve şunları görür:

- hangi bağlayıcıların, hangi amaçlarla kullanıldığını;
- e-posta aramalarında banka hesap numaralarının çıktığını;
- işin bir kısmının belirtilmiş bir amaç olmadan yapıldığını; bunun olmaması gerekirdi.

Bu, tahminlere değil, gerçekte olanlara dayanan bir başlangıç noktasıdır.

## Neyi yapmaz?

- Asistanın yaptığı hiçbir şeyi **durdurmaz** veya değiştirmez. Sadece kayıt tutar. (Kardeş araç olan Sensitivity Policy Enforcer ise bir şeyleri engelleyebilir veya gizleyebilir.)
- **Her şeyi yakalamaz.** E-posta adreslerini, telefon numaralarını ve banka hesap numaralarını iyi tanır. Ama bazı şeyleri kaçırabilir ve bazen kişisel veri olmayan bir şeyi de sayabilir. İsimler, ancak isteğe bağlı ek bir bileşenle tanınır.
- Gözlemlenemeyen şeyleri, örneğin verilerin ne kadar süre saklanacağını veya hukuki dayanağı, **doldurmaz**. Bu kısımlar bir insanın doldurması için boş bırakılır.
- Hukuki tavsiye **değildir** ve yasaya uyumun garantisi **değildir**.
- Yalnızca, eklentilerin asistanın işlemlerini izleyebildiği yapay zekâ uygulamalarında çalışır. Şu anda bu Claude Code'dur. Asistanın web ve telefon sürümlerini kapsamaz.

## Durum

Bu, **erken ve deneysel bir sürümdür** (0.1.0). Kendi testlerini geçmiştir, ancak henüz gerçek kuruluşlarda denenmemiştir. Deneyebilirsiniz, ama yalnızca buna güvenmeyin.

## Daha fazla bilgi

- Kod ve kullanım bilgileri: <https://github.com/can-pekdemir/agent-processing-ledger>
- Bilimsel makale (İngilizce): aynı projenin `paper/` klasöründe
- Yazar: Can Pekdemir, Pekventures B.V.

*Bu metin CC BY 4.0 lisansı altındadır.*
