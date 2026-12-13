# 성경 원문 데이터 검토 결과 (개역개정 · ESV)

검토 대상: `text_DB/개역개정-text/*.txt` (66개 파일), `text_DB/ESV-text/ESV_cleaned.txt`  
검토 방법: 줄 단위 전수 검사, 정경 66권 1,189장 기준 대조, 두 번역의 장별 절 수 대조, 본문 이상 징후 검사, KJV 어휘와 대조한 영어 띄어쓰기 검사

## 수정 내역 (2026-12-14)

아래 1~5번과 6-1번을 고쳤습니다. 6-2, 6-3(낱말 붙음/끊김 후보)과 시편 표제는 사람이 판단해야 해서 그대로 두었습니다.

| 항목 | 처리 |
|---|---|
| 1. ESV 2Th 1:6, 2Pe 2:8 | 앞 절 줄에서 분리해 각자의 줄로 복구 (`2Pe 2Pe` 중복 코드도 제거) |
| 2. `?`로 깨진 음절 16절 | 웻·훕·쁄으로 복원 |
| 3. NUL 문자 3절 | 제거 |
| 4. 각주 번호 16곳 | 제거 |
| 개역개정 연속 공백 (눅 20:42) | 한 칸으로 정리 |
| 5. 고후 13:11–14 절 번호 | 원문은 그대로 두고, 불러올 때 ESV를 개역개정 번호로 다시 묶음 (`loader._ESV_TO_KOR_VERSIFICATION`). 개역개정 11절 = ESV 11–12절, 12절 = ESV 13절, 13절 = ESV 14절 |
| 5. 행 24:2–3 | 번호 체계가 아니라 번역에서 절이 나뉘는 위치의 차이라서 그대로 둠 |
| 6-1. ESV 문장부호 뒤 공백 62곳 | 공백 추가 |
| ESV `(Empty)` 표기 | 빈 절로 처리하도록 로더에 추가 |

재발 방지 검사: `tests/test_data.py` (책·장·절 누락, 붙은 절, 깨진 음절, NUL, 각주 번호, 문장부호 공백, 두 번역의 절 수 일치)

## 요약 (수정 전)

| 항목 | 개역개정 | ESV |
|---|---|---|
| 책 / 장 | 66권 / 1,189장 모두 있음 | 66권 / 1,189장 모두 있음 |
| 장별 마지막 절 번호 | ESV와 모두 일치 | 개역개정과 모두 일치 |
| 줄 자체가 없는 절 | 없음 | 2절 (앞 절 줄 끝에 붙어 있음 → 복구 가능) |
| 글자가 깨진 절 | 16절 (`?`로 바뀐 음절) + 3절 (NUL 문자) | 없음 |
| 본문에 섞인 각주 번호 | 15절 16곳 | 없음 |
| 띄어쓰기 오류 | 1절 (연속 공백) | 문장부호 뒤 62곳, 붙은 낱말 후보 591곳, 끊긴 낱말 후보 178곳 |
| 절 번호 체계 차이 | 고후 13:11–13 (ESV보다 한 절씩 앞섬) | — |

## 1. 줄이 없는 ESV 절 — 실제로는 앞 절에 붙어 있음

| 절 | 원인 |
|---|---|
| 2Th 1:6 | 1:5 줄 끝에 `…suffering2Th 1:6 since indeed God…` 형태로 붙어 있음 |
| 2Pe 2:8 | 2:7 줄 끝에 `…the wicked2Pe 2Pe 2:8 (for as that…` 형태로 붙어 있음 (책 코드가 두 번 들어감) |

두 절 모두 파일 안의 내용만으로 분리해 복구할 수 있습니다.

## 2. 개역개정: `?`로 바뀐 음절 (옛 한글 인코딩에 없는 글자가 변환 중 사라짐)

`웻`, `훕`, `쁄`은 옛 완성형(KS X 1001) 2,350자에 없는 글자입니다. 영어 이름으로 원래 글자를 확인할 수 있습니다.

| 절 | 현재 | 원래 (영어 이름) |
|---|---|---|
| 창세기 10:26 | `하살마?과` | `하살마웻과` (Hazarmaveth) |
| 창세기 46:21 | `?빔과` | `훕빔과` (Huppim) |
| 사무엘하 23:31 | `아스마?과` | `아스마웻과` (Azmaveth) |
| 역대상 1:20 | `하살마?과` | `하살마웻과` (Hazarmaveth) |
| 역대상 7:12 | `?빔이요` | `훕빔이요` (Huppim) |
| 역대상 7:15 | `?빔과` | `훕빔과` (Huppim) |
| 역대상 8:36 | `아스마?과` | `아스마웻과` (Azmaveth) |
| 역대상 9:42 | `아스마?과` | `아스마웻과` (Azmaveth) |
| 역대상 11:33 | `아스마?과` | `아스마웻과` (Azmaveth) |
| 역대상 12:3 | `아스마?의` | `아스마웻의` (Azmaveth) |
| 역대상 24:13 | `?바요` | `훕바요` (Huppah) |
| 역대상 27:25 | `아스마?은` | `아스마웻은` (Azmaveth) |
| 에스라 2:24 | `아스마?` | `아스마웻` (Azmaveth) |
| 느헤미야 7:28 | `벧아스마?` | `벧아스마웻` (Azmaveth) |
| 느헤미야 12:29 | `아스마?` | `아스마웻` (Azmaveth) |
| 이사야 62:4 | `?라라` | `쁄라라` (Beulah) |

## 3. 개역개정: 문자열 끝의 NUL 문자

| 절 | 내용 |
|---|---|
| 사사기 21:25 | 절 끝에 NUL(0x00) 7개 — 화면에는 안 보이지만 다른 프로그램에서 문제를 일으킬 수 있음 |
| 스바냐 3:20 | 절 끝에 NUL(0x00) 9개 — 화면에는 안 보이지만 다른 프로그램에서 문제를 일으킬 수 있음 |
| 베드로전서 5:14 | 절 끝에 NUL(0x00) 14개 — 화면에는 안 보이지만 다른 프로그램에서 문제를 일으킬 수 있음 |

## 4. 개역개정: 본문에 섞인 각주 번호

| 절 | 위치 |
|---|---|
| 시편 72:2 | `…를 정의로 재판1)하리니…` |
| 잠언 13:7 | `…스스로 부1)한 체하여…` |
| 잠언 13:7 | `…고 스스로 가난1)한 체하여…` |
| 이사야 7:15 | `…택할 줄 알 때3)가 되면 …` |
| 이사야 15:2 | `… 느보와 메드바1)를 위하여…` |
| 이사야 21:14 | `…하는 자를 영접2)하라…` |
| 예레미야 40:7 | `…고 남녀와 유아1)와 바벨론…` |
| 요엘 2:18 | `…을 불쌍히 여기4)실 것이라…` |
| 요엘 2:20 | `…하였음이니라 하4)시리라…` |
| 마태복음 27:49 | `…나 보자 하더라3)…` |
| 마가복음 14:68 | `… 앞뜰로 나갈새6)…` |
| 누가복음 9:55 | `…시며 꾸짖으시고2)…` |
| 빌립보서 2:18 | `…나와 함께 기뻐6)하라…` |
| 히브리서 2:7 | `… 관을 씌우시며3)…` |
| 히브리서 13:25 | `…에게 있을지어다2)…` |
| 베드로후서 3:18 | `…에게 있을지어다3)…` |

## 5. 절 번호 체계 차이 — 한/영 동시 슬라이드가 어긋나는 곳

| 범위 | 개역개정 | ESV | 결과 |
|---|---|---|---|
| 고후 13:11–14 | 11절 끝에 "거룩하게 입맞춤으로 서로 문안하라", 12절 성도 문안, 13절 축도, 14절 (없음) | 12절 입맞춤, 13절 성도 문안, 14절 축도 | "고후 13:13"(축도)을 넣으면 영어는 "All the saints greet you."가 나옴 |
| 행 24:2–3 | 2절이 짧고 "벨릭스 각하여…"가 3절에 있음 | "Since through you…"가 2절에 있음 | 한 절씩 넣으면 영어 내용이 일부 앞뒤로 밀림 |

## 6. ESV 띄어쓰기 오류 (PDF에서 뽑은 원본 `ESV_text.txt`부터 있던 문제)

### 6-1. 문장부호 뒤 공백 없음 (62곳) — 기계적으로 고칠 수 있음

| 절 | 위치 |
|---|---|
| Gen 10:25 | `…was divided,and his b…` |
| Exo 6:16 | `… and Merari,the years…` |
| Exo 17:14 | `…s of Joshua,that I wi…` |
| Lev 23:37 | `…convocation,for prese…` |
| Num 4:16 | `…ant incense,the regul…` |
| Num 16:16 | `…ou and they,and Aaron…` |
| Num 22:23 | `…in his hand.And the d…` |
| Deu 1:7 | `… Canaanites,and Leban…` |
| Jos 2:1 | `…ew the land,especiall…` |
| Jdg 9:18 | `… of Shechem,because h…` |
| Jdg 18:18 | `…sehold gods,and the m…` |
| Jdg 20:15 | `…w the sword,besides t…` |
| 1Ki 9:20 | `…e Jebusites,who were …` |
| 1Ki 18:10 | `…to seek you.And when …` |
| 1Ki 20:31 | `…g of Israel.Perhaps h…` |
| 2Ch 33:19 | `…led himself,behold, t…` |
| Psa 19:8 | `…ORD is pure,enlighten…` |
| Psa 40:12 | `… cannot see;they are …` |
| Psa 63:1 | `… are my God;earnestly…` |
| Psa 72:17 | `…ssed in him,all natio…` |
| Psa 94:1 | `…f vengeance,O God of …` |
| Psa 104:1 | `…, O my soul!O LORD my…` |
| Psa 137:1 | `… of Babylon,there we …` |
| Pro 8:1 | `…wisdom call?Does not …` |
| Pro 9:1 | `…t her house;she has h…` |
| Pro 24:1 | `…of evil men,nor desir…` |
| Ecc 8:1 | `…ke the wise?And who k…` |
| Sol 6:1 | `…eloved gone,O most be…` |
| Isa 22:25 | `…ll give way,and it wi…` |
| Isa 25:1 | `… are my God;I will ex…` |
| Isa 29:1 | `…riel, Ariel,the city …` |
| Isa 33:1 | `…u destroyer,who yours…` |
| Isa 34:1 | `…ns, to hear,and give …` |
| Isa 48:1 | `…se of Jacob,who are c…` |
| Isa 49:1 | `… coastlands,and give …` |
| Isa 57:1 | `…an perishes,and no on…` |
| Isa 66:15 | `…ger in fury,and his r…` |
| Jer 8:4 | `… turns away,does he n…` |
| Jer 33:12 | `… its cities,there sha…` |
| Jer 48:1 | `…erning Moab.Thus says…` |
| Jer 49:1 | `…e Ammonites.Thus says…` |
| Lam 4:1 | `…s grown dim,how the p…` |
| Eze 12:13 | `… to Babylon,the land …` |
| Dan 3:28 | `…nd Abednego,who has s…` |
| Hos 8:1 | `…o your lips!One like …` |
| Hos 9:1 | `…t, O Israel!Exult not…` |
| Joe 2:1 | `…pet in Zion;sound an …` |
| Mic 3:1 | `…And I said:Hear, you…` |
| Mic 3:4 | `…t that time,because t…` |
| Mic 6:1 | `…e LORD says:Arise, pl…` |
| Nah 3:1 | `…bloody city,all full …` |
| Zep 2:1 | `…yes, gather,O shamele…` |
| Mar 1:13 | `…ild animals,and the a…` |
| Mar 12:18 | `… a question,saying,…` |
| Luk 10:11 | `…s know this,that the …` |
| Luk 14:7 | `…es of honor,saying to…` |
| Joh 7:28 | `…I come from?But I hav…` |
| Act 4:13 | `… uneducated,common me…` |
| 1Co 8:6 | `…nd one Lord,Jesus Chr…` |
| 1Co 12:17 | `…were an ear,where wou…` |
| 1Th 4:10 | `…we urge you,brothers,…` |
| 1Pe 1:1 | `…esus Christ,To those …` |

### 6-2. 붙은 낱말 후보 (591곳) — 사람이 확인해야 함

KJV 어휘에 없고 흔한 두 낱말로 나뉘는 낱말입니다. `anywhere`, `downcast`, `outdoors`처럼 KJV에 없는 정상 낱말도 섞여 있습니다.

| 절 | 현재 | 나눈 형태 |
|---|---|---|
| Gen 1:30 | `theearth` | `the earth` |
| Gen 6:5 | `thethoughts` | `the thoughts` |
| Gen 7:19 | `heavenwere` | `heaven were` |
| Gen 13:16 | `youroffspring` | `your offspring` |
| Gen 15:7 | `thisland` | `this land` |
| Gen 18:5 | `onsince` | `on since` |
| Gen 19:17 | `anywhere` | `any where` |
| Gen 20:7 | `Butif` | `But if` |
| Gen 23:2 | `mournfor` | `mourn for` |
| Gen 29:20 | `thelove` | `the love` |
| Gen 31:14 | `ourfather` | `our father` |
| Gen 31:46 | `theyate` | `they ate` |
| Gen 32:26 | `youbless` | `you bless` |
| Gen 34:8 | `Pleasegive` | `Please give` |
| Gen 40:7 | `downcast` | `down cast` |
| Gen 41:44 | `uphand` | `up hand` |
| Gen 44:15 | `mecan` | `me can` |
| Gen 47:24 | `fifths` | `fifth s` |
| Gen 48:19 | `alsoshall` | `also shall` |
| Exo 4:4 | `andcaught` | `and caught` |
| Exo 7:21 | `theNile` | `the Nile` |
| Exo 8:29 | `offlies` | `off lies` |
| Exo 10:26 | `servethe` | `serve the` |
| Exo 12:19 | `personwill` | `person will` |
| Exo 14:11 | `inthe` | `in the` |
| Exo 15:13 | `byyour` | `by your` |
| Exo 16:16 | `Youshall` | `You shall` |
| Exo 20:11 | `theseventh` | `the seventh` |
| Exo 21:14 | `willfully` | `will fully` |
| Exo 21:19 | `outdoors` | `out doors` |
| Exo 22:16 | `brideprice` | `bride price` |
| Exo 22:29 | `outflow` | `out flow` |
| Exo 23:8 | `blinds` | `blind s` |
| Exo 26:6 | `sothat` | `so that` |
| Exo 28:11 | `enclose` | `en close` |
| Exo 29:30 | `succeeds` | `succeed s` |
| Exo 33:5 | `asingle` | `a single` |
| Exo 38:23 | `Ahis` | `A his` |
| Lev 2:1 | `Heshall` | `He shall` |
| Lev 4:30 | `burntoffering` | `burnt offering` |
| Lev 6:10 | `undergarment` | `under garment` |
| Lev 10:9 | `lestyou` | `lest you` |
| Lev 13:2 | `caseof` | `case of` |
| Lev 14:6 | `andthe` | `and the` |
| Lev 16:4 | `undergarment` | `under garment` |
| Lev 22:3 | `frommy` | `from my` |
| Lev 22:12 | `layman` | `lay man` |
| Lev 23:4 | `thetime` | `the time` |
| Lev 25:6 | `slavesand` | `slave sand` |
| Lev 25:34 | `pastureland` | `pasture land` |
| Lev 26:31 | `aromas` | `aroma s` |
| Lev 27:15 | `donor` | `do nor` |
| Lev 27:28 | `devotes` | `devote s` |
| Lev 27:32 | `herdsman` | `herds man` |
| Num 2:32 | `theircompanies` | `their companies` |
| Num 5:2 | `adischarge` | `a discharge` |
| Num 5:9 | `donations` | `do nations` |
| Num 5:10 | `donations` | `do nations` |
| Num 11:1 | `outlying` | `out lying` |
| Num 12:8 | `beholds` | `be holds` |
| Num 15:25 | `shallbe` | `shall be` |
| Num 18:17 | `pleasingaroma` | `pleasing aroma` |
| Num 21:25 | `inall` | `in all` |
| Num 23:28 | `overlooks` | `over looks` |
| Num 26:54 | `smallinheritance` | `small inheritance` |
| Num 29:38 | `itsdrink` | `its drink` |
| Num 30:6 | `thoughtless` | `thought less` |
| Num 30:8 | `thoughtless` | `thought less` |
| Num 31:14 | `thecommanders` | `the commanders` |
| Num 32:31 | `yourservants` | `your servants` |
| Num 33:1 | `leadership` | `leader ship` |
| Num 34:17 | `priestand` | `priest and` |
| Num 35:5 | `pastureland` | `pasture land` |
| Num 35:8 | `inherits` | `inherit s` |
| Deu 3:21 | `tothese` | `to these` |
| Deu 5:5 | `youwere` | `you were` |
| Deu 7:1 | `clears` | `clear s` |
| Deu 15:21 | `notsacrifice` | `not sacrifice` |
| Deu 16:19 | `blinds` | `blind s` |
| Deu 19:3 | `distances` | `distance s` |
| Deu 19:5 | `swings` | `s wings` |
| Deu 21:16 | `assigns` | `as signs` |
| Deu 21:22 | `punishable` | `punish able` |
| Deu 22:26 | `punishable` | `punish able` |
| Deu 25:8 | `totake` | `to take` |
| Deu 28:9 | `thecommandments` | `the commandments` |
| Deu 28:57 | `afterbirth` | `after birth` |
| Deu 29:2 | `youreyes` | `your eyes` |
| Deu 30:2 | `youtoday` | `you today` |
| Deu 31:11 | `youshall` | `you shall` |
| Deu 32:23 | `disasters` | `disaster s` |
| Deu 32:25 | `Outdoors` | `Out doors` |
| Deu 32:25 | `indoors` | `in doors` |
| Deu 32:47 | `thatyou` | `that you` |
| Deu 33:28 | `downdew` | `down dew` |
| Jos 4:18 | `theirplace` | `their place` |
| Jos 6:7 | `beforethe` | `before the` |
| Jos 7:9 | `ourname` | `our name` |
| Jos 11:23 | `Joshuagave` | `Joshua gave` |
| Jos 17:2 | `theirclans` | `their clans` |
| Jos 18:16 | `overlooks` | `over looks` |
| Jos 20:6 | `thetown` | `the town` |
| Jos 24:19 | `ajealous` | `a jealous` |
| Jdg 3:26 | `Seirah` | `Seir ah` |
| Jdg 6:5 | `numberboth` | `number both` |
| Jdg 6:31 | `contends` | `contend s` |
| Jdg 11:8 | `gowith` | `go with` |
| Jdg 11:37 | `upand` | `up and` |
| Jdg 13:12 | `andwhat` | `and what` |
| Jdg 16:5 | `overpower` | `over power` |
| Jdg 16:6 | `bebound` | `be bound` |
| Jdg 20:45 | `themwere` | `them were` |
| Rut 1:2 | `sonswere` | `sons were` |
| Rut 2:20 | `redeemers` | `redeemer s` |
| Rut 3:11 | `townsmen` | `towns men` |
| Rut 3:17 | `emptyhanded` | `empty handed` |
| Rut 4:1 | `hadspoken` | `had spoken` |
| 1Sa 3:13 | `becausehis` | `because his` |
| 1Sa 6:17 | `forAshdod` | `for Ashdod` |
| 1Sa 8:9 | `whoshall` | `who shall` |
| 1Sa 9:19 | `withme` | `with me` |
| 1Sa 12:7 | `righteousdeeds` | `righteous deeds` |
| 1Sa 13:16 | `athan` | `a than` |
| 1Sa 13:21 | `thirds` | `third s` |
| 1Sa 14:45 | `Farfrom` | `Far from` |
| 1Sa 18:4 | `andeven` | `and even` |
| 1Sa 23:6 | `Ahim` | `A him` |
| 1Sa 24:2 | `Wildgoats` | `Wild goats` |
| 1Sa 29:9 | `ofGod` | `of God` |
| 2Sa 1:10 | `armlet` | `arm let` |
| 2Sa 2:23 | `placewhere` | `place where` |
| 2Sa 4:12 | `Abnerat` | `Abner at` |
| 2Sa 12:3 | `andit` | `and it` |
| 2Sa 12:31 | `allthe` | `all the` |
| 2Sa 18:18 | `iscalled` | `is called` |
| 2Sa 18:23 | `outran` | `out ran` |
| 2Sa 19:12 | `backthe` | `back the` |
| 2Sa 20:11 | `favors` | `favor s` |
| 2Sa 23:4 | `cloudless` | `cloud less` |
| 1Ki 2:13 | `youcome` | `you come` |
| 1Ki 2:42 | `shalldie` | `shall die` |
| 1Ki 3:26 | `minenor` | `mine nor` |
| 1Ki 6:6 | `offsets` | `off sets` |
| 1Ki 6:10 | `timbers` | `timber s` |
| 1Ki 6:16 | `hebuilt` | `he built` |
| 1Ki 7:5 | `doorways` | `door ways` |
| 1Ki 7:39 | `southeast` | `south east` |
| 1Ki 7:47 | `thebronze` | `the bronze` |
| 1Ki 9:27 | `seamen` | `sea men` |
| 1Ki 10:5 | `seating` | `s eating` |
| 1Ki 14:6 | `ofJeroboam` | `of Jeroboam` |
| 1Ki 14:28 | `guardroom` | `guard room` |
| 1Ki 16:34 | `byJoshua` | `by Joshua` |
| 1Ki 18:40 | `seizedthem` | `seized them` |
| 1Ki 20:1 | `horsesand` | `horse sand` |
| 1Ki 22:51 | `ofJehoshaphat` | `of Jehoshaphat` |
| 2Ki 2:8 | `sideand` | `side and` |
| 2Ki 3:13 | `andto` | `and to` |
| 2Ki 3:26 | `swordsmen` | `swords men` |
| 2Ki 4:15 | `doorway` | `door way` |
| 2Ki 5:5 | `withhim` | `with him` |
| 2Ki 6:30 | `walland` | `wall and` |
| 2Ki 9:37 | `noone` | `no one` |
| 2Ki 10:27 | `thisday` | `this day` |
| 2Ki 10:29 | `sinthat` | `sin that` |
| 2Ki 12:5 | `donor` | `do nor` |
| 2Ki 12:12 | `outlay` | `out lay` |
| 2Ki 15:29 | `bethmaacah` | `beth maacah` |
| 2Ki 15:38 | `Ahazhis` | `Ahaz his` |
| 2Ki 17:9 | `builtfor` | `built for` |
| 2Ki 19:18 | `andstone` | `and stone` |
| 2Ki 20:12 | `apresent` | `a present` |
| 2Ki 25:1 | `allaround` | `all around` |
| 1Ch 6:77 | `Rimmono` | `Rimmon o` |
| 1Ch 8:28 | `inJerusalem` | `in Jerusalem` |
| 1Ch 11:3 | `bySamuel` | `by Samuel` |
| 1Ch 14:15 | `forGod` | `for God` |
| 1Ch 17:4 | `dwellin` | `dwell in` |
| 1Ch 21:12 | `overtakes` | `over takes` |
| 1Ch 21:23 | `givethe` | `give the` |
| 1Ch 22:4 | `timbers` | `timber s` |
| 1Ch 26:15 | `gatehouse` | `gate house` |
| 1Ch 26:17 | `gatehouse` | `gate house` |
| 1Ch 29:27 | `thirtythree` | `thirty three` |
| 2Ch 1:3 | `ofmeeting` | `of meeting` |
| 2Ch 4:10 | `southeast` | `south east` |
| 2Ch 4:12 | `tocover` | `to cover` |
| 2Ch 6:36 | `givethem` | `give them` |
| 2Ch 9:4 | `seating` | `s eating` |
| 2Ch 9:12 | `whatshe` | `what she` |
| 2Ch 10:14 | `madeyour` | `made your` |
| 2Ch 11:14 | `holdings` | `holding s` |
| 2Ch 12:7 | `notbe` | `not be` |
| 2Ch 12:11 | `guardroom` | `guard room` |
| 2Ch 13:20 | `hedied` | `he died` |
| 2Ch 15:13 | `youngor` | `young or` |
| 2Ch 17:11 | `alsobrought` | `also brought` |
| 2Ch 18:25 | `toJoash` | `to Joash` |
| 2Ch 20:9 | `thishouse` | `this house` |
| 2Ch 20:12 | `powerless` | `power less` |
| 2Ch 21:1 | `Jehoramhis` | `Jehoram his` |
| 2Ch 22:9 | `withall` | `with all` |
| 2Ch 24:1 | `Hismother` | `His mother` |
| 2Ch 25:1 | `inJerusalem` | `in Jerusalem` |
| 2Ch 27:9 | `reignedin` | `reigned in` |
| 2Ch 28:19 | `sinfully` | `sin fully` |
| 2Ch 29:29 | `andworshiped` | `and worshiped` |
| 2Ch 30:19 | `thesanctuary` | `the sanctuary` |
| 2Ch 31:17 | `twentyyears` | `twenty years` |
| 2Ch 32:24 | `andhe` | `and he` |
| 2Ch 32:30 | `outlet` | `out let` |
| 2Ch 35:15 | `departfrom` | `depart from` |
| Ezr 7:6 | `ofIsrael` | `of Israel` |
| Ezr 9:5 | `myknees` | `my knees` |
| Neh 1:11 | `whodelight` | `who delight` |
| Neh 3:10 | `theson` | `the son` |
| Neh 5:14 | `thefood` | `the food` |
| Neh 9:27 | `saviors` | `savior s` |
| Neh 10:22 | `Anai` | `An ai` |
| Neh 12:24 | `theman` | `the man` |
| Neh 12:31 | `onto` | `on to` |
| Est 1:5 | `bothgreat` | `both great` |
| Est 3:12 | `theprovinces` | `the provinces` |
| Est 9:10 | `theplunder` | `the plunder` |
| Est 9:31 | `fasts` | `fast s` |
| Job 6:6 | `tasteless` | `taste less` |
| Job 6:29 | `stake` | `s take` |
| Job 7:14 | `scare` | `s care` |
| Job 8:8 | `bygone` | `by gone` |
| Job 12:11 | `tastes` | `taste s` |
| Job 12:18 | `looses` | `loose s` |
| Job 12:18 | `waistcloth` | `waist cloth` |
| Job 12:24 | `pathless` | `path less` |
| Job 21:34 | `nothings` | `no things` |
| Job 24:5 | `wasteland` | `waste land` |
| Job 26:7 | `hangs` | `hang s` |
| Job 30:8 | `nameless` | `name less` |
| Job 34:3 | `tastes` | `taste s` |
| Job 34:9 | `profits` | `profit s` |
| Job 36:25 | `beholds` | `be holds` |
| Job 37:6 | `downpour` | `down pour` |
| Job 37:6 | `downpour` | `down pour` |
| Job 40:21 | `lotus` | `lot us` |
| Job 40:22 | `lotus` | `lot us` |
| Job 41:30 | `underparts` | `under parts` |
| Psa 1:1 | `manwho` | `man who` |
| Psa 15:3 | `reproachagainst` | `reproach against` |
| Psa 25:3 | `wantonly` | `want only` |
| Psa 37:3 | `befriend` | `be friend` |
| Psa 41:3 | `sickbed` | `sick bed` |
| Psa 42:7 | `waterfalls` | `water falls` |
| Psa 45:1 | `theme` | `the me` |
| Psa 48:13 | `ramparts` | `ram parts` |
| Psa 52:5 | `uproot` | `up root` |
| Psa 55:22 | `bemoved` | `be moved` |
| Psa 57:1 | `storms` | `storm s` |
| Psa 58:2 | `wrongs` | `wrong s` |
| Psa 60:8 | `washbasin` | `wash basin` |
| Psa 65:7 | `stills` | `still s` |
| Psa 69:2 | `foothold` | `foot hold` |
| Psa 69:5 | `wrongs` | `wrong s` |
| Psa 69:14 | `sinking` | `sin king` |
| Psa 78:50 | `theplague` | `the plague` |
| Psa 79:10 | `outpoured` | `out poured` |
| Psa 91:14 | `myname` | `my name` |
| Psa 95:7 | `hearhis` | `hear his` |
| Psa 103:3 | `forgives` | `for gives` |
| Psa 106:7 | `rememberthe` | `remember the` |
| Psa 108:9 | `washbasin` | `wash basin` |
| Psa 112:9 | `isexalted` | `is exalted` |
| Psa 119:83 | `wineskin` | `wine skin` |
| Psa 119:85 | `pitfalls` | `pit falls` |
| Psa 122:4 | `thename` | `the name` |
| Pro 7:1 | `wordsand` | `word sand` |
| Pro 7:16 | `linens` | `linen s` |
| Pro 10:24 | `dreads` | `dread s` |
| Pro 11:17 | `hurts` | `hurt s` |
| Pro 12:18 | `thrusts` | `thrust s` |
| Pro 15:6 | `income` | `in come` |
| Pro 15:18 | `quiets` | `quiet s` |
| Pro 24:31 | `overgrown` | `over grown` |
| Pro 26:2 | `alight` | `a light` |
| Pro 26:10 | `everybody` | `every body` |
| Pro 28:7 | `shames` | `shame s` |
| Ecc 2:11 | `allwas` | `all was` |
| Ecc 5:10 | `income` | `in come` |
| Ecc 5:20 | `hisheart` | `his heart` |
| Ecc 6:2 | `enjoys` | `enjoy s` |
| Ecc 9:14 | `buildinggreat` | `building great` |
| Ecc 10:2 | `inclines` | `incline s` |
| Sol 3:1 | `nightI` | `night I` |
| Sol 3:10 | `inlaid` | `in laid` |
| Sol 8:9 | `enclose` | `en close` |
| Isa 1:23 | `Theydo` | `They do` |
| Isa 1:25 | `smelt` | `s melt` |
| Isa 3:16 | `wantonly` | `want only` |
| Isa 5:1 | `belovedmy` | `beloved my` |
| Isa 5:27 | `waistband` | `waist band` |
| Isa 6:13 | `remainswhen` | `remains when` |
| Isa 8:2 | `attest` | `at test` |
| Isa 8:8 | `outspread` | `out spread` |
| Isa 14:20 | `nevermore` | `never more` |
| Isa 14:22 | `andremnant` | `and remnant` |
| Isa 15:2 | `wails` | `wail s` |
| Isa 15:3 | `wails` | `wail s` |
| Isa 18:4 | `sunshine` | `sun shine` |
| Isa 18:5 | `clears` | `clear s` |
| Isa 19:13 | `cornerstones` | `corner stones` |
| Isa 24:20 | `sways` | `s ways` |
| Isa 28:13 | `andtaken` | `and taken` |
| Isa 29:16 | `sayof` | `say of` |
| Isa 30:8 | `inscribe` | `in scribe` |
| Isa 30:14 | `shard` | `s hard` |
| Isa 30:23 | `theground` | `the ground` |
| Isa 30:30 | `cloudburst` | `cloud burst` |
| Isa 31:7 | `sinfully` | `sin fully` |
| Isa 34:5 | `thepeople` | `the people` |
| Isa 41:17 | `theLORD` | `the LORD` |
| Isa 47:2 | `throughthe` | `through the` |
| Isa 48:19 | `grains` | `grain s` |
| Isa 48:19 | `wouldnever` | `would never` |
| Isa 50:1 | `yourtransgressions` | `your transgressions` |
| Isa 50:10 | `obeys` | `obey s` |
| Isa 51:22 | `pleads` | `plead s` |
| Isa 56:3 | `fromhis` | `from his` |
| Isa 57:10 | `hopeless` | `hope less` |
| Isa 58:2 | `righteousnessand` | `righteousness and` |
| Isa 58:7 | `homeless` | `home less` |
| Isa 59:17 | `garmentsof` | `garments of` |
| Isa 61:3 | `ofrighteousness` | `of righteousness` |
| Isa 65:7 | `formerdeeds` | `former deeds` |
| Isa 66:3 | `slaughters` | `slaughter s` |
| Jer 2:3 | `cameupon` | `came upon` |
| Jer 2:25 | `hopeless` | `hope less` |
| Jer 3:1 | `wifeand` | `wife and` |
| Jer 3:2 | `waysides` | `way sides` |
| Jer 3:2 | `awaiting` | `a waiting` |
| Jer 3:13 | `favors` | `favor s` |
| Jer 4:3 | `notamong` | `not among` |
| Jer 5:1 | `thestreets` | `the streets` |
| Jer 6:27 | `metals` | `metal s` |
| Jer 11:23 | `theirpunishment` | `their punishment` |
| Jer 14:17 | `notcease` | `not cease` |
| Jer 16:4 | `beas` | `be as` |
| Jer 18:17 | `theday` | `the day` |
| Jer 19:13 | `godsshall` | `gods shall` |
| Jer 20:5 | `toBabylon` | `to Babylon` |
| Jer 22:2 | `yourservants` | `your servants` |
| Jer 23:32 | `donot` | `do not` |
| Jer 24:6 | `uproot` | `up root` |
| Jer 25:11 | `Babylonseventy` | `Babylon seventy` |
| Jer 29:1 | `eldersof` | `elders of` |
| Jer 31:39 | `Goah` | `Go ah` |
| Jer 32:29 | `withthe` | `with the` |
| Jer 33:22 | `sands` | `sand s` |
| Jer 34:9 | `enslave` | `en slave` |
| Jer 38:7 | `putJeremiah` | `put Jeremiah` |
| Jer 38:27 | `overheard` | `over heard` |
| Jer 42:11 | `amwith` | `am with` |
| Jer 43:12 | `cleans` | `clean s` |
| Jer 46:26 | `ofBabylon` | `of Babylon` |
| Jer 49:17 | `disasters` | `disaster s` |
| Jer 50:2 | `aredismayed` | `are dismayed` |
| Jer 51:46 | `oneyear` | `one year` |
| Jer 52:13 | `everygreat` | `every great` |
| Lam 1:1 | `citythat` | `city that` |
| Lam 1:2 | `weeps` | `weep s` |
| Lam 2:1 | `angerhas` | `anger has` |
| Lam 2:13 | `Imay` | `I may` |
| Lam 3:47 | `pitfall` | `pit fall` |
| Eze 1:15 | `foreach` | `for each` |
| Eze 6:6 | `bewaste` | `be waste` |
| Eze 7:19 | `stomachs` | `stomach s` |
| Eze 9:6 | `outright` | `out right` |
| Eze 13:17 | `theirown` | `their own` |
| Eze 14:22 | `Ihave` | `I have` |
| Eze 16:26 | `toprovoke` | `to provoke` |
| Eze 16:30 | `lovesick` | `love sick` |
| Eze 17:4 | `topmost` | `top most` |
| Eze 17:22 | `Iwill` | `I will` |
| Eze 17:22 | `topmost` | `top most` |
| Eze 18:17 | `obeys` | `obey s` |
| Eze 18:27 | `isjust` | `is just` |
| Eze 19:11 | `scepters` | `scepter s` |
| Eze 20:12 | `amthe` | `am the` |
| Eze 20:28 | `aromas` | `aroma s` |
| Eze 20:46 | `southland` | `south land` |
| Eze 21:24 | `thatyour` | `that your` |
| Eze 23:42 | `carefree` | `care free` |
| Eze 25:9 | `thecountry` | `the country` |
| Eze 27:6 | `inlaid` | `in laid` |
| Eze 29:1 | `tome` | `to me` |
| Eze 31:14 | `theclouds` | `the clouds` |
| Eze 32:25 | `themuncircumcised` | `them uncircumcised` |
| Eze 33:3 | `warns` | `warn s` |
| Eze 33:32 | `plays` | `play s` |
| Eze 37:24 | `inmy` | `in my` |
| Eze 39:1 | `againstyou` | `against you` |
| Eze 40:30 | `vestibules` | `vestibule s` |
| Eze 41:6 | `offsets` | `off sets` |
| Eze 41:12 | `thewall` | `the wall` |
| Eze 41:15 | `vestibules` | `vestibule s` |
| Eze 44:30 | `yourhouse` | `your house` |
| Eze 48:14 | `itis` | `it is` |
| Dan 1:10 | `youwould` | `you would` |
| Dan 3:2 | `justices` | `justice s` |
| Dan 3:3 | `justices` | `justice s` |
| Dan 3:16 | `Abed` | `A bed` |
| Dan 4:25 | `timeshall` | `time shall` |
| Dan 5:15 | `makeknown` | `make known` |
| Dan 6:13 | `pays` | `pay s` |
| Dan 7:14 | `thatshall` | `that shall` |
| Dan 8:14 | `mornings` | `morning s` |
| Dan 8:26 | `mornings` | `morning s` |
| Dan 9:16 | `cityJerusalem` | `city Jerusalem` |
| Dan 10:16 | `andspoke` | `and spoke` |
| Dan 10:21 | `contends` | `contend s` |
| Dan 11:24 | `hisfathers` | `his fathers` |
| Dan 12:6 | `longshall` | `long shall` |
| Hos 4:13 | `brides` | `bride s` |
| Hos 4:14 | `brides` | `bride s` |
| Hos 7:1 | `bandits` | `band its` |
| Hos 9:16 | `puttheir` | `put their` |
| Hos 11:4 | `eases` | `ease s` |
| Hos 12:1 | `windand` | `wind and` |
| Hos 14:8 | `evergreen` | `ever green` |
| Hos 14:9 | `theways` | `the ways` |
| Amo 2:8 | `theirGod` | `their God` |
| Amo 4:3 | `Harmon` | `Harm on` |
| Amo 6:10 | `anoints` | `anoint s` |
| Amo 7:14 | `herdsman` | `herds man` |
| Amo 8:5 | `offerwheat` | `offer wheat` |
| Amo 8:9 | `daylight` | `day light` |
| Amo 9:6 | `founds` | `found s` |
| Oba 1:7 | `haveprevailed` | `have prevailed` |
| Oba 1:21 | `Saviors` | `Savior s` |
| Mic 7:6 | `inlaw` | `in law` |
| Mic 7:9 | `pleads` | `plead s` |
| Nah 2:1 | `ramparts` | `ram parts` |
| Hab 1:7 | `fearsome` | `fear some` |
| Hab 1:10 | `andtake` | `and take` |
| Hab 2:11 | `woodwork` | `wood work` |
| Hab 2:12 | `founds` | `found s` |
| Zep 2:1 | `shameless` | `shame less` |
| Hag 2:16 | `onecame` | `one came` |
| Zec 5:7 | `leaden` | `lead en` |
| Zec 5:8 | `leaden` | `lead en` |
| Zec 7:10 | `evilagainst` | `evil against` |
| Zec 10:1 | `LORDin` | `LORD in` |
| Zec 12:10 | `weeps` | `weep s` |
| Zec 13:8 | `thirds` | `third s` |
| Zec 14:18 | `afflicts` | `afflict s` |
| Mal 2:16 | `withviolence` | `with violence` |
| Mat 10:32 | `acknowledges` | `acknowledge s` |
| Mat 10:35 | `daughterin` | `daughter in` |
| Mat 12:39 | `givento` | `given to` |
| Mat 14:3 | `brotherPhilip` | `brother Philip` |
| Mat 22:16 | `truthfully` | `truth fully` |
| Mat 23:27 | `whitewashed` | `white washed` |
| Mat 24:32 | `youknow` | `you know` |
| Mat 25:23 | `willset` | `will set` |
| Mat 27:60 | `theentrance` | `the entrance` |
| Mar 1:24 | `arethe` | `are the` |
| Mar 1:32 | `sundown` | `sun down` |
| Mar 4:37 | `windstorm` | `wind storm` |
| Mar 5:36 | `overhearing` | `over hearing` |
| Mar 6:48 | `headway` | `head way` |
| Mar 6:48 | `painfully` | `pain fully` |
| Mar 8:1 | `hisdisciples` | `his disciples` |
| Mar 9:1 | `untilthey` | `until they` |
| Mar 9:39 | `soonafterward` | `soon afterward` |
| Mar 11:15 | `andthose` | `and those` |
| Mar 13:9 | `insynagogues` | `in synagogues` |
| Luk 2:34 | `andrising` | `and rising` |
| Luk 6:45 | `hisevil` | `his evil` |
| Luk 7:12 | `considerable` | `consider able` |
| Luk 7:49 | `forgives` | `for gives` |
| Luk 8:18 | `hasnot` | `has not` |
| Luk 8:23 | `windstorm` | `wind storm` |
| Luk 11:22 | `divides` | `divide s` |
| Luk 12:1 | `meantime` | `mean time` |
| Luk 12:8 | `acknowledges` | `acknowledge s` |
| Luk 13:11 | `straighten` | `straight en` |
| Luk 15:9 | `Ihave` | `I have` |
| Luk 21:28 | `straighten` | `straight en` |
| Luk 23:56 | `thecommandment` | `the commandment` |
| Luk 24:18 | `visitor` | `visit or` |
| Joh 2:20 | `threedays` | `three days` |
| Joh 4:36 | `reaps` | `reap s` |
| Joh 4:37 | `reaps` | `reap s` |
| Joh 4:38 | `intotheir` | `into their` |
| Joh 5:23 | `nothonor` | `not honor` |
| Joh 6:12 | `leftover` | `left over` |
| Joh 8:54 | `yousay` | `you say` |
| Joh 11:47 | `performs` | `perform s` |
| Joh 14:9 | `hasseen` | `has seen` |
| Joh 19:26 | `nearby` | `near by` |
| Joh 20:4 | `outran` | `out ran` |
| Joh 20:29 | `notseen` | `not seen` |
| Joh 21:12 | `breakfast` | `break fast` |
| Joh 21:15 | `breakfast` | `break fast` |
| Act 2:22 | `attested` | `at tested` |
| Act 5:38 | `undertaking` | `under taking` |
| Act 7:6 | `enslave` | `en slave` |
| Act 7:58 | `thefeet` | `the feet` |
| Act 8:34 | `orabout` | `or about` |
| Act 10:6 | `seaside` | `sea side` |
| Act 10:24 | `calledtogether` | `called together` |
| Act 12:19 | `thatthey` | `that they` |
| Act 14:14 | `thecrowd` | `the crowd` |
| Act 15:21 | `readevery` | `read every` |
| Act 16:13 | `riverside` | `river side` |
| Act 17:30 | `overlooked` | `over looked` |
| Act 18:28 | `powerfully` | `power fully` |
| Act 19:1 | `inland` | `in land` |
| Act 19:12 | `andtheir` | `and their` |
| Act 21:4 | `weretelling` | `were telling` |
| Act 22:30 | `sethim` | `set him` |
| Act 23:3 | `whitewashed` | `white washed` |
| Act 25:6 | `nextday` | `next day` |
| Act 26:10 | `authorityfrom` | `authority from` |
| Act 27:12 | `southwest` | `south west` |
| Act 27:12 | `northwest` | `north west` |
| Rom 1:27 | `shameless` | `shame less` |
| Rom 1:31 | `heartless` | `heart less` |
| Rom 3:19 | `accountable` | `account able` |
| Rom 5:5 | `theHoly` | `the Holy` |
| Rom 10:12 | `richeson` | `riches on` |
| Rom 12:10 | `Outdo` | `Out do` |
| 1Co 2:13 | `truths` | `truth s` |
| 1Co 3:17 | `thattemple` | `that temple` |
| 1Co 4:11 | `homeless` | `home less` |
| 1Co 5:6 | `leavens` | `leaven s` |
| 1Co 5:10 | `sincethen` | `since then` |
| 1Co 12:24 | `presentable` | `present able` |
| 1Co 14:7 | `lifeless` | `life less` |
| 1Co 15:12 | `noresurrection` | `no resurrection` |
| 1Co 15:39 | `humans` | `human s` |
| 2Co 4:2 | `underhanded` | `under handed` |
| 2Co 4:17 | `slight` | `s light` |
| 2Co 6:5 | `sleepless` | `sleep less` |
| 2Co 7:5 | `turnfighting` | `turn fighting` |
| 2Co 7:6 | `downcast` | `down cast` |
| 2Co 8:19 | `actof` | `act of` |
| 2Co 10:14 | `comeall` | `come all` |
| 2Co 11:12 | `undermine` | `under mine` |
| 2Co 11:20 | `airs` | `air s` |
| 2Co 11:27 | `sleepless` | `sleep less` |
| 2Co 13:14 | `withyou` | `with you` |
| Gal 2:12 | `hedrew` | `he drew` |
| Gal 3:16 | `offsprings` | `off springs` |
| Gal 5:9 | `leavens` | `leaven s` |
| Eph 1:11 | `whoworks` | `who works` |
| Eph 3:6 | `thepromise` | `the promise` |
| Col 1:29 | `powerfully` | `power fully` |
| 2Ti 2:4 | `enlisted` | `en listed` |
| 2Ti 2:18 | `upsetting` | `up setting` |
| 2Ti 3:3 | `heartless` | `heart less` |
| Tit 1:11 | `upsetting` | `up setting` |
| Tit 2:14 | `ownpossession` | `own possession` |
| Heb 1:2 | `throughwhom` | `through whom` |
| Heb 2:3 | `attested` | `at tested` |
| Heb 2:6 | `somewhere` | `some where` |
| Heb 2:15 | `lifelong` | `life long` |
| Heb 4:4 | `somewhere` | `some where` |
| Heb 7:13 | `everserved` | `ever served` |
| Heb 8:6 | `enacted` | `en acted` |
| Heb 9:5 | `nowspeak` | `now speak` |
| Heb 11:12 | `grains` | `grain s` |
| Heb 11:14 | `homeland` | `home land` |
| Heb 11:33 | `enforced` | `en forced` |
| Heb 12:19 | `messages` | `message s` |
| Heb 12:25 | `warns` | `warn s` |
| Jam 2:10 | `accountable` | `account able` |
| Jam 5:12 | `letyour` | `let your` |
| 1Jo 2:22 | `theFather` | `the Father` |
| 1Jo 2:27 | `youabide` | `you abide` |
| 1Jo 4:4 | `whois` | `who is` |
| 3Jo 1:9 | `likes` | `like s` |
| Jud 1:7 | `undergoing` | `under going` |
| Jud 1:12 | `fruitless` | `fruit less` |
| Rev 2:22 | `onto` | `on to` |
| Rev 2:22 | `sickbed` | `sick bed` |
| Rev 3:9 | `liebehold` | `lie behold` |
| Rev 9:2 | `greatfurnace` | `great furnace` |
| Rev 13:13 | `performs` | `perform s` |
| Rev 14:9 | `andits` | `and its` |
| Rev 16:13 | `themouth` | `the mouth` |
| Rev 18:4 | `hersins` | `her sins` |
| Rev 18:14 | `splendors` | `splendor s` |
| Rev 21:5 | `Writethis` | `Write this` |

### 6-3. 끊긴 낱말 후보 (178곳) — 사람이 확인해야 함

`Com mandments`처럼 한 낱말이 끊긴 경우와, ESV가 하이픈으로 쓰는 지명이 하이픈 없이 끊긴 경우(`En mishpat` → `En-mishpat`)가 섞여 있습니다. 정리본은 원본보다 하이픈이 82개 적습니다.

| 절 | 현재 | 고친 형태 |
|---|---|---|
| Gen 14:7 | `En mishpat` | `Enmishpat` 또는 `En-mishpat` |
| Gen 14:7 | `Hazazon tamar` | `Hazazontamar` 또는 `Hazazon-tamar` |
| Gen 14:13 | `Amo rite` | `Amorite` 또는 `Amo-rite` |
| Gen 21:32 | `Abim elech` | `Abimelech` 또는 `Abim-elech` |
| Gen 23:17 | `Mach pelah` | `Machpelah` 또는 `Mach-pelah` |
| Gen 23:19 | `Mach pelah` | `Machpelah` 또는 `Mach-pelah` |
| Gen 31:47 | `Jegar sahadutha` | `Jegarsahadutha` 또는 `Jegar-sahadutha` |
| Gen 33:20 | `El Elohe` | `ElElohe` 또는 `El-Elohe` |
| Gen 35:18 | `Ben oni` | `Benoni` 또는 `Ben-oni` |
| Gen 36:13 | `Sham mah` | `Shammah` 또는 `Sham-mah` |
| Gen 36:18 | `Ohol ibamah` | `Oholibamah` 또는 `Ohol-ibamah` |
| Exo 3:8 | `Periz zites` | `Perizzites` 또는 `Periz-zites` |
| Exo 14:2 | `Pi hahiroth` | `Pihahiroth` 또는 `Pi-hahiroth` |
| Exo 14:9 | `Pi hahiroth` | `Pihahiroth` 또는 `Pi-hahiroth` |
| Exo 38:23 | `Ahis amach` | `Ahisamach` 또는 `Ahis-amach` |
| Num 26:12 | `Ja minites` | `Jaminites` 또는 `Ja-minites` |
| Num 26:13 | `Sha ulites` | `Shaulites` 또는 `Sha-ulites` |
| Num 26:24 | `Ja shubites` | `Jashubites` 또는 `Ja-shubites` |
| Num 26:26 | `Jah leelites` | `Jahleelites` 또는 `Jah-leelites` |
| Num 26:27 | `Zeb ulunites` | `Zebulunites` 또는 `Zeb-ulunites` |
| Deu 4:13 | `Com mandments` | `Commandments` 또는 `Com-mandments` |
| Jos 10:1 | `Adoni zedek` | `Adonizedek` 또는 `Adoni-zedek` |
| Jos 10:3 | `Adoni zedek` | `Adonizedek` 또는 `Adoni-zedek` |
| Jos 11:8 | `Misrephoth maim` | `Misrephothmaim` 또는 `Misrephoth-maim` |
| Jos 12:20 | `Shimron meron` | `Shimronmeron` 또는 `Shimron-meron` |
| Jos 13:6 | `Misrephoth maim` | `Misrephothmaim` 또는 `Misrephoth-maim` |
| Jos 15:27 | `Hazar gaddah` | `Hazargaddah` 또는 `Hazar-gaddah` |
| Jos 15:36 | `Sha araim` | `Shaaraim` 또는 `Sha-araim` |
| Jos 15:37 | `Migdal gad` | `Migdalgad` 또는 `Migdal-gad` |
| Jos 15:59 | `Beth anoth` | `Bethanoth` 또는 `Beth-anoth` |
| Jos 16:6 | `Taanath shiloh` | `Taanathshiloh` 또는 `Taanath-shiloh` |
| Jos 19:5 | `Beth marcaboth` | `Bethmarcaboth` 또는 `Beth-marcaboth` |
| Jos 19:5 | `Hazar susah` | `Hazarsusah` 또는 `Hazar-susah` |
| Jos 19:11 | `Jokne am` | `Jokneam` 또는 `Jokne-am` |
| Jos 19:21 | `En haddah` | `Enhaddah` 또는 `En-haddah` |
| Jos 19:21 | `Beth pazzez` | `Bethpazzez` 또는 `Beth-pazzez` |
| Jos 19:26 | `Shihor libnath` | `Shihorlibnath` 또는 `Shihor-libnath` |
| Jos 19:27 | `Beth emek` | `Bethemek` 또는 `Beth-emek` |
| Jos 19:34 | `Aznoth tabor` | `Aznothtabor` 또는 `Aznoth-tabor` |
| Jos 19:38 | `Migdal el` | `Migdalel` 또는 `Migdal-el` |
| Jos 19:45 | `Bene berak` | `Beneberak` 또는 `Bene-berak` |
| Jos 19:46 | `Me jarkon` | `Mejarkon` 또는 `Me-jarkon` |
| Jos 21:32 | `Hammoth dor` | `Hammothdor` 또는 `Hammoth-dor` |
| Jdg 5:14 | `lieutenant s` | `lieutenants` 또는 `lieutenant-s` |
| Jdg 7:24 | `Beth barah` | `Bethbarah` 또는 `Beth-barah` |
| Jdg 7:24 | `Beth barah` | `Bethbarah` 또는 `Beth-barah` |
| Jdg 13:25 | `Mahaneh dan` | `Mahanehdan` 또는 `Mahaneh-dan` |
| Jdg 15:19 | `En hakkore` | `Enhakkore` 또는 `En-hakkore` |
| Jdg 20:10 | `Gibe ah` | `Gibeah` 또는 `Gibe-ah` |
| 1Sa 1:1 | `Ramathaim zophim` | `Ramathaimzophim` 또는 `Ramathaim-zophim` |
| 1Sa 7:11 | `Beth car` | `Bethcar` 또는 `Beth-car` |
| 1Sa 13:16 | `Jon athan` | `Jonathan` 또는 `Jon-athan` |
| 1Sa 14:50 | `Ahima az` | `Ahimaaz` 또는 `Ahima-az` |
| 1Sa 17:1 | `Ephes dammim` | `Ephesdammim` 또는 `Ephes-dammim` |
| 1Sa 23:6 | `Ahim elech` | `Ahimelech` 또는 `Ahim-elech` |
| 1Sa 24:1 | `fol lowing` | `following` 또는 `fol-lowing` |
| 1Sa 27:7 | `Phil istines` | `Philistines` 또는 `Phil-istines` |
| 1Sa 30:28 | `Esh temoa` | `Eshtemoa` 또는 `Esh-temoa` |
| 1Sa 30:29 | `Ke nites` | `Kenites` 또는 `Ke-nites` |
| 2Sa 2:16 | `Helkath hazzurim` | `Helkathhazzurim` 또는 `Helkath-hazzurim` |
| 2Sa 3:17 | `el ders` | `elders` 또는 `el-ders` |
| 2Sa 8:1 | `Metheg ammah` | `Methegammah` 또는 `Metheg-ammah` |
| 2Sa 10:19 | `Am monites` | `Ammonites` 또는 `Am-monites` |
| 2Sa 17:4 | `el ders` | `elders` 또는 `el-ders` |
| 2Sa 18:29 | `Ahima az` | `Ahimaaz` 또는 `Ahima-az` |
| 2Sa 21:16 | `Ishbi benob` | `Ishbibenob` 또는 `Ishbi-benob` |
| 2Sa 21:19 | `Jaare oregim` | `Jaareoregim` 또는 `Jaare-oregim` |
| 2Sa 23:31 | `Abi albon` | `Abialbon` 또는 `Abi-albon` |
| 1Ki 4:9 | `Elonbeth hanan` | `Elonbethhanan` 또는 `Elonbeth-hanan` |
| 1Ki 11:31 | `Jer oboam` | `Jeroboam` 또는 `Jer-oboam` |
| 1Ki 14:25 | `Re hoboam` | `Rehoboam` 또는 `Re-hoboam` |
| 1Ki 14:30 | `Re hoboam` | `Rehoboam` 또는 `Re-hoboam` |
| 1Ki 15:20 | `Chin neroth` | `Chinneroth` 또는 `Chin-neroth` |
| 2Ki 11:2 | `Aha ziah` | `Ahaziah` 또는 `Aha-ziah` |
| 2Ki 15:1 | `Aza riah` | `Azariah` 또는 `Aza-riah` |
| 2Ki 17:30 | `Succoth benoth` | `Succothbenoth` 또는 `Succoth-benoth` |
| 2Ki 17:31 | `Sephar vaim` | `Sepharvaim` 또는 `Sephar-vaim` |
| 2Ki 18:9 | `Shal maneser` | `Shalmaneser` 또는 `Shal-maneser` |
| 2Ki 20:19 | `Heze kiah` | `Hezekiah` 또는 `Heze-kiah` |
| 2Ki 25:23 | `Tan humeth` | `Tanhumeth` 또는 `Tan-humeth` |
| 2Ki 25:23 | `Jaaza niah` | `Jaazaniah` 또는 `Jaaza-niah` |
| 1Ch 1:3 | `Methuse lah` | `Methuselah` 또는 `Methuse-lah` |
| 1Ch 1:29 | `Ne baioth` | `Nebaioth` 또는 `Ne-baioth` |
| 1Ch 2:51 | `Beth gader` | `Bethgader` 또는 `Beth-gader` |
| 1Ch 3:18 | `Hosh ama` | `Hoshama` 또는 `Hosh-ama` |
| 1Ch 3:20 | `Jushab hesed` | `Jushabhesed` 또는 `Jushab-hesed` |
| 1Ch 4:31 | `Beth marcaboth` | `Bethmarcaboth` 또는 `Beth-marcaboth` |
| 1Ch 4:43 | `Amalek ites` | `Amalekites` 또는 `Amalek-ites` |
| 1Ch 5:14 | `Je shishai` | `Jeshishai` 또는 `Je-shishai` |
| 1Ch 6:42 | `Zim mah` | `Zimmah` 또는 `Zim-mah` |
| 1Ch 6:79 | `Ked emoth` | `Kedemoth` 또는 `Ked-emoth` |
| 1Ch 6:80 | `Maha naim` | `Mahanaim` 또는 `Maha-naim` |
| 1Ch 7:10 | `Che naanah` | `Chenaanah` 또는 `Che-naanah` |
| 1Ch 7:10 | `Ahish ahar` | `Ahishahar` 또는 `Ahish-ahar` |
| 1Ch 8:5 | `Shephu phan` | `Shephuphan` 또는 `Shephu-phan` |
| 1Ch 11:13 | `Pas dammim` | `Pasdammim` 또는 `Pas-dammim` |
| 1Ch 15:20 | `Shemira moth` | `Shemiramoth` 또는 `Shemira-moth` |
| 1Ch 15:23 | `Elka nah` | `Elkanah` 또는 `Elka-nah` |
| 1Ch 16:5 | `Shemira moth` | `Shemiramoth` 또는 `Shemira-moth` |
| 1Ch 23:17 | `Re habiah` | `Rehabiah` 또는 `Re-habiah` |
| 1Ch 24:16 | `Petha hiah` | `Pethahiah` 또는 `Petha-hiah` |
| 1Ch 25:4 | `Romamti ezer` | `Romamtiezer` 또는 `Romamti-ezer` |
| 1Ch 25:4 | `Ma hazioth` | `Mahazioth` 또는 `Ma-hazioth` |
| 1Ch 25:31 | `Romamti ezer` | `Romamtiezer` 또는 `Romamti-ezer` |
| 2Ch 8:7 | `Per izzites` | `Perizzites` 또는 `Per-izzites` |
| 2Ch 17:8 | `Je honathan` | `Jehonathan` 또는 `Je-honathan` |
| 2Ch 20:2 | `Hazazon tamar` | `Hazazontamar` 또는 `Hazazon-tamar` |
| 2Ch 29:12 | `Ko hathites` | `Kohathites` 또는 `Ko-hathites` |
| Ezr 2:57 | `Shepha tiah` | `Shephatiah` 또는 `Shepha-tiah` |
| Ezr 2:59 | `Tel melah` | `Telmelah` 또는 `Tel-melah` |
| Ezr 5:14 | `Shesh bazzar` | `Sheshbazzar` 또는 `Shesh-bazzar` |
| Neh 3:15 | `Col hozeh` | `Colhozeh` 또는 `Col-hozeh` |
| Neh 6:14 | `No adiah` | `Noadiah` 또는 `No-adiah` |
| Neh 7:61 | `Tel melah` | `Telmelah` 또는 `Tel-melah` |
| Neh 10:4 | `Mal luch` | `Malluch` 또는 `Mal-luch` |
| Neh 10:7 | `Meshul lam` | `Meshullam` 또는 `Meshul-lam` |
| Neh 10:10 | `Sheb aniah` | `Shebaniah` 또는 `Sheb-aniah` |
| Neh 10:20 | `Meshul lam` | `Meshullam` 또는 `Meshul-lam` |
| Neh 10:21 | `Za dok` | `Zadok` 또는 `Za-dok` |
| Neh 10:22 | `Anai ah` | `Anaiah` 또는 `Anai-ah` |
| Neh 11:5 | `Col hozeh` | `Colhozeh` 또는 `Col-hozeh` |
| Neh 11:17 | `Je duthun` | `Jeduthun` 또는 `Je-duthun` |
| Neh 12:3 | `Sheca niah` | `Shecaniah` 또는 `Sheca-niah` |
| Neh 12:34 | `She maiah` | `Shemaiah` 또는 `She-maiah` |
| Job 8:16 | `a lush` | `alush` 또는 `a-lush` |
| Job 42:14 | `Keren happuch` | `Kerenhappuch` 또는 `Keren-happuch` |
| Psa 9:1 | `MUTH LABBEN` | `MUTHLABBEN` 또는 `MUTH-LABBEN` |
| Psa 60:1 | `SHUSHAN EDUTH` | `SHUSHANEDUTH` 또는 `SHUSHAN-EDUTH` |
| Psa 60:1 | `ARAM NAHARAIM` | `ARAMNAHARAIM` 또는 `ARAM-NAHARAIM` |
| Sol 7:4 | `Bath rabbim` | `Bathrabbim` 또는 `Bath-rabbim` |
| Sol 8:11 | `Baal hamon` | `Baalhamon` 또는 `Baal-hamon` |
| Isa 16:11 | `Kir hareseth` | `Kirhareseth` 또는 `Kir-hareseth` |
| Isa 27:12 | `Eu phrates` | `Euphrates` 또는 `Eu-phrates` |
| Jer 6:21 | `stumbling blocks` | `stumblingblocks` 또는 `stumbling-blocks` |
| Jer 12:9 | `hyena s` | `hyenas` 또는 `hyena-s` |
| Jer 39:3 | `Rab mag` | `Rabmag` 또는 `Rab-mag` |
| Jer 39:13 | `Rab mag` | `Rabmag` 또는 `Rab-mag` |
| Jer 40:8 | `Netha niah` | `Nethaniah` 또는 `Netha-niah` |
| Jer 44:30 | `Pharaoh Hophra` | `PharaohHophra` 또는 `Pharaoh-Hophra` |
| Jer 48:31 | `Kir hareseth` | `Kirhareseth` 또는 `Kir-hareseth` |
| Jer 49:9 | `grape gatherers` | `grapegatherers` 또는 `grape-gatherers` |
| Jer 50:29 | `Bab ylon` | `Babylon` 또는 `Bab-ylon` |
| Jer 51:59 | `Sera iah` | `Seraiah` 또는 `Sera-iah` |
| Jer 52:24 | `Zepha niah` | `Zephaniah` 또는 `Zepha-niah` |
| Eze 23:15 | `Bab ylonians` | `Babylonians` 또는 `Bab-ylonians` |
| Eze 39:15 | `Hamon gog` | `Hamongog` 또는 `Hamon-gog` |
| Eze 47:18 | `Da mascus` | `Damascus` 또는 `Da-mascus` |
| Dan 2:47 | `re vealer` | `revealer` 또는 `re-vealer` |
| Dan 3:16 | `Abed nego` | `Abednego` 또는 `Abed-nego` |
| Dan 4:1 | `peo ples` | `peoples` 또는 `peo-ples` |
| Dan 4:28 | `Neb uchadnezzar` | `Nebuchadnezzar` 또는 `Neb-uchadnezzar` |
| Dan 4:34 | `Neb uchadnezzar` | `Nebuchadnezzar` 또는 `Neb-uchadnezzar` |
| Dan 6:20 | `a tone` | `atone` 또는 `a-tone` |
| Hos 10:14 | `Beth arbel` | `Betharbel` 또는 `Beth-arbel` |
| Oba 1:5 | `grape gatherers` | `grapegatherers` 또는 `grape-gatherers` |
| Hag 1:12 | `She altiel` | `Shealtiel` 또는 `She-altiel` |
| Zec 4:9 | `Ze rubbabel` | `Zerubbabel` 또는 `Ze-rubbabel` |
| Mal 3:17 | `trea sured` | `treasured` 또는 `trea-sured` |
| Mat 6:28 | `Con sider` | `Consider` 또는 `Con-sider` |
| Mat 21:1 | `Beth phage` | `Bethphage` 또는 `Beth-phage` |
| Mat 26:17 | `Un leavened` | `Unleavened` 또는 `Un-leavened` |
| Mar 11:27 | `Jeru salem` | `Jerusalem` 또는 `Jeru-salem` |
| Mar 12:14 | `Cae sar` | `Caesar` 또는 `Cae-sar` |
| Mar 14:70 | `Cer tainly` | `Certainly` 또는 `Cer-tainly` |
| Mar 15:21 | `Alex ander` | `Alexander` 또는 `Alex-ander` |
| Luk 10:16 | `re jects` | `rejects` 또는 `re-jects` |
| Luk 11:15 | `Beelze bul` | `Beelzebul` 또는 `Beelze-bul` |
| Act 17:1 | `Apol lonia` | `Apollonia` 또는 `Apol-lonia` |
| Act 19:35 | `town clerk` | `townclerk` 또는 `town-clerk` |
| Act 22:24 | `tri bune` | `tribune` 또는 `tri-bune` |
| 1Co 7:34 | `be trothed` | `betrothed` 또는 `be-trothed` |
| 1Co 7:36 | `be trothed` | `betrothed` 또는 `be-trothed` |
| Col 4:17 | `re ceived` | `received` 또는 `re-ceived` |
| 1Ti 3:8 | `double tongued` | `doubletongued` 또는 `double-tongued` |
| 1Pe 1:1 | `Cap padocia` | `Cappadocia` 또는 `Cap-padocia` |
| 1Pe 1:2 | `accord ing` | `according` 또는 `accord-ing` |
| 1Pe 1:2 | `Spir it` | `Spirit` 또는 `Spir-it` |
| Rev 21:15 | `mea sure` | `measure` 또는 `mea-sure` |

## 7. 누락이 아닌 것 (정상)

- 개역개정 `(없음)` 15절: 사본에 없어 개역개정이 번호만 남긴 절 (마 17:21, 18:11, 23:14, 막 9:44, 9:46, 11:26, 15:28, 눅 17:36, 23:17, 행 8:37, 15:34, 24:7, 28:29, 롬 16:24, 고후 13:14)
- 개역개정 `(N절에 포함)` 13절: 앞 절과 합쳐 번역한 절 (신 6:19, 15:5, 30:10, 대상 16:13, 시 92:2–3, 105:6, 렘 32:4–5, 33:11, 겔 24:5, 행 15:26, 롬 9:2)
- ESV 빈 절 17절: ESV가 본문에서 뺀 절 (마 12:47, 17:21, 18:11, 23:14, 막 7:16, 9:44, 9:46, 11:26, 15:28, 눅 17:36, 23:17, 요 5:4, 행 8:37, 15:34, 24:7, 28:29, 롬 16:24). 표기는 빈칸, `(None)`, `(Empty)`가 섞여 있음
- 괄호가 한 절 안에서 닫히지 않는 92곳: 여러 절에 걸친 괄호 설명 (예: 신 2:10–12), 두 번역이 같은 구조
- ESV 시편 107편: 1절 앞에 대문자 표제가 붙어 있음 (예: `TO THE CHOIRMASTER. A PSALM OF DAVID…`). 개역개정 파일에는 표제가 없어서, 한/영 슬라이드에서 영어에만 표제가 나옴
