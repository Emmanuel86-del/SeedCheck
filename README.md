# SeedCheck on Vercel
1. Upload app.py, core.py, chat.py, test_app.py, requirements.txt, vercel.json to the TOP level of the repo.
2. In Vercel > Storage, add a Postgres database (Neon) and connect it to this project.
3. In Settings > Environment Variables add ADMIN_PASSWORD, SMS_SECRET, CRON_SECRET
   (long random text), then AT_USERNAME and AT_API_KEY for Africa's Talking.
   Check that DATABASE_URL was added by step 2.
4. Redeploy. Open the site and log in as admin.
5. Africa's Talking incoming SMS callback: https://seedcheck-inky.vercel.app/sms/YOUR_SMS_SECRET
The follow-up job runs daily at about 09:00 Nairobi time.
Local test: python test_app.py  |  python chat.py
Without AT_API_KEY, replies are only printed in the logs, not sent.
