// Qo'llanma → Chizmalar (Konstruktor): drawing a Loyiha's windows and doors, the price, the calculation and the
// cut plan. Pictures: backend/scripts/guide/konstruktor.py
import type { GuideSection } from "../types";

export const CHAPTERS: GuideSection[] = [
  {
    id: "konstruktor",
    part: "Savdo",
    pics: "konstruktor",
    pages: ["constructions"],
    title: "Chizmalar — Konstruktor",
    who: "Sotuv menejeri va zamerchik uchun",
    intro:
      "Konstruktorda Loyihaning har bir derazasi, eshigi va balkon bloki brauzerda chiziladi. Tizim chizmadan profil kesimlarini, oyna o'lchamlarini, rezina metrini va furnitura sonini o'zi hisoblaydi, narxni ko'rsatadi va hisob-kitobni to'ldiradi. Qo'lda 15–40 ta son yozish shart emas.",
    blocks: [
      {
        h: "Loyihadagi chizmalar",
        text: "Loyiha kartasida «Chizmalar — Konstruktor» bo'limi bor. Bu yerda Loyihaning barcha konstruksiyalari kichik rasm bo'lib turadi.",
        shot: {
          img: "panel",
          caption: "Loyiha kartasi → Chizmalar — Konstruktor",
          marks: [
            "«Yangi konstruksiya» — yangi deraza yoki eshik chizish",
            "Konstruksiya kartasi: nomi, kodi (KS-…), o'lchami, m². Bosilsa — tahrirlash; burchakdagi «…» — nusxa olish yoki o'chirish",
            "«Hisob-kitobga o'tkazish» — chizmadagi hamma material sonini hisob-kitobga yozadi",
            "«Raskroy» — profillarni xlistlarga qanday kesish kerakligi",
            "Jami: dona, m² va taxminiy narx",
          ],
        },
        points: [
          "Menyudan ham kirish mumkin: Savdo → «Chizmalar». U yerda barcha Loyihalarning chizmalari bir ro'yxatda turadi; «Yangi chizma» mavjud Loyihani tanlash yoki shu yerning o'zida yangi Loyiha (nomi va mijoz) ochishni so'raydi, keyin konstruktor ochiladi.",
          "Konstruksiya qo'shilganda Loyihaning «Buyurtma turi» jadvali (m² va soni) chizmalardan o'zi to'ladi.",
          "«Xaridda» bosqichidan boshlab chizmalar qulflanadi — tugmalar ko'rinmaydi.",
        ],
      },
      {
        h: "1-qadam: shablon tanlash",
        shot: {
          img: "templates",
          caption: "Yangi konstruksiya → Shablon tanlang",
          marks: [
            "Gluxoy — ochilmaydigan oyna",
            "Uch qism — o'rtasi qo'zg'almas, chetlari ochiladigan deraza",
            "Balkon bloki — eshik va deraza birga",
            "Eshik",
          ],
        },
        text: "Eng yaqin shaklni tanlang — keyin o'lcham, kataklar va ochilishni o'zgartirasiz. Shablonni keyin ham «Shablon» tugmasi bilan almashtirish mumkin.",
      },
      {
        h: "2-qadam: o'lcham va soni",
        shot: {
          img: "editor",
          caption: "Konstruktor",
          marks: [
            "Eni — tashqi o'lcham, mm (300 dan 6000 gacha)",
            "Bo'yi — tashqi o'lcham, mm",
            "Soni — shunday konstruksiyadan nechta (masalan, 5 ta bir xil deraza — bitta chizma, soni 5)",
            "Chizma: o'lchamlar va ochilish belgilari rasmda; katak raqamlari burchakda",
            "Shablon — boshqa shaklga almashtirish",
            "Maydon va taxminiy narx — har o'zgarishda darrov yangilanadi",
          ],
        },
        tip: "Xato qilsangiz — Ctrl+Z (orqaga) va Ctrl+Y (qaytarish). Saqlamaguningizcha hech narsa yozilmaydi.",
      },
      {
        h: "3-qadam: katakni sozlash",
        text: "Chizmadagi katakni bosing — o'ng tomonda shu katak sozlamalari ochiladi.",
        shot: {
          img: "cell",
          caption: "Katak tanlangan",
          marks: [
            "Chizma: tanlangan katak ko'k ramka bilan",
            "Ochilishi: qo'zg'almas, burilma, burilma-qiyalama, fortochka yoki eshik",
            "Lup tomoni — tabaqa qaysi tomonga ochiladi (chap / o'ng)",
            "To'ldirish: oyna, panel yoki lambri; pastda — oyna turi (narx ro'yxatidan)",
            "Bo'lish: 2, 3 yoki 4 qismga — ustunlarga (vertikal impost) yoki qatorlarga (gorizontal impost)",
          ],
        },
        points: [
          "«Aniq o'lcham bilan…» — impostni chapdan yoki o'ngdan (tepadan yoki pastdan) kerakli masofaga qo'yadi, har necha mm da takrorlaydi yoki katakni teng qismlarga bo'ladi.",
          "«Qo'shni katak bilan birlashtirish» — impostni olib tashlab, ikki katakni bittaga qaytaradi.",
          "Har katak kamida 150 mm bo'lishi kerak — juda kichik bo'lsa, tizim ogohlantiradi.",
        ],
      },
      {
        h: "Tabaqa: ruchka, to'r, shtulp",
        text: "Tabaqali katakni bosing va «Tabaqa sozlamalari…» ni oching.",
        points: [
          "Ruchka balandligi — o'rtada yoki tabaqa pastidan necha mm; «Tashqariga ochiladi» va «Moskit to'r» ham shu yerda.",
          "Katakni ikki marta bossangiz, luplar boshqa tomonga o'tadi.",
          "Balkon eshigi (tepasi oyna, pasti panel): eshikni bosing, «Bo'lish» da «Tabaqa ichida» ni tanlab, qatorlarga bo'ling. Pastki katakka «Panel» qo'ying.",
          "Ustunsiz ikki tabaqa: kataklar orasidagi impostni bosing va «Orasida» dan «Shtulp» ni tanlang.",
          "Chizmadagi punktir chiziq — ichkariga, uzluksiz chiziq — tashqariga ochiladi. «M» — moskit to'r.",
          "Sariq uchburchak — tabaqa furnitura ko'taradigan o'lchamdan chiqqan. Saqlash mumkin, lekin sex bilan kelishing. Chegaralar Profil tizimida yoziladi.",
        ],
      },
      {
        h: "Razdvijnoy (suriladigan) tabaqalar",
        text: "Katakni bosing va «Ochilishi» dan «Razdvijnoy» ni tanlang. Tabaqalar orasida impost bo'lmaydi.",
        points: [
          "«Tabaqalar» — 2 dan 8 gacha; «Ochilishi» — markazdan (faqat juft son), chapga yoki o'ngga.",
          "Chizma tepasida ko'rinish yuqoridan: qaysi tabaqa qaysi relsda yurishi.",
          "Tepasi gluxoy bo'lsa — «Razdvijnoy, tepasi gluxoy» shablonidan boshlang.",
          "«Razdvijnoy ustamasi 0 mm» ogohlantirishi chiqsa, tabaqa va oyna eni taxminiy: Profil tizimida sex bergan sonni yozing.",
        ],
      },
      {
        h: "Chizma PDF",
        text: "«Chizma PDF» tugmasi Loyiha kartasida (barcha konstruksiyalar) va konstruktorda (bittasi, saqlangandan keyin) bor.",
        points: [
          "Birinchi varaq — o'lchamli chizmalar, mijoz, manzil, m², tizim, oyna va profil rangi.",
          "Katak ichida — oyna yoki panelning kesim o'lchami va nomi. Ruchka yonidagi son — tabaqa pastidan balandligi, mm.",
          "Chizma — ichkaridan ko'rinish: «chap» va «o'ng» xona tomondan qaraganda.",
          "Mijozga o'lchamsiz varaq kerak bo'lsa — Loyihada tugma yonidagi ⌄ dan tanlang. Konstruktorda PDF ekrandagi «O'lchamlar» tanlovi bilan chiqadi.",
          "Keyingi betlar — nechta xlist kerakligi, kesish ro'yxati, oyna o'lchamlari, tabaqalar (ruchka, to'r) va boshqa materiallar. Narx yozilmaydi.",
          "Perfougol, rels, lift va etaj qatorlari bo'sh chiqadi — qo'lda to'ldiriladi.",
        ],
      },
      {
        h: "4-qadam: qismlar o'lchami (impost)",
        text: "Eng tezi — chizmadagi o'lcham sonini bosib, yangisini yozish va Enter. Ko'k — o'zgarayotgan qism, sariq — moslashadigan qo'shnisi. Yoki kataklar orasidagi impostni bosing va o'lchamlarni o'ng tomonda yozing.",
        points: [
          "«Teng bo'lish» uch xil: «Oyna» — oynalar bir xil; «Yorug' joy» — profillar orasidagi ochiq joy bir xil; «O'q» — impost o'qlari orasi bir xil.",
          "Qismlar o'q bo'yicha teng bo'lsa ham, oynalar teng chiqmaydi: chetdagi qismdan rom ko'proq joy oladi. Bir xil oyna kerak bo'lsa — «Oyna» ni bosing.",
          "Tashqi eni va bo'yini ham chizmadagi sonni bosib o'zgartirish mumkin.",
        ],
        shot: {
          img: "impost",
          caption: "Impost tanlangan",
          marks: [
            "Tanlangan impost — ko'k",
            "Har ustun (yoki qator) o'lchami, mm: bittasini o'zgartirsangiz, qo'shnisi moslashadi. Pastida «Teng bo'lish»",
          ],
        },
      },
      {
        h: "5-qadam: hisobni tekshirish va saqlash",
        shot: {
          img: "result",
          caption: "Hisob va konstruksiya ma'lumotlari",
          marks: [
            "Narx — har material: soni va summasi (narx ro'yxatidan)",
            "Detallar — profil kesimlari: qaysi profil, uzunligi mm, nechta",
            "Oynalar — har oynaning o'lchami va m² (oyna buyurtmasi uchun)",
            "Konstruksiya: nomi («Mehmonxona derazasi»), profil tizimi, buyurtma turi, izoh",
          ],
        },
        steps: [
          "Konstruksiyaga tushunarli nom bering — mijoz va sex shu nom bilan taniydi.",
          "Profil tizimini tekshiring (masalan, «Rombo Termo 65»): narx va kesim qoidalari shundan olinadi.",
          "Yuqoridagi «Saqlash» ni bosing. Saqlangach «Nusxa» (bir xil konstruksiyadan yana bitta) va «O'chirish» chiqadi.",
        ],
        tip: "Sariq yozuv «sex tomonidan hali tasdiqlanmagan» — profil tizimi qiymatlarini sex hali tekshirmagan. Kesish uzunliklarini sex bilan solishtirib turing.",
      },
      {
        h: "6-qadam: hisob-kitobga o'tkazish",
        text: "Barcha konstruksiyalar chizilgach, Loyiha kartasida «Hisob-kitobga o'tkazish» ni bosing. Tizim hisob-kitobni ochadi va chizmadan olingan sonlarni yozadi.",
        shot: {
          img: "calc-drawing",
          caption: "Chizmadan to'ldirilgan hisob-kitob",
          marks: [
            "Chizmadan olingan qator",
            "«chizmadan» belgisi — bu son konstruksiyalardan hisoblangan",
            "Tarixda: «Hisob-kitob chizmadan to'ldirildi» — nechta qator o'zgargani bilan",
          ],
        },
        points: [
          "Qo'lda yozilgan qatorlar (masalan, transport, montaj) saqlanib qoladi — faqat «chizmadan» qatorlari yangilanadi.",
          "Chizmani o'zgartirsangiz, «Hisob-kitobga o'tkazish» ni yana bosing.",
          "Loyiha summasi hisob-kitobdan o'zi olinadi; MRP Loyihaga aniq materiallarni chizmadan oladi.",
        ],
      },
      {
        h: "Raskroy: profil kesish xaritasi",
        text: "Loyihaning barcha konstruksiyalari birga kesiladi — xlist kamroq ketadi. Bu sahifa sex uchun: qaysi xlistdan qaysi bo'laklar kesiladi.",
        shot: {
          img: "cut-plan",
          caption: "Loyiha → Raskroy",
          marks: [
            "Chop etish — sexga qog'ozda berish",
            "Xlistlar — jami nechta 6,5 metrlik xlist kerak",
            "Bitta xlist: har bo'lak uzunligi mm bilan, kesish tartibida",
            "Qoldiq — xlist oxirida qoladigan bo'lak",
            "Profil bo'yicha jami: xlist soni, detallar uzunligi va chiqindi foizi",
          ],
        },
        points: [
          "Har kesimga arra qalinligi (5 mm) qo'shiladi.",
          "Bitta deraza uchun chiqindi katta ko'rinadi — Loyihada konstruksiya ko'p bo'lsa, foiz kamayadi.",
        ],
      },
      {
        h: "Profil qoldiqlari",
        text: "Profil tizimida «Qoldiqlar» yoqilsa, Raskroy xlist oxiridagi qoldiqlarni «L -ka · 1240 mm × 3» ko'rinishida ko'rsatadi. Loyiha «Ishlab chiqarishda» bo'lgach menejer keraklilarini belgilab «Omborga olish» ni bosadi. Keyingi loyihalarning Raskroyida mos qoldiqlar taklif qilinadi.",
        points: [
          "Sozlamalar → Profil tizimlari → «Qoldiqlar»: yoqish va eng qisqa uzunlik (masalan 500 mm). O'chiq bo'lsa — hech narsa so'ralmaydi.",
          "Nomi bo'sh qolsa, profil nomi yoziladi. Har bo'lak o'z kodini oladi (QL-00001).",
          "Taklif: faqat shu loyihadagi biror detal sig'adigan qoldiqlar. Qisqasi ko'rsatilmaydi.",
          "«Ishlatish» belgilansa, qoldiq shu loyihaga band bo'ladi va avval undan kesiladi — yangi xlist kamroq hisoblanadi. Hisob-kitobni qayta o'tkazing.",
          "Chizma oynasida mos qoldiq bo'lsa, «Hisob» ustida eslatma chiqadi — tanlov Raskroyda.",
          "Ombor → Profil qoldiqlari: barcha bo'laklar, qayerdan va qayerga ketgani; qo'lda qo'shish va hisobdan chiqarish.",
        ],
      },
      {
        h: "Podokonnik, demontaj va smeta qatorlari",
        text: "Smeta varag'idagi qatorlar endi chizmadan hisoblanadi. Konstruksiya oynasida, «Konstruksiya» bo'limida: «Podokonnik» — narx ro'yxatidagi «Подокон …» qatori va uzunligi; «Demontaj» — eski deraza olinadi.",
        points: [
          "Podokonnik uzunligi o'zi: eni + tizimdagi «Podokonnik ustamasi» (odatda 100 mm). Boshqa son yozsangiz — shu qoladi; «Eniga qaytarish» avtomatikka qaytaradi.",
          "Qatori metrda (м) bo'lsa — metr hisoblanadi (1400 mm, 3 dona, ustama 100 → 4,5 m); donada (шт) bo'lsa — dona.",
          "Profil tizimida bog'lansa: «Burchaklar (yolka)» — rom va har tabaqaga 4 tadan; «O'rta rezina» — tabaqa ochig'i perimetri, metr; «Demontaj» — belgilangan har konstruksiyaga.",
          "«Armatura» bog'lansa, rom, tabaqa, impost va shtulp ichiga metall qo'shiladi (uzunligi − «Armatura ayirmasi» har uchidan) va Raskroyda kesiladi.",
          "«Eshik imposti (Balkon T)» bog'lansa, eshik tabaqasi bor konstruksiyadagi impostlar shu profildan kesiladi.",
          "Tizimdagi o'zgarish chizilgan konstruksiyalarga darrov o'tmaydi — konstruksiyani ochib «Saqlash» ni bosing.",
        ],
      },
      {
        h: "Arka, ostona, kengaytirgich, ulanish, shotlanka",
        text: "Konstruksiya oynasidagi «Konstruksiya» bo'limida: «Arka» va uning balandligi, «Ostona (porog)», har tomonga kengaytirgich va ulanish. Shotlanka — oynali katakni tanlab, «Shotlanka» da.",
        points: [
          "Arka — romning tepasi butun eni bo'ylab yoy. Balandligi 100 mm dan eni yarmigacha (eni yarmi — yarim doira). Tayyor: Shablon → «Arkali».",
          "Arka ostidagi katakka tabaqa qo'yilmaydi. Gorizontal impost arka boshlanishidan pastda bo'lsin; vertikal impost arkagacha boradi.",
          "Arka ostidagi oyna to'g'ri to'rtburchak o'lchamida hisoblanadi (oyna shundan kesiladi). Rom tepasi va shtapik yoyi — «Arka» qatori, metr.",
          "Ostona — rom pasti o'rniga, ikki yon orasida (eni − 2 × rom eni). Eshik tabaqasi bo'lmasa ogohlantiradi.",
          "Kengaytirgich — romning tashqarisiga, o'sha tomon uzunligida (10–200 mm). Eni × bo'yi rom o'lchami qoladi; chizmada umumiy o'lcham ham chiqadi.",
          "Ulanish — keyingi konstruksiya bilan: «Biriktirgich» yoki «Adapter truba», o'sha tomon uzunligida, Raskroyda kesiladi. Ikki konstruksiyadan faqat bittasiga qo'ying.",
          "Shotlanka — qator × ustun, tor yoki keng. Hisob: tayoqlar metri, kesishmalar (plyus), uchlar (finish) va shotlankali oyna m².",
          "Profil tizimida bu qatorlar bog'lanmagan bo'lsa, arka va shotlanka «Narx ro'yxatida bog'lanmagan» ostida ko'rinadi — narxga kirmaydi, yo'qolmaydi ham.",
        ],
      },
      {
        h: "Variantlar: boshqa tizimda qancha turadi",
        text: "Mijoz «plastik qancha, termo qancha?» deb so'rasa — qayta chizish shart emas. Loyiha kartasida «Variantlar» → «Variant qo'shish»: boshqa profil tizimini tanlang, narxlar yonma-yon chiqadi. 4 tagacha variant.",
        steps: [
          "«Hamma konstruksiya uchun tizim» ni tanlang yoki har biriga alohida (masalan derazalar plastik, eshik termo). «Hisoblash».",
          "Har ustunda: jami, 1 m² narxi va hozirgidan farqi. «Tarkibi» — qaysi qator qancha.",
          "«Taklif (mijozga)» — variantlar bir varaqda, chop etish yoki PDF. Qaysilari chiqishini yuqorida belgilang.",
          "Mijoz tanladi — «Tanlash»: konstruksiyalar shu tizimga o'tadi, hisob-kitob qayta to'ladi. Oldingi holat variant bo'lib qoladi, istalgan payt qaytarsa bo'ladi.",
        ],
        points: [
          "Oyna va podokonnik yangi ro'yxatdan nomi bo'yicha topiladi. Topilmasa — variantda sariq bilan yoziladi.",
          "«Narxi to'liq emas» — biror detal narx ro'yxatiga bog'lanmagan, summa haqiqatdan kam. Bunday variant taklif varag'iga o'zi chiqmaydi.",
          "Ro'yxatlar har xil valyutada bo'lsa, loyihaga USD kursini yozing — shunda bitta summa chiqadi.",
          "Faqat faol tizimlar tanlanadi. «Xaridda» bosqichidan boshlab variantni o'zgartirib bo'lmaydi.",
        ],
      },
      {
        h: "Yangi profil tizimi qo'shish",
        text: "Tizimni noldan yozish shart emas: tayyorini boshqa narx ro'yxatiga nusxalang. Sozlamalar → Profil tizimlari → tizim → «Boshqa narx ro'yxatiga nusxa».",
        steps: [
          "Narx ro'yxati bo'lmasa, avval yuklang: Sozlamalar → Narxlar → «Jadvaldan yuklash».",
          "Ro'yxatni va nomini tanlang. Profil va furnitura nomi yoki turi bo'yicha o'zi bog'lanadi; taxminlari va topilmaganlari ko'rsatiladi.",
          "Yangi tizimni oching: rom, impost, tabaqa enlari, xlist uzunligi va oyna ayirmalari eski tizimniki — sex bergan sonlarni yozing.",
          "Tekshirib bo'lgach «Faol» ni yoqing va «Sex hali tasdiqlamagan» ni o'chiring.",
        ],
      },
      {
        h: "Profil tizimi (sozlamalar)",
        text: "Konstruktor qanday hisoblashi profil tizimida yoziladi: profil enlari, zaxiralar, oyna ayirmalari va narx ro'yxatiga bog'lanish. Buni rahbar yoki texnolog bir marta sozlaydi: Sozlamalar → Profil tizimlari.",
        shot: {
          img: "system",
          caption: "Sozlamalar → Profil tizimlari → Rombo Termo 65",
          marks: [
            "Narx ro'yxati — material narxlari shu ro'yxatdan olinadi",
            "«Sex hali tasdiqlamagan» — yoqilgan bo'lsa, konstruktorda sariq ogohlantirish chiqadi",
            "Xlist uzunligi (6500 mm)",
            "Arra qalinligi — har kesimga qo'shiladi",
            "O'lchamlar sxemasi — har qiymat rasmda qayerda ekanini ko'rsatadi",
          ],
        },
        tip: "Loyiha tasdiqlanganda uning konstruksiyalari hisobi «muzlatiladi»: keyin profil tizimi o'zgarsa ham, tasdiqlangan loyihaning kesimlari o'zgarmaydi.",
      },
    ],
    faq: [
      ["«Yangi konstruksiya» tugmasi yo'q.", "Loyiha «Xaridda» yoki undan keyingi bosqichda — chizmalar qulflangan. Yoki sizda konstruksiya yaratish ruxsati yo'q."],
      ["Narx «…» bo'lib turibdi yoki ba'zi detallar narxsiz.", "Profil tizimida bu material narx ro'yxatiga bog'lanmagan. Ogohlantirishda nomi yoziladi — Sozlamalar → Profil tizimlari da bog'lang."],
      ["Bir xil 10 ta deraza bor — 10 marta chizamanmi?", "Yo'q. Bitta chizing va «Soni» ga 10 yozing. Biroz farqli bo'lsa — «Nusxa» bilan ko'paytirib, o'lchamini o'zgartiring."],
      ["Raskroyda qoldiqni omborga olish tugmasi yo'q.", "Loyiha hali «Ishlab chiqarishda» emas, yoki sizda «Profil qoldiqlari» yaratish ruxsati yo'q. Profil tizimida «Qoldiqlar» yoqilganini ham tekshiring."],
      ["Profil xlistdan uzun degan xato chiqdi.", "Konstruksiyaning bir tomoni 6,5 metrdan uzun — bitta profildan kesib bo'lmaydi. Konstruksiyani ikkiga bo'ling."],
    ],
    to: "/projects",
  },
];
