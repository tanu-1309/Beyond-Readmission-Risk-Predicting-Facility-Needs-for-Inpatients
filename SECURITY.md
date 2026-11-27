# Accounts and security
* **First run:** open the website on the server computer and create the administrator account.
* **Staff:** the administrator adds one account per person on the Admin page, and can reset passwords or turn accounts off.
* **Run for this computer only:** `python code/postacute/app.py`
* **Share with the department network:** `python code/postacute/app.py --share`, then others open `https://<server-computer-IP>:8502`.
  The certificate is self-made, so browsers show a warning the first time. Windows may ask to allow Python through the firewall.
* **Protections:** salted password hashes, 10-character minimum, lockout after 5 wrong tries, 30-minute idle sign-out, CSRF token, activity record.
* **Data:** `data/desk.db` (accounts, plans, bookings) and `data/secret.key`. Keep both private; they are excluded from Git and the zip.
* **Not enough for real patient data:** no security audit, two-factor sign-in, database encryption, backups or health-privacy compliance.
