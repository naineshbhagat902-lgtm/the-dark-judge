# नरक.exe | यमराज का दरबार (Streamlit)

यमराज के दरबार का real-time confession game। पूरा app एक ही फ़ाइल `app.py` में है। Voice-over सिर्फ़ हिंदी और मराठी में है (gTTS)।

## Files
| File | काम |
|---|---|
| `app.py` | पूरा app: UI, SQLite backend, scoring engine, leaderboard, voice-over |
| `requirements.txt` | `streamlit`, `gTTS` |
| `.streamlit/config.toml` | dark theme |
| `.gitignore` | `.db` aur secrets git mein nahi jayenge |

## Local run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud par deploy
1. In files ko GitHub repo ke root mein push karo (purani Node.js files hata do).
2. https://share.streamlit.io par login karo, **Create app** dabao.
3. Repo aur branch chuno, **Main file path** mein `app.py` likho.
4. **Advanced settings > Secrets** mein ye daalo:
   ```toml
   ADMIN_KEY = "apna-password"
   ```
5. **Deploy** dabao.

## Exhibition mein kaise use karein
- Visitors ke liye deployed URL ka QR code banao (qr-code-generator.com).
- Projector par `<URL>/?view=board` kholo. Leaderboard har 3 second mein khud refresh hota hai.
- Sidebar se hindi/marathi chuno. Verdict ki voice-over usi bhasha mein chalti hai.
- Sidebar ke Admin section mein password daalkar "क़यामत बटन" se sab reset karo.

## Dhyan rakhne wali baatein
- Database temporary storage mein hai (SQLite). App restart ya sleep hone par data reset ho jata hai. Exhibition se pehle app khol kar rakho.
- Voice-over ke liye internet chahiye (gTTS Google ki service use karta hai).
- Browser kabhi autoplay rok sakta hai. Tab audio player mein play dabao.

## Backend concepts (viva ke liye)
- Sin Scoring Engine: `weight x (0.6 + 0.2 x severity) x (1 + 0.25 x repeats)`
- SQL schema (players, confessions, meta) aur indexing
- Rate limiting (4 second cooldown), profanity filter, input validation
- Auto-refresh live board (`st.fragment(run_every=3)`)
- Admin-protected reset, secrets management
