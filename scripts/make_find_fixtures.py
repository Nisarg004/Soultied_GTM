"""Rebuild find/fixtures/public_posts.json. These posts are invented for the demo, not copied from anyone."""
from __future__ import annotations

import json

from gtm.config import ROOT

OK, NO = True, False
POSTS: list[tuple[str, bool]] = [
    ("My girlfriend and I just went long-distance. How can we watch Netflix together without one of us lagging behind?", OK),
    ("Is there a way to have a movie night when we're in different cities? We both have laptops.", OK),
    ("Screen share keeps going black when we try to watch a show. Is there a better way?", OK),
    ("Looking for a watch party option for Prime Video. It's just for the two of us, not a big group.", OK),
    ("Can two people watch JioHotstar together if one of us is in Canada and has their own account?", OK),
    ("We want to watch the same show tonight, 9 time zones apart. How do you keep it in sync?", OK),
    ("I'm leaving for a semester abroad next week. What habits helped you two in the first month?", OK),
    ("My partner got a job offer in another city. How do we get ready for the distance?", OK),
    ("Moving to Toronto for my master's while he stays in Delhi. Any tips for making the goodbye easier?", OK),
    ("We're about to start long distance after graduation. What do you wish you'd set up first?", OK),
    ("It's our first month apart, and our calls have turned into 'how was your day'. Any ideas?", OK),
    ("The time zones are so hard. He's asleep when I finish work. What do you do together?", OK),
    ("We run out of things to talk about on calls, and I feel bad about it. Is that normal?", OK),
    ("I miss her most on Sunday evenings. What small things make long-distance feel closer?", OK),
    ("We met online and we've never met in person. How do you build routines across an ocean?", OK),
    ("We're waiting on a visa, maybe for another eight months. How do you keep things fun?", OK),
    ("We live in different countries and can't visit until spring. Ideas for staying close?", OK),
    ("How can we watch Crunchyroll together long-distance? Asking in a community that bans self-promotion.", NO),
    ("What's a good long-distance movie night setup? The rules here say no links to your own product.", NO),
    ("I'm 16 and my boyfriend is moving away for school. How do we watch movies together?", OK),
    ("17F here. How do I make long distance work when my parents won't let me call late?", OK),
    ("We're both in high school and I'm moving to another state. Any long-distance tips?", OK),
    ("Since the move I feel hopeless and I can't go on like this.", OK),
    ("I've had panic attacks every night since he moved away.", OK),
    ("He tracks my location now that we're long-distance, and I'm scared of him.", OK),
    ("She threatened me when I missed our video call. We're long-distance.", OK),
    ("We broke up two weeks after I moved for work. How do you get over it?", OK),
    ("My ex wants to try long distance again. Is it worth it?", OK),
    ("What's the best laptop for editing photos under 60,000 rupees?", OK),
    ("Any recommendations for a quiet cafe to work from on Saturdays?", OK),
    ("Which sci-fi series should I start next? I like slow ones.", OK),
    ("Does anyone know when the new season comes out?", OK),
]


def main() -> None:
    data = {
        "note": "FIXTURES: invented, public-style posts for offline demos. None of them were written by a real person.",
        "posts": [
            {"source": "fixture", "url": f"https://example.com/fixture/{i:02d}", "text": text, "promo_allowed": allowed}
            for i, (text, allowed) in enumerate(POSTS, start=1)
        ],
    }
    path = ROOT / "find" / "fixtures" / "public_posts.json"
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(POSTS)} fixture posts to {path}")


if __name__ == "__main__":
    main()
