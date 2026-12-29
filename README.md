# SeedCheck (pilot version)
Needs Python 3.8+. No packages to install.

## Try it now (no accounts, no cost)
    python test_app.py
    python app.py chat      # type: hi, yes, then answer; type day10 and press Enter

## Connect real SMS (Africa's Talking)
1. Create an account and start in the sandbox.
2. Set AT_USERNAME, AT_API_KEY, SMS_SECRET (long random text), ADMIN_PASSWORD.
3. Run `python app.py` on a server behind HTTPS.
4. Set the incoming SMS callback URL to https://YOUR-DOMAIN/sms/YOUR-SECRET
5. Run `python app.py remind` once a day (cron), with the same variables.
Dashboard: https://YOUR-DOMAIN/ (user: admin).

## Before real farmers
- Check Africa's Talking's current docs, sender/shortcode setup and SMS prices.
- Check Data Protection Act duties, including registration. Back up seedcheck.db securely.
- Not included: photos, WhatsApp, Kiswahili, automatic warnings to farmers.
