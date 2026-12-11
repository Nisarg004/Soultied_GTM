# Soultied prototype, with the GTM machine inside

A guided, 13-step walkthrough of soultied.app with our GTM machine in it. Follow one fictional
couple, Aanya and Rohan, from building a room to staying on Plus. Each step shows what Aanya or
Rohan sees on the left (the room, an email, Rohan's browser) and, on the right, what is happening
and what our machine does, in plain words. Use Back and Next, or the arrow keys. The top bar
jumps to a part of the journey.

This is **not** the real app and holds none of its code or art. The room is drawn by our own
renderer (`gtm/render/room_card.py`), and every couple is fictional.

```bash
make demo        # once, in another terminal: fills data/demo.db and starts the console on :8501
make prototype   # builds prototype/generated/ and serves http://127.0.0.1:8520
```

If the console runs on another port, add it to the address: `http://127.0.0.1:8520/?console=8511`.
