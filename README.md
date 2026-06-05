# 🤖 Referral Bot — O'rnatish qo'llanmasi

## 1. BotFather dan token olish
1. Telegramda @BotFather ga yozing
2. `/newbot` yuboring
3. Bot nomini yozing (masalan: `Mening Referral Botim`)
4. Bot username yozing (masalan: `mening_ref_bot`)
5. Token olasiz — uni saqlab qo'ying!

---

## 2. Botni ishga tushirish

### Python o'rnatish (agar yo'q bo'lsa)
```
https://python.org dan yuklab oling
```

### Kutubxonalarni o'rnatish
```bash
pip install -r requirements.txt
```

### Token qo'yish
`bot.py` faylida shu qatorni toping:
```python
TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
```
`YOUR_BOT_TOKEN_HERE` o'rniga o'z tokeningizni yozing.

### Botni ishga tushirish
```bash
python bot.py
```

---

## 3. Guruhga qo'shish
1. Botni guruhingizga qo'shing
2. Botga **admin huquqi** bering (muhim!)
3. "Members" huquqi bo'lishi kerak

---

## 4. Buyruqlar

### 👑 Admin uchun:
| Buyruq | Nima qiladi |
|--------|-------------|
| `/newgame` | Yangi o'yin boshlaydi, tugma chiqaradi |
| `/endgame` | O'yinni tugatadi, g'olib e'lon qiladi |
| `/reset` | Natijalarni nolga tushiradi |

### 👤 Hammaga:
| Buyruq | Nima qiladi |
|--------|-------------|
| `/top` | Top 10 natijalar |
| `/mystats` | Mening natijam va o'rnim |
| `/help` | Yordam |

---

## 5. O'yin qanday ishlaydi

```
1. Admin /newgame → guruhda "✅ O'yinga qo'shilish" tugmasi chiqadi
2. Ishtirokchilar tugmani bosib qo'shiladi
3. Kimdir guruhga yangi odam qo'shsa → bot avtomatik hisoblab +1 beradi
4. /top → hozirgi natijalar ko'rinadi
5. Admin /endgame → o'yin tugaydi, g'olib e'lon qilinadi
```

---

## ⚠️ Muhim eslatmalar
- Bot **admin** bo'lishi kerak — aks holda yangi a'zolarni ko'rmaydi
- Faqat o'yinga qo'shilgan odamlar (+tugma bosganlar) hisoblanadi
- Ma'lumotlar `bot_data.db` faylida saqlanadi

---

## 🆘 Muammo chiqsa
- Token noto'g'ri: `ERROR: Unauthorized` — tokenni tekshiring
- Bot yangi a'zolarni ko'rmayapti: botga admin huquqi bering
