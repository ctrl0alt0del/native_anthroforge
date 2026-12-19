# Що повторюється під поверхневими м’язами

[Описи за м’язами](superficial-muscles.md) · [Таблиця зв’язків для фільтрування](underlying-entities.csv) · [Варіанти геометрії](patterns.md)

У **77 зі 114** описів згадано глибший м’яз, групу м’язів або іншу частину
того самого м’яза. У **61 із цих 77** також є щонайменше одна нем’язова
категорія з таблиці. Наприклад, під deltoid на різних ділянках плеча
лежать м’язи, сухожилки, синовіальна сумка й капсула суглоба.

## Десять категорій

Числа показують, у скількох описах трапляється категорія. Кожну категорію
рахуємо один раз для кожного верхнього м’яза. У колонці
«У проєкті» враховано 52 поверхневі записи з номером AF. Решта 62 — поза
вибіркою проєкту. Розподіл стосується **верхнього м’яза**.
Наявність окремого меша нижньої структури потребує власної перевірки.

| Що лежить глибше | Приклади | Усього з 114 | У проєкті з 52 | Поза проєктом з 62 |
| --- | --- | ---: | ---: | ---: |
| М’язова тканина | Черевця, окремі головки та групи м’язів | 77 | 44 | 33 |
| Фасції та фіброзні опори | Фасції, апоневрози, перегородки, фіброзні піхви, утримувачі, перетинки й вузли | 33 | 13 | 20 |
| Нерви й судини | Артерії, вени, нерви та сплетення | 29 | 19 | 10 |
| Капсули й зв’язки | Капсули суглобів і зв’язки | 19 | 12 | 7 |
| Хрящі | Реброві, носові, вушні та гортанні хрящі | 16 | 1 | 15 |
| Сухожилки | Сухожилки інших м’язів у місцях перехрестя | 15 | 12 | 3 |
| Жирова та пухка сполучна тканина | Локальні жирові пакети, жирові прошарки й пухка сполучна тканина | 13 | 1 | 12 |
| Синовіальні сумки й піхви | Сумки, завороти суглобової порожнини та синовіальні піхви сухожилків | 12 | 12 | 0 |
| Оболонки й покриви | Окістя, охрястя, слизова й підслизова основа, плевра та очеревина | 11 | 2 | 9 |
| Органи й м’які об’єми | Залози, око, язик, трахея, черевний вміст та еректильні тканини | 9 | 2 | 7 |

**Як читати ці числа.** Враховано описані структури вздовж усього ходу
м’яза, включно з місцями перехрестя сухожилків. Частоту визначає докладність
вихідного опису. Наприклад, у 12 описах згадано синовіальну сумку або піхву.
Кількість згадок не дає їхньої товщини чи частки поверхні. Відсутність згадки
не доводить відсутності тканини.

**Окремо від проміжних тканин** враховано кістки й зуби як орієнтири,
канали й простори як ділянки проходження, а також сусідні або недостатньо
визначені структури.

У 110 описах виявлено принаймні одну з десяти категорій. У решті чотирьох
вказано лише кісткові орієнтири або сусідні структури. Це scalenus medius,
scalenus posterior, abductor ossis metatarsi quinti і transversus menti.
Наприклад, передхребтова фасція вкриває scalenus medius ззовні, тому під
ним вказано тільки шийні хребці й перше ребро. У випадку transversus menti
опис вказує на близькість до platysma, а порядок цих м’язів залишається
невизначеним.

## Спільні опори

| Структура | Під якими м’язами її описано |
| --- | --- |
| Supinator | Brachioradialis, Extensor carpi radialis longus, Extensor carpi radialis brevis, Extensor digitorum, Extensor carpi ulnaris |
| Gluteus minimus | Gluteus maximus, Gluteus medius, Tensor fasciae latae |
| Vastus intermedius | Rectus femoris, Vastus lateralis, Vastus medialis |
| Adductor magnus | Adductor longus, Gracilis, Biceps femoris, Semitendinosus, Semimembranosus |
| Interosseous membrane, forearm | Flexor digitorum superficialis, Extensor digitorum, Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина |
| Elbow joint capsule | Brachialis, Triceps brachii, Anconeus, Extensor carpi radialis brevis |
| Extensor carpi radialis longus tendon | Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина, Extensor pollicis longus · дистальний сухожилок |
| Pes anserine bursa | Sartorius, Gracilis, Semitendinosus |

Ту саму структуру можна зустріти з обох боків зв’язку. Наприклад,
serratus anterior сам є поверхневим на ребрах і водночас лежить під
частиною pectoralis major. З боку ребер у serratus є infraserratus bursa,
а з боку лопатки — supraserratus bursa. Це дві різні ділянки ковзання.
Один спільний об’єкт може мати різні поверхні контакту з різними м’язами.

## Як використати в AnthroForge

Нижче — пропозиції для [оцінки за критеріями проєкту](../../tasks/guide-support-criteria.md).
Літери відповідають [геометричним моделям](patterns.md).
Вибір залежить від ділянки. Наприклад, висота м’яза, зазор у сумці та прохід
для судини мають різні наслідки для наступної поверхні.

| Категорія | Що перевірити | Моделі |
| --- | --- | --- |
| М’язова тканина | Відтворити глибший м’яз перед поверхневим. Частини одного м’яза можна залишити в спільному об’ємі. | M, S |
| Фасції та фіброзні опори | Зберегти межу шару або натягнуту між опорами поверхню. Товщина залежить від конкретної структури. | S, I |
| Нерви й судини | Позначити хід пучка. Окремий об’єм потрібен, якщо пучок впливає на контур або на потрібний просвіт. | T, X |
| Капсули й зв’язки | Врахувати місцеву поверхню суглоба або смужку між точками прикріплення. | S, T, I |
| Хрящі | Перевірити, чи вже є потрібна опора у скелетному шарі. За її відсутності задати контур хряща. | R, S |
| Сухожилки | Простежити вузьку траєкторію під м’язом. Врахувати, де змінюється напрямок чи порядок перехрещення. | T |
| Жирова та пухка сполучна тканина | Розрізняти подушку зі змінною товщиною та тонкий рухомий прошарок. | P, I |
| Синовіальні сумки й піхви | Вказати, які поверхні ковзають. Задавати окремий об’єм лише за наявності підстав для його товщини. | I |
| Оболонки й покриви | Зберегти відповідну сторону поверхні. Уникати повторного врахування покриву, який уже є у формі опори. | I, S |
| Органи й м’які об’єми | Відтворити обвід тієї частини, що впливає на поверхню. Зберегти отвори. | V, X |
| Кістки та зуби | Відділяти фонову опору від додаткових шарів. | R |
| Канали й простори | Зберегти потрібну прохідність. Об’єм простору не додається до об’єму його стінок. | X |
| Орієнтири та невизначені ділянки | Не вважати сусідство доведеним контактом. | D |

## Покажчик за структурою

Назва структури подана англійською для пошуку. Поруч вказані м’язи з
[вихідного переліку](superficial-muscles.md). Спочатку в кожному розділі
стоять структури з більшою кількістю згадок. М’яз і його сухожилок мають
окремі записи. Вказану групу м’язів збережено як групу, якщо її склад
для цієї ділянки не уточнено. Рядки покажчика не можна додавати, щоб
отримати кількість окремих анатомічних об’єктів.

У [CSV](underlying-entities.csv) один рядок пов’язує структуру з одним
поверхневим записом. Поле `relation` розрізняє проміжну структуру
(`underlying`), кістковий або зубний орієнтир (`landmark`), простір
(`passage`) і контекст (`context`). Поле `source_url` веде до джерела
про верхній м’яз. Додаткові джерела й точне розташування наведені в його
[регіональному розділі](superficial-muscles.md).

Поділ на категорії робочий. Назви звірено з [Terminologia Anatomica](https://cdn.dal.ca/content/dam/dalhousie/pdf/library/FIPAT/TA2/FIPAT-TA2-Part-2.pdf#page=53).
Фіброзні опори охоплюють [фасції, перегородки й апоневрози](https://www.ncbi.nlm.nih.gov/sites/books/NBK526038/).
[Тарзальні пластинки повік](https://pmc.ncbi.nlm.nih.gov/articles/PMC6486368/)
теж складаються зі щільної сполучної тканини. Для [сухожилків і піхв](https://pmc.ncbi.nlm.nih.gov/articles/PMC2408985/)
розділено власне тяж, фіброзний утримувач та синовіальну поверхню ковзання.
Дві [лопатково-грудні сумки](https://pmc.ncbi.nlm.nih.gov/articles/PMC3445084/) збережено окремо.

<details>
<summary>М’язова тканина · 77 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Adductor magnus | Adductor longus, Gracilis, Biceps femoris, Semitendinosus, Semimembranosus |
| Supinator | Brachioradialis, Extensor carpi radialis longus, Extensor carpi radialis brevis, Extensor digitorum, Extensor carpi ulnaris |
| Adductor brevis | Pectineus, Adductor longus, Gracilis |
| Brachialis | Biceps brachii, Brachioradialis, Pronator teres |
| Buccinator | Zygomaticus major, Risorius, Depressor anguli oris |
| Flexor digitorum profundus | Flexor carpi ulnaris, Palmaris longus, Flexor digitorum superficialis |
| Gluteus minimus | Gluteus maximus, Gluteus medius, Tensor fasciae latae |
| Masseter | Zygomaticus major, Risorius, Platysma |
| Scalenes | Sternocleidomastoid, Omohyoid, Levator scapulae |
| Subscapularis | Serratus anterior, Teres major, Deltoid |
| Vastus intermedius | Rectus femoris, Vastus lateralis, Vastus medialis |
| Adductor pollicis | Flexor pollicis brevis · поверхнева головка, Dorsal interossei I–IV · кисть |
| Deep forearm extensors | Extensor digiti minimi, Extensor carpi ulnaris |
| Erector spinae | Trapezius, Latissimus dorsi |
| Fibularis brevis | Fibularis tertius, Fibularis longus |
| Flexor digitorum superficialis | Flexor carpi radialis, Palmaris longus |
| Gastrocnemius, medial head | Semitendinosus, Semimembranosus |
| Geniohyoid | Digastric · переднє черевце, Mylohyoid |
| Iliopsoas | Rectus femoris, Sartorius |
| Intercostal muscles | Pectoralis major, Serratus anterior |
| Levator anguli oris | Levator labii superioris, Zygomaticus minor |
| Levator scapulae | Sternocleidomastoid, Trapezius |
| Opponens digiti minimi, hand | Abductor digiti minimi · кисть, Flexor digiti minimi brevis · кисть |
| Pectoralis major | Platysma, Sternalis |
| Pronator teres | Brachioradialis, Flexor carpi radialis |
| Quadratus plantae | Flexor digitorum brevis, Abductor digiti minimi · стопа |
| Semispinalis capitis | Splenius capitis, Trapezius |
| Serratus anterior | Pectoralis major, Rhomboid major |
| Soleus | Gastrocnemius, Plantaris |
| Temporalis | Temporoparietalis, Auricularis anterior |
| Transversus abdominis | External oblique, Internal oblique |
| Anconeus | Extensor carpi ulnaris |
| Biceps femoris, short head | Biceps femoris |
| Coracobrachialis | Biceps brachii |
| Corrugator supercilii | Orbicularis oculi |
| Deep cervical muscles | Levator scapulae |
| Deep extensors of thumb and index | Extensor digitorum |
| Deep forearm flexors | Pronator teres |
| Deep infrahyoid muscles | Omohyoid |
| Deep posterior leg flexors | Gastrocnemius |
| Deeper plantar muscle layers | Flexor digitorum brevis |
| Deltoid | Platysma |
| Depressor labii inferioris | Depressor anguli oris |
| Extensor carpi radialis brevis | Extensor carpi radialis longus |
| Extensor digitorum brevis | Extensor digitorum longus |
| Extensor hallucis longus | Extensor digitorum longus |
| Flexor digiti minimi brevis, foot | Abductor digiti minimi · стопа |
| Flexor digitorum longus | Soleus |
| Flexor hallucis brevis | Abductor hallucis |
| Flexor hallucis longus | Soleus |
| Flexor pollicis brevis | Abductor pollicis brevis |
| Flexor pollicis brevis, deep head | Flexor pollicis brevis · поверхнева головка |
| Flexor pollicis longus | Flexor digitorum superficialis |
| Gluteus medius | Gluteus maximus |
| Hypothenar muscles | Palmaris brevis |
| Iliocostalis lumborum | Latissimus dorsi |
| Infrahyoid muscles | Platysma |
| Infraspinatus | Deltoid |
| Innermost intercostals, where present | External intercostals |
| Internal anal sphincter | External anal sphincter · підшкірна й поверхнева частини |
| Internal intercostals | External intercostals |
| Internal oblique | External oblique |
| Interossei, foot | Extensor digitorum brevis |
| Longissimus capitis | Splenius capitis |
| Longissimus thoracis | Latissimus dorsi |
| Longitudinal muscle of anal canal | External anal sphincter · підшкірна й поверхнева частини |
| Lumbricals, foot | Flexor digitorum brevis |
| Masseter, deep part | Masseter |
| Mentalis | Depressor labii inferioris |
| Mylohyoid | Digastric · переднє черевце |
| Obturator externus | Pectineus |
| Omohyoid | Sternocleidomastoid |
| Opponens pollicis | Abductor pollicis brevis |
| Orbicularis oris | Levator labii superioris alaeque nasi |
| Palmar interossei | Dorsal interossei I–IV · кисть |
| Pectineus | Sartorius |
| Pectoralis minor | Pectoralis major |
| Piriformis | Gluteus maximus |
| Plantar interossei | Dorsal interossei I–IV · стопа |
| Popliteus | Plantaris |
| Quadratus femoris | Gluteus maximus |
| Rectus abdominis | Pyramidalis |
| Rectus femoris | Sartorius |
| Rhomboid major | Trapezius |
| Rhomboid minor | Trapezius |
| Semimembranosus | Semitendinosus |
| Serratus posterior inferior | Latissimus dorsi |
| Splenius capitis | Sternocleidomastoid |
| Splenius group | Trapezius |
| Sternocleidomastoid | Platysma |
| Sternothyroid | Sternohyoid |
| Subclavius | Pectoralis major |
| Superior and inferior gemelli | Gluteus maximus |
| Supraspinatus | Trapezius |
| Teres major | Latissimus dorsi |
| Teres minor | Deltoid |
| Thigh adductors | Sartorius |
| Thyrohyoid | Sternohyoid |
| Tibialis posterior | Soleus |
| Trapezius | Transversus nuchae |
| Triceps brachii, long head | Teres minor |
| Triceps brachii, medial head | Triceps brachii |
| Vastus lateralis | Tensor fasciae latae |

</details>

<details>
<summary>Фасції та фіброзні опори · 33 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Interosseous membrane, forearm | Flexor digitorum superficialis, Extensor digitorum, Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина |
| Interosseous membrane, leg | Tibialis anterior, Extensor digitorum longus, Extensor hallucis longus, Fibularis tertius |
| Carotid sheath | Sternocleidomastoid, Omohyoid |
| Perineal membrane | Bulbospongiosus, Superficial transverse perineal |
| Temporal fascia | Auricularis anterior, Auricularis superior |
| Transversalis fascia | Rectus abdominis, External oblique |
| Cervical fascia | Platysma |
| Clavipectoral fascia | Pectoralis major |
| Deep temporal fascia | Temporoparietalis |
| Endothoracic fascia | External intercostals |
| Fascial sheet in triangle of auscultation | Rhomboid major |
| Fibrous tissue of auricular notch | Muscle of terminal notch |
| Fibrous tissue over nasal dorsum | Procerus |
| Flexor retinaculum, wrist | Palmaris longus |
| Hypothenar fascia | Palmaris brevis |
| Lateral intermuscular septum, thigh | Vastus lateralis |
| Orbital septum | Orbicularis oculi |
| Parotidomasseteric fascia | Risorius |
| Pectoral fascia | Sternalis |
| Perineal body, fibromuscular junction | Superficial transverse perineal |
| Posterior rectus sheath above arcuate line | Rectus abdominis |
| Roof of adductor canal | Sartorius |
| Tarsal plates of eyelids | Orbicularis oculi |
| Thoracolumbar fascia | Latissimus dorsi |
| Transverse intermuscular septum, leg | Soleus |
| Transversus abdominis aponeurosis | Internal oblique |

</details>

<details>
<summary>Нерви й судини · 29 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Branch of obturator nerve | Pectineus, Adductor longus |
| Deep fibular nerve | Tibialis anterior, Extensor hallucis brevis |
| Median nerve | Pronator teres, Flexor digitorum superficialis |
| Radial artery | Brachioradialis, Dorsal interossei I–IV · кисть |
| Sciatic nerve | Gluteus maximus, Biceps femoris |
| Ulnar artery | Pronator teres, Palmaris brevis |
| Anterior tibial vessels | Tibialis anterior |
| Axillary nerve | Deltoid |
| Axillary vessels and nerves | Axillary arch · дуга Лангера |
| Brachial plexus region | Omohyoid |
| Common fibular nerve | Fibularis longus |
| Deep artery of arm | Triceps brachii |
| Deep branches of ulnar vessels and nerve | Flexor digiti minimi brevis · кисть |
| Deep femoral vessels | Adductor longus |
| Deep plantar arch | Dorsal interossei I–IV · стопа |
| Deep temporal nerves and vessels | Temporalis |
| Dorsalis pedis artery | Extensor hallucis brevis |
| Facial vessels | Zygomaticus major |
| Femoral vessels | Sartorius |
| Infraorbital nerve and vessels | Levator labii superioris |
| Intercostal neurovascular plane | External intercostals |
| Medial plantar nerve and vessels | Abductor hallucis |
| Posterior interosseous nerve | Extensor digitorum |
| Posterior tibial vessels | Soleus |
| Radial nerve | Triceps brachii |
| Superficial branch of radial nerve | Brachioradialis |
| Superficial branch of ulnar nerve | Palmaris brevis |
| Superficial cervical veins | Platysma |
| Superior gluteal vessels and nerve | Gluteus medius |
| Tibial nerve | Soleus |
| Ulnar nerve | Flexor carpi ulnaris |
| Ulnar vessels | Flexor carpi ulnaris |

</details>

<details>
<summary>Капсули й зв’язки · 19 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Elbow joint capsule | Brachialis, Triceps brachii, Anconeus, Extensor carpi radialis brevis |
| Knee joint capsule | Vastus medialis, Semimembranosus, Gastrocnemius, Plantaris |
| Glenohumeral joint capsule | Infraspinatus, Teres minor, Deltoid |
| Ankle joint capsule | Extensor hallucis longus, Fibularis tertius |
| Tarsal joint capsules | Extensor digitorum brevis, Extensor hallucis brevis |
| Annular ligament of radius | Anconeus |
| Anococcygeal ligament | External anal sphincter · підшкірна й поверхнева частини |
| Dorsal tarsal ligaments | Extensor digitorum brevis |
| Fibular collateral ligament | Biceps femoris |
| Hip joint capsule | Rectus femoris |
| Tibial collateral ligament | Gracilis |

</details>

<details>
<summary>Хрящі · 16 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Auricular cartilage, helix | Auricularis anterior, Helicis major, Helicis minor |
| Auricular cartilage, posterior folds | Transversus auriculae, Obliquus auriculae |
| Costal cartilage | Pectoralis major, Sternalis |
| Auricular cartilage, antitragus | Antitragicus |
| Auricular cartilage, concha | Auricularis posterior |
| Auricular cartilage, margins of notch | Muscle of terminal notch |
| Auricular cartilage, site unspecified | Auricularis superior |
| Auricular cartilage, tragus | Tragicus |
| Auricular cartilage, tragus to helix | Pyramidalis auriculae |
| Laryngeal cartilages | Sternohyoid |
| Nasal cartilages, dorsum and ala | Nasalis |
| Upper lateral nasal cartilage | Procerus |

</details>

<details>
<summary>Сухожилки · 15 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Extensor carpi radialis brevis tendon | Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина, Extensor pollicis longus · дистальний сухожилок |
| Extensor carpi radialis longus tendon | Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина, Extensor pollicis longus · дистальний сухожилок |
| Latissimus dorsi tendon | Teres major, Coracobrachialis |
| Biceps brachii long head tendon | Deltoid |
| Fibularis brevis tendon | Fibularis longus |
| Flexor carpi ulnaris tendon | Abductor digiti minimi · кисть |
| Flexor digitorum longus tendons | Flexor digitorum brevis |
| Flexor pollicis longus tendon | Flexor pollicis brevis · поверхнева головка |
| Gracilis tendon | Sartorius |
| Long flexor tendons of foot | Abductor hallucis |
| Obturator internus tendon | Gluteus maximus |
| Other quadriceps tendons | Rectus femoris |
| Plantaris tendon | Gastrocnemius |
| Semitendinosus tendon | Sartorius |
| Subscapularis tendon | Coracobrachialis |
| Supraspinatus tendon | Deltoid |
| Teres major tendon | Coracobrachialis |

</details>

<details>
<summary>Жирова та пухка сполучна тканина · 13 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Buccal region fat, compartment unspecified | Zygomaticus major, Risorius |
| Deep cheek fat | Levator labii superioris, Zygomaticus minor |
| Loose subgaleal tissue | Frontalis, Occipitalis |
| Axillary fat | Axillary arch · дуга Лангера |
| Deep chin fat | Mentalis |
| Extraperitoneal fat | Rectus abdominis |
| Fibrofatty tissue of nose | Nasalis |
| Loose temporal tissue | Temporoparietalis |
| Orbital rim fat pads | Orbicularis oculi |
| Retroperitoneal connective tissue | Internal oblique |

</details>

<details>
<summary>Синовіальні сумки й піхви · 12 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Pes anserine bursa | Sartorius, Gracilis, Semitendinosus |
| Bicipitoradial bursa | Biceps brachii |
| Bursa under gluteus medius tendon | Gluteus medius |
| Common fibular tendon sheath | Fibularis brevis |
| Gastrocnemius–semimembranosus bursa | Semimembranosus |
| Infraserratus bursa, thoracic side | Serratus anterior |
| Ischial bursa | Gluteus maximus |
| Local bursae at gastrocnemius heads | Gastrocnemius |
| Subacromial–subdeltoid bursa | Deltoid |
| Suprapatellar bursa or recess | Rectus femoris |
| Supraserratus bursa, scapular side | Serratus anterior |
| Trochanteric bursa under gluteus maximus | Gluteus maximus |

</details>

<details>
<summary>Оболонки й покриви · 11 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Pericranium | Frontalis, Occipitalis, Temporalis, Auricularis superior |
| Oral mucosa | Orbicularis oris, Depressor labii inferioris |
| Auricular perichondrium | Helicis major |
| Mastoid periosteum | Auricularis posterior |
| Oral submucosa | Orbicularis oris |
| Periosteum of orbital margin | Orbicularis oculi |
| Peritoneum | Rectus abdominis |
| Pleura | External intercostals |

</details>

<details>
<summary>Органи й м’які об’єми · 9 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Abdominal contents, unspecified | External oblique |
| Bowel loops | Rectus abdominis |
| Bulb of penis or bulbs of vestibule | Bulbospongiosus |
| Crus of corpus cavernosum | Ischiocavernosus |
| Globe of eye | Orbicularis oculi |
| Greater omentum | Rectus abdominis |
| Labial glands | Orbicularis oris |
| Liver | Rectus abdominis |
| Sublingual gland | Mylohyoid |
| Submandibular gland | Platysma |
| Thyroid gland | Sternohyoid |
| Tongue | Mylohyoid |
| Trachea | Sternohyoid |

</details>

<details>
<summary>Кістки та зуби · 93 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Radius | Biceps brachii, Anconeus, Brachioradialis, Pronator teres, Flexor digitorum superficialis, Extensor carpi radialis longus, Extensor carpi radialis brevis, Extensor digitorum, Abductor pollicis longus · дистальна частина, Extensor pollicis brevis · дистальна частина, Extensor pollicis longus · дистальний сухожилок |
| Ribs | Levator scapulae, Scalenus medius, Scalenus posterior, Pectoralis major, Serratus anterior, External intercostals, External oblique, Trapezius, Latissimus dorsi, Rhomboid major |
| Humerus | Infraspinatus, Teres minor, Teres major, Deltoid, Biceps brachii, Brachialis, Coracobrachialis, Triceps brachii |
| Ulna | Brachialis, Anconeus, Flexor carpi ulnaris, Flexor digitorum superficialis, Extensor digitorum, Extensor digiti minimi, Extensor carpi ulnaris, Abductor pollicis longus · дистальна частина |
| Femur | Rectus femoris, Vastus lateralis, Vastus medialis, Adductor longus, Biceps femoris, Semitendinosus, Gastrocnemius |
| Mandible | Masseter, Risorius, Depressor anguli oris, Depressor labii inferioris, Mentalis, Transversus menti, Digastric · переднє черевце |
| Scapula | Levator scapulae, Serratus anterior, Trapezius, Rhomboid major, Infraspinatus, Teres minor, Teres major |
| Fibula | Soleus, Extensor digitorum longus, Extensor hallucis longus, Fibularis tertius, Fibularis longus, Fibularis brevis |
| Maxilla | Nasalis, Levator labii superioris alaeque nasi, Levator labii superioris, Zygomaticus minor |
| Cervical vertebrae | Sternocleidomastoid, Splenius capitis, Scalenus medius |
| Fifth metacarpal | Palmaris brevis, Abductor digiti minimi · кисть, Flexor digiti minimi brevis · кисть |
| Ilium | Gluteus maximus, Gluteus medius, Tensor fasciae latae |
| Metatarsals | Extensor digitorum brevis, Dorsal interossei I–IV · стопа, Flexor digitorum brevis |
| Occipital bone | Occipitalis, Splenius capitis, Transversus nuchae |
| Tibia | Gracilis, Soleus, Tibialis anterior |
| Trapezium | Flexor carpi radialis, Extensor pollicis longus · дистальний сухожилок, Abductor pollicis brevis |
| Calcaneus | Extensor digitorum brevis, Abductor digiti minimi · стопа |
| Fifth metatarsal | Abductor digiti minimi · стопа, Abductor ossis metatarsi quinti |
| Greater trochanter | Gluteus maximus, Gluteus medius |
| Ischial tuberosity | Gluteus maximus, Superficial transverse perineal |
| Lateral skull wall | Auricularis anterior, Auricularis superior |
| Pisiform | Flexor carpi ulnaris, Abductor digiti minimi · кисть |
| Sternum | Pectoralis major, Sternalis |
| Temporal fossa | Temporoparietalis, Temporalis |
| Zygomatic bone | Zygomaticus major, Zygomaticus minor |
| Adjacent metacarpals | Dorsal interossei I–IV · кисть |
| Anterior pelvis | Pectineus |
| Carpus, site unspecified | Flexor pollicis brevis · поверхнева головка |
| Coccyx | External anal sphincter · підшкірна й поверхнева частини |
| Cranial base | Sternocleidomastoid |
| First metacarpal | Abductor pollicis brevis |
| First metatarsal | Abductor hallucis |
| Frontal bone | Frontalis |
| Hook of hamate | Flexor digiti minimi brevis · кисть |
| Hyoid region | Digastric · переднє черевце |
| Ischiopubic ramus | Ischiocavernosus |
| Mastoid process | Auricularis posterior |
| Nasal bones | Procerus |
| Orbital rim | Orbicularis oculi |
| Pubis | Pyramidalis |
| Scaphoid | Extensor pollicis longus · дистальний сухожилок |
| Teeth and alveolar processes | Orbicularis oris |

</details>

<details>
<summary>Канали й простори · 9 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Adductor canal | Vastus medialis, Sartorius |
| Intercostal spaces | External oblique, Rhomboid major |
| Second dorsal wrist compartment | Extensor carpi radialis longus, Extensor carpi radialis brevis |
| Fifth dorsal wrist compartment | Extensor digiti minimi |
| Flexor carpi radialis tunnel | Flexor carpi radialis |
| Oral vestibule and opening | Orbicularis oris |

</details>

<details>
<summary>Орієнтири та невизначені ділянки · 10 / 114</summary>

| Структура або група | Поверхневі м’язи |
| --- | --- |
| Bony margins only, no central bony bed | Mylohyoid |
| Digastric intermediate tendon and sling, attachment context | Digastric · переднє черевце |
| Distal radioulnar joint, tissue unspecified | Extensor digiti minimi |
| Floor of mouth | Digastric · переднє черевце |
| Iliotibial tract, continuation of target | Tensor fasciae latae |
| Nasal ala, exact tissue unspecified | Levator labii superioris alaeque nasi |
| Proximal hamstring attachments, tissue unspecified | Gluteus maximus |
| Retroauricular groove tissue, type unspecified | Auricularis posterior |
| Tissue over nuchal line, type unspecified | Transversus nuchae |
| Tissues near platysma, plane uncertain | Transversus menti |
| Upper thoracic wall, tissue unspecified | Scalenus posterior |

</details>
