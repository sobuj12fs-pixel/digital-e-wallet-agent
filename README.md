# Digital E-Wallet Agent

বাংলা-ভিত্তিক একটি ছোট Flask অ্যাপ: গ্রাহক আবেদন/Transaction ID জমা দিতে পারে, স্ট্যাটাস দেখতে পারে এবং Admin ম্যানুয়ালি আবেদন Approve/Reject করতে পারে।

## গুরুত্বপূর্ণ সীমাবদ্ধতা
- এটি **পেমেন্ট গেটওয়ে নয়**। bKash/Nagad/Rocket-এ টাকা পাঠায় না এবং Transaction ID স্বয়ংক্রিয়ভাবে যাচাই করে না।
- Approve করার আগে আপনার অনুমোদিত অফিসিয়াল মার্চেন্ট/ওয়ালেট চ্যানেলে লেনদেন যাচাই করুন।
- কোনো PIN, OTP, পাসওয়ার্ড বা কার্ড তথ্য সংগ্রহ করবেন না।
- বাস্তব ব্যবহারের আগে HTTPS, ব্যাকআপ, শক্তিশালী পাসওয়ার্ড, rate limiting এবং গোপনীয়তা/আইনি পর্যালোচনা যোগ করুন।

## লোকাল রান
1. Python 3.10+ ইনস্টল করুন।
2. `pip install -r requirements.txt`
3. Admin password hash বানান:
   ```bash
   python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('আপনার-শক্তিশালী-পাসওয়ার্ড'))"
   ```
4. Environment variables সেট করুন:
   - `SECRET_KEY`: লম্বা random secret
   - `ADMIN_USERNAME`: Admin username
   - `ADMIN_PASSWORD_HASH`: আগের ধাপে তৈরি hash
   - `DATABASE_PATH`: `wallet.db`
5. `python app.py` চালান এবং `http://127.0.0.1:5000` খুলুন।

## Render-এ Deploy
1. ZIP extract করে ফাইলগুলো GitHub repository-র root-এ upload করুন।
2. Render-এ New > Blueprint নির্বাচন করে GitHub repository connect করুন; `render.yaml` ব্যবহার হবে।
3. Render Environment-এ `ADMIN_PASSWORD_HASH`-এ নিজের password hash দিন। `SECRET_KEY` Render নিজে generate করবে।
4. Deploy শেষ হলে Render-এর দেওয়া URL খুলুন। Admin পেজ: `/admin/login`।
5. Persistent Disk ব্যবহারের জন্য Render account/plan-এ disk support ও billing শর্ত যাচাই করুন।

## Admin নিরাপত্তা
Default username `admin`, কিন্তু password hash না থাকলে login বন্ধ থাকবে। Deploy করার আগে অবশ্যই নিজের শক্তিশালী password hash সেট করুন। Public repository-তে password বা secret commit করবেন না।
