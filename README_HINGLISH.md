# RawFact Publisher • Windows guide

## Windows par start karo

1. ZIP ko **Extract All** karke ek naya folder banao. Apni purani working copy overwrite mat karo.
2. [Python 3.12](https://www.python.org/downloads/windows/) install karo. Python 3.11 bhi use kar sakte ho. Installer mein PATH option select karo.
3. **START_WINDOWS.bat** double-click karo. Pehli baar internet se Python packages install honge. Terminal open rakho. Browser na khule to terminal mein diya local address kholo.
4. Bina login test karne ke liye **Try a Hindi example** dabao. Metadata edit karke score dekho aur JSON save karo. Apna video select karte hi example clear ho jayega.

Agar pehle se ye app use karte ho, purane aur naye instance ek saath mat chalao. Nayi copy mein duplicate history blank hogi. Purani history chahiye to dono apps band karke purane folder se sirf local_data/uploads.sqlite3 ki backup copy nayi copy ke khaali local_data folder mein rakho. Existing database overwrite mat karo. Token aur secret files share mat karna.

## Apne video ka title aur description

- Video select karo. Title, description, keyword, tags aur hashtags khud bhi bhar sakte ho.
- Optional AI ke liye [Google AI Studio](https://aistudio.google.com/apikey) mein available video-capable model ka exact ID aur API key sidebar mein daalo. Zero spend ke liye pehle project ki billing aur quota check karo. App tumhara plan verify nahi kar sakta.
- **Generate SEO with Gemini** selected file ko Google ko bhejta hai. App remote file delete karne ki koshish karta hai. Confidential video ke liye manual mode use karo.
- Actual scene, narration aur generated text match karo. Score local checklist hai. 100/100 se relevance, accuracy ya views guarantee nahi hote.

## YouTube ko pehli baar connect karna

1. Apne [Cloud project mein YouTube Data API](https://console.cloud.google.com/apis/library/youtube.googleapis.com) enable karo.
2. [Google Auth Platform](https://console.cloud.google.com/auth/overview) mein consent settings complete karo. Testing mein ho to apna Google account test users mein add karo. App youtube.upload aur youtube.readonly scopes use karta hai.
3. Desktop app OAuth client ka JSON download karo. Uska naam client_secrets.json rakhkar app.py ke paas rakho. Windows mein double extension check karo.
4. **Connect YouTube** dabao. Sirf apne project aur intended channel ko authorize karo. Channel ID ko [YouTube account](https://www.youtube.com/account_advanced) se match karo. Login token local_data mein save hota hai.

## Draft ya schedule

Default **Private draft** hai. Schedule chahiye to **Schedule** select karo. Time IST mein hai. Kal subah 8 baje prefill hota hai. Shaam ke liye 18:00 choose karo. Upload aur processing ke liye kaafi time do. App do minute ya usse kam ka gap reject karta hai.

Audience aur synthetic media disclosure sahi bharo. Channel, rights, metadata aur time verify karke final checkbox select karo. Actual upload ke liye upload button dabana zaroori hai. Upload complete hone tak app open rakho. Schedule ki final confirmation [YouTube Studio](https://studio.youtube.com/) mein dekho. Processing ya account restrictions se publication ruk sakti hai.

| History mein kya dikha | Kya karna hai |
| --- | --- |
| scheduled | API lookup mein requested time match hua. Studio mein restrictions check karo. |
| private | Draft private hai. Koi publish time report nahi hua. |
| uploaded / check Studio | ID mili, lekin final status verify nahi hua. Studio mein ID check karo. |
| pending / uncertain | Repeat upload mat karo. Pehle confirm karo ki upload chal nahi raha aur Studio mein file nahi hai. Tabhi pending receipt clear karo. |

History local hai. Same channel aur same file bytes par duplicate block hota hai. Re-encoded file, doosre computer ya doosri app se hua upload detect nahi hoga.

## Troubleshooting

- 401/403 par correct OAuth project, test user, scopes aur channel check karo. 429 par quota reset ka wait karo.
- Python setup fail ho to folder mein terminal se neeche wali commands chalao.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Tests ke liye setup ke baad **TEST_WINDOWS.bat** dabao. Tests real upload nahi karte.
