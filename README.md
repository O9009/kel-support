# Kel Support

<div dir="rtl">

תוכנת תמיכה מרחוק ל-Windows בעברית, במיתוג kel1.com. מבוססת על [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5.

## בניית ה-EXE

1. פותחים ב-GitHub מאגר **ציבורי** חדש ומעלים אליו את כל הקבצים, כולל התיקייה `.github`.
2. נכנסים ל-Actions, בוחרים Build Windows EXE ולוחצים Run workflow.
3. בסיום מורידים מ-Artifacts שבתחתית עמוד ההרצה שני קבצים: גרסה ניידת, וגרסה ששמה מסתיים ב-`install.exe` ופותחת את ההתקנה.

## שינוי מיתוג

- שם, אתר ושרת: `brand/brand.json`. שם התוכנה באנגלית וללא רווחים.
- אופן ההתחברות: `access_mode` הוא `click` (אישור בלחיצה), `password` או `both`. ‏`numeric_password` קובע סיסמה חד-פעמית של מספרים בלבד.
- כרטיס "התקן" ושורת הקרדיט במסך הראשי: `show_install_card` ו-`show_credit_on_main`. הקרדיט נשאר תמיד במסך "אודות".
- לוגו: מחליפים את `brand/logo.png` בתמונה ריבועית, רצוי 1024×1024.

## שרת משלך (לא חובה)

מריצים את `server/docker-compose.yml` על VPS, ממלאים את `server_host` ואת `server_key` ובונים מחדש.

## רישיון

AGPL-3.0. מי שמקבל את התוכנה זכאי לקבל גם את קוד המקור, כולל השינויים. לכן המאגר צריך להישאר זמין, ואין להסיר את הקרדיט ל-RustDesk.

</div>
