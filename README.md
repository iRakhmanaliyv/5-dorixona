autentifikatsiya

POST /api/auth/login/ - tizimga kirsh login parol yuborb access bn refresh token olsh

POST /api/auth/refresh/ - eskrgan access token orniga refresh bn yangisini olsh

GET /api/auth/me/ - xozirgi profil boyicha rol bn malumotlarni korsh

yetkazberuvchilar

GET /api/suppliers/ - hamma dostavshik va postavshikla royxatini olsh

POST /api/suppliers/ - yangi yetkazib beruvchi firmami qoshsh

dorilar katalogi

GET /api/medicines/ - katalokdagi barcha dorilani krib chqsh

POST /api/medicines/ - yangi dori turini shtrixkod va xususiyati bn qoshsh

GET /api/medicines/{id}/ - bita dorini id raqami bn topb krmoq

PATCH /api/medicines/{id}/ - dorini nomini yo minimal qoldiqni qisman ozgartsh

DELETE /api/medicines/{id}/ - dorini sistemadan uchrb tawlash

GET /api/medicines/barcode/{barcode}/ - shtrixkodni skaner qb dorini topsh

dori partiyalari

GET /api/batches/ - krib kegan hamma partiyala spiskasini korsh

POST /api/batches/ - yangi partiya yaratsh mudat va narxlari bn

GET /api/batches/{id}/ - bitta partiyani idisi boyicha korish

PATCH /api/batches/{id}/ - partiya sanasi yo narxlarini ozgartersh

kirim va chiqim harakatlari

GET /api/stock-in/ - omborga kiringan barcha hujatla tarixini korsh

POST /api/stock-in/ - omborga dori kirim qb zapasni oshrish

GET /api/stock-out/ - ombordan chqib ketgan sotilga va spani tarixi

POST /api/stock-out/ - ombordan dori chqim qb qoldiqni kamaytsh

ombor qoldiqi va hisobotlar

GET /api/stock/ - ombortdagi umumiy dorila va qoldigi

GET /api/stock/batches/ - xar bir partiya kesimida alohda qoldiqni korsh

GET /api/stock/expiring/ - yaroqlik muddati utshiga oz qogan partiyala

GET /api/stock/expired/ - yaroqlik muddati utb ketgan brak dorila

GET /api/stock/low/ - miqdori min qoldiqdan kamayp ketgan dorila

GET /api/stock/movements/ - ombordagi hamma krim chqim dvijeniyalari

GET /api/reports/summary/ - obshi hisobot jami dorila ombor summasi va mddati yaqinla# kotta_loyiha
