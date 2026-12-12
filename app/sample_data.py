"""Built-in sample posts so people can try the app without an Apify token.

A fictional music festival ("Sunwave Fest") over six weeks: excitement at the
line-up announcement, then complaints about ticket prices and queues.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import Post

_RAW = [
    # (days ago, platform, author, text, likes)
    (41, "x", "beatsbyamara", "Sunwave Fest line-up just dropped and I am SCREAMING. Best line-up in years 🔥", 412),
    (40, "tiktok", "festfam", "POV: you see your fave artist on the Sunwave poster #sunwavefest", 2380),
    (40, "instagram", "lagosvibes", "Already planning outfits for Sunwave. Who's coming with me?", 310),
    (39, "reddit", "u/gigguy", "Sunwave line-up thread: honestly a strong mix of local and international acts.", 88),
    (38, "x", "kudzai_m", "Love that Sunwave added more local artists this year. Representation matters.", 156),
    (35, "tiktok", "danceqween", "Practising my Sunwave choreo already 😂 #sunwavefest", 1720),
    (33, "x", "budgetraver", "Sunwave early bird tickets sold out in 4 minutes?? The site crashed for me 3 times.", 503),
    (33, "reddit", "u/ticketwatch", "Ticket site crashed, now tier 2 is 40% more expensive. Not great, Sunwave.", 240),
    (32, "instagram", "neo.sounds", "Got my Sunwave tickets!! Worth every cent for this line-up", 98),
    (30, "x", "thandi_writes", "Sunwave prices are getting out of reach for students. Feels like it's not for us anymore.", 721),
    (28, "tiktok", "festfam", "Rating Sunwave ticket tiers: VIP is lowkey a scam #sunwavefest", 3100),
    (27, "reddit", "u/ecofan", "Glad Sunwave is going plastic-free this year. More festivals should do this.", 132),
    (25, "instagram", "greenbeats", "Sunwave's sustainability plan looks legit. Refill stations everywhere 🌱", 205),
    (21, "x", "logisticslee", "Has Sunwave said anything about shuttle buses? Last year the parking was chaos.", 87),
    (20, "reddit", "u/gigguy", "Sunwave still hasn't published transport info. Last year people waited 3 hours for buses.", 190),
    (18, "tiktok", "travelwithtee", "Flying in for Sunwave! Any tips for first timers?", 640),
    (14, "x", "sunwave_superfan", "Sunwave set times are out and the clashes are brutal 😭", 380),
    (13, "instagram", "lagosvibes", "Set times look good to me! Can't wait 🎶", 120),
    (12, "x", "budgetraver", "Sunwave finally announced free shuttles. About time, but thank you!", 260),
    (10, "reddit", "u/ticketwatch", "Resale prices for Sunwave are insane. 3x face value on some sites.", 310),
    (8, "tiktok", "danceqween", "One week to Sunwave and I'm not ready emotionally #sunwavefest", 2900),
    (7, "x", "kudzai_m", "The Sunwave app is actually useful this year: map, set times, water points.", 95),
    (5, "instagram", "neo.sounds", "Sunwave day 1 was MAGIC. That sunset set... no words.", 840),
    (5, "x", "thandi_writes", "Queue for Sunwave entry was 2 hours in the heat. Security was understaffed.", 1100),
    (4, "tiktok", "festfam", "Sunwave day 2 vlog: the crowd energy was unreal #sunwavefest", 5400),
    (4, "reddit", "u/ecofan", "Water refill points ran dry by 4pm on day 2 at Sunwave. Plastic-free doesn't work without water.", 410),
    (3, "x", "logisticslee", "Shuttles out of Sunwave ran smoothly tonight. Big improvement on last year.", 140),
    (2, "instagram", "greenbeats", "Sunwave crew cleaned the grounds overnight. Respect to the volunteers 🙌", 330),
    (1, "x", "beatsbyamara", "Post-Sunwave blues. Best weekend of the year despite the queues.", 610),
    (1, "reddit", "u/gigguy", "Sunwave review: great music, better transport, but entry queues and water need fixing.", 275),
]


def sample_posts() -> list[Post]:
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    posts = []
    for i, (days, platform, author, text, likes) in enumerate(_RAW):
        posts.append(
            Post(
                id=f"sample-{i}",
                platform=platform,
                source=f"{platform} (sample)",
                text=text,
                author=author,
                url=None,
                created_at=now - timedelta(days=days),
                likes=likes,
            )
        )
    return posts


SAMPLE_CONTEXT = (
    "Sunwave Fest is a three-day music festival on the coast. Our goal for this year was to make the festival "
    "feel more inclusive and affordable for young local fans, to showcase more local artists, and to fix last "
    "year's transport problems. We also launched a plastic-free sustainability plan. We want to know whether the "
    "online conversation shows we delivered on those goals and what we should fix before next year."
)
